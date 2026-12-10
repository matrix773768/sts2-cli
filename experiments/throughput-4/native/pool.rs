//! Fixed worker pool for battle futures. Only dispatcher-owned tasks may be resumed.
use super::{collect, Assets, Features, Net, Policy, Rules, Value};
use super::transport::Exchange;
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::future::Future;
use std::fs::File;
use std::io::{self, BufRead, BufReader, Write};
use std::os::windows::io::{FromRawHandle, RawHandle};
use std::pin::Pin;
use std::sync::{mpsc, Arc};
use std::task::{Context, Poll, Waker};
use std::time::Instant;

const FRAME_LIMIT: usize = 16 * 1024 * 1024;

enum Command {
    Start(u64, Value),
    Reply(u64, u32, String),
    Cancel(u64),
    Eof,
}

fn read_command(input: &mut impl BufRead) -> io::Result<Command> {
    fn invalid(reason: &str) -> io::Error { io::Error::new(io::ErrorKind::InvalidData, reason) }
    let mut header = Vec::new();
    if std::io::Read::take(&mut *input,129).read_until(b'\n', &mut header)? == 0 { return Ok(Command::Eof); }
    if !header.ends_with(b"\n") || header.len() > 128 { return Err(invalid("invalid pool header")); }
    let header = std::str::from_utf8(&header).map_err(|_| invalid("header encoding"))?;
    let fields: Vec<_> = header.split_ascii_whitespace().collect();
    let [kind, id, sequence, length] = fields.as_slice() else { return Err(invalid("header shape")); };
    let id: u64 = id.parse().map_err(|_| invalid("battle identity"))?;
    let sequence: u32 = sequence.parse().map_err(|_| invalid("request sequence"))?;
    let length: usize = length.parse().map_err(|_| invalid("body length"))?;
    if length > FRAME_LIMIT { return Err(invalid("oversized pool frame")); }
    let mut raw = vec![0; length];
    input.read_exact(&mut raw)?;
    match (*kind, sequence, length) {
        ("S", 0, 1..) => Ok(Command::Start(id, serde_json::from_slice(&raw)?)),
        ("R", 1.., 1..) => Ok(Command::Reply(id, sequence,
            String::from_utf8(raw).map_err(|_| invalid("reply encoding"))?)),
        ("X", 0, 0) => Ok(Command::Cancel(id)),
        _ => Err(invalid("invalid pool command")),
    }
}

fn frame(output: &mut impl Write, kind: char, id: u64, seq: u32, bytes: &[u8]) -> io::Result<()> {
    assert!(bytes.len() <= FRAME_LIMIT);
    writeln!(output, "{kind} {id} {seq} {}", bytes.len())?;
    output.write_all(bytes)?;
    output.flush()
}

fn control(kind: char, bytes: &[u8]) -> io::Result<()> {
    frame(&mut io::stdout().lock(),kind,0,0,bytes)
}

type Endpoints = (Box<dyn BufRead + Send>, Box<dyn Write>);

pub fn inherited(description: &str) -> Vec<Endpoints> {
    description.split(',').map(|pair| {
        let (input,output)=pair.split_once(':').expect("private pipe handle pair");
        let input=input.parse::<usize>().expect("private read handle");
        let output=output.parse::<usize>().expect("private write handle");
        assert!(input!=0 && output!=0 && input!=output);
        // The parent marks only these anonymous pipe ends inheritable and
        // transfers their ownership when launching the isolated process.
        let input=unsafe { File::from_raw_handle(input as RawHandle) };
        let output=unsafe { File::from_raw_handle(output as RawHandle) };
        (Box::new(BufReader::new(input)) as Box<dyn BufRead+Send>,Box::new(output) as Box<dyn Write>)
    }).collect()
}

#[repr(C)]
#[derive(Default)]
struct FileTime { low: u32, high: u32 }

#[link(name="kernel32")]
unsafe extern "system" {
    fn GetCurrentThread() -> *mut std::ffi::c_void;
    fn GetThreadTimes(thread: *mut std::ffi::c_void, start: *mut FileTime, stop: *mut FileTime,
                      kernel: *mut FileTime, user: *mut FileTime) -> i32;
}

fn cpu_ns() -> u64 {
    let (mut start, mut stop, mut kernel, mut user) = (FileTime::default(), FileTime::default(), FileTime::default(), FileTime::default());
    let ok = unsafe { GetThreadTimes(GetCurrentThread(), &mut start, &mut stop, &mut kernel, &mut user) };
    assert_ne!(ok, 0, "collector thread CPU accounting");
    let ticks = |time: FileTime| ((time.high as u64) << 32) | time.low as u64;
    (ticks(kernel) + ticks(user)) * 100
}

#[derive(Default, Serialize)]
struct Metrics {
    polls: u32,
    migrations: u32,
    run_ns: u64,
    wait_ns: u64,
    cpu_ns: u64,
    actor_checks: u64,
    actor_logits: u64,
}

#[derive(Serialize)]
struct Finished { episode: Value, metrics: Metrics }

struct Battle<'a> {
    id: u64,
    lane: usize,
    sequence: u32,
    exchange: Arc<Exchange>,
    future: Pin<Box<dyn Future<Output=Value> + Send + 'a>>,
    locals: collect::PollLocals,
    previous: Option<usize>,
    ready_since: Instant,
    metrics: Metrics,
}

enum Event<'a> {
    Input(usize, io::Result<Command>),
    Suspended(usize, Battle<'a>, String),
    Complete(usize, usize, u64, Vec<u8>),
}

fn run_on_worker<'a>(index: usize, input: mpsc::Receiver<Battle<'a>>, events: mpsc::SyncSender<Event<'a>>) {
    while let Ok(mut battle) = input.recv() {
        let start = Instant::now();
        let cpu = cpu_ns();
        if battle.previous.is_some_and(|worker| worker != index) { battle.metrics.migrations += 1; }
        battle.previous = Some(index);
        battle.metrics.polls += 1;
        battle.metrics.wait_ns += start.duration_since(battle.ready_since).as_nanos() as u64;
        battle.locals.swap();
        let state = battle.future.as_mut().poll(&mut Context::from_waker(Waker::noop()));
        battle.locals.swap();
        battle.metrics.run_ns += start.elapsed().as_nanos() as u64;
        battle.metrics.cpu_ns += cpu_ns() - cpu;
        let event = match state {
            Poll::Pending => {
                battle.sequence = battle.sequence.checked_add(1).expect("request limit");
                let question = battle.exchange.question();
                battle.ready_since = Instant::now();
                Event::Suspended(index, battle, question)
            }
            Poll::Ready(episode) => {
                let checks=battle.locals.actor_checks();
                battle.metrics.actor_checks=checks[0];
                battle.metrics.actor_logits=checks[1];
                let output = Finished { episode, metrics: battle.metrics };
                Event::Complete(index, battle.lane, battle.id, serde_json::to_vec(&output).unwrap())
            }
        };
        if events.send(event).is_err() { return; }
    }
}

pub fn serve(a: &Assets, f: &Features, rules: &Rules, net: &Net, outside: Option<&Net>,
             workers: usize, slots: usize, routes: Option<Vec<Endpoints>>) -> io::Result<()> {
    assert!((1..=16).contains(&workers) && (workers..=64).contains(&slots));
    let force_migration = std::env::var_os("TP4_FORCE_MIGRATION").is_some();
    let routes=routes.unwrap_or_else(||vec![(Box::new(BufReader::new(io::stdin())),Box::new(io::stdout()))]);
    assert!(!routes.is_empty() && routes.len()<=slots);
    std::thread::scope(|scope| {
        let (events, incoming) = mpsc::sync_channel(2 * slots + 1);
        let mut outputs=Vec::with_capacity(routes.len());
        for (lane,(mut input,output)) in routes.into_iter().enumerate() {
            outputs.push(output);
            let read_events=events.clone();
            scope.spawn(move || loop {
                let frame=read_command(&mut input);
                let stop=frame.is_err() || matches!(frame,Ok(Command::Eof));
                if read_events.send(Event::Input(lane,frame)).is_err() || stop { break; }
            });
        }
        let mut threads = Vec::new();
        for index in 0..workers {
            let (sender, receiver) = mpsc::sync_channel(1);
            let events = events.clone();
            scope.spawn(move || run_on_worker(index, receiver, events));
            threads.push(sender);
        }
        drop(events);
        let mut idle = vec![true; workers];
        let mut ready = VecDeque::<Battle<'_>>::new();
        let mut waiting = BTreeMap::<u64, Battle<'_>>::new();
        let mut admitted = BTreeMap::new();
        let mut canceled = BTreeSet::new();
        let mut newest = vec![0;outputs.len()];
        let mut live_lanes=outputs.len();
        let mut max_live = 0;
        let mut completed = 0;
        // A protocol failure terminates this isolated research collector. Any
        // completed FULL receipts already published by the independent host survive.
        let fail = |message: &str| -> ! {
            let _ = control('E',message.as_bytes());
            eprintln!("battle pool: {message}");
            std::process::exit(2)
        };
        let mut respond=|lane:usize,kind,id,sequence,body:&[u8]| {
            frame(&mut outputs[lane],kind,id,sequence,body).unwrap_or_else(|e|fail(&e.to_string()));
        };
        loop {
            let event = incoming.recv().expect("pool channels closed");
            match event {
                Event::Input(_,Err(error)) => fail(&error.to_string()),
                Event::Input(lane,Ok(Command::Eof)) => {
                    if admitted.values().any(|&active| active==lane) { fail("EOF with incomplete battle slots"); }
                    live_lanes-=1;
                    if live_lanes==0 {
                        control('Z',&serde_json::to_vec(&serde_json::json!({"completed":completed,"max_live":max_live,"workers":workers,"slots":slots})).unwrap())?;
                        return Ok(());
                    }
                }
                Event::Input(lane,Ok(Command::Start(id, job))) => {
                    if id<=newest[lane] || admitted.contains_key(&id) || admitted.len()>=slots || !job.is_object() {
                        fail("duplicate identity, invalid job or exhausted battle slots");
                    }
                    newest[lane]=id;
                    admitted.insert(id,lane);
                    max_live = max_live.max(admitted.len());
                    let exchange = Arc::<Exchange>::default();
                    let bridge = exchange.clone();
                    let future = Box::pin(async move {
                        let policy = Policy::new(net);
                        collect::pooled(a,f,rules,&policy,job,outside,&bridge).await
                    });
                    ready.push_back(Battle { id, lane, sequence: 0, exchange, future, locals: Default::default(),
                        previous: None, ready_since: Instant::now(), metrics: Metrics::default() });
                }
                Event::Input(lane,Ok(Command::Reply(id, sequence, reply))) => {
                    let Some(battle) = waiting.remove(&id) else { fail("reply to a non-waiting battle"); };
                    if battle.sequence!=sequence || battle.lane!=lane { fail("reply sequence or channel mismatch"); }
                    battle.exchange.respond(reply);
                    ready.push_back(battle);
                }
                Event::Input(lane,Ok(Command::Cancel(id))) => {
                    if admitted.get(&id)!=Some(&lane) || !canceled.insert(id) { fail("unknown or repeated cancel"); }
                    if waiting.remove(&id).is_some() {
                        admitted.remove(&id);
                        canceled.remove(&id);
                        respond(lane,'X',id,0,b"");
                    }
                }
                Event::Suspended(worker, battle, question) => {
                    idle[worker] = true;
                    let (id,lane,sequence) = (battle.id,battle.lane,battle.sequence);
                    if canceled.remove(&id) {
                        admitted.remove(&id);
                        respond(lane,'X',id,0,b"");
                    } else {
                        assert!(waiting.insert(id, battle).is_none());
                        respond(lane,'Q',id,sequence,question.as_bytes());
                    }
                }
                Event::Complete(worker,lane,id,episode) => {
                    idle[worker] = true;
                    assert_eq!(admitted.remove(&id),Some(lane));
                    if canceled.remove(&id) {
                        respond(lane,'X',id,0,b"");
                    } else {
                        completed += 1;
                        respond(lane,'D',id,0,&episode);
                    }
                }
            }
            for _ in 0..ready.len() {
                let battle = ready.pop_front().unwrap();
                if canceled.remove(&battle.id) {
                    admitted.remove(&battle.id);
                    respond(battle.lane,'X',battle.id,0,b"");
                    continue;
                }
                let worker = idle.iter().enumerate().find(|(i, available)| **available &&
                    (!force_migration || workers == 1 || battle.previous != Some(*i))).map(|(i,_)| i);
                if let Some(worker) = worker {
                    idle[worker] = false;
                    threads[worker].send(battle).unwrap_or_else(|_| fail("worker queue closed"));
                } else {
                    ready.push_back(battle);
                }
            }
        }
    })
}

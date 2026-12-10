//! Isolated full-proof worker transport. The verifier itself remains in collect/paired.
use super::{collect, Assets, Features, Net, Policy, Rules};
use serde_json::{json, Value};
use std::ffi::c_void;
use std::fs;
use std::io::{self, BufRead, Read, Write};
use std::path::Path;
use std::time::Instant;

const MAX_FRAME: usize = 32 << 20;
const VERSION: &str = "throughput-1/full/v1";

#[link(name = "bcrypt")]
extern "system" {
    fn BCryptOpenAlgorithmProvider(handle: *mut *mut c_void, id: *const u16,
                                    provider: *const u16, flags: u32) -> i32;
    fn BCryptCloseAlgorithmProvider(handle: *mut c_void, flags: u32) -> i32;
    fn BCryptHash(handle: *mut c_void, secret: *const u8, secret_len: u32,
                  input: *const u8, input_len: u32, output: *mut u8, output_len: u32) -> i32;
}

struct Sha256(*mut c_void);
impl Sha256 {
    fn new() -> Self {
        let mut handle = std::ptr::null_mut();
        let name = [83, 72, 65, 50, 53, 54, 0]; // SHA256
        let code = unsafe { BCryptOpenAlgorithmProvider(&mut handle, name.as_ptr(), std::ptr::null(), 0) };
        assert_eq!(code, 0);
        Self(handle)
    }

    fn digest(&self, data: &[u8]) -> [u8; 32] {
        let mut result = [0; 32];
        let code = unsafe { BCryptHash(self.0, std::ptr::null(), 0, data.as_ptr(),
                                       data.len().try_into().unwrap(), result.as_mut_ptr(), 32) };
        assert_eq!(code, 0);
        result
    }
}

impl Drop for Sha256 {
    fn drop(&mut self) { unsafe { BCryptCloseAlgorithmProvider(self.0, 0); } }
}

#[link(name = "kernel32")]
extern "system" {
    fn GetCurrentProcess() -> *mut c_void;
    fn GetProcessTimes(process: *mut c_void, created: *mut u64, exit: *mut u64,
                       kernel: *mut u64, user: *mut u64) -> i32;
}

fn cpu_ns() -> u64 {
    let (mut created, mut exit, mut kernel, mut user) = (0, 0, 0, 0);
    let code = unsafe { GetProcessTimes(GetCurrentProcess(), &mut created, &mut exit, &mut kernel, &mut user) };
    assert_ne!(code, 0);
    (kernel + user) * 100
}

fn ns(start: Instant) -> u64 { start.elapsed().as_nanos() as u64 }

fn invalid(why: &'static str) -> io::Error { io::Error::new(io::ErrorKind::InvalidData, why) }

fn receive(input: &mut impl Read) -> io::Result<Option<([u8;32], Vec<u8>, u64, u64)>> {
    let idle = Instant::now();
    let mut size = [0; 4];
    if input.read(&mut size[..1])? == 0 { return Ok(None); }
    let idle_ns = ns(idle);
    let started = Instant::now();
    input.read_exact(&mut size[1..])?;
    let len = u32::from_le_bytes(size) as usize;
    if len == 0 || len > MAX_FRAME { return Err(invalid("invalid proof frame length")); }
    let mut request = [0; 32];
    let mut raw = vec![0; len];
    input.read_exact(&mut request)?;
    input.read_exact(&mut raw)?;
    Ok(Some((request, raw, ns(started), idle_ns)))
}

fn expand_jobs(parsed: Value) -> io::Result<(Value, bool)> {
    if parsed["version"] != VERSION { return Err(invalid("wrong proof protocol version")); }
    let compact = parsed["compact"].as_bool().ok_or_else(|| invalid("missing proof format"))?;
    let window = parsed["window"].as_u64().filter(|n| matches!(n, 0 | 1 | 8 | 32))
        .ok_or_else(|| invalid("invalid cache window"))?;
    let mut jobs = parsed["jobs"].as_array().filter(|jobs| !jobs.is_empty() && jobs.len() <= 512)
        .ok_or_else(|| invalid("invalid jobs"))?.clone();
    let shared = &parsed["query"];
    for job in &mut jobs {
        if compact {
            if job.get("outer_query").is_some() || !shared.is_object() {
                return Err(invalid("invalid common outer query"));
            }
            job["outer_query"] = shared.clone();
        }
        if !collect::perf21_proof::eligible(job, true) ||
            job["seed"].as_u64().and_then(|seed| u32::try_from(seed).ok()).is_none() ||
            job["outer_query"]["prefix"].as_array().is_none_or(|p| p.is_empty()) ||
            job["perf21_profile"] != true || job.get("tp1_window").is_some() || job.get("cache_key").is_some() {
            return Err(invalid("unsupported FULL proof request"));
        }
        job["tp1_window"] = window.into();
    }
    Ok((Value::Array(jobs), compact))
}

fn pack_roots(report: &mut [Value]) -> Value {
    let shared = report.iter().find_map(|row| row.get("outer_root")).cloned();
    let Some(root) = shared else { return Value::Null; };
    let mut common = Vec::new();
    for (index, row) in report.iter_mut().enumerate() {
        if row.get("outer_root").is_some_and(|value| value == &root) {
            row.as_object_mut().unwrap().remove("outer_root");
            common.push(index);
        }
    }
    json!([root, common])
}

pub fn serve(mode: &str, a: &Assets, f: &Features, r: &Rules, work: &Path) -> io::Result<()> {
    let net = Net::load(work, f, r);
    let policy = Policy::new(&net);
    let mut input = io::stdin().lock();
    let mut output = io::stdout().lock();
    let sha = Sha256::new();
    let mut command = String::new();
    loop {
        let cpu0 = cpu_ns();
        let mut wire = json!({});
        let (request, raw) = if mode == "tp1-pipe" {
            let Some((request, raw, read_ns, idle_ns)) = receive(&mut input)? else { return Ok(()); };
            wire["receive_ns"] = read_ns.into();
            wire["idle_ns"] = idle_ns.into();
            let start = Instant::now();
            if sha.digest(&raw) != request { return Err(invalid("request digest mismatch")); }
            wire["request_hash_ns"] = ns(start).into();
            (request, raw)
        } else {
            command.clear();
            let idle = Instant::now();
            if input.read_line(&mut command)? == 0 { return Ok(()); }
            wire["idle_ns"] = ns(idle).into();
            if command.trim_end() != "run" { return Err(invalid("invalid file worker command")); }
            let start = Instant::now();
            let raw = fs::read(work.join("jobs.json"))?;
            wire["request_file_read_ns"] = ns(start).into();
            ([0;32], raw)
        };
        let start = Instant::now();
        let request_value: Value = serde_json::from_slice(&raw).map_err(io::Error::other)?;
        wire["request_parse_ns"] = ns(start).into();
        let start = Instant::now();
        let (jobs, compact) = if mode == "tp1-pipe" {
            expand_jobs(request_value)?
        } else { (request_value, false) };
        wire["request_expand_ns"] = ns(start).into();
        let start = Instant::now();
        let (mut report, mut meters) = collect::produce(a, f, r, &policy, work, &jobs, mode == "tp1-file");
        wire["produce_ns"] = ns(start).into();
        let start = Instant::now();
        let shared = if compact { pack_roots(&mut report) } else { Value::Null };
        wire["compact_ns"] = ns(start).into();
        let start = Instant::now();
        let evidence = serde_json::to_vec(&report).map_err(io::Error::other)?;
        wire["result_serialize_ns"] = ns(start).into();
        wire["result_bytes"] = evidence.len().into();
        if mode == "tp1-file" {
            let start = Instant::now();
            fs::write(work.join("episodes.json"), &evidence)?;
            wire["result_file_write_ns"] = ns(start).into();
            meters["wire"] = wire;
            fs::write(work.join("perf21.json"), serde_json::to_vec(&meters)?)?;
            let start = Instant::now();
            output.write_all(b"done\n")?;
            output.flush()?;
            let trailer = [ns(start), cpu_ns() - cpu0];
            for field in trailer { output.write_all(&field.to_le_bytes())?; }
            output.flush()?;
        } else {
            meters["wire"] = wire;
            let metadata = serde_json::to_vec(&(VERSION, shared, meters))?;
            let mut payload = Vec::with_capacity(4 + metadata.len() + evidence.len());
            payload.extend_from_slice(&(metadata.len() as u32).to_le_bytes());
            payload.extend_from_slice(&metadata);
            payload.extend(evidence);
            if payload.len() > MAX_FRAME { return Err(invalid("proof response too large")); }
            let start = Instant::now();
            let result_hash = sha.digest(&payload);
            let hash_ns = ns(start);
            let start = Instant::now();
            output.write_all(&(payload.len() as u32).to_le_bytes())?;
            output.write_all(&request)?;
            output.write_all(&result_hash)?;
            output.write_all(&payload)?;
            output.flush()?;
            let trailer = [hash_ns, ns(start), cpu_ns() - cpu0];
            for field in trailer { output.write_all(&field.to_le_bytes())?; }
            output.flush()?;
        }
    }
}

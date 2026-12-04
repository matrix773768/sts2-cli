use std::{env,fs,io::{self,BufRead,Write}};
fn main(){
    let args:Vec<_>=env::args().collect();
    let raw=fs::read(&args[1]).unwrap();
    let packets:Vec<_>=raw.split_inclusive(|b|*b==b'\n').collect();
    assert!(packets.len()%2==0);
    let mut input=io::stdin().lock();let mut output=io::stdout().lock();
    output.write_all(b"READY\n").unwrap();output.flush().unwrap();
    let mut buf=Vec::new();
    for _ in 0..args[2].parse::<usize>().unwrap(){
        for pair in packets.chunks_exact(2){
            output.write_all(pair[0]).unwrap();output.flush().unwrap();
            buf.clear();input.read_until(b'\n',&mut buf).unwrap();
            assert_eq!(buf,pair[1]);
        }
    }
}

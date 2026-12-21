// Rust adapters. Usage: adapter <cpio|cpio_reader> <listfile> <outfile>
use sha2::{Digest, Sha256};
use std::io::Read;
use std::panic;

fn hex(b: &[u8]) -> String { b.iter().map(|x| format!("{:02x}", x)).collect() }
fn jstr(s: &str) -> String { serde_json::to_string(s).unwrap() }
fn opt(s: Option<String>) -> String { match s { Some(v) =>jstr(&v), None => "null".into() } }

fn entry(name: &[u8], mode: u32, size: u64, uid: u32, gid: u32, nlink: Option<u32>, data: &[u8]) -> String {
    let t = mode & 0o170000;
    let sha = if t == 0o100000 { Some(hex(&Sha256::digest(data))) } else { None };
    let link = if t == 0o120000 { Some(hex(data)) } else { None };
    let nl = match nlink { Some(n) => n.to_string(), None => "null".into() };
    format!("{{\"name\":\"{}\",\"mode\":{},\"size\":{},\"uid\":{},\"gid\":{},\"nlink\":{},\"sha256\":{},\"link\":{}}}",
        hex(name), mode, size, uid, gid, nl, opt(sha), opt(link))
}

fn read_cpio(data: &[u8]) -> Result<Vec<String>, String> {
    let mut ents = Vec::new();
    let mut cur = data;
    loop {
        let r = cpio::newc::Reader::new(cur).map_err(|e| e.to_string())?;
        if r.entry().is_trailer() { break; }
        let e = r.entry();
        let name = e.name().as_bytes().to_vec();
        let (mode, size, uid, gid, nlink) = (e.mode(), e.file_size(), e.uid(), e.gid(), e.nlink());
        let mut body = Vec::new();
        let mut rr = r;
        rr.read_to_end(&mut body).map_err(|e| e.to_string())?;
        ents.push(entry(&name, mode, size as u64, uid, gid, Some(nlink), &body));
        cur = rr.finish().map_err(|e| e.to_string())?;
        if ents.len() > 100000 { return Err("too many entries".into()); }
    }
    Ok(ents)
}

fn read_cpio_reader(data: &[u8]) -> Vec<String> {
    let mut ents = Vec::new();
    for e in cpio_reader::iter_files(data) {
        if e.name() == "TRAILER!!!" { break; }
        ents.push(entry(e.name().as_bytes(), e.mode().bits(), e.file().len() as u64, e.uid(), e.gid(), Some(e.nlink()), e.file()));
    }
    ents
}

fn main() {
    panic::set_hook(Box::new(|_| {}));
    let args: Vec<String> = std::env::args().collect();
    let lib = args[1].clone();
    let list = std::fs::read_to_string(&args[2]).unwrap();
    let mut out: Vec<String> = Vec::new();
    for l in list.lines() {
        let f = l.trim();
        if f.is_empty() { continue; }
        let data = std::fs::read(f).unwrap_or_default();
        let lib2 = lib.clone();
        let r = panic::catch_unwind(move || {
            if lib2 == "cpio" { read_cpio(&data).map(|v| (v, false)) }
            else { Ok((read_cpio_reader(&data), true)) }
        });
        let js = match r {
            Err(_) => "{\"status\":\"crash\",\"error\":\"panic\",\"entries\":[]}".to_string(),
            Ok(Err(e)) => format!("{{\"status\":\"error\",\"error\":{},\"entries\":[]}}",jstr(&e)),
            Ok(Ok((v, _))) => format!("{{\"status\":\"ok\",\"entries\":[{}]}}", v.join(",")),
        };
        out.push(format!("{}:{}", jstr(f), js));
    }
    std::fs::write(&args[3], format!("{{{}}}", out.join(","))).unwrap();
}

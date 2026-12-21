// Rust adapter for the ar crate. Usage: arprobe listfile out.json
use std::io::Read;
fn hex(b: &[u8]) -> String { b.iter().map(|x| format!("{:02x}", x)).collect() }
fn jstr(s: &str) -> String { serde_json::to_string(s).unwrap() }
fn main() {
    let args: Vec<String> = std::env::args().collect();
    let list = std::fs::read_to_string(&args[1]).unwrap();
    let mut out: Vec<String> = Vec::new();
    for p in list.lines().map(|l| l.trim()).filter(|l| !l.is_empty()) {
        let mut entries: Vec<String> = Vec::new();
        let mut err: Option<String> = None;
        match std::fs::File::open(p) {
            Err(e) => err = Some(e.to_string()),
            Ok(f) => {
                let mut a = ar::Archive::new(f);
                loop {
                    match a.next_entry() {
                        None => break,
                        Some(Err(e)) => { err = Some(e.to_string()); break; }
                        Some(Ok(mut e)) => {
                            let h = e.header();
                            let name = h.identifier().to_vec();
                            let (size, mode, uid, gid) = (h.size(), h.mode(), h.uid(), h.gid());
                            let mut buf = Vec::new();
                            let sha = match e.read_to_end(&mut buf) { Ok(_) => { use sha2::Digest; let d = sha2::Sha256::digest(&buf); format!("\"{}\"", hex(&d)) }, Err(er) => { err = Some(er.to_string()); "null".to_string() } };
                            entries.push(format!("{{\"name\": \"{}\", \"size\": {}, \"mode\": {}, \"uid\": {}, \"gid\": {}, \"sha256\": {}}}", hex(&name), size, mode, uid, gid, sha));
                            if err.is_some() { break; }
                        }
                    }
                }
            }
        }
        let rec = match err {
            Some(e) => { let m: String = e.chars().take(200).collect(); format!("\"{}\": {{\"status\": \"error\", \"error\": {}, \"entries\": []}}", p, jstr(&m)) }
            None => format!("\"{}\": {{\"status\": \"ok\", \"entries\": [{}]}}", p, entries.join(", ")),
        };
        out.push(rec);
    }
    std::fs::write(&args[2], format!("{{\n{}\n}}\n", out.join(",\n"))).unwrap();
}

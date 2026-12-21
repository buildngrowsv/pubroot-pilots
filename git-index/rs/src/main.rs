// gix-index adapter. Usage: adapter <listfile> <outfile>
use std::panic;
fn hex(b: &[u8]) -> String { b.iter().map(|x| format!("{:02x}", x)).collect() }
fn main() {
    panic::set_hook(Box::new(|_| {}));
    let args: Vec<String> = std::env::args().collect();
    let list = std::fs::read_to_string(&args[1]).unwrap();
    let mut out: Vec<String> = Vec::new();
    for l in list.lines() {
        let f = l.trim();
        if f.is_empty() { continue; }
        let path = f.to_string();
        let r = panic::catch_unwind(|| {
            gix_index::File::at(&path, gix_hash::Kind::Sha1, false, gix_index::decode::Options::default())
        });
        let js = match r {
            Err(_) => format!("{{\"status\":\"crash\",\"error\":\"panic\",\"entries\":[]}}"),
            Ok(Err(e)) => format!("{{\"status\":\"error\",\"error\":{},\"entries\":[]}}", serde_json::to_string(&format!("{}", e)).unwrap()),
            Ok(Ok(file)) => {
                let mut es = Vec::new();
                for e in file.entries() {
                    let fl = e.flags;
                    let stage = e.stage_raw();
                    es.push(format!("{{\"path\":\"{}\",\"mode\":\"{:06o}\",\"oid\":\"{}\",\"stage\":{},\"skip\":{},\"ita\":{}}}",
                        hex(e.path_in(file.path_backing())), e.mode.bits(), e.id, stage,
                        fl.contains(gix_index::entry::Flags::SKIP_WORKTREE), fl.contains(gix_index::entry::Flags::INTENT_TO_ADD)));
                }
                format!("{{\"status\":\"ok\",\"entries\":[{}]}}", es.join(","))
            }
        };
        out.push(format!("{}:{}", serde_json::to_string(f).unwrap(), js));
    }
    std::fs::write(&args[2], format!("{{{}}}", out.join(","))).unwrap();
}

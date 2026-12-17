// One adapter binary for the four Rust crates. Usage: ti_rs <lib> <path> <caps.json> <ext,names>
mod termini_caps;
use serde_json::{json, Map, Value};
use std::collections::BTreeMap;
fn hex(b: &[u8]) -> String { b.iter().map(|x| format!("{:02x}", x)).collect() }
fn run(lib: &str, path: &str, caps: &Value, ext: &[String]) -> Value {
    let names = |k: &str| -> Vec<String> { caps[k].as_array().unwrap().iter().map(|p| p[0].as_str().unwrap().to_string()).collect() };
    let (bn, nn, sn) = (names("bool"), names("num"), names("str"));
    let mut bools: Vec<String> = vec![]; let mut nums = Map::new(); let mut strs = BTreeMap::new();
    let mut nm: Value = Value::Null;
    match lib {
        "term" => {
            let ti = match term::terminfo::TermInfo::from_path(path) { Ok(t) => t, Err(e) => return json!({"status": format!("reject: {}", e)}) };
            nm = json!(ti.names);
            for (k, v) in &ti.bools { if *v { bools.push(k.to_string()); } }
            for (k, v) in &ti.numbers { nums.insert(k.to_string(), json!(*v as i64)); }
            for (k, v) in &ti.strings { strs.insert(k.to_string(), hex(v)); }
        }
        "terminfo" => {
            let db = match terminfo::Database::from_path(path) { Ok(t) => t, Err(e) => return json!({"status": format!("reject: {}", e)}) };
            let mut n = vec![db.name().to_string()]; n.extend(db.aliases().iter().cloned()); n.push(db.description().to_string()); nm = json!(n);
            let longs: std::collections::HashMap<String, String> = ["bool", "num", "str"].iter().flat_map(|k| caps[*k].as_array().unwrap().iter().map(|p| (p[0].as_str().unwrap().to_string(), p[1].as_str().unwrap().to_string()))).collect();
            for q in bn.iter().chain(nn.iter()).chain(sn.iter()).chain(ext.iter()) {
                // ask by capname first, then by the long name, whichever the crate knows
                let v = db.raw(q).or_else(|| longs.get(q).and_then(|l| db.raw(l)));
                match v {
                    Some(terminfo::Value::True) => bools.push(q.clone()),
                    Some(terminfo::Value::Number(v)) => { nums.insert(q.clone(), json!(*v)); }
                    Some(terminfo::Value::String(s)) => { strs.insert(q.clone(), hex(s)); }
                    _ => {}
                }
            }
        }
        "termini" => {
            let ti = match termini::TermInfo::from_path(path) { Ok(t) => t, Err(e) => return json!({"status": format!("reject: {:?}", e)}) };
            let mut n = vec![ti.name.clone()]; n.extend(ti.aliases.iter().cloned()); n.push(ti.description.clone()); nm = json!(n);
            for (i, q) in bn.iter().enumerate() { if let Some(c) = termini_caps::b(i) { if ti.flag_cap(c) { bools.push(q.clone()); } } }
            for (i, q) in nn.iter().enumerate() { if let Some(c) = termini_caps::n(i) { if let Some(v) = ti.number_cap(c) { nums.insert(q.clone(), json!(v)); } } }
            for (i, q) in sn.iter().enumerate() { if let Some(c) = termini_caps::s(i) { if let Some(v) = ti.raw_string_cap(c) { strs.insert(q.clone(), hex(v)); } } }
            for q in ext {
                match ti.extended_cap(q) {
                    Some(termini::Value::True) => bools.push(q.clone()),
                    Some(termini::Value::Number(v)) => { nums.insert(q.clone(), json!(v)); }
                    Some(termini::Value::RawString(s)) => { strs.insert(q.clone(), hex(s)); }
                    Some(termini::Value::Utf8String(s)) => { strs.insert(q.clone(), hex(s.as_bytes())); }
                    None => {}
                }
            }
        }
        "terminfo-lean" => {
            let buf = match std::fs::read(path) { Ok(b) => b, Err(e) => return json!({"status": format!("reject: {}", e)}) };
            let ti = match terminfo_lean::parse::parse(&buf) { Ok(t) => t, Err(e) => return json!({"status": format!("reject: {:?}", e)}) };
            for k in &ti.booleans { bools.push(k.to_string()); }
            for (k, v) in &ti.numbers { nums.insert(k.to_string(), json!(*v)); }
            for (k, v) in &ti.strings { strs.insert(k.to_string(), hex(v)); }
        }
        _ => return json!({"status": "bad lib"}),
    }
    bools.sort(); bools.dedup();
    json!({"status": "ok", "names": nm, "bools": bools, "nums": nums, "strs": strs})
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let caps: Value = serde_json::from_str(&std::fs::read_to_string(&a[3]).unwrap()).unwrap();
    let ext: Vec<String> = a.get(4).map(|s| s.split(',').filter(|x| !x.is_empty()).map(String::from).collect()).unwrap_or_default();
    std::panic::set_hook(Box::new(|_| {}));
    let r = std::panic::catch_unwind(|| run(&a[1], &a[2], &caps, &ext));
    let out = match r { Ok(v) => v, Err(e) => {
        let m = e.downcast_ref::<&str>().map(|s| s.to_string()).or_else(|| e.downcast_ref::<String>().cloned()).unwrap_or_default();
        json!({"status": format!("CRASH panic: {}", m.chars().take(120).collect::<String>())}) } };
    println!("{}", out);
}

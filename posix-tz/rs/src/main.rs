// Rust adapters: tz-rs TimeZone::from_tz_data on the same TZif v3 file the Python and Go adapters read (common.py tzif),
// tz-rs TimeZone::from_posix_tz (strict POSIX, no RFC 8536 extensions), and jiff TimeZone::posix.
// Usage: tz_rs_adapter <tz-rs-tzif|tz-rs|jiff> job.json out.json
fn tzif(tz: &str) -> Vec<u8> {
    let mut h = b"TZif3".to_vec(); h.extend([0u8; 15]);
    for v in [0i32, 0, 0, 0, 1, 4] { h.extend(v.to_be_bytes()); }
    h.extend(0i32.to_be_bytes()); h.extend([0u8, 0u8]); h.extend(b"-00\0");
    let mut f = h.clone(); f.extend(&h); f.push(b'\n'); f.extend(tz.chars().map(|c| c as u32 as u8)); f.push(b'\n'); f
}
use serde_json::{json, Map, Value};
fn one(lib: &str, tz: &str, inst: &[i64]) -> Value {
    let mut r: Vec<Value> = Vec::with_capacity(inst.len());
    match lib {
        "tz-rs" | "tz-rs-tzif" => {
            let z = if lib == "tz-rs" { tz::TimeZone::from_posix_tz(tz).map_err(|e| e.to_string()) } else { tz::TimeZone::from_tz_data(&tzif(tz)).map_err(|e| e.to_string()) };
            let z = match z { Ok(z) => z, Err(e) => return json!({"status": format!("reject: {}", e)}) };
            for &s in inst {
                match z.find_local_time_type(s) {
                    Ok(t) => r.push(json!([t.ut_offset(), t.is_dst() as i32, t.time_zone_designation()])),
                    Err(e) => return json!({"status": format!("error at {}: {}", s, e)}),
                }
            }
        }
        "jiff" => {
            let z = match jiff::tz::TimeZone::posix(tz) { Ok(z) => z, Err(e) => return json!({"status": format!("reject: {}", e)}) };
            for &s in inst {
                let ts = match jiff::Timestamp::from_second(s) { Ok(t) => t, Err(e) => return json!({"status": format!("error at {}: {}", s, e)}) };
                let i = z.to_offset_info(ts);
                r.push(json!([i.offset().seconds(), i.dst().is_dst() as i32, i.abbreviation()]));
            }
        }
        _ => return json!({"status": "bad lib"}),
    }
    json!({"status": "ok", "res": r})
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let jobs: Vec<Value> = serde_json::from_str(&std::fs::read_to_string(&a[2]).unwrap()).unwrap();
    std::panic::set_hook(Box::new(|_| {}));
    let mut out = Map::new();
    for j in jobs {
        let id = j["id"].as_str().unwrap().to_string(); let tz = j["tz"].as_str().unwrap().to_string();
        let inst: Vec<i64> = j["inst"].as_array().unwrap().iter().map(|v| v.as_i64().unwrap()).collect();
        let lib = a[1].clone();
        let v = std::panic::catch_unwind(|| one(&lib, &tz, &inst)).unwrap_or_else(|e| {
            let m = e.downcast_ref::<&str>().map(|s| s.to_string()).or_else(|| e.downcast_ref::<String>().cloned()).unwrap_or_default();
            json!({"status": format!("CRASH panic: {}", m.chars().take(120).collect::<String>())})
        });
        out.insert(id, v);
    }
    std::fs::write(&a[3], serde_json::to_string(&Value::Object(out)).unwrap()).unwrap();
}

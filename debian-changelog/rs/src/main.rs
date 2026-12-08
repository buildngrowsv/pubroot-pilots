// Rust adapter. Usage: dc_rs FILE -> {status, entries}.
// debian-changelog: the documented entry point `text.parse::<ChangeLog>()`; per entry package(), version(),
// distributions() (joined with spaces), urgency(), maintainer() and email() (joined as "Name <email>"), timestamp().
use serde_json::{json, Value};
fn main() {
    let raw = std::fs::read(std::env::args().nth(1).unwrap()).unwrap();
    let text = String::from_utf8_lossy(&raw).to_string();
    let out = match text.parse::<debian_changelog::ChangeLog>() {
        Err(e) => json!({"status": format!("ERR: {e}").chars().take(200).collect::<String>(), "entries": []}),
        Ok(cl) => {
            let ent: Vec<Value> = cl.iter().map(|e| {
                let m = match (e.maintainer(), e.email()) {
                    (Some(n), Some(m)) => Some(format!("{n} <{m}>")),
                    (Some(n), None) => Some(n),
                    (None, Some(m)) => Some(format!("<{m}>")),
                    (None, None) => None,
                };
                json!({"source": e.package(), "version": e.version().map(|v| v.to_string()),
                       "distribution": e.distributions().map(|d| d.join(" ")), "urgency": e.urgency().map(|u| u.to_string()),
                       "maintainer": m, "date": e.timestamp()})
            }).collect();
            json!({"status": "ok", "entries": ent})
        }
    };
    println!("{out}");
}

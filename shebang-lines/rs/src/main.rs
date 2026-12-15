// Rust adapter. Usage: sb_rs file. Documented entry point: file_identify::parse_shebang_from_file(path).
use serde_json::json;
fn main() {
    let path = std::env::args().nth(1).unwrap();
    let r = match std::panic::catch_unwind(|| file_identify::parse_shebang_from_file(&path)) {
        Err(_) => json!({"status": "ERR: panic", "cmd": []}),
        Ok(Err(e)) => json!({"status": format!("ERR: {}", e), "cmd": []}),
        Ok(Ok(v)) => json!({"status": "ok", "cmd": v}),
    };
    println!("{}", r);
}

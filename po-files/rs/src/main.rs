// Rust adapter. Usage: po_rs file.po
// Documented entry point, default options: polib::po_file::parse(path), then catalog.messages().
// polib 0.3.0 has no obsolete-entry model and stores the context as a plain string.
use serde_json::{json, Value};
use std::path::Path;
fn main() {
    let path = std::env::args().nth(1).unwrap();
    let r = match std::panic::catch_unwind(|| polib::po_file::parse(Path::new(&path))) {
        Err(_) => json!({"status": "ERR: panic", "entries": []}),
        Ok(Err(e)) => json!({"status": format!("ERR: {}", e), "entries": []}),
        Ok(Ok(cat)) => {
            let mut out: Vec<Value> = vec![];
            for m in cat.messages() {
                let (plural, strs): (Value, Vec<String>) = if m.is_plural() {
                    (json!(m.msgid_plural().unwrap()), m.msgstr_plural().unwrap().clone())
                } else {
                    (Value::Null, vec![m.msgstr().unwrap().to_string()])
                };
                out.push(json!({"ctx": m.msgctxt(), "id": m.msgid(), "plural": plural, "str": strs,
                                "fuzzy": m.is_fuzzy(), "obsolete": false}));
            }
            json!({"status": "ok", "entries": out})
        }
    };
    let mut r = r;
    r["unsupported"] = json!(["obsolete", "ctx-empty"]);
    println!("{}", r);
}

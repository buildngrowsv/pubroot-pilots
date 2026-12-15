// Rust adapters. Usage: ud_rs patch|unidiff file. Prints {status, files: [[old, new, added, deleted, binary]]}.
// The file is read as UTF-8 with invalid bytes replaced (both crates take &str).
// patch 0.7.0: Patch::from_multiple(text) -> old.path, new.path, hunks lines Add/Remove.
// unidiff 0.4.1: PatchSet::parse(text) -> source_file, target_file, added(), removed(), is_binary_file? (no; counted).
use serde_json::{json, Value};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (lib, path) = (a[1].clone(), a[2].clone());
    let bytes = std::fs::read(&path).unwrap();
    let text = String::from_utf8_lossy(&bytes).to_string();
    let r = std::panic::catch_unwind(move || -> Result<Vec<Value>, String> {
        let mut files = vec![];
        if lib == "patch" {
            let ps = patch::Patch::from_multiple(&text).map_err(|e| e.to_string())?;
            for p in ps {
                let (mut ad, mut de) = (0, 0);
                for h in &p.hunks { for l in &h.lines { match l { patch::Line::Add(_) => ad += 1, patch::Line::Remove(_) => de += 1, _ => {} } } }
                files.push(json!([p.old.path.to_string(), p.new.path.to_string(), ad, de, false]));
            }
        } else {
            let mut ps = unidiff::PatchSet::new();
            ps.parse(&text).map_err(|e| e.to_string())?;
            for f in ps.files() {
                files.push(json!([f.source_file.clone(), f.target_file.clone(), f.added(), f.removed(), false]));
            }
        }
        Ok(files)
    });
    let out = match r {
        Ok(Ok(f)) => json!({"status": "ok", "files": f}),
        Ok(Err(e)) => json!({"status": "error", "message": e.chars().take(200).collect::<String>(), "files": []}),
        Err(_) => json!({"status": "error", "message": "panic", "files": []}),
    };
    println!("{}", out);
}

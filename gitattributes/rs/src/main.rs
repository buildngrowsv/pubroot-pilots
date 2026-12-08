// Rust adapter. Usage: ga_rs REPO < {"paths": [...]} -> {status, results}.
// gix-attributes: Search::new_globals with no global files (which installs the built-in binary macro), then the
// top-level .gitattributes (macros allowed, root None), each subdirectory .gitattributes ordered by depth with the
// repository as root (macros not allowed, as in Git), then .git/info/attributes last (highest priority).
use gix_attributes::search::{MetadataCollection, Outcome};
use gix_glob::pattern::Case;
use serde_json::{json, Map, Value};
use std::io::Read;
use std::path::{Path, PathBuf};
fn walk(dir: &Path, out: &mut Vec<PathBuf>) {
    let mut ents: Vec<_> = std::fs::read_dir(dir).unwrap().filter_map(|e| e.ok()).collect();
    ents.sort_by_key(|e| e.file_name());
    for e in ents {
        let p = e.path();
        if e.file_name() == ".git" { continue; }
        if p.is_dir() { walk(&p, out); } else if e.file_name() == ".gitattributes" { out.push(p); }
    }
}
fn main() {
    let repo = PathBuf::from(std::env::args().nth(1).unwrap());
    let mut s = String::new(); std::io::stdin().read_to_string(&mut s).unwrap();
    let q: Value = serde_json::from_str(&s).unwrap();
    let mut collection = MetadataCollection::default();
    let mut buf = Vec::new();
    let mut search = gix_attributes::Search::new_globals(std::iter::empty::<PathBuf>(), &mut buf, &mut collection).unwrap();
    let mut files = Vec::new(); walk(&repo, &mut files);
    files.sort_by_key(|p| (p.components().count(), p.clone()));
    let mut status = "ok".to_string();
    for f in files {
        let top = f.parent() == Some(repo.as_path());
        let root = if top { None } else { Some(repo.as_path()) };
        if let Err(e) = search.add_patterns_file(f.clone(), true, root, &mut buf, &mut collection, top) { status = format!("ERR: {e}"); }
    }
    let info = repo.join(".git/info/attributes");
    if info.exists() {
        if let Err(e) = search.add_patterns_file(info, true, None, &mut buf, &mut collection, true) { status = format!("ERR: {e}"); }
    }
    let mut res = Map::new();
    for p in q["paths"].as_array().unwrap() {
        let p = p.as_str().unwrap();
        let mut out = Outcome::default();
        out.initialize(&collection);
        search.pattern_matching_relative_path(p.into(), Case::Sensitive, Some(false), &mut out);
        let mut d = Map::new();
        for m in out.iter() {
            let a = m.assignment;
            let name = a.name.as_str().to_string();
            match a.state {
                gix_attributes::StateRef::Set => { d.insert(name, json!("set")); }
                gix_attributes::StateRef::Unset => { d.insert(name, json!("unset")); }
                gix_attributes::StateRef::Value(v) => { d.insert(name, json!(format!("value:{}", v.as_bstr()))); }
                gix_attributes::StateRef::Unspecified => {}
            }
        }
        res.insert(p.to_string(), Value::Object(d));
    }
    println!("{}", json!({"status": status, "results": res}));
}

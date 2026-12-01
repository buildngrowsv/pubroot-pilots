// Rust adapter. Usage: maven_versions_rs cases.json out.json. mvn_version 0.1.0: ComparableVersion::new + Ord.
use std::{cmp::Ordering, collections::BTreeMap, fs};
use mvn_version::ComparableVersion;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let cases: Vec<serde_json::Value> = serde_json::from_str(&fs::read_to_string(&a[1]).unwrap()).unwrap();
    let mut m: BTreeMap<String, String> = BTreeMap::new();
    for c in cases {
        let (x, y) = (c["a"].as_str().unwrap().to_string(), c["b"].as_str().unwrap().to_string());
        let r = std::panic::catch_unwind(move || match ComparableVersion::new(&x).cmp(&ComparableVersion::new(&y)) {
            Ordering::Less => "<", Ordering::Equal => "=", Ordering::Greater => ">" }.to_string()).unwrap_or_else(|_| "PANIC".into());
        m.insert(c["id"].as_str().unwrap().to_string(), r);
    }
    let mut out = BTreeMap::new(); out.insert("mvn_version", m);
    fs::write(&a[2], serde_json::to_string_pretty(&out).unwrap()).unwrap();
}

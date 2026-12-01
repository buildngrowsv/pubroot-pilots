// Rust adapters. Usage: distro_versions_rs cases.json out.json
// debversion 0.5.5: Version::from_str + Ord. rpm-version 0.5.2: Evr::parse + Ord (no error path).
use std::{cmp::Ordering, collections::BTreeMap, fs, str::FromStr};
fn rel(o: Ordering) -> String { match o { Ordering::Less => "<", Ordering::Equal => "=", Ordering::Greater => ">" }.to_string() }
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let cases: Vec<serde_json::Value> = serde_json::from_str(&fs::read_to_string(&a[1]).unwrap()).unwrap();
    let mut out: BTreeMap<String, BTreeMap<String, String>> = BTreeMap::new();
    for c in cases {
        let (id, fam, x, y) = (c["id"].as_str().unwrap().to_string(), c["fam"].as_str().unwrap(), c["a"].as_str().unwrap(), c["b"].as_str().unwrap());
        match fam {
            "deb" => {
                let r = match (debversion::Version::from_str(x), debversion::Version::from_str(y)) {
                    (Ok(p), Ok(q)) => rel(p.cmp(&q)),
                    (Err(e), _) | (_, Err(e)) => format!("ERR: {:?}", e),
                };
                out.entry("debversion".into()).or_default().insert(id, r);
            }
            "rpm" => {
                let r = std::panic::catch_unwind(|| rel(rpm_version::Evr::parse(x).cmp(&rpm_version::Evr::parse(y))))
                    .unwrap_or_else(|_| "PANIC".to_string());
                out.entry("rpm-version".into()).or_default().insert(id, r);
            }
            _ => {}
        }
    }
    fs::write(&a[2], serde_json::to_string_pretty(&out).unwrap()).unwrap();
}

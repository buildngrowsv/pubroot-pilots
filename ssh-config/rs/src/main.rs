// Rust adapter, one lookup per call. Usage: ssh_config_rs CONFIG HOST -> JSON {status, values}.
// ssh2-config 0.9.0: SshConfig::default().parse(reader, ALLOW_UNKNOWN_FIELDS | ALLOW_UNSUPPORTED_FIELDS).query(host).
// Only the crate's typed HostParams fields are read.
use ssh2_config::{ParseRule, SshConfig};
use std::{collections::BTreeMap, fs::File, io::BufReader};
use serde_json::{json, Value};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let out = std::panic::catch_unwind(|| {
        let f = match File::open(&a[1]) { Ok(f) => f, Err(e) => return json!({"status": format!("ERR: {e}"), "values": {}}) };
        let mut r = BufReader::new(f);
        let cfg = match SshConfig::default().parse(&mut r, ParseRule::ALLOW_UNKNOWN_FIELDS | ParseRule::ALLOW_UNSUPPORTED_FIELDS) {
            Ok(c) => c, Err(e) => return json!({"status": format!("ERR: {e}"), "values": {}}) };
        let p = cfg.query(&a[2]);
        let yn = |b: Option<bool>| b.map(|x| if x { "yes" } else { "no" }.to_string());
        let mut v: BTreeMap<&str, Value> = BTreeMap::new();
        v.insert("hostname", json!(p.host_name));
        v.insert("user", json!(p.user));
        v.insert("port", json!(p.port.map(|x| x.to_string())));
        v.insert("identityfile", json!(p.identity_file.as_ref().map(|l| l.iter().map(|x| x.display().to_string()).collect::<Vec<_>>())));
        v.insert("proxyjump", json!(p.proxy_jump.as_ref().map(|l| l.join(","))));
        v.insert("forwardagent", json!(yn(p.forward_agent)));
        v.insert("compression", json!(yn(p.compression)));
        v.insert("connecttimeout", json!(p.connect_timeout.map(|d| d.as_secs().to_string())));
        v.insert("serveraliveinterval", json!(p.server_alive_interval.map(|d| d.as_secs().to_string())));
        // Keys without a typed field are not read from unsupported_fields/ignored_fields (raw storage, one value per
        // keyword); analyze.py scores them as not supported.
        for k in ["proxycommand", "identitiesonly", "stricthostkeychecking", "serveralivecountmax", "sendenv", "localforward"] {
            v.insert(k, Value::Null);
        }
        json!({"status": "ok", "values": v})
    }).unwrap_or_else(|_| json!({"status": "PANIC", "values": {}}));
    println!("{}", out);
}

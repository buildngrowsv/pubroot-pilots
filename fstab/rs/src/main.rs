use serde::Serialize;
use std::collections::BTreeMap;
use std::fs;
use std::panic;
use std::path::Path;
use std::str::FromStr;

#[derive(Serialize)]
struct Entry {
    source: String,
    target: String,
    fstype: String,
    options: String,
    freq: i64,
    passno: i64,
}

#[derive(Serialize)]
struct ResultRec {
    ok: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    error: Option<String>,
    entries: Vec<Entry>,
}

fn run_rs_fstab(path: &Path) -> ResultRec {
    let p = path.to_path_buf();
    let res = panic::catch_unwind(move || {
        let f = fstab::FsTab::new(&p);
        f.get_entries()
    });
    match res {
        Err(_) => ResultRec { ok: false, error: Some("panic".into()), entries: vec![] },
        Ok(Err(e)) => ResultRec { ok: false, error: Some(e.to_string()), entries: vec![] },
        Ok(Ok(ents)) => {
            let entries = ents.into_iter().map(|e| Entry {
                source: e.fs_spec,
                target: e.mountpoint.to_string_lossy().into_owned(),
                fstype: e.vfs_type,
                options: e.mount_options.join(","),
                freq: e.dump as i64,
                passno: e.fsck_order as i64,
            }).collect();
            ResultRec { ok: true, error: None, entries }
        }
    }
}

fn run_rs_fstable(path: &Path) -> ResultRec {
    let text = match fs::read_to_string(path) {
        Ok(s) => s,
        Err(e) => return ResultRec { ok: false, error: Some(e.to_string()), entries: vec![] },
    };
    let res = panic::catch_unwind(move || filesystem_table::FsTable::from_str(&text));
    match res {
        Err(_) => ResultRec { ok: false, error: Some("panic".into()), entries: vec![] },
        Ok(Err(e)) => ResultRec { ok: false, error: Some(e.to_string()), entries: vec![] },
        Ok(Ok(tbl)) => {
            let entries = tbl.entries.into_iter().map(|e| Entry {
                source: e.device_spec,
                target: e.mountpoint.unwrap_or_else(|| "none".into()),
                fstype: e.fs_type,
                options: e.options.join(","),
                freq: e.dump_freq as i64,
                passno: e.pass as i64,
            }).collect();
            ResultRec { ok: true, error: None, entries }
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let case_dir = Path::new(&args[1]);
    let out_dir = Path::new(&args[2]);
    let mut files: Vec<String> = fs::read_dir(case_dir).unwrap()
        .filter_map(|e| e.ok())
        .map(|e| e.file_name().to_string_lossy().into_owned())
        .filter(|n| n.ends_with(".fstab"))
        .collect();
    files.sort();
    let mut r1 = BTreeMap::new();
    let mut r2 = BTreeMap::new();
    for f in &files {
        let cid = f.trim_end_matches(".fstab").to_string();
        let p = case_dir.join(f);
        r1.insert(cid.clone(), run_rs_fstab(&p));
        r2.insert(cid, run_rs_fstable(&p));
    }
    fs::write(out_dir.join("rs_fstab.json"), serde_json::to_string_pretty(&r1).unwrap()).unwrap();
    fs::write(out_dir.join("rs_fstable.json"), serde_json::to_string_pretty(&r2).unwrap()).unwrap();
    println!("rs_fstab, rs_fstable: {} cases", files.len());
}

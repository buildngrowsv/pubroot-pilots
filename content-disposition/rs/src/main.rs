use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs;
use std::panic;
use std::path::Path;

#[derive(Deserialize)]
struct Case {
    id: String,
    header: String,
}

#[derive(Serialize)]
struct Out {
    ok: bool,
    disp: String,
    filename: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    error: Option<String>,
}

fn run_rs_cd(h: &str) -> Out {
    let hs = h.to_string();
    let res = panic::catch_unwind(move || {
        let p = content_disposition::parse_content_disposition(&hs);
        let disp = match p.disposition {
            content_disposition::DispositionType::Inline => "inline".to_string(),
            content_disposition::DispositionType::Attachment => "attachment".to_string(),
            content_disposition::DispositionType::FormData => "form-data".to_string(),
            content_disposition::DispositionType::Extension(ref s) => s.to_lowercase(),
        };
        let fn_opt = p.filename_full();
        (disp, fn_opt)
    });
    match res {
        Err(_) => Out { ok: false, disp: String::new(), filename: None, error: Some("panic".into()) },
        Ok((disp, fn_opt)) => Out { ok: true, disp, filename: fn_opt, error: None },
    }
}

fn run_rs_hcd(h: &str) -> Out {
    let hs = h.to_string();
    let res = panic::catch_unwind(move || http_content_disposition::ContentDisposition::parse(&hs));
    match res {
        Err(_) => Out { ok: false, disp: String::new(), filename: None, error: Some("panic".into()) },
        Ok(Err(e)) => Out { ok: false, disp: String::new(), filename: None, error: Some(e.to_string()) },
        Ok(Ok(cd)) => Out {
            ok: true,
            disp: cd.disposition_type().to_lowercase(),
            filename: cd.filename().map(|s| s.to_string()),
            error: None,
        },
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let cases: Vec<Case> = serde_json::from_str(&fs::read_to_string(&args[1]).unwrap()).unwrap();
    let out_dir = Path::new(&args[2]);
    let mut r1 = BTreeMap::new();
    let mut r2 = BTreeMap::new();
    for c in &cases {
        r1.insert(c.id.clone(), run_rs_cd(&c.header));
        r2.insert(c.id.clone(), run_rs_hcd(&c.header));
    }
    fs::write(out_dir.join("rs_cd.json"), serde_json::to_string_pretty(&r1).unwrap()).unwrap();
    fs::write(out_dir.join("rs_hcd.json"), serde_json::to_string_pretty(&r2).unwrap()).unwrap();
    println!("rs_cd, rs_hcd: {} cases", cases.len());
}

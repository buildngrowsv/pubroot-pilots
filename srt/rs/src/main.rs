use serde::Serialize;
use std::collections::BTreeMap;
use std::fs;
use std::panic;
use std::path::Path;

#[derive(Serialize)]
struct Cue {
    start: i64,
    end: i64,
    text: String,
}

#[derive(Serialize)]
struct Out {
    ok: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    error: Option<String>,
    cues: Vec<Cue>,
}

fn norm_t(s: &str) -> String {
    s.replace("\r\n", "\n").replace("\r", "\n").trim_end_matches('\n').to_string()
}

fn subtp_ms(t: &subtp::srt::SrtTimestamp) -> i64 {
    (((t.hours as i64 * 60) + t.minutes as i64) * 60 + t.seconds as i64) * 1000 + t.milliseconds as i64
}

fn run_subtp(path: &Path) -> Out {
    let text = match fs::read_to_string(path) {
        Ok(s) => s,
        Err(e) => return Out { ok: false, error: Some(e.to_string()), cues: vec![] },
    };
    let res = panic::catch_unwind(move || subtp::srt::SubRip::parse(&text));
    match res {
        Err(_) => Out { ok: false, error: Some("panic".into()), cues: vec![] },
        Ok(Err(e)) => Out { ok: false, error: Some(format!("{:?}", e)), cues: vec![] },
        Ok(Ok(sr)) => {
            let cues = sr.subtitles.into_iter().map(|s| Cue {
                start: subtp_ms(&s.start),
                end: subtp_ms(&s.end),
                text: norm_t(&s.text.join("\n")),
            }).collect();
            Out { ok: true, error: None, cues }
        }
    }
}

fn run_srtlib(path: &Path) -> Out {
    let text = match fs::read_to_string(path) {
        Ok(s) => s,
        Err(e) => return Out { ok: false, error: Some(e.to_string()), cues: vec![] },
    };
    let res = panic::catch_unwind(move || srtlib::Subtitles::parse_from_str(text));
    match res {
        Err(_) => Out { ok: false, error: Some("panic".into()), cues: vec![] },
        Ok(Err(e)) => Out { ok: false, error: Some(format!("{:?}", e)), cues: vec![] },
        Ok(Ok(sr)) => {
            let cues = sr.to_vec().into_iter().map(|s| {
                let (h1, m1, s1, ms1) = s.start_time.get();
                let (h2, m2, s2, ms2) = s.end_time.get();
                Cue {
                    start: srtlib::Timestamp::convert_to_milliseconds(h1, m1, s1, ms1) as i64,
                    end: srtlib::Timestamp::convert_to_milliseconds(h2, m2, s2, ms2) as i64,
                    text: norm_t(&s.text),
                }
            }).collect();
            Out { ok: true, error: None, cues }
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
        .filter(|n| n.ends_with(".srt"))
        .collect();
    files.sort();
    let mut r1 = BTreeMap::new();
    let mut r2 = BTreeMap::new();
    for f in &files {
        let cid = f.trim_end_matches(".srt").to_string();
        let p = case_dir.join(f);
        r1.insert(cid.clone(), run_subtp(&p));
        r2.insert(cid, run_srtlib(&p));
    }
    fs::write(out_dir.join("rs_subtp.json"), serde_json::to_string_pretty(&r1).unwrap()).unwrap();
    fs::write(out_dir.join("rs_srtlib.json"), serde_json::to_string_pretty(&r2).unwrap()).unwrap();
    println!("rs_subtp, rs_srtlib: {} cases", files.len());
}

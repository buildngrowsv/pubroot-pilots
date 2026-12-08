// Rust adapter. Usage: de_rs FILE -> {status, values}.
// freedesktop-desktop-entry 0.8.4: DesktopEntry::from_path(FILE, None) (no locale filter), then
// desktop_entry(key) for Type, Name, GenericName, Comment, Icon, Exec; terminal(), no_display(), hidden();
// categories(), mime_type(); localized Name through name(&[locale]).
use freedesktop_desktop_entry::DesktopEntry;
use serde_json::json;
fn main() {
    let p = std::env::args().nth(1).unwrap();
    let out = match DesktopEntry::from_path(&p, None::<&[String]>) {
        Err(e) => json!({"status": format!("ERR: {e:?}").replace(&p, "<file>").chars().take(200).collect::<String>(), "values": {}}),
        Ok(e) => {
            let s = |k: &str| e.desktop_entry(k).map(|x| x.to_string());
            json!({"status": "ok", "values": {
                "Type": s("Type"), "Name": s("Name"), "GenericName": s("GenericName"), "Comment": s("Comment"),
                "Icon": s("Icon"), "Exec": s("Exec"), "Terminal": e.terminal(), "NoDisplay": e.no_display(), "Hidden": e.hidden(),
                "Categories": e.categories(), "MimeType": e.mime_type(),
                "Name@de_DE": e.name(&["de_DE"]).map(|x| x.to_string()),
                "Name@sr_RS@latin": e.name(&["sr_RS@latin"]).map(|x| x.to_string())}})
        }
    };
    println!("{out}");
}

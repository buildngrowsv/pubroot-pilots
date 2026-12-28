# Content-Disposition Parser Differential Testing Pilot

Compares eight pinned third-party `Content-Disposition` header parsers in Python, JavaScript, and Rust against Go standard library `mime.ParseMediaType` (Go 1.27.3) on 90 synthetic edge cases and 24 live public HTTP download headers.

## Reference & Libraries
- Reference: Go 1.27.3 stdlib `mime.ParseMediaType`
- Python: `werkzeug==3.1.9`, `aiohttp==3.13.3`, `python-multipart==0.0.22`
- JavaScript: `content-disposition@3.1.0`, `content-disposition-header@0.6.0`, `content-disposition-parser@1.0.2`
- Rust: `content_disposition=0.4.0`, `http-content-disposition=0.2.2`

## Reproduce
```bash
cd content-disposition/js && npm ci && cd ../..
python3 -m venv .venv && .venv/bin/pip install werkzeug==3.1.9 aiohttp==3.13.3 python-multipart==0.0.22
PY=$PWD/.venv/bin/python bash content-disposition/run_all.sh
```

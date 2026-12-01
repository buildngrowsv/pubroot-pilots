# ssh-config: six ssh_config libraries against `ssh -G`

Differential test of how ssh_config parsers in five languages resolve the options for one host, using OpenSSH's own
`ssh -G -F <file> <host>` (OpenSSH 10.0p2) as the reference.

| library | language | API used |
|---|---|---|
| paramiko 5.1.0 | Python | `SSHConfig.from_path(f).lookup(host)` |
| asyncssh 2.24.2 | Python | `asyncssh.config.SSHClientConfig.load(...)` then `.get(Option)` |
| kevinburke/ssh_config v1.6.0 | Go | `Decode(f)` then `(*Config).Get/GetAll` (no system file, no defaults) |
| ssh-config 5.3.1 | npm | `SSHConfig.parse(text).compute(host)` |
| ssh2-config 0.9.0 | Rust | `SshConfig::default().parse(.., ALLOW_UNKNOWN_FIELDS \| ALLOW_UNSUPPORTED_FIELDS).query(host)`, typed fields only |
| JSch 2.28.8 (com.github.mwiede) | Java | `OpenSSHConfig.parseFile(f).getConfig(host)` |

## Method

* `gen_cases.py` writes 87 cases (config text, extra files for Include, host argument) in nine groups: F first-obtained
  value, P Host patterns, K keyword/line syntax, M multi-valued options, I Include, X Match, T %-tokens, V values,
  H host argument forms. No expected values are written by hand.
* `ref.py` runs `ssh -G` for each case, and again with `-F /dev/null` for OpenSSH's defaults (the baseline).
* `libs.py` runs each adapter (`py/one.py`, `go/main.go`, `js/one.mjs`, `rs/src/main.rs`, `java/One.java`) once per case.
* Every lookup, reference or library, runs in a user+mount+network namespace (`unshare -rmn`) with the case's home
  directory bind-mounted on `/root` and `HOME=/root`. OpenSSH and some libraries find `~` through passwd and others
  through `$HOME`; this makes both point at the sandbox. There is no network, so hostname canonicalisation cannot do DNS.
* `analyze.py` scores 15 keys (hostname, user, port, identityfile, proxyjump, proxycommand, forwardagent, compression,
  identitiesonly, stricthostkeychecking, serveraliveinterval, serveralivecountmax, connecttimeout, sendenv,
  localforward). Classes: A agree; D agree after an equivalent representation (unexpanded %-token, literal `none`,
  `true`/`false` for yes/no, milliseconds); B both reject; W wrong value; R library rejects what ssh accepts; L library accepts what ssh rejects.
  A key a library leaves unset agrees when ssh's value is its default. Keys with no API in a library are not scored
  for it (asyncssh: LocalForward, StrictHostKeyChecking; ssh2-config: the six keys without a typed field).

## Real-world corpus

`realworld/fetch_sources.sh` clones the six libraries and openssh-portable at pinned commits; `realworld/build_cases.py`
takes their ssh_config test fixtures (75 files; 7 with `Match exec` are skipped because `ssh -G` would run the command)
and queries each file's literal Host / Match host names plus `rw-probe.example.net` (140 lookups). The fixture texts
are not copied into this repository: `realworld/sources.tsv` lists path and sha256, and `results/realworld.*` keep case
ids, host names, classes and key names only. The clones are deleted at the end of `run_all.sh`.
Files that enable hostname canonicalisation are in groups `*+canon` and depend on offline DNS behaviour.

## Reproduce

    pip install -r py/requirements.txt      # paramiko, asyncssh
    ./run_all.sh                            # about 30 s; SSHCFG_PY=..., CARGO=... to pick interpreters

Needs OpenSSH client, util-linux `unshare` with unprivileged user namespaces, Go, Node/npm, Rust >= 1.88, a JDK, git,
curl. Outputs: `results/cases.{ref,libs,summary}.json`, `results/cases.report.txt`, `results/realworld.{summary.json,report.txt}`,
`results/versions.txt`.

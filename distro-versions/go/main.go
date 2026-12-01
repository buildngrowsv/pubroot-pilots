// Go adapters. Usage: go run . cases.json out.json
// Each library answers "<", "=", ">" or "ERR: ..."; a panic is caught and reported as "PANIC: ...".
// "NA" marks a case the library has no API for (cavaliergopher/rpm and go-rpmutils only compare version strings,
// so they get the rpm cases whose two strings contain no ':' and no '-').
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strings"

	crpm "github.com/cavaliergopher/rpm"
	"github.com/google/osv-scalibr/semantic"
	apkv "github.com/knqyf263/go-apk-version"
	debv "github.com/knqyf263/go-deb-version"
	rpmv "github.com/knqyf263/go-rpm-version"
	rpmutils "github.com/sassoftware/go-rpmutils"
)

type Case struct {
	ID  string `json:"id"`
	Fam string `json:"fam"`
	A   string `json:"a"`
	B   string `json:"b"`
}

func rel(c int) string {
	switch {
	case c < 0:
		return "<"
	case c > 0:
		return ">"
	}
	return "="
}

func safe(f func() string) (out string) {
	defer func() {
		if r := recover(); r != nil {
			out = fmt.Sprintf("PANIC: %v", r)
		}
	}()
	return f()
}

func scalibr(eco, a, b string) string {
	v, err := semantic.Parse(a, eco)
	if err != nil {
		return "ERR: " + err.Error()
	}
	c, err := v.CompareStr(b)
	if err != nil {
		return "ERR: " + err.Error()
	}
	return rel(c)
}

func main() {
	var cases []Case
	raw, _ := os.ReadFile(os.Args[1])
	if err := json.Unmarshal(raw, &cases); err != nil {
		panic(err)
	}
	out := map[string]map[string]string{}
	put := func(lib, id, r string) {
		if out[lib] == nil {
			out[lib] = map[string]string{}
		}
		out[lib][id] = r
	}
	for _, c := range cases {
		a, b := c.A, c.B
		switch c.Fam {
		case "deb":
			put("go-deb-version", c.ID, safe(func() string {
				x, err := debv.NewVersion(a)
				if err != nil {
					return "ERR: " + err.Error()
				}
				y, err := debv.NewVersion(b)
				if err != nil {
					return "ERR: " + err.Error()
				}
				return rel(x.Compare(y))
			}))
			put("osv-scalibr", c.ID, safe(func() string { return scalibr("Debian", a, b) }))
		case "rpm":
			put("go-rpm-version", c.ID, safe(func() string {
				return rel(rpmv.NewVersion(a).Compare(rpmv.NewVersion(b)))
			}))
			put("osv-scalibr", c.ID, safe(func() string { return scalibr("Red Hat", a, b) }))
			plain := !strings.ContainsAny(a+b, ":-")
			if plain {
				put("cavaliergopher/rpm", c.ID, safe(func() string { return rel(crpm.CompareVersions(a, b)) }))
				put("go-rpmutils", c.ID, safe(func() string { return rel(rpmutils.Vercmp(a, b)) }))
			} else {
				put("cavaliergopher/rpm", c.ID, "NA")
				put("go-rpmutils", c.ID, "NA")
			}
		case "apk":
			put("go-apk-version", c.ID, safe(func() string {
				x, err := apkv.NewVersion(a)
				if err != nil {
					return "ERR: " + err.Error()
				}
				y, err := apkv.NewVersion(b)
				if err != nil {
					return "ERR: " + err.Error()
				}
				return rel(x.Compare(y))
			}))
			put("osv-scalibr", c.ID, safe(func() string { return scalibr("Alpine", a, b) }))
		}
	}
	j, _ := json.MarshalIndent(out, "", " ")
	os.WriteFile(os.Args[2], j, 0o644)
}

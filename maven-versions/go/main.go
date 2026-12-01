// Go adapters. Usage: go run . cases.json out.json
// go-mvn-version (masahiro331; used by Trivy): NewVersion + Compare. osv-scalibr semantic, ecosystem "Maven".
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/google/osv-scalibr/semantic"
	mvn "github.com/masahiro331/go-mvn-version"
)

type Case struct{ ID, A, B string }

func rel(c int) string {
	if c < 0 {
		return "<"
	} else if c > 0 {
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

func main() {
	var cases []Case
	raw, _ := os.ReadFile(os.Args[1])
	if err := json.Unmarshal(raw, &cases); err != nil {
		panic(err)
	}
	out := map[string]map[string]string{"go-mvn-version": {}, "osv-scalibr": {}}
	for _, c := range cases {
		a, b := c.A, c.B
		out["go-mvn-version"][c.ID] = safe(func() string {
			x, err := mvn.NewVersion(a)
			if err != nil {
				return "ERR: " + err.Error()
			}
			y, err := mvn.NewVersion(b)
			if err != nil {
				return "ERR: " + err.Error()
			}
			return rel(x.Compare(y))
		})
		out["osv-scalibr"][c.ID] = safe(func() string {
			v, err := semantic.Parse(a, "Maven")
			if err != nil {
				return "ERR: " + err.Error()
			}
			r, err := v.CompareStr(b)
			if err != nil {
				return "ERR: " + err.Error()
			}
			return rel(r)
		})
	}
	j, _ := json.MarshalIndent(out, "", " ")
	os.WriteFile(os.Args[2], j, 0o644)
}

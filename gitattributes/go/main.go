// Go adapter. Usage: ga-go REPO < {"paths": [...]} -> {status, results}.
// go-git v5 plumbing/format/gitattributes: ReadPatterns(fs, nil) loads the top-level file (macros allowed) and walks
// subdirectories (macros not allowed); .git/info/attributes is read with ReadAttributes(f, nil, true) and appended last
// (highest priority, as the stack is matched from the end). Match is called per path; a panic is reported for that path.
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"

	"github.com/go-git/go-billy/v5/osfs"
	"github.com/go-git/go-git/v5/plumbing/format/gitattributes"
)

func main() {
	repo := os.Args[1]
	var q struct{ Paths []string }
	json.NewDecoder(os.Stdin).Decode(&q)
	out := map[string]any{"status": "ok"}
	res := map[string]map[string]string{}
	defer func() {
		out["results"] = res
		j, _ := json.Marshal(out)
		fmt.Println(string(j))
	}()
	attrs, err := gitattributes.ReadPatterns(osfs.New(repo), nil)
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		return
	}
	if f, err := os.Open(filepath.Join(repo, ".git", "info", "attributes")); err == nil {
		info, err := gitattributes.ReadAttributes(f, nil, true)
		f.Close()
		if err != nil {
			out["status"] = "ERR(info): " + err.Error()
			return
		}
		attrs = append(attrs, info...)
	}
	m := gitattributes.NewMatcher(attrs)
	for _, p := range q.Paths {
		func() {
			defer func() {
				if r := recover(); r != nil {
					res[p] = map[string]string{"__error__": fmt.Sprintf("PANIC: %v", r)}
				}
			}()
			r, _ := m.Match(strings.Split(p, "/"), nil)
			d := map[string]string{}
			for k, a := range r {
				switch {
				case a.IsValueSet():
					d[k] = "value:" + a.Value()
				case a.IsSet():
					d[k] = "set"
				case a.IsUnset():
					d[k] = "unset"
				}
			}
			res[p] = d
		}()
	}
}

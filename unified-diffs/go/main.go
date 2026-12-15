// Go adapters. Usage: ud_go go-gitdiff|go-diff file. Prints {status, files: [[old, new, added, deleted, binary]]}.
// go-gitdiff: gitdiff.Parse(reader) -> OldName, NewName, IsBinary, TextFragments LinesAdded/LinesDeleted.
// sourcegraph/go-diff: diff.ParseMultiFileDiff(bytes) -> OrigName, NewName, hunk bodies counted by first byte.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"strings"
	"unicode/utf8"

	"github.com/bluekeyes/go-gitdiff/gitdiff"
	sgdiff "github.com/sourcegraph/go-diff/diff"
)

// s keeps valid UTF-8 and writes each invalid byte as \xNN, the same form the Python adapters and ref.py use,
// so names are compared as the library returns them.
func s(x string) string {
	var b strings.Builder
	for i := 0; i < len(x); {
		r, n := utf8.DecodeRuneInString(x[i:])
		if r == utf8.RuneError && n == 1 {
			fmt.Fprintf(&b, "\\x%02x", x[i])
		} else {
			b.WriteString(x[i : i+n])
		}
		i += n
	}
	return b.String()
}

func main() {
	lib, path := os.Args[1], os.Args[2]
	b, _ := os.ReadFile(path)
	files := [][]any{}
	var err error
	func() {
		defer func() {
			if r := recover(); r != nil {
				err = fmt.Errorf("panic: %v", r)
			}
		}()
		if lib == "go-gitdiff" {
			var fs []*gitdiff.File
			fs, _, err = gitdiff.Parse(bytes.NewReader(b))
			for _, f := range fs {
				var a, d int64
				for _, fr := range f.TextFragments {
					a += fr.LinesAdded
					d += fr.LinesDeleted
				}
				files = append(files, []any{s(f.OldName), s(f.NewName), a, d, f.IsBinary})
			}
		} else {
			var fds []*sgdiff.FileDiff
			fds, err = sgdiff.ParseMultiFileDiff(b)
			for _, f := range fds {
				a, d := 0, 0
				for _, h := range f.Hunks {
					for _, l := range bytes.Split(h.Body, []byte("\n")) {
						if len(l) > 0 && l[0] == '+' {
							a++
						} else if len(l) > 0 && l[0] == '-' {
							d++
						}
					}
				}
				files = append(files, []any{s(f.OrigName), s(f.NewName), a, d, false})
			}
		}
	}()
	r := map[string]any{"status": "ok", "files": files}
	if err != nil {
		m := s(err.Error())
		if len(m) > 200 {
			m = m[:200]
		}
		r = map[string]any{"status": "error", "message": m, "files": [][]any{}}
	}
	o, _ := json.Marshal(r)
	fmt.Println(string(o))
}

// Go adapters. Usage: arprobe <blakesmith|anchore> listfile out.json
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"strings"

	bblake "github.com/blakesmith/ar"
	banch "github.com/anchore/ar"
)

type Entry struct {
	Name   string  `json:"name"`
	Size   int64   `json:"size"`
	Mode   *int64  `json:"mode"`
	Uid    *int    `json:"uid"`
	Gid    *int    `json:"gid"`
	Sha256 *string `json:"sha256"`
}
type Rec struct {
	Status  string  `json:"status"`
	Error   string  `json:"error,omitempty"`
	Entries []Entry `json:"entries"`
}

func ip(v int) *int { return &v }
func i64(v int64) *int64 { return &v }

func rd(lib, p string) (out []Entry, err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("panic: %v", r)
		}
	}()
	f, err := os.Open(p)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	out = []Entry{}
	if lib == "blakesmith" {
		r := bblake.NewReader(f)
		for {
			h, e := r.Next()
			if e == io.EOF {
				break
			}
			if e != nil {
				return out, e
			}
			b, e := io.ReadAll(r)
			if e != nil {
				return out, e
			}
			s := sha256.Sum256(b)
			hs := hex.EncodeToString(s[:])
			out = append(out, Entry{hex.EncodeToString([]byte(h.Name)), h.Size, i64(h.Mode), ip(h.Uid), ip(h.Gid), &hs})
		}
	} else {
		r, e := banch.NewReader(f)
		if e != nil {
			return out, e
		}
		for {
			h, e := r.Next()
			if e == io.EOF {
				break
			}
			if e != nil {
				return out, e
			}
			b, e := io.ReadAll(r)
			if e != nil {
				return out, e
			}
			s := sha256.Sum256(b)
			hs := hex.EncodeToString(s[:])
			out = append(out, Entry{hex.EncodeToString([]byte(h.Name)), h.Size, i64(h.Mode), ip(h.Uid), ip(h.Gid), &hs})
		}
	}
	return out, nil
}

func main() {
	lib := os.Args[1]
	f, _ := os.Open(os.Args[2])
	sc := bufio.NewScanner(f)
	res := map[string]Rec{}
	for sc.Scan() {
		p := strings.TrimSpace(sc.Text())
		if p == "" {
			continue
		}
		ents, err := rd(lib, p)
		if ents == nil {
			ents = []Entry{}
		}
		if err != nil {
			msg := err.Error()
			if len(msg) > 200 {
				msg = msg[:200]
			}
			res[p] = Rec{"error", msg, []Entry{}}
		} else {
			res[p] = Rec{"ok", "", ents}
		}
	}
	b, _ := json.MarshalIndent(res, "", " ")
	os.WriteFile(os.Args[3], b, 0644)
}

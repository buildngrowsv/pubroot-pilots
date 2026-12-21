// go-git index adapter. Usage: adapter <listfile> <outfile>
package main

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"strings"

	"github.com/go-git/go-git/v5/plumbing/format/index"
)

type Ent struct {
	Path  string `json:"path"`
	Mode  string `json:"mode"`
	Oid   string `json:"oid"`
	Stage int    `json:"stage"`
	Skip  bool   `json:"skip"`
	Ita   bool   `json:"ita"`
}
type Res struct {
	Status  string `json:"status"`
	Error   string `json:"error,omitempty"`
	Entries []Ent  `json:"entries"`
}

func read(f string) (r Res) {
	r.Entries = []Ent{}
	defer func() {
		if x := recover(); x != nil {
			r = Res{Status: "crash", Error: fmt.Sprint(x), Entries: []Ent{}}
		}
	}()
	fh, err := os.Open(f)
	if err != nil {
		return Res{Status: "error", Error: err.Error(), Entries: []Ent{}}
	}
	defer fh.Close()
	var idx index.Index
	if err := index.NewDecoder(fh).Decode(&idx); err != nil {
		return Res{Status: "error", Error: err.Error(), Entries: []Ent{}}
	}
	for _, e := range idx.Entries {
		r.Entries = append(r.Entries, Ent{Path: hex.EncodeToString([]byte(e.Name)), Mode: fmt.Sprintf("%06o", uint32(e.Mode)),
			Oid: e.Hash.String(), Stage: int(e.Stage), Skip: e.SkipWorktree, Ita: e.IntentToAdd})
	}
	r.Status = "ok"
	return r
}

func main() {
	b, _ := os.ReadFile(os.Args[1])
	out := map[string]Res{}
	for _, l := range strings.Split(string(b), "\n") {
		l = strings.TrimSpace(l)
		if l == "" {
			continue
		}
		out[l] = read(l)
	}
	o, _ := json.Marshal(out)
	os.WriteFile(os.Args[2], o, 0644)
}

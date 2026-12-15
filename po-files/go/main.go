// Go adapters. Usage: .bin-go gotext|gettext-go file.po
// Documented entry points, default options: gotext.NewPo().ParseFile(path) then GetDomain().GetTranslations()
// and GetCtxTranslations(); gettext-go po.LoadFile(path).
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"sort"

	"github.com/chai2010/gettext-go/po"
	"github.com/leonelquinteros/gotext"
)

type Entry struct {
	Ctx      *string  `json:"ctx"`
	ID       string   `json:"id"`
	Plural   *string  `json:"plural"`
	Str      []string `json:"str"`
	Fuzzy    bool     `json:"fuzzy"`
	Obsolete bool     `json:"obsolete"`
}
type Result struct {
	Status      string   `json:"status"`
	Entries     []Entry  `json:"entries"`
	Unsupported []string `json:"unsupported"`
}

func sp(s string) *string { return &s }
func opt(s string) *string {
	if s == "" {
		return nil
	}
	return &s
}
func trs(t *gotext.Translation) []string {
	keys := []int{}
	for k := range t.Trs {
		keys = append(keys, k)
	}
	sort.Ints(keys)
	out := []string{}
	for _, k := range keys {
		out = append(out, t.Trs[k])
	}
	return out
}
func main() {
	lib, path := os.Args[1], os.Args[2]
	r := Result{Status: "ok", Entries: []Entry{}}
	defer func() {
		if e := recover(); e != nil {
			r = Result{Status: fmt.Sprintf("ERR: panic: %v", e), Entries: []Entry{}, Unsupported: r.Unsupported}
		}
		b, _ := json.Marshal(r)
		fmt.Println(string(b))
	}()
	if lib == "gotext" {
		// The Translation type has no flags and no obsolete marker; contexts are keyed by string.
		r.Unsupported = []string{"fuzzy", "obsolete", "ctx-empty"}
		p := gotext.NewPo()
		p.ParseFile(path)
		d := p.GetDomain()
		for _, t := range d.GetTranslations() {
			r.Entries = append(r.Entries, Entry{nil, t.ID, opt(t.PluralID), trs(t), false, false})
		}
		for c, m := range d.GetCtxTranslations() {
			for _, t := range m {
				r.Entries = append(r.Entries, Entry{opt(c), t.ID, opt(t.PluralID), trs(t), false, false})
			}
		}
	} else {
		// po.Message has no obsolete marker and a plain-string context.
		r.Unsupported = []string{"obsolete", "ctx-empty"}
		f, err := po.LoadFile(path)
		if err != nil {
			r.Status = "ERR: " + err.Error()
			return
		}
		for _, m := range f.Messages {
			fz := false
			for _, x := range m.Flags {
				if x == "fuzzy" {
					fz = true
				}
			}
			var s []string
			if m.MsgIdPlural != "" {
				s = append([]string{}, m.MsgStrPlural...)
			} else {
				s = []string{m.MsgStr}
			}
			r.Entries = append(r.Entries, Entry{opt(m.MsgContext), m.MsgId, opt(m.MsgIdPlural), s, fz, false})
		}
	}
	_ = sp
}

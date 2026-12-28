package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"github.com/antage/mntent"
	"github.com/d-tux/go-fstab"
)

type Entry struct {
	Source  string `json:"source"`
	Target  string `json:"target"`
	Fstype  string `json:"fstype"`
	Options string `json:"options"`
	Freq    int    `json:"freq"`
	Passno  int    `json:"passno"`
}

type Result struct {
	OK      bool    `json:"ok"`
	Error   string  `json:"error,omitempty"`
	Entries []Entry `json:"entries"`
}

func runGoFstab(path string) (res Result) {
	defer func() {
		if r := recover(); r != nil {
			res = Result{OK: false, Error: fmt.Sprintf("panic: %v", r), Entries: []Entry{}}
		}
	}()
	mounts, err := fstab.ParseFile(path)
	if err != nil {
		return Result{OK: false, Error: err.Error(), Entries: []Entry{}}
	}
	entries := make([]Entry, 0, len(mounts))
	for _, m := range mounts {
		entries = append(entries, Entry{
			Source:  m.Spec,
			Target:  m.File,
			Fstype:  m.VfsType,
			Options: func() string {
				keys := make([]string, 0, len(m.MntOps))
				for k := range m.MntOps {
					keys = append(keys, k)
				}
				sort.Strings(keys)
				parts := make([]string, 0, len(keys))
				for _, k := range keys {
					if v := m.MntOps[k]; v != "" {
						parts = append(parts, k+"="+v)
					} else {
						parts = append(parts, k)
					}
				}
				return strings.Join(parts, ",")
			}(),
			Freq:    m.Freq,
			Passno:  m.PassNo,
		})
	}
	return Result{OK: true, Entries: entries}
}

func runMntent(path string) (res Result) {
	defer func() {
		if r := recover(); r != nil {
			res = Result{OK: false, Error: fmt.Sprintf("panic: %v", r), Entries: []Entry{}}
		}
	}()
	ents, err := mntent.Parse(path)
	if err != nil {
		return Result{OK: false, Error: err.Error(), Entries: []Entry{}}
	}
	entries := make([]Entry, 0, len(ents))
	for _, e := range ents {
		entries = append(entries, Entry{
			Source:  e.Name,
			Target:  e.Directory,
			Fstype:  strings.Join(e.Types, ","),
			Options: strings.Join(e.Options, ","),
			Freq:    e.DumpFrequency,
			Passno:  e.PassNumber,
		})
	}
	return Result{OK: true, Entries: entries}
}

func writeJSON(path string, v any) {
	b, err := json.MarshalIndent(v, "", "  ")
	if err != nil {
		panic(err)
	}
	if err := os.WriteFile(path, b, 0644); err != nil {
		panic(err)
	}
}

func main() {
	caseDir, outDir := os.Args[1], os.Args[2]
	des, err := os.ReadDir(caseDir)
	if err != nil {
		panic(err)
	}
	var files []string
	for _, d := range des {
		if strings.HasSuffix(d.Name(), ".fstab") {
			files = append(files, d.Name())
		}
	}
	sort.Strings(files)
	r1 := make(map[string]Result, len(files))
	r2 := make(map[string]Result, len(files))
	for _, f := range files {
		cid := strings.TrimSuffix(f, ".fstab")
		p := filepath.Join(caseDir, f)
		r1[cid] = runGoFstab(p)
		r2[cid] = runMntent(p)
	}
	writeJSON(filepath.Join(outDir, "go_fstab.json"), r1)
	writeJSON(filepath.Join(outDir, "go_mntent.json"), r2)
	fmt.Printf("go_fstab, go_mntent: %d cases\n", len(files))
}

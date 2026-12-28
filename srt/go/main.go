package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"github.com/asticode/go-astisub"
)

type Cue struct {
	Start int64  `json:"start"`
	End   int64  `json:"end"`
	Text  string `json:"text"`
}

type Out struct {
	OK    bool   `json:"ok"`
	Error string `json:"error,omitempty"`
	Cues  []Cue  `json:"cues"`
}

func runAstisub(path string) (res Out) {
	defer func() {
		if r := recover(); r != nil {
			res = Out{OK: false, Error: fmt.Sprintf("panic: %v", r), Cues: []Cue{}}
		}
	}()
	s, err := astisub.OpenFile(path)
	if err != nil {
		return Out{OK: false, Error: err.Error(), Cues: []Cue{}}
	}
	cues := make([]Cue, 0, len(s.Items))
	for _, it := range s.Items {
		t := strings.ReplaceAll(it.String(), "\r\n", "\n")
		t = strings.TrimRight(t, "\n")
		cues = append(cues, Cue{
			Start: it.StartAt.Milliseconds(),
			End:   it.EndAt.Milliseconds(),
			Text:  t,
		})
	}
	return Out{OK: true, Cues: cues}
}

func main() {
	caseDir, outDir := os.Args[1], os.Args[2]
	des, err := os.ReadDir(caseDir)
	if err != nil {
		panic(err)
	}
	var files []string
	for _, d := range des {
		if strings.HasSuffix(d.Name(), ".srt") {
			files = append(files, d.Name())
		}
	}
	sort.Strings(files)
	res := make(map[string]Out, len(files))
	for _, f := range files {
		res[strings.TrimSuffix(f, ".srt")] = runAstisub(filepath.Join(caseDir, f))
	}
	b, _ := json.MarshalIndent(res, "", "  ")
	if err := os.WriteFile(filepath.Join(outDir, "go_astisub.json"), b, 0644); err != nil {
		panic(err)
	}
	fmt.Printf("go_astisub: %d cases\n", len(files))
}

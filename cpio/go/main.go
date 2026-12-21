// Go adapters. Usage: adapter <cavalier|aibor> <listfile> <outfile>
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"strings"

	acpio "github.com/aibor/cpio"
	ccpio "github.com/cavaliergopher/cpio"
)

type Ent struct {
	Name   string  `json:"name"`
	Mode   int64   `json:"mode"`
	Size   int64   `json:"size"`
	Uid    int     `json:"uid"`
	Gid    int     `json:"gid"`
	Nlink  int     `json:"nlink"`
	Sha256 *string `json:"sha256"`
	Link   *string `json:"link"`
}

type Res struct {
	Status  string `json:"status"`
	Error   string `json:"error,omitempty"`
	Entries []Ent  `json:"entries"`
}

func sp(s string) *string { return &s }

func run(lib string, f string) (res Res) {
	res.Entries = []Ent{}
	defer func() {
		if r := recover(); r != nil {
			res = Res{Status: "crash", Error: fmt.Sprint(r), Entries: []Ent{}}
		}
	}()
	data, err := os.ReadFile(f)
	if err != nil {
		return Res{Status: "error", Error: err.Error(), Entries: []Ent{}}
	}
	if lib == "cavalier" {
		r := ccpio.NewReader(bytes.NewReader(data))
		for {
			h, err := r.Next()
			if err == io.EOF {
				break
			}
			if err != nil {
				res.Status = "error"
				res.Error = err.Error()
				return
			}
			body, err := io.ReadAll(r)
			if err != nil {
				res.Status = "error"
				res.Error = err.Error()
				return
			}
			e := Ent{Name: hex.EncodeToString([]byte(h.Name)), Mode: int64(h.Mode), Size: h.Size, Uid: h.Uid, Gid: h.Guid, Nlink: h.Links}
			if h.Mode&0170000 == 0100000 {
				s := sha256.Sum256(body)
				e.Sha256 = sp(hex.EncodeToString(s[:]))
			}
			if h.Mode&0170000 == 0120000 {
				l := hex.EncodeToString(body)
				if h.Linkname != "" {
					l = hex.EncodeToString([]byte(h.Linkname))
				}
				e.Link = sp(l)
			}
			res.Entries = append(res.Entries, e)
		}
	} else {
		r := acpio.NewReader(bytes.NewReader(data))
		for {
			h, err := r.Next()
			if err == io.EOF {
				break
			}
			if err != nil {
				res.Status = "error"
				res.Error = err.Error()
				return
			}
			body, err := io.ReadAll(r)
			if err != nil {
				res.Status = "error"
				res.Error = err.Error()
				return
			}
			e := Ent{Name: hex.EncodeToString([]byte(h.Name)), Mode: int64(h.Mode), Size: h.Size, Uid: h.Uid, Gid: h.Guid, Nlink: h.Links}
			if h.Mode&0170000 == 0100000 {
				s := sha256.Sum256(body)
				e.Sha256 = sp(hex.EncodeToString(s[:]))
			}
			if h.Mode&0170000 == 0120000 {
				l := hex.EncodeToString(body)
				e.Link = sp(l)
			}
			res.Entries = append(res.Entries, e)
		}
	}
	res.Status = "ok"
	return
}

func main() {
	lib := os.Args[1]
	b, _ := os.ReadFile(os.Args[2])
	out := map[string]Res{}
	for _, l := range strings.Split(string(b), "\n") {
		l = strings.TrimSpace(l)
		if l == "" {
			continue
		}
		out[l] = run(lib, l)
	}
	o, _ := json.Marshal(out)
	os.WriteFile(os.Args[3], o, 0644)
}

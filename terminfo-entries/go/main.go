// Adapter for github.com/xo/terminfo and github.com/Nvveen/Gotty. Usage: tigo <lib> <path> <caps.json> <ext,names>
package main

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"

	gotty "github.com/Nvveen/Gotty"
	"github.com/xo/terminfo"
)

type out struct {
	Status string            `json:"status"`
	Names  []string          `json:"names"`
	Bools  []string          `json:"bools"`
	Nums   map[string]int    `json:"nums"`
	Strs   map[string]string `json:"strs"`
}

func main() {
	lib, path := os.Args[1], os.Args[2]
	var caps map[string][][2]string
	b, _ := os.ReadFile(os.Args[3])
	json.Unmarshal(b, &caps)
	var ext []string
	if len(os.Args) > 4 && os.Args[4] != "" {
		ext = strings.Split(os.Args[4], ",")
	}
	o := out{Status: "ok", Nums: map[string]int{}, Strs: map[string]string{}, Bools: []string{}}
	defer func() {
		if r := recover(); r != nil {
			s := fmt.Sprint(r)
			if len(s) > 120 {
				s = s[:120]
			}
			j, _ := json.Marshal(map[string]string{"status": "CRASH panic: " + s})
			fmt.Println(string(j))
		}
	}()
	switch lib {
	case "xo":
		buf, err := os.ReadFile(path)
		if err != nil {
			o = out{Status: "reject: " + err.Error()}
			break
		}
		ti, err := terminfo.Decode(buf)
		if err != nil {
			o = out{Status: "reject: " + err.Error()}
			break
		}
		o.Names = ti.Names
		for _, m := range []map[string]bool{ti.BoolCapsShort(), ti.ExtBoolCapsShort()} {
			for k, v := range m {
				if v {
					o.Bools = append(o.Bools, k)
				}
			}
		}
		for _, m := range []map[string]int{ti.NumCapsShort(), ti.ExtNumCapsShort()} {
			for k, v := range m {
				o.Nums[k] = v
			}
		}
		for _, m := range []map[string][]byte{ti.StringCapsShort(), ti.ExtStringCapsShort()} {
			for k, v := range m {
				o.Strs[k] = hex.EncodeToString(v)
			}
		}
	case "gotty":
		// Gotty only searches $HOME/.terminfo etc. when TERMINFO is unset.
		home, _ := os.MkdirTemp("", "gotty-")
		defer os.RemoveAll(home)
		tree := filepath.Dir(filepath.Dir(path))
		os.Symlink(tree, filepath.Join(home, ".terminfo"))
		os.Unsetenv("TERMINFO")
		os.Setenv("HOME", home)
		ti, err := gotty.OpenTermInfo(filepath.Base(path))
		if err != nil || ti == nil {
			msg := "nil"
			if err != nil {
				msg = err.Error()
			}
			o = out{Status: "reject: " + strings.ReplaceAll(msg, home, "<home>")}
			break
		}
		o.Names = ti.Names
		var qs []string
		for _, k := range []string{"bool", "num", "str"} {
			for _, p := range caps[k] {
				qs = append(qs, p[0])
			}
		}
		qs = append(qs, ext...)
		for _, q := range qs {
			v, err := ti.GetAttribute(q)
			if err != nil {
				continue
			}
			switch x := v.(type) {
			case bool:
				if x {
					o.Bools = append(o.Bools, q)
				}
			case int16:
				o.Nums[q] = int(x)
			case string:
				o.Strs[q] = hex.EncodeToString([]byte(x))
			}
		}
	}
	sort.Strings(o.Bools)
	j, _ := json.Marshal(o)
	fmt.Println(string(j))
}

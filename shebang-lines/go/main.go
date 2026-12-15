// Go adapters. Usage: .bin-go mvdan-sh|go-enry file.
// mvdan.cc/sh/v3/fileutil.Shebang(content) returns the shell named by the shebang ("" if none);
// go-enry GetLanguagesByShebang("", content, nil) returns the languages implied by the shebang.
// Both report a name, not a command, so each also reports its answer for the canonical line "#!/usr/bin/P\n" for
// any program P the analysis asks about (flag -canon P).
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/go-enry/go-enry/v2"
	"mvdan.cc/sh/v3/fileutil"
)

func value(lib string, b []byte) []string {
	if lib == "mvdan-sh" {
		if s := fileutil.Shebang(b); s != "" {
			return []string{s}
		}
		return []string{}
	}
	l := enry.GetLanguagesByShebang("", b, nil)
	if l == nil {
		l = []string{}
	}
	return l
}

func main() {
	lib := os.Args[1]
	r := map[string]any{"status": "ok"}
	defer func() {
		if e := recover(); e != nil {
			r = map[string]any{"status": fmt.Sprintf("ERR: panic: %v", e), "cmd": []string{}}
		}
		b, _ := json.Marshal(r)
		fmt.Println(string(b))
	}()
	if lib == "-canon" { // .bin-go -canon LIB PROGRAM
		r["cmd"] = value(os.Args[2], []byte("#!/usr/bin/"+os.Args[3]+"\n"))
		return
	}
	b, err := os.ReadFile(os.Args[2])
	if err != nil {
		r["status"] = "ERR: " + err.Error()
		r["cmd"] = []string{}
		return
	}
	r["cmd"] = value(lib, b)
}

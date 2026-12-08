// Go adapter. Usage: de-go FILE -> {status, values}.
// codeberg.org/tslocum/desktop v0.1.6: desktop.Parse(reader, buffer) returns an *Entry with Type, Name, GenericName,
// Comment, Icon, Exec and Terminal. The package has no list, NoDisplay/Hidden or locale API: those queries are
// reported as unsupported. Parse returns a nil entry and a nil error for a NoDisplay or Hidden entry (documented).
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"codeberg.org/tslocum/desktop"
)

func main() {
	out := map[string]any{"status": "ok", "values": map[string]any{},
		"unsupported": []string{"NoDisplay", "Hidden", "Categories", "MimeType", "Name@de_DE", "Name@sr_RS@latin"}}
	defer func() {
		if r := recover(); r != nil {
			out["status"] = fmt.Sprintf("PANIC: %v", r)
			out["values"] = map[string]any{}
		}
		j, _ := json.Marshal(out)
		fmt.Println(string(j))
	}()
	f, err := os.Open(os.Args[1])
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		return
	}
	e, err := desktop.Parse(f, make([]byte, 1<<20))
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		return
	}
	if e == nil {
		out["status"] = "NIL: no entry returned"
		return
	}
	t := map[desktop.EntryType]any{desktop.Application: "Application", desktop.Link: "Link", desktop.Directory: "Directory", desktop.Unknown: nil}[e.Type]
	out["values"] = map[string]any{"Type": t, "Name": e.Name, "GenericName": e.GenericName, "Comment": e.Comment,
		"Icon": e.Icon, "Exec": e.Exec, "Terminal": e.Terminal}
}

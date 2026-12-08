// Go adapter. Usage: dc-go FILE -> {status, entries}.
// pault.ag/go/debian/changelog: Parse(reader) returns the entries; Source, Version, Target (distribution),
// Arguments["urgency"], ChangedBy, When (a time.Time, reported as a Unix timestamp because the raw date string is not kept).
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"

	"pault.ag/go/debian/changelog"
)

func main() {
	out := map[string]any{"status": "ok", "entries": []any{}}
	defer func() {
		if r := recover(); r != nil {
			out = map[string]any{"status": fmt.Sprintf("PANIC: %v", r), "entries": []any{}}
		}
		j, _ := json.Marshal(out)
		fmt.Println(string(j))
	}()
	f, err := os.Open(os.Args[1])
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		return
	}
	es, err := changelog.Parse(f)
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		return
	}
	ent := []any{}
	for _, e := range es {
		ent = append(ent, map[string]any{"source": e.Source, "version": e.Version.String(), "distribution": e.Target,
			"urgency": e.Arguments["urgency"], "maintainer": e.ChangedBy, "timestamp": strconv.FormatInt(e.When.Unix(), 10)})
	}
	out["entries"] = ent
}

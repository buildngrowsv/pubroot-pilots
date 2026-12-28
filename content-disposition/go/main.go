package main

import (
	"encoding/json"
	"fmt"
	"mime"
	"os"
)

type Case struct {
	ID     string `json:"id"`
	Header string `json:"header"`
}

type Out struct {
	OK       bool    `json:"ok"`
	Disp     string  `json:"disp"`
	Filename *string `json:"filename"`
	Error    string  `json:"error,omitempty"`
}

func main() {
	inPath, outPath := os.Args[1], os.Args[2]
	raw, err := os.ReadFile(inPath)
	if err != nil {
		panic(err)
	}
	var cases []Case
	if err := json.Unmarshal(raw, &cases); err != nil {
		panic(err)
	}
	res := make(map[string]Out, len(cases))
	for _, c := range cases {
		mt, params, err := mime.ParseMediaType(c.Header)
		if err != nil {
			res[c.ID] = Out{OK: false, Error: err.Error()}
			continue
		}
		var fn *string
		if v, ok := params["filename"]; ok {
			vv := v
			fn = &vv
		}
		res[c.ID] = Out{OK: true, Disp: mt, Filename: fn}
	}
	b, _ := json.MarshalIndent(res, "", "  ")
	if err := os.WriteFile(outPath, b, 0644); err != nil {
		panic(err)
	}
	fmt.Printf("ref (go mime.ParseMediaType): %d cases\n", len(res))
}

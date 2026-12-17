// Go adapter: time.LoadLocationFromTZData with a TZif file whose footer is the TZ string. Usage: tzgo job.json out.json
package main

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"
	"time"
)

type job struct {
	ID   string  `json:"id"`
	TZ   string  `json:"tz"`
	Inst []int64 `json:"inst"`
}
type res struct {
	Status string          `json:"status"`
	Res    [][]interface{} `json:"res,omitempty"`
}

func tzif(tz string) []byte {
	var b []byte
	head := append([]byte("TZif2"), make([]byte, 15)...)
	counts := make([]byte, 24)
	for i, v := range []uint32{0, 0, 0, 0, 1, 4} {
		binary.BigEndian.PutUint32(counts[i*4:], v)
	}
	body := []byte{0, 0, 0, 0, 0, 0, '-', '0', '0', 0}
	for i := 0; i < 2; i++ {
		b = append(b, head...)
		b = append(b, counts...)
		b = append(b, body...)
	}
	b = append(b, '\n')
	b = append(b, []byte(tz)...)
	return append(b, '\n')
}

func one(j job) (r res) {
	defer func() {
		if p := recover(); p != nil {
			r = res{Status: fmt.Sprintf("CRASH panic: %v", p)}
		}
	}()
	loc, err := time.LoadLocationFromTZData("case", tzif(j.TZ))
	if err != nil {
		return res{Status: "reject: " + err.Error()}
	}
	r.Status = "ok"
	for _, s := range j.Inst {
		t := time.Unix(s, 0).In(loc)
		name, off := t.Zone()
		d := 0
		if t.IsDST() {
			d = 1
		}
		r.Res = append(r.Res, []interface{}{off, d, name})
	}
	return r
}

func main() {
	var jobs []job
	b, _ := os.ReadFile(os.Args[1])
	if err := json.Unmarshal(b, &jobs); err != nil {
		panic(err)
	}
	out := map[string]res{}
	for _, j := range jobs {
		out[j.ID] = one(j)
	}
	o, _ := json.Marshal(out)
	os.WriteFile(os.Args[2], o, 0o644)
}

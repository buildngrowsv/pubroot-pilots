// Probe interpreter. Copies of this static binary stand in for every interpreter in the throwaway root; it prints
// the file the kernel actually executed (/proc/self/exe) and its argv as one JSON line.
package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	exe, _ := os.Readlink("/proc/self/exe")
	b, _ := json.Marshal(map[string]any{"exe": exe, "argv": os.Args})
	fmt.Println(string(b))
}

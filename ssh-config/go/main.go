// Go adapter, one lookup per call. Usage: ssh-config-go CONFIG HOST -> JSON {status, values} on stdout.
// kevinburke/ssh_config v1.6.0: Decode(file) then (*Config).Get / GetAll. The package-level and UserSettings getters are
// not used because they also read /etc/ssh/ssh_config and fill in defaults; ssh -G -F reads only the given file.
package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/kevinburke/ssh_config"
)

var keys = []string{"hostname", "user", "port", "identityfile", "proxyjump", "proxycommand", "forwardagent", "compression",
	"identitiesonly", "stricthostkeychecking", "serveraliveinterval", "serveralivecountmax", "connecttimeout",
	"sendenv", "localforward"}
var multi = map[string]bool{"identityfile": true, "sendenv": true, "localforward": true}

func main() {
	out := map[string]any{"status": "ok"}
	vals := map[string]any{}
	defer func() {
		if r := recover(); r != nil {
			out = map[string]any{"status": fmt.Sprintf("PANIC: %v", r), "values": map[string]any{}}
		}
		j, _ := json.Marshal(out)
		fmt.Println(string(j))
	}()
	f, err := os.Open(os.Args[1])
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		out["values"] = vals
		return
	}
	cfg, err := ssh_config.Decode(f)
	if err != nil {
		out["status"] = "ERR: " + err.Error()
		out["values"] = vals
		return
	}
	host := os.Args[2]
	for _, k := range keys {
		if multi[k] {
			v, err := cfg.GetAll(host, k)
			if err != nil {
				out["status"] = "ERR: " + err.Error()
			} else if len(v) > 0 {
				vals[k] = v
			} else {
				vals[k] = nil
			}
		} else {
			v, err := cfg.Get(host, k)
			if err != nil {
				out["status"] = "ERR: " + err.Error()
			} else if v != "" {
				vals[k] = v
			} else {
				vals[k] = nil
			}
		}
	}
	out["values"] = vals
}

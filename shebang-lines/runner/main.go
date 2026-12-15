// Runner: chroot into ROOT and execve /s directly (no execvp-style fallback to /bin/sh on ENOEXEC), so the result
// is the kernel's own. Usage (inside an unprivileged user+mount+PID namespace): runner ROOT. On failure it prints
// "execve: <errno name>" to stderr and exits 126.
package main

import (
	"fmt"
	"os"
	"syscall"

	"golang.org/x/sys/unix"
)

func main() {
	if err := syscall.Chroot(os.Args[1]); err != nil {
		fmt.Fprintln(os.Stderr, "chroot:", err)
		os.Exit(125)
	}
	_ = syscall.Chdir("/")
	err := syscall.Exec("/s", []string{"/s"}, []string{"PATH=/usr/local/bin:/usr/bin:/bin"})
	fmt.Fprintln(os.Stderr, "execve:", unix.ErrnoName(err.(syscall.Errno)))
	os.Exit(126)
}

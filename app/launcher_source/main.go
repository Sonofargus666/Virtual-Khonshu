// Windows GUI fallback launcher. Prefer a private runtime, then installed Python.
package main

import (
	"context"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

const noWindow = 0x08000000

func dialog(s string) {
	t, _ := syscall.UTF16PtrFromString("Virtual Khonshu")
	b, _ := syscall.UTF16PtrFromString(s)
	// Set foreground as well as a normal visible error box.
	syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(b)), uintptr(unsafe.Pointer(t)), 0x00010010)
}
func hidden(c *exec.Cmd, dir string) {
	c.Dir = dir
	c.Env = append(os.Environ(), "PYTHONUTF8=1", "PYTHONUNBUFFERED=1", "KHONSHU_SILENT_LAUNCH=1")
	c.SysProcAttr = &syscall.SysProcAttr{CreationFlags: noWindow}
}
func candidates() []string {
	var out []string
	for _, name := range []string{"py.exe", "python.exe"} {
		if p, e := exec.LookPath(name); e == nil {
			out = append(out, p)
		}
		if name == "py.exe" {
			for _, p := range []string{filepath.Join(os.Getenv("WINDIR"), name), filepath.Join(os.Getenv("LOCALAPPDATA"), "Programs", "Python", "Launcher", name)} {
				if filepath.IsAbs(p) {
					if f, e := os.Stat(p); e == nil && !f.IsDir() {
						out = append(out, p)
					}
				}
			}
		}
	}
	return out
}
func findPython(dir string, log io.Writer) string {
	// Prefer exactly the Python selected by `py -3`, not an unrelated venv.
	paths := []string{filepath.Join(dir, "runtime", "python.exe")}
	paths = append(paths, candidates()...)
	for _, pattern := range []string{filepath.Join(os.Getenv("LOCALAPPDATA"), "Programs", "Python", "Python*", "python.exe"), filepath.Join(os.Getenv("ProgramFiles"), "Python*", "python.exe")} {
		if matches, _ := filepath.Glob(pattern); len(matches) > 0 {
			paths = append(paths, matches...)
		}
	}
	if py, e := exec.LookPath("py.exe"); e == nil {
		ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
		cmd := exec.CommandContext(ctx, py, "-0p")
		hidden(cmd, dir)
		if out, e := cmd.CombinedOutput(); e == nil {
			for _, line := range strings.Split(string(out), "\n") {
				line = strings.TrimSpace(line)
				i := strings.Index(line, `:\`)
				if i > 0 {
					candidate := strings.Trim(strings.TrimSpace(line[i-1:]), `"`)
					if filepath.IsAbs(candidate) {
						paths = append(paths, candidate)
					}
				}
			}
		}
		cancel()
	}
	for _, folder := range []string{".venv", "venv"} {
		paths = append(paths, filepath.Join(dir, folder, "Scripts", "python.exe"))
	}
	seen := map[string]bool{}
	for _, p := range paths {
		key := strings.ToLower(p)
		if seen[key] || strings.Contains(key, `\windowsapps\`) {
			continue
		}
		seen[key] = true
		a := []string{"-c", "import sys; import pygame; from PIL import Image, ImageTk; import tkinter; print('KHONSHU_PYTHON='+sys.executable)"}
		if strings.EqualFold(filepath.Base(p), "py.exe") {
			a = append([]string{"-3"}, a...)
		}
		ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
		c := exec.CommandContext(ctx, p, a...)
		hidden(c, dir)
		out, e := c.CombinedOutput()
		cancel()
		fmt.Fprintf(log, "Probe %s: %v\n%s\n", p, e, out)
		if e != nil {
			continue
		}
		for _, line := range strings.Split(string(out), "\n") {
			if !strings.HasPrefix(line, "KHONSHU_PYTHON=") {
				continue
			}
			target := strings.TrimSpace(strings.TrimPrefix(line, "KHONSHU_PYTHON="))
			if filepath.IsAbs(target) {
				if f, e := os.Stat(target); e == nil && !f.IsDir() {
					return target
				}
			}
		}
	}
	return ""
}
func main() {
	e, err := os.Executable()
	if err != nil {
		dialog(err.Error())
		return
	}
	dir := filepath.Dir(e)
	script := filepath.Join(dir, "virtual_khonshu_v225.py")
	if _, err = os.Stat(script); err != nil {
		dialog("Extract the entire ZIP. Keep this EXE with virtual_khonshu_v225.py.")
		return
	}
	var f *os.File
	var logPath string
	for _, folder := range []string{filepath.Join(os.Getenv("LOCALAPPDATA"), "VirtualKhonshu"), filepath.Join(os.TempDir(), "VirtualKhonshu")} {
		if !filepath.IsAbs(folder) { continue }
		if e := os.MkdirAll(folder, 0700); e != nil { continue }
		logPath = filepath.Join(folder, "khonshu_launcher.log")
		f, err = os.OpenFile(logPath, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0600)
		if err == nil { break }
	}
	if f == nil {
		dialog("Cannot write a diagnostic log. Extract to a writable local folder.\n\n" + fmt.Sprint(err))
		return
	}
	defer f.Close()
	fmt.Fprintf(f, "\n=== Virtual Khonshu 2.28.27 | %s ===\n", time.Now().Format(time.RFC3339))
	p := findPython(dir, f)
	if p == "" {
		dialog("No compatible Python runtime with Pygame, Pillow and Tk was found. Use the standalone distribution (build with BUILD_STANDALONE.bat on a Windows build PC) or open KHONSHU_TANI.bat for diagnostics.\n\nLog: " + logPath)
		return
	}
	fmt.Fprintf(f, "Launching %s\n", p)
	f.Sync()
	// python.exe has normal stdout/stderr; CREATE_NO_WINDOW suppresses its console.
	// pythonw.exe is reserved for the optional child process, not the main app.
	c := exec.Command(p, append([]string{script}, os.Args[1:]...)...)
	hidden(c, dir)
	c.Stdout = f
	c.Stderr = f
	if err = c.Run(); err != nil {
		fmt.Fprintf(f, "Application exit: %v\n", err)
		f.Sync()
		dialog("Khonshu could not start or exited with an error.\n\nLog: " + logPath + "\n\n" + err.Error())
		return
	}
	fmt.Fprintln(f, "Application exited normally.")
	if len(os.Args) > 1 && os.Args[1] == "--startup-check" {
		t, _ := syscall.UTF16PtrFromString("Virtual Khonshu — Startup check")
		b, _ := syscall.UTF16PtrFromString("Startup check finished. Look for KHONSHU_STARTUP_CHECK_OK in:\n"+logPath)
		syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(b)), uintptr(unsafe.Pointer(t)), 0x40)
	}
}

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ProxyGo - Free Proxifier Alternative for macOS
================================================
Select Mac applications and route their traffic through a local SOCKS5 proxy.

Proxy mechanism (per app type):
  - Chromium / Electron apps  -> --proxy-server flag  (captures ALL app traffic)
  - CLI & general apps        -> ALL_PROXY / HTTP(S)_PROXY env vars

Requires: macOS system Python3 (/usr/bin/python3) with Tkinter.
No third-party dependencies.

Scroll design (canonical macOS Tkinter pattern):
  - Canvas + inner Frame (pack-based)
  - <Configure> on inner frame keeps scrollregion in sync
  - Mousewheel: bind_all on <Enter>, unbind_all on <Leave>
    so the wheel only fires while the cursor is over the list
  - macOS event.delta is already a small integer (±1..±5);
    use it directly: yview_scroll(int(-delta), "units")
"""

import os
import sys
import json
import platform
import plistlib
import subprocess
import threading
import queue
import tkinter as tk
from tkinter import messagebox

# ================================================================== #
#  Constants
# ================================================================== #
PROXY_HOST = "127.0.0.1"
PROXY_PORT = 10808
SOCKS_URL = f"socks5://{PROXY_HOST}:{PROXY_PORT}"
HTTP_PROXY_URL = f"http://{PROXY_HOST}:{PROXY_PORT}"

CONFIG_PATH = os.path.expanduser("~/.proxygo_config.json")

APP_DIRS = [
    "/Applications",
    "/System/Applications",
    "/System/Applications/Utilities",
    os.path.expanduser("~/Applications"),
]

CHROMIUM_HINTS = frozenset([
    "chrome", "chromium", "edge", "brave", "arc",
    "visual studio code", "vscode", "cursor",
    "discord", "slack", "spotify", "obsidian",
    "notion", "figma", "postman", "telegram",
    "signal", "teams", "whatsapp", "1password",
    "bitwarden", "warp", "hyper", "tabby",
])

# ================================================================== #
#  Color palette  (Tokyo Night)
# ================================================================== #
C_BG      = "#1a1b26"
C_BG2     = "#24283b"
C_BG3     = "#292e42"
C_FG      = "#c0caf5"
C_FG_DIM  = "#565f89"
C_ACCENT  = "#7aa2f7"
C_GREEN   = "#9ece6a"
C_RED     = "#f7768e"
C_YELLOW  = "#e0af68"
C_INPUT   = "#1f2335"
C_BORDER  = "#3b4261"
C_BTN_FG  = "#1a1b26"

# ================================================================== #
#  Utility functions
# ================================================================== #

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {"selected_paths": []}


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def get_executable(app_path):
    if not app_path.endswith(".app"):
        return app_path if os.access(app_path, os.X_OK) else None
    plist_path = os.path.join(app_path, "Contents", "Info.plist")
    if os.path.exists(plist_path):
        try:
            with open(plist_path, "rb") as f:
                info = plistlib.load(f)
            exe = info.get("CFBundleExecutable")
            if exe:
                p = os.path.join(app_path, "Contents", "MacOS", exe)
                if os.path.exists(p):
                    return p
        except Exception:
            pass
    macos_dir = os.path.join(app_path, "Contents", "MacOS")
    if os.path.isdir(macos_dir):
        for name in sorted(os.listdir(macos_dir)):
            fp = os.path.join(macos_dir, name)
            if os.path.isfile(fp) and os.access(fp, os.X_OK):
                return fp
    return None


def detect_chromium(name):
    low = name.lower()
    return any(kw in low for kw in CHROMIUM_HINTS)


def scan_applications():
    apps = []
    seen = set()
    for d in APP_DIRS:
        if not os.path.isdir(d):
            continue
        try:
            for entry in sorted(os.listdir(d)):
                if entry.endswith(".app"):
                    full = os.path.join(d, entry)
                    clean = entry[:-4]
                    if full not in seen:
                        seen.add(full)
                        apps.append({
                            "name": clean,
                            "path": full,
                            "chromium": detect_chromium(clean),
                        })
        except Exception:
            pass
    apps.sort(key=lambda a: a["name"].lower())
    return apps


# ================================================================== #
#  HoverButton
# ================================================================== #
class HoverButton(tk.Button):
    def __init__(self, master, hover_bg=None, hover_fg=None, **kw):
        self._normal_bg = kw.get("bg", kw.get("background", C_BG))
        self._normal_fg = kw.get("fg", kw.get("foreground", C_FG))
        self._hover_bg  = hover_bg or self._normal_bg
        self._hover_fg  = hover_fg or self._normal_fg
        super().__init__(master, **kw)
        self.bind("<Enter>", lambda _: self.config(bg=self._hover_bg, fg=self._hover_fg))
        self.bind("<Leave>", lambda _: self.config(bg=self._normal_bg, fg=self._normal_fg))


# ================================================================== #
#  ScrollableFrame  — canonical macOS Tkinter pattern
# ================================================================== #
class ScrollableFrame(tk.Frame):
    """
    A Frame that scrolls vertically.

    Key design decisions (from StackOverflow best-practice research):
    1. Canvas + inner Frame; inner Frame uses pack geometry manager.
    2. <Configure> on inner Frame keeps canvas scrollregion in sync.
    3. Mousewheel: bind_all on <Enter>, unbind_all on <Leave>.
       This is the ONLY reliable cross-platform pattern that avoids
       double-firing, out-of-area scrolling, and overlap artifacts.
    4. On macOS event.delta is already a small integer (±1..±5),
       so we pass it directly — NO multiplication or division.
    5. inner_frame.pack/pack_forget preserves widget references;
       we rebuild the visible pack order on each search change.
    """

    def __init__(self, master, bg=C_BG2, **kw):
        super().__init__(master, bg=bg, **kw)

        # Canvas (no highlight border, no yscrollincrement override)
        self._canvas = tk.Canvas(self, bg=bg,
                                 highlightthickness=0, borderwidth=0)

        # Scrollbar
        self._vsb = tk.Scrollbar(self, orient=tk.VERTICAL,
                                 command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._vsb.set)

        # Inner frame — the container for list rows
        self.inner = tk.Frame(self._canvas, bg=bg)

        # Keep scrollregion in sync with inner frame size
        self.inner.bind(
            "<Configure>",
            lambda _: self._canvas.configure(
                scrollregion=self._canvas.bbox("all")))

        # Place inner frame inside canvas
        self._win = self._canvas.create_window(
            (0, 0), window=self.inner, anchor="nw")

        # Keep inner frame width = canvas width
        self._canvas.bind("<Configure>", self._on_canvas_resize)

        # Layout
        self._vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Mousewheel: activate only while cursor is inside the canvas area.
        # bind_all/<Enter> + unbind_all/<Leave> is the canonical pattern.
        self._canvas.bind("<Enter>", self._bind_wheel)
        self._canvas.bind("<Leave>", self._unbind_wheel)
        self.inner.bind("<Enter>", self._bind_wheel)
        self.inner.bind("<Leave>", self._unbind_wheel)

    def _on_canvas_resize(self, event):
        self._canvas.itemconfigure(self._win, width=event.width)

    # -- Mousewheel (macOS canonical) --
    def _bind_wheel(self, _event):
        # bind_all so every widget inside also scrolls
        self._canvas.bind_all("<MouseWheel>", self._on_wheel)

    def _unbind_wheel(self, _event):
        self._canvas.unbind_all("<MouseWheel>")

    def _on_wheel(self, event):
        # macOS Tkinter: event.delta is a small integer (±1..±5 per notch).
        # Pass directly; no division by 120, no multiplication.
        self._canvas.yview_scroll(int(-1 * event.delta), "units")

    def scroll_to_top(self):
        self._canvas.yview_moveto(0)


# ================================================================== #
#  Main Application
# ================================================================== #
class ProxyGoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ProxyGo")
        self.root.geometry("580x740")
        self.root.minsize(480, 560)
        self.root.configure(bg=C_BG)

        self.cfg     = load_config()
        self.apps    = []
        self.app_vars = {}   # path -> BooleanVar
        self.app_rows = {}   # path -> row Frame
        self.sep_rows = {}   # path -> separator Frame
        self.proxied  = {}   # path -> Popen
        self.log_q    = queue.Queue()

        self._build_ui()

        threading.Thread(target=self._scan, daemon=True).start()
        self.root.after(80, self._drain_log)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # -------------------------------------------------------------- #
    #  UI layout
    # -------------------------------------------------------------- #
    def _build_ui(self):
        # Pack bottom widgets FIRST so the expanding middle gets remainder.

        # Header
        hdr = tk.Frame(self.root, bg=C_BG2, padx=16, pady=14)
        hdr.pack(side=tk.TOP, fill=tk.X)
        tk.Label(hdr, text="⚡ ProxyGo",
                 bg=C_BG2, fg=C_ACCENT,
                 font=("Helvetica", 18, "bold")).pack(side=tk.LEFT)
        tk.Label(hdr, text=f"SOCKS5  {PROXY_HOST}:{PROXY_PORT}",
                 bg=C_BG2, fg=C_GREEN,
                 font=("Courier", 11, "bold")).pack(side=tk.RIGHT)

        # Search bar
        sf = tk.Frame(self.root, bg=C_BG, padx=16, pady=8)
        sf.pack(side=tk.TOP, fill=tk.X)
        tk.Label(sf, text="🔍", bg=C_BG, fg=C_FG_DIM,
                 font=("Helvetica", 14)).pack(side=tk.LEFT, padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search)
        tk.Entry(sf, textvariable=self.search_var,
                 bg=C_INPUT, fg=C_FG, insertbackground=C_FG,
                 relief="flat", font=("Helvetica", 13),
                 highlightthickness=1, highlightcolor=C_ACCENT,
                 highlightbackground=C_BORDER
                 ).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)

        # Log panel (bottom)
        log_frame = tk.Frame(self.root, bg=C_BG2, padx=12, pady=8)
        log_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=12, pady=(0, 10))
        tk.Label(log_frame, text="📋 Log", bg=C_BG2, fg=C_FG_DIM,
                 font=("Helvetica", 10, "bold")).pack(anchor="w")
        self.log_text = tk.Text(
            log_frame, height=5,
            bg="#11111b", fg=C_GREEN,
            insertbackground=C_FG, relief="flat",
            font=("Courier", 10), state=tk.DISABLED, wrap=tk.WORD,
            highlightthickness=0, borderwidth=0)
        self.log_text.pack(fill=tk.X, pady=(4, 0))

        # Buttons (bottom, above log)
        btn_bar = tk.Frame(self.root, bg=C_BG, padx=16, pady=10)
        btn_bar.pack(side=tk.BOTTOM, fill=tk.X)
        HoverButton(btn_bar,
                    text="▶  Start Selected with Proxy",
                    bg=C_GREEN, fg=C_BTN_FG,
                    hover_bg="#b5e48c", hover_fg=C_BTN_FG,
                    activebackground="#b5e48c", activeforeground=C_BTN_FG,
                    font=("Helvetica", 13, "bold"),
                    relief="flat", borderwidth=0, cursor="hand2",
                    padx=16, pady=8,
                    command=self._launch_selected
                    ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        HoverButton(btn_bar,
                    text="■  Stop All",
                    bg=C_RED, fg=C_BTN_FG,
                    hover_bg="#ffa0b4", hover_fg=C_BTN_FG,
                    activebackground="#ffa0b4", activeforeground=C_BTN_FG,
                    font=("Helvetica", 13, "bold"),
                    relief="flat", borderwidth=0, cursor="hand2",
                    padx=16, pady=8,
                    command=self._stop_all
                    ).pack(side=tk.RIGHT)

        # Scrollable list (middle — packed last, gets all remaining space)
        self.scroll_widget = ScrollableFrame(self.root, bg=C_BG2)
        self.scroll_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True,
                                padx=16, pady=4)

    # -------------------------------------------------------------- #
    #  Logging
    # -------------------------------------------------------------- #
    def _log(self, msg):
        self.log_q.put(msg + "\n")

    def _drain_log(self):
        while not self.log_q.empty():
            try:
                m = self.log_q.get_nowait()
                self.log_text.config(state=tk.NORMAL)
                self.log_text.insert(tk.END, m)
                self.log_text.see(tk.END)
                self.log_text.config(state=tk.DISABLED)
            except queue.Empty:
                break
        self.root.after(80, self._drain_log)

    # -------------------------------------------------------------- #
    #  App scanning & list population
    # -------------------------------------------------------------- #
    def _scan(self):
        self._log("[scan] Searching for applications ...")
        self.apps = scan_applications()
        self._log(f"[scan] Found {len(self.apps)} apps.")
        self.root.after(0, self._populate_list)

    def _populate_list(self):
        selected = set(self.cfg.get("selected_paths", []))
        inner = self.scroll_widget.inner
        for app in self.apps:
            path = app["path"]
            var  = tk.BooleanVar(value=(path in selected))
            self.app_vars[path] = var

            # Separator
            sep = tk.Frame(inner, bg=C_BORDER, height=1)
            sep.pack(fill=tk.X, padx=8)
            self.sep_rows[path] = sep

            # Row
            row = tk.Frame(inner, bg=C_BG2)
            row.pack(fill=tk.X, padx=4)
            self.app_rows[path] = row

            # Checkbox
            tk.Checkbutton(
                row, variable=var,
                bg=C_BG2, fg=C_FG, selectcolor=C_BG3,
                activebackground=C_BG2, activeforeground=C_FG,
                highlightthickness=0, borderwidth=0,
                font=("Helvetica", 12),
                text="  " + app["name"],
                anchor="w", padx=6, pady=6,
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)

            # Status label
            status = tk.Label(row, text="", bg=C_BG2, fg=C_GREEN,
                              font=("Helvetica", 9, "bold"), padx=4)
            status.pack(side=tk.RIGHT, padx=(0, 6))
            row._status_label = status

            # Chromium tag
            if app["chromium"]:
                tk.Label(row, text="[Chromium]", bg=C_BG2, fg=C_YELLOW,
                         font=("Helvetica", 9), padx=4,
                         ).pack(side=tk.RIGHT, padx=(0, 2))

        # Ensure view starts at the top after all rows are packed
        self.root.after(50, self.scroll_widget.scroll_to_top)

    # -------------------------------------------------------------- #
    #  Search / Filter
    # -------------------------------------------------------------- #
    def _on_search(self, *_):
        q = self.search_var.get().lower()

        # Step 1 – remove ALL rows from pack layout (widget objects preserved)
        for app in self.apps:
            p = app["path"]
            if p in self.app_rows:
                self.app_rows[p].pack_forget()
            if p in self.sep_rows:
                self.sep_rows[p].pack_forget()

        # Step 2 – re-pack only matching rows IN ORIGINAL ORDER
        for app in self.apps:
            if q == "" or q in app["name"].lower():
                p = app["path"]
                if p in self.sep_rows:
                    self.sep_rows[p].pack(fill=tk.X, padx=8)
                if p in self.app_rows:
                    self.app_rows[p].pack(fill=tk.X, padx=4)

        self.scroll_widget.scroll_to_top()

    # -------------------------------------------------------------- #
    #  Launch / Stop
    # -------------------------------------------------------------- #
    def _launch_selected(self):
        selected = [a for a in self.apps
                    if self.app_vars.get(a["path"], tk.BooleanVar()).get()]
        if not selected:
            messagebox.showinfo("ProxyGo", "No applications selected.")
            return
        self.cfg["selected_paths"] = [a["path"] for a in selected]
        save_config(self.cfg)
        for app in selected:
            threading.Thread(target=self._launch_one, args=(app,),
                             daemon=True).start()

    def _launch_one(self, app):
        import time
        path, name, is_chrom = app["path"], app["name"], app["chromium"]

        exe = get_executable(path)
        if not exe:
            self._log(f"[err] Cannot find binary for: {name}")
            return

        self._log(f"[{name}] Closing existing instance ...")
        try:
            subprocess.run(
                ["osascript", "-e", f'tell application "{name}" to quit'],
                timeout=5, capture_output=True)
        except Exception:
            pass
        time.sleep(1.5)

        env = os.environ.copy()
        for k in ("ALL_PROXY", "all_proxy"):
            env[k] = SOCKS_URL
        for k in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
            env[k] = HTTP_PROXY_URL
        env["NO_PROXY"] = env["no_proxy"] = "localhost,127.0.0.1,::1"

        cmd = [exe]
        if is_chrom:
            cmd.append(f"--proxy-server=socks5://{PROXY_HOST}:{PROXY_PORT}")
            self._log(f"[{name}] Chromium mode: --proxy-server injected")

        self._log(f"[{name}] Launching: {' '.join(cmd)}")
        try:
            proc = subprocess.Popen(cmd, env=env,
                                    stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE,
                                    text=True, bufsize=1)
            self.proxied[path] = proc
            self._log(f"[{name}] Started (PID {proc.pid})")
            self.root.after(0, self._set_status, path, "PROXIED")

            def drain(stream, tag):
                try:
                    for line in iter(stream.readline, ""):
                        s = line.rstrip()
                        if s:
                            self._log(f"[{name}/{tag}] {s}")
                except Exception:
                    pass
                finally:
                    stream.close()

            threading.Thread(target=drain, args=(proc.stdout, "out"),
                             daemon=True).start()
            threading.Thread(target=drain, args=(proc.stderr, "err"),
                             daemon=True).start()

            rc = proc.wait()
            self._log(f"[{name}] Exited (code {rc})")
            self.proxied.pop(path, None)
            self.root.after(0, self._set_status, path, "")
        except Exception as e:
            self._log(f"[{name}] ERROR: {e}")

    def _set_status(self, path, text):
        row = self.app_rows.get(path)
        if row and hasattr(row, "_status_label"):
            row._status_label.config(text=text)

    def _stop_all(self):
        if not self.proxied:
            self._log("[stop] No proxied apps running.")
            return
        for path, proc in list(self.proxied.items()):
            name = os.path.basename(path).replace(".app", "")
            try:
                proc.terminate()
                self._log(f"[stop] Terminated: {name}")
            except Exception:
                pass
        self.proxied.clear()
        for row in self.app_rows.values():
            if hasattr(row, "_status_label"):
                row._status_label.config(text="")

    # -------------------------------------------------------------- #
    #  Cleanup
    # -------------------------------------------------------------- #
    def _on_close(self):
        selected = [p for p, v in self.app_vars.items() if v.get()]
        self.cfg["selected_paths"] = selected
        save_config(self.cfg)
        for proc in self.proxied.values():
            try:
                proc.terminate()
            except Exception:
                pass
        self.root.destroy()


# ================================================================== #
#  Entry point
# ================================================================== #
if __name__ == "__main__":
    root = tk.Tk()
    ProxyGoApp(root)
    root.mainloop()

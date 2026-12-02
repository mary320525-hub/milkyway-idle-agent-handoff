#!/usr/bin/env python3
"""Start two isolated Chrome instances with CDP ports 9222/9223.
Run once before using any other script. Each profile keeps its own login."""
import glob
import os
import subprocess
import sys

from envkit import ROOT, PROFILES, EXTENSIONS

PORTS = [
    (9222, "bs-d036fc16ade4"),
    (9223, "bs-80b2552af3b7"),
]
URL = "https://www.milkywayidle.com/"


def find_chrome():
    env = os.environ.get("MWI_CHROME")
    if env and os.path.exists(env):
        return env
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
        "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    hits = glob.glob(r"C:\Program Files\Google\Chrome*\Application\chrome.exe")
    if hits:
        return hits[0]
    raise SystemExit("Chrome not found. Set MWI_CHROME to the chrome executable path.")


def main():
    chrome = find_chrome()
    os.makedirs(PROFILES, exist_ok=True)
    tamper = os.path.join(EXTENSIONS, "tampermonkey")
    for port, name in PORTS:
        profile = os.path.join(PROFILES, name)
        os.makedirs(profile, exist_ok=True)
        args = [chrome, "--remote-debugging-port=%d" % port,
                "--user-data-dir=" + profile, "--no-first-run",
                "--no-default-browser-check", "--no-sandbox"]
        if os.path.isdir(tamper):
            args.append("--load-extension=" + tamper)
        args.append(URL)
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0)
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen(args, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **kwargs)
        print("started port", port, "profile", profile)
    print("Now log in manually in both windows (including any captcha) before running scripts.")


if __name__ == "__main__":
    main()

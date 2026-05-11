#!/usr/bin/env python3
"""
Focus Lab — Network Monitor (Shame Notifications)
==================================================
Background daemon that watches for visits to forbidden websites during focus
mode. When a match is detected, sends a mock-insulting push notification to
your WeChat via PushDeer.

Detection strategy (no sudo required):
  1. Resolve forbidden domains → IP addresses via DNS
  2. Scan active TCP connections with `lsof -i -n -P`
  3. If any connection matches a forbidden IP, fire a notification
  4. Cooldown period prevents notification spam

Usage:
  python network_monitor.py        # run in foreground
  python network_monitor.py --daemon  # run in background (macOS)
"""

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.yaml")
SHAME_MESSAGES = [
    "Back to work! QQQ just dropped 0.1% while you were slacking!",
    "Seriously? Your portfolio needs attention, not cat videos.",
    "The bulls don't rest, and neither should you. Close that tab.",
    "NASDAQ isn't going to check itself. Get back to the books.",
    "Warren Buffett didn't become a billionaire watching {site}. Just saying.",
    "That meme will still be there in 25 minutes. Your focus streak won't.",
    "Imagine explaining this distraction to your future self. Painful, right?",
    "The only algorithm you should be studying is the one in your textbook.",
]


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)


def resolve_domains(domains: list[str]) -> dict[str, set[str]]:
    """Resolve each domain to its IPv4 addresses. Returns {domain: {ip, ...}}."""
    mapping = {}
    for domain in domains:
        ips = set()
        # Check the bare domain and www subdomain
        for variant in (domain, f"www.{domain}"):
            try:
                for info in socket.getaddrinfo(variant, 443, socket.AF_INET, socket.SOCK_STREAM):
                    ips.add(info[4][0])
            except socket.gaierror:
                continue
        if ips:
            mapping[domain] = ips
    return mapping


def get_active_connections() -> set[str]:
    """Return a set of remote IPs from current user's ESTABLISHED TCP connections."""
    ips = set()
    try:
        result = subprocess.run(
            ["lsof", "-i", "TCP", "-s", "TCP:ESTABLISHED", "-n", "-P"],
            capture_output=True, timeout=5,
        )
        stdout = result.stdout.decode("utf-8", errors="replace")
        for line in stdout.splitlines():
            # Lines look like: "App   PID USER  FD  TYPE  ...  TCP 1.2.3.4:port->5.6.7.8:443 (ESTABLISHED)"
            if "->" not in line:
                continue
            # Extract the remote part after "->"
            remote = line.split("->")[-1].strip()
            # remote is like "5.6.7.8:443" or "hostname:443"
            host = remote.rsplit(":", 1)[0]
            ips.add(host)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return ips


def check_forbidden(
    connections: set[str],
    ip_map: dict[str, set[str]],
) -> str | None:
    """If any active connection matches a forbidden domain's IP, return the domain name."""
    for domain, ips in ip_map.items():
        if connections & ips:
            return domain
    return None


def send_pushdeer(key: str, text: str) -> bool:
    """Send a PushDeer notification. Returns True on success."""
    encoded = urllib.parse.quote(text, safe="")
    url = f"https://api2.pushdeer.com/message/push?pushkey={key}&text={encoded}"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode())
            if body.get("code") == 0:
                print(f"[Monitor] Notification sent: {text}")
                return True
            else:
                print(f"[Monitor] PushDeer error: {body}")
                return False
    except Exception as e:
        print(f"[Monitor] PushDeer request failed: {e}")
        return False


def run_loop(config: dict):
    """Main monitoring loop."""
    flag_file = config.get("flag_file", "/tmp/focus_mode_active")
    forbidden_sites = config.get("forbidden_sites", [])
    pushdeer_key = config.get("pushdeer", {}).get("key", "")
    scan_interval = config.get("monitor", {}).get("scan_interval", 5)
    cooldown = config.get("monitor", {}).get("notification_cooldown", 120)

    if pushdeer_key in ("YOUR_PUSHDEER_KEY_HERE", ""):
        print("[Monitor] WARNING: PushDeer key not configured. Notifications disabled.")
        print("[Monitor] Set 'pushdeer.key' in config.yaml and restart.")

    if not forbidden_sites:
        print("[Monitor] No forbidden sites configured. Nothing to monitor.")
        return

    print(f"[Monitor] Resolving {len(forbidden_sites)} forbidden domains to IPs...")
    ip_map = resolve_domains(forbidden_sites)
    if not ip_map:
        print("[Monitor] ERROR: Could not resolve any domains. Check network.")
        return

    total_ips = sum(len(ips) for ips in ip_map.values())
    print(f"[Monitor] Watching {len(ip_map)} domains ({total_ips} IPs).")
    print(f"[Monitor] Scan interval: {scan_interval}s, cooldown: {cooldown}s")
    print("[Monitor] Running. Press Ctrl+C to stop.")

    last_notification: dict[str, float] = {}  # domain -> last notified timestamp

    while True:
        if not os.path.exists(flag_file):
            # Focus mode is off — sleep longer to save CPU
            time.sleep(10)
            continue

        connections = get_active_connections()
        domain = check_forbidden(connections, ip_map)

        if domain:
            now = time.time()
            last_time = last_notification.get(domain, 0)
            if now - last_time >= cooldown:
                import random
                msg = random.choice(SHAME_MESSAGES).format(site=domain)
                if pushdeer_key not in ("YOUR_PUSHDEER_KEY_HERE", ""):
                    send_pushdeer(pushdeer_key, msg)
                else:
                    print(f"[Monitor] Would notify: {msg}")
                last_notification[domain] = now

        time.sleep(scan_interval)


def main():
    parser = argparse.ArgumentParser(description="Focus Lab — Network Monitor")
    parser.add_argument("--daemon", action="store_true", help="Fork into background")
    args = parser.parse_args()

    config = load_config()

    if args.daemon:
        # Fork into background (macOS/Linux)
        pid = os.fork()
        if pid > 0:
            print(f"[Monitor] Daemon started (PID: {pid})")
            sys.exit(0)
        # Child: detach from terminal
        os.setsid()
        # Redirect stdio to /dev/null
        for fd in (0, 1, 2):
            try:
                os.close(fd)
            except OSError:
                pass
        os.open(os.devnull, os.O_RDWR)
        os.dup2(0, 1)
        os.dup2(0, 2)

    def handle_signal(sig, frame):
        print("\n[Monitor] Shutting down.")
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    run_loop(config)


if __name__ == "__main__":
    main()

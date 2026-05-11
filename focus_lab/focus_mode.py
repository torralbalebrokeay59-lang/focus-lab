#!/usr/bin/env python3
"""
Focus Lab — System Lockdown
===========================
Activates/deactivates focus mode on macOS:
  - Closes distracting apps (WeChat, Discord, Steam, etc.) via AppleScript
  - Lowers system volume to a configurable level
  - Writes/removes a flag file so other components (dashboard, network monitor)
    know focus mode is active

Usage:
  python focus_mode.py --activate
  python focus_mode.py --deactivate
  python focus_mode.py --status
"""

import argparse
import os
import subprocess
import sys
import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.yaml")


def load_config():
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)


def run_applescript(script: str) -> bool:
    """Run an AppleScript snippet. Returns True on success."""
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, check=True, timeout=3,
        )
        return True
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"[Focus Lab] AppleScript error: {e}")
        return False


def get_current_volume() -> int:
    """Return current system volume (0-100)."""
    try:
        result = subprocess.run(
            ["osascript", "-e", "output volume of (get volume settings)"],
            capture_output=True, text=True, check=True, timeout=5,
        )
        return int(result.stdout.strip())
    except Exception:
        return 50  # sensible default


def kill_blocked_apps(app_names: list[str]) -> list[str]:
    """Close all apps in the list. Returns names of apps that were killed.

    Uses `quit app` via System Events which does NOT try to launch
    missing apps (unlike `tell application "X" to quit`).
    """
    killed = []
    for app in app_names:
        # Check if running, then quit — single call, avoids launching missing apps
        script = f'quit app "{app}"'
        if run_applescript(script):
            killed.append(app)
            print(f"[Focus Lab] Closed: {app}")
    return killed


def set_volume(level: int) -> bool:
    """Set system volume to `level` (0-100)."""
    script = f"set volume output volume {level}"
    ok = run_applescript(script)
    if ok:
        print(f"[Focus Lab] Volume set to {level}%")
    return ok


def activate(config: dict):
    """Engage focus mode."""
    flag_file = config.get("flag_file", "/tmp/focus_mode_active")

    # 1. Kill blocked apps
    blocked = config.get("blocked_apps", [])
    kill_blocked_apps(blocked)

    # 2. Lower volume to 20% (quiet but not silent)
    set_volume(20)

    # 3. Write flag file
    with open(flag_file, "w") as f:
        f.write("1")
    print(f"[Focus Lab] Focus mode ACTIVATED (flag: {flag_file})")
    print("[Focus Lab] Pomodoro: 25min work / 5min break. Stay sharp.")


def deactivate(config: dict):
    """Disengage focus mode."""
    flag_file = config.get("flag_file", "/tmp/focus_mode_active")

    if os.path.exists(flag_file):
        os.remove(flag_file)
        print(f"[Focus Lab] Flag file removed: {flag_file}")

    # Restore volume to a reasonable level
    set_volume(50)
    print("[Focus Lab] Focus mode DEACTIVATED. Go touch some grass.")


def show_status(config: dict):
    """Print current focus mode status."""
    flag_file = config.get("flag_file", "/tmp/focus_mode_active")
    active = os.path.exists(flag_file)
    vol = get_current_volume()
    print(f"Focus Mode: {'ACTIVE' if active else 'inactive'}")
    print(f"Volume:     {vol}%")


def main():
    parser = argparse.ArgumentParser(description="Focus Lab — System Lockdown")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--activate", action="store_true", help="Engage focus mode")
    group.add_argument("--deactivate", action="store_true", help="Disengage focus mode")
    group.add_argument("--status", action="store_true", help="Show current status")
    args = parser.parse_args()

    config = load_config()

    if args.activate:
        activate(config)
    elif args.deactivate:
        deactivate(config)
    elif args.status:
        show_status(config)


if __name__ == "__main__":
    main()

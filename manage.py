#!/usr/bin/env python3
"""Install and remove Slate Touch without touching system or IME settings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
NAME = "SlateTouch"
ASSETS = (
    "themes/SlateTouch.theme",
    "themes/SlateTouch.colors",
    "layouts/SlateTouch.onboard",
    "layouts/SlateTouch.svg",
)
BASE = "org.onboard"
WINDOW = BASE + ".window"
PALETTE = BASE + ".theme-settings"
AUTO = BASE + ".auto-show"


def xdg_home(variable, default):
    value = os.environ.get(variable, "")
    return Path(value) if value and Path(value).is_absolute() else Path.home() / default


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def monitor_size(output):
    """Prefer the primary connected XRandR output, then first active output."""
    matches = []
    for line in output.splitlines():
        match = re.match(r"^\S+ connected (primary )?(\d+)x(\d+)[+-]\d+[+-]\d+", line)
        if match:
            matches.append((bool(match[1]), int(match[2]), int(match[3])))
    if not matches:
        raise RuntimeError("No active XRandR output. Use --height PIXELS.")
    _, width, height = max(matches, key=lambda item: item[0])
    return width, height


def dock_heights(width, height):
    """Return heights for the two orientations, scaled to the screen."""
    return round(min(width, height) * 0.33), round(max(width, height) * 0.33)


def height_settings(explicit=None):
    if explicit is None:
        try:
            output = subprocess.check_output(["xrandr", "--current"], text=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise RuntimeError("Cannot query XRandR. Use --height PIXELS.") from exc
        landscape, portrait = dock_heights(*monitor_size(output))
    else:
        landscape = portrait = explicit
    return {
        WINDOW + ".landscape": {"dock-height": landscape},
        WINDOW + ".portrait": {"dock-height": portrait},
    }


def settings_plan(theme_only=False, auto_show=False, height=None):
    if theme_only and height is not None:
        raise RuntimeError("--height cannot be used with --theme-only.")
    changes = {BASE: {"theme": NAME, "system-theme-tracking-enabled": False}}
    if not theme_only:
        changes[BASE]["layout"] = NAME
        changes[WINDOW] = {
            "docking-enabled": True, "docking-edge": "bottom",
            "docking-monitor": "primary", "docking-shrink-workarea": True,
            "force-to-top": True, "window-decoration": False,
            "transparent-background": False, "background-transparency": 0.0,
            "transparency": 0.0, "enable-inactive-transparency": False,
            "keep-aspect-ratio": False,
        }
        changes.update(height_settings(height))
        for orient in (".landscape", ".portrait"):
            changes[WINDOW + orient]["dock-expand"] = True
    if auto_show:
        changes[BASE]["start-minimized"] = True
        changes[AUTO] = {"enabled": True, "keyboard-device-detection-enabled": True}
    return changes


class Settings:
    """Typed GLib settings interface; preserve user-value vs schema defaults."""

    def __init__(self):
        try:
            from gi.repository import Gio, GLib
        except ImportError as exc:
            raise RuntimeError("PyGObject is required (Debian package python3-gi).") from exc
        self.gio, self.glib = Gio, GLib
        self.source = Gio.SettingsSchemaSource.get_default()
        self.cache = {}

    def schema(self, name):
        if name not in self.cache:
            schema = self.source.lookup(name, True) if self.source else None
            if schema is None:
                raise RuntimeError(f"Missing GSettings schema {name}; install Onboard first.")
            self.cache[name] = (schema, self.gio.Settings.new_full(schema, None, None))
        return self.cache[name]

    def check(self, name, key):
        schema, settings = self.schema(name)
        if not schema.has_key(key):
            raise RuntimeError(f"Unsupported GSettings key: {name} {key}")
        if not settings.is_writable(key):
            raise RuntimeError(f"Non-writable GSettings key: {name} {key}")
        return settings

    def snapshot(self, plan):
        managed = {name: list(keys) for name, keys in plan.items()}
        # The native Onboard theme loader writes these settings at launch.
        managed[PALETTE] = self.schema(PALETTE)[0].list_keys()
        result = {}
        for name, keys in managed.items():
            result[name] = {}
            for key in keys:
                value = self.check(name, key).get_user_value(key)
                result[name][key] = None if value is None else value.print_(True)
        return result

    def apply(self, plan):
        entries = []
        for name, keys in plan.items():
            for key, value in keys.items():
                settings = self.check(name, key)
                expected = settings.get_value(key).get_type_string()
                variant = self.glib.Variant(expected, value)
                schema = self.schema(name)[0]
                if not schema.get_key(key).range_check(variant):
                    raise RuntimeError(f"Invalid setting: {name} {key}")
                entries.append((settings, name, key, variant))
        for settings, name, key, value in entries:
            if not settings.set_value(key, value):
                raise RuntimeError(f"Could not set {name} {key}")
        self.gio.Settings.sync()
        for settings, name, key, value in entries:
            if not settings.get_value(key).equal(value):
                raise RuntimeError(f"Setting not persisted: {name} {key}")

    def restore(self, snapshot):
        for name, keys in snapshot.items():
            if not name.startswith(BASE + ".") and name != BASE:
                raise RuntimeError("Invalid backup schema.")
            for key, value in keys.items():
                settings = self.check(name, key)
                if value is None:
                    settings.reset(key)
                else:
                    expected = settings.get_value(key).get_type()
                    variant = self.glib.Variant.parse(expected, value, None, None)
                    if not settings.set_value(key, variant):
                        raise RuntimeError(f"Could not restore {name} {key}")
        self.gio.Settings.sync()


class Installer:
    def __init__(self, settings, data_root, state_root):
        self.settings = settings
        self.data = data_root
        self.state = state_root
        self.manifest = self.state / "backup.json"

    def read_backup(self):
        if not self.manifest.is_file():
            raise RuntimeError("No Slate Touch installation backup found.")
        state = json.loads(self.manifest.read_text(encoding="utf-8"))
        if state.get("format") != 1 or not set(state["assets"]) <= set(ASSETS):
            raise RuntimeError("Unrecognized installation backup.")
        return state

    def install(self, plan, theme_only):
        if self.manifest.exists():
            raise RuntimeError("Slate Touch is already installed. Uninstall first.")
        assets = ASSETS[:2] if theme_only else ASSETS
        for rel in assets:
            target = self.data / rel
            if target.exists() or target.is_symlink():
                raise RuntimeError(f"Refusing to overwrite existing file: {target}")
        previous = self.settings.snapshot(plan)
        state = {"format": 1, "settings": previous, "assets": {
            rel: digest(ROOT / rel) for rel in assets
        }, "docked": not theme_only}
        self.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Exclusive creation avoids accidentally replacing a previous backup.
        with self.manifest.open("x", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2, ensure_ascii=False)
        self.manifest.chmod(0o600)
        try:
            for rel in assets:
                target = self.data / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with (ROOT / rel).open("rb") as source, target.open("xb") as dest:
                    shutil.copyfileobj(source, dest)
            self.settings.apply(plan)
        except Exception:
            print("Installation interrupted. Attempting rollback.", file=sys.stderr)
            self.uninstall()
            raise
        print("Installed Slate Touch. Launch Onboard to load the theme.")
        print(f"Backup: {self.manifest}")

    def uninstall(self):
        state = self.read_backup()
        self.settings.restore(state["settings"])
        for rel, expected in state["assets"].items():
            target = self.data / rel
            if target.is_symlink() or (target.exists() and
                    (not target.is_file() or digest(target) != expected)):
                print(f"Keeping modified asset: {target}")
            elif target.is_file():
                target.unlink()
        self.manifest.unlink()
        print("Previous Onboard settings restored.")

    def resize(self, explicit=None):
        if not self.read_backup()["docked"]:
            raise RuntimeError("Theme-only installation does not manage docking.")
        plan = height_settings(explicit)
        self.settings.apply(plan)
        print("Dock heights:", plan[WINDOW + ".landscape"]["dock-height"],
              "(landscape),", plan[WINDOW + ".portrait"]["dock-height"], "(portrait)")


def positive_height(value):
    number = int(value)
    if not 120 <= number <= 2000:
        raise argparse.ArgumentTypeError("height must be between 120 and 2000 pixels")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    install = sub.add_parser("install")
    install.add_argument("--theme-only", action="store_true")
    install.add_argument("--auto-show", action="store_true")
    install.add_argument("--height", type=positive_height)
    sub.add_parser("uninstall")
    resize = sub.add_parser("resize")
    resize.add_argument("--height", type=positive_height)
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("Run as your normal desktop user, not root.")
    try:
        installer = Installer(
            Settings(),
            xdg_home("XDG_DATA_HOME", ".local/share") / "onboard",
            xdg_home("XDG_STATE_HOME", ".local/state") / "slate-touch-onboard-theme",
        )
        if args.command == "install":
            installer.install(settings_plan(args.theme_only, args.auto_show, args.height),
                              args.theme_only)
        elif args.command == "uninstall":
            installer.uninstall()
        else:
            installer.resize(args.height)
        return 0
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

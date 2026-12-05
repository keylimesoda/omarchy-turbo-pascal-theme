#!/usr/bin/env python3
"""Build the native border plugin when needed and toggle GTK styling on theme switches."""

import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from gtk import GtkTheme, Gtk4Theme


ERRORS = (OSError, ValueError, RuntimeError, subprocess.CalledProcessError)
PACKAGES = ("pixman-1", "libdrm", "hyprland", "pangocairo",
            "libinput", "libudev", "wayland-server", "xkbcommon")


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    result.check_returncode()
    return result.stdout.strip()


class Runtime:
    def __init__(self, home=None):
        self.home = home or Path.home()
        self.data = self.home / ".local/share/omarchy-turbo-pascal"
        self.current = self.home / ".local/state/omarchy/current"
        self.source = self.data / "hyprland-plugins/borders-plus-plus"
        self.plugin = self.source / "borders-plus-plus.so"
        self.session = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
        if not self.session:
            raise RuntimeError("Run inside your Hyprland desktop session.")

    def loaded(self):
        return any(item["name"] == "borders-plus-plus"
                   for item in json.loads(run("hyprctl", "plugins", "list", "-j")))

    def ours(self):
        result = subprocess.run(
            ("hyprctl", "getoption", "plugin:borders-plus-plus:active_only", "-j"),
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            return False
        try:
            data = json.loads(result.stdout)
        except ValueError:
            return False
        return isinstance(data, dict) and data.get("option") == "plugin:borders-plus-plus:active_only"

    def build(self):
        version = json.loads(run("hyprctl", "version", "-j"))
        flags = shlex.split(run("pkg-config", "--cflags", *PACKAGES))
        run("g++", "-std=c++2b", *flags, str(self.data / "client-hash.cpp"),
            "-o", str(self.data / "client-hash"))
        header_hash = run(str(self.data / "client-hash"))
        if not version.get("commit") or header_hash.split("_", 1)[0] != version["commit"]:
            raise RuntimeError("Headers do not match the running compositor commit; borders skipped.")
        if version.get("abiHash") and header_hash != version["abiHash"]:
            raise RuntimeError("Headers/dependencies do not match the compositor ABI; borders skipped.")
        if version.get("abiHash"):
            dependencies = run("pkg-config", "--modversion", "aquamarine", "hyprutils",
                               "hyprgraphics", "hyprcursor", "hyprlang").splitlines()
            if len(dependencies) != 5:
                raise RuntimeError("Could not identify installed dependency versions.")
            installed_hash = version["commit"] + "".join(
                f"_{name}_{value.rsplit('.', 1)[0]}"
                for name, value in zip(("aq", "hu", "hg", "hc", "hlg"), dependencies))
            if installed_hash != version["abiHash"]:
                raise RuntimeError("Installed dependency versions do not match the compositor ABI.")
        if (self.source.parent / ".git").exists():
            try:
                tag = run("git", "-C", str(self.source.parent), "describe", "--tags", "--exact-match", "HEAD")
            except (OSError, subprocess.CalledProcessError):
                tag = ""
            tag_match = re.match(r"v?(\d+)\.(\d+)\.", tag)
            ver_match = re.match(r"v?(\d+)\.(\d+)\.", version.get("version", ""))
            if (tag_match and ver_match
                    and (int(tag_match[1]), int(tag_match[2])) != (int(ver_match[1]), int(ver_match[2]))):
                raise RuntimeError(
                    f"Border plugin source ({tag}) does not match Hyprland {version['version']}; "
                    "update Turbo Pascal to rebuild borders."
                )
        run("make", "-s", "-C", str(self.source))
        (self.data / "build-hash").write_text(header_hash + "\n")

    def reload(self):
        reply = run("hyprctl", "reload")
        if reply and reply.lower() != "ok":
            raise RuntimeError(f"Reload failed: {reply}")
        errors = run("hyprctl", "configerrors")
        if errors:
            raise RuntimeError(errors)

    def ensure_borders(self):
        loaded = self.loaded()
        if loaded and not self.ours():
            raise RuntimeError("Another borders-plus-plus is loaded; preserving it.")
        version = json.loads(run("hyprctl", "version", "-j"))
        built = self.data / "build-hash"
        abi = built.read_text().strip() if built.is_file() else ""
        needs_build = (
            not self.plugin.is_file() or not abi
            or abi.split("_", 1)[0] != version.get("commit")
            or version.get("abiHash", abi) != abi
        )
        if needs_build:
            if loaded:
                self.unload()
            self.build()
        if needs_build or not loaded:
            reply = run("hyprctl", "plugin", "load", str(self.plugin))
            if not self.loaded() or not self.ours():
                raise RuntimeError(f"The border plugin did not load: {reply}")
            errors = run("hyprctl", "configerrors")
            if errors:
                raise RuntimeError(errors)

    def unload(self):
        if self.loaded() and self.ours():
            reply = run("hyprctl", "plugin", "unload", str(self.plugin))
            if self.loaded():
                raise RuntimeError(f"The border plugin did not unload: {reply}")

    @staticmethod
    def strip_legacy(text):
        return re.sub(r"\n(?:--|#) BEGIN TURBO PASCAL EXTRAS\n.*?"
                      r"(?:--|#) END TURBO PASCAL EXTRAS\n", "", text, flags=re.S)

    def cleanup_legacy_overlay(self):
        for name in ("hyprland.lua", "hyprland.conf"):
            path = self.current / "theme" / name
            if path.is_file():
                original = path.read_text()
                base = self.strip_legacy(original)
                if base != original:
                    path.write_text(base)
                    self.reload()

    def remove(self, unload_plugin=False):
        gtk_errors = []
        for label, helper in (
            ("GTK3", GtkTheme(self.home)), ("GTK4", Gtk4Theme(self.home))
        ):
            try:
                helper.remove()
            except ERRORS as error:
                gtk_errors.append(f"{label}: {error}")
        self.cleanup_legacy_overlay()
        if unload_plugin:
            self.unload()
        if gtk_errors:
            raise RuntimeError("; ".join(gtk_errors))

    def apply(self):
        status = {"active": [], "skipped": []}
        features = json.loads((self.data / "features.json").read_text())
        active = (self.current / "theme.name").read_text().strip() == "turbo-pascal"
        for feature, label, helper in (
            ("gtk", "GTK3 styling", GtkTheme(self.home)),
            ("gtk4", "GTK4/libadwaita styling", Gtk4Theme(self.home)),
        ):
            if features.get(feature) and active:
                try:
                    helper.apply()
                    status["active"].append(label)
                except ERRORS as error:
                    try:
                        helper.remove()
                    except ERRORS as restore_error:
                        self.warn(status, f"{label} restoration", restore_error)
                    self.warn(status, label, error)
        if not active:
            self.remove(unload_plugin=False)
            status["dormant"] = True
        elif features.get("borders"):
            try:
                self.ensure_borders()
                status["active"].append("double borders")
            except ERRORS as error:
                self.warn(status, "double borders", error)
        (self.data / "runtime-status.json").write_text(json.dumps(status, indent=2) + "\n")
        if status["skipped"]:
            try:
                run("omarchy-notification-send", "Turbo Pascal: some extras skipped",
                    "See ~/.local/share/omarchy-turbo-pascal/runtime-status.json")
            except (OSError, subprocess.CalledProcessError) as error:
                print(f"Could not send notification: {error}", file=sys.stderr)

    @staticmethod
    def warn(status, feature, error):
        message = f"{feature}: {error}"
        status["skipped"].append(message)
        print(f"Skipped {message}", file=sys.stderr)


def main():
    try:
        runtime = Runtime()
        if sys.argv[1:] == ["--build"]:
            runtime.build()
        elif sys.argv[1:] == ["--unload"]:
            runtime.remove(unload_plugin=True)
        else:
            runtime.apply()
    except ERRORS as error:
        print(f"Turbo Pascal extras: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

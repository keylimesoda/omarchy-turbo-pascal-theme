import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
BASE = "-- generated base theme stays\n"


class BorderHookTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.home = Path(self.directory.name)
        self.data = self.home / ".local/share/omarchy-turbo-pascal"
        self.data.mkdir(parents=True)
        for name in ("runtime.py", "client-hash.cpp"):
            shutil.copy2(ROOT / "extras/borders" / name, self.data)
        shutil.copy2(ROOT / "extras/gtk/gtk.py", self.data)
        self.features()
        self.current = self.home / ".local/state/omarchy/current"
        (self.current / "theme").mkdir(parents=True)
        (self.current / "theme.name").write_text("turbo-pascal")
        self.native = self.current / "theme/hyprland.lua"
        self.native.write_text(BASE)
        self.loaded = self.home / "loaded.json"
        self.loaded.write_text("[]")
        self.ours_flag = self.home / "ours"
        self.ours_flag.write_text("0")
        self.log = self.home / "commands.log"
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.gtk_value = self.home / "gtk-value"
        self.gtk_value.write_text("'Adwaita-dark'")
        self.command("gsettings", r'''
printf 'gsettings %s\n' "$*" >> "$FAKE_LOG"
if [ "$1" = get ]; then
  cat "$FAKE_GTK"
elif [ "${FAKE_GTK_ERROR:-0}" != 1 ]; then
  printf '%s' "$4" > "$FAKE_GTK"
fi
''')
        self.command("hyprctl", r'''
printf 'hyprctl %s\n' "$*" >> "$FAKE_LOG"
case "$1 ${2:-}" in
  "version -j")
    printf '{"version":"%s","commit":"%s","abiHash":"%s"}\n' "$FAKE_VERSION" "$FAKE_COMMIT" "$FAKE_ABI" ;;
  "plugins list") cat "$FAKE_LOADED" ;;
  "getoption plugin:borders-plus-plus:active_only")
    if [ "$(cat "$FAKE_OURS")" = 1 ]; then
      printf '{"option":"plugin:borders-plus-plus:active_only","bool":true,"set":true}\n'
    else
      printf 'no such option\n'
      exit 1
    fi ;;
  "plugin load")
    if [ "${FAKE_LOAD_ERROR:-0}" = 1 ]; then
      printf 'error: failed to load plugin\n'
    elif [ -f "$FAKE_PLUGIN_DIR/borders-plus-plus.so" ]; then
      printf '[{"name":"borders-plus-plus"}]' > "$FAKE_LOADED"
      printf '1' > "$FAKE_OURS"
      printf 'ok\n'
    fi ;;
  "plugin unload")
    if [ "${FAKE_UNLOAD_ERROR:-0}" = 1 ]; then
      printf 'error: failed to unload plugin\n'
    else
      printf '[]' > "$FAKE_LOADED"
      printf '0' > "$FAKE_OURS"
    fi ;;
  "configerrors ")
    if [ "${FAKE_PARSE_ERROR:-0}" = 1 ]; then
      printf 'unknown plugin setting\n'
    fi ;;
  "reload ")
    printf 'ok\n' ;;
esac
''')
        self.command("pkg-config", r'''
if [ "$1" = --modversion ]; then printf '%s\n' "$FAKE_DEPS"; fi
''')
        self.command("g++", r'''
while [ "$1" != -o ]; do shift; done
shift
printf '#!/bin/bash\nprintf "%%s\\n" "$FAKE_HEADERS"\n' > "$1"
chmod +x "$1"
''')
        self.command("make", r'''
printf 'make\n' >> "$FAKE_LOG"
mkdir -p "$FAKE_PLUGIN_DIR"
printf 'fixture binary\n' > "$FAKE_PLUGIN_DIR/borders-plus-plus.so"
''')
        self.command("omarchy-notification-send", 'printf "notification\\n" >> "$FAKE_LOG"')
        self.env = {
            **os.environ, "HOME": str(self.home),
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "HYPRLAND_INSTANCE_SIGNATURE": "fixture-session",
            "FAKE_VERSION": "0.57.2", "FAKE_COMMIT": "fixture",
            "FAKE_ABI": "fixture_aq_0.16_hu_0.14_hg_0.7_hc_0.1_hlg_0.6",
            "FAKE_HEADERS": "fixture_aq_0.16_hu_0.14_hg_0.7_hc_0.1_hlg_0.6",
            "FAKE_DEPS": "0.16.0\n0.14.4\n0.7.0\n0.1.14\n0.6.8",
            "FAKE_LOADED": str(self.loaded), "FAKE_OURS": str(self.ours_flag),
            "FAKE_LOG": str(self.log),
            "FAKE_PLUGIN_DIR": str(self.data / "hyprland-plugins/borders-plus-plus"),
            "FAKE_GTK": str(self.gtk_value),
        }

    def tearDown(self):
        self.directory.cleanup()

    def features(self, borders=True, gtk=False, gtk4=False):
        (self.data / "features.json").write_text(json.dumps({
            "borders": borders, "gtk": gtk, "gtk4": gtk4}))
        if gtk4:
            shutil.copy2(ROOT / "extras/gtk/gtk4.css", self.data)
        if gtk:
            path = self.home / ".local/share/themes/omarchy-turbo-pascal/gtk-3.0"
            path.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "extras/gtk/gtk.css", path)

    def command(self, name, text):
        path = self.bin / name
        path.write_text("#!/bin/bash\nset -eu\n" + text)
        path.chmod(0o755)

    def invoke(self, *args):
        return subprocess.run(
            ["bash", str(ROOT / "extras/borders/apply-borders"), *args],
            env=self.env, text=True, capture_output=True,
        )

    def commands(self):
        return self.log.read_text() if self.log.exists() else ""

    def status(self):
        return json.loads((self.data / "runtime-status.json").read_text())

    def set_loaded(self, own=False):
        self.loaded.write_text(json.dumps([{"name": "borders-plus-plus"}]))
        self.ours_flag.write_text("1" if own else "0")

    def test_hyprland_lua_contains_focus_and_native_plugin_load(self):
        lua = (ROOT / "hyprland.lua").read_text()
        self.assertIn("dim_inactive = true", lua)
        self.assertIn('opacity = "0.97 override"', lua)
        self.assertIn('name = "turbo-pascal-pop-square"', lua)
        self.assertIn("hl.plugin.load(", lua)
        self.assertIn("active_only = true", lua)
        self.assertIn("add_borders = 2", lua)

    def test_activation_builds_and_loads_without_mutating_hyprland_lua(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.native.read_text(), BASE)
        self.assertEqual(self.status()["active"], ["double borders"])
        self.assertIn("make\n", self.commands())
        self.assertIn("hyprctl plugin load", self.commands())

    def test_repeated_apply_is_idempotent_and_does_not_rebuild_or_reload(self):
        self.assertEqual(self.invoke().returncode, 0)
        self.log.write_text("")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertEqual(self.native.read_text(), BASE)
        self.assertNotIn("make\n", self.commands())
        self.assertNotIn("plugin load", self.commands())

    def test_theme_switch_leaves_plugin_dormant_and_restores_gtk(self):
        self.features(borders=True, gtk=True, gtk4=True)
        self.assertEqual(self.invoke().returncode, 0)
        self.log.write_text("")
        (self.current / "theme.name").write_text("catppuccin")
        result = self.invoke("catppuccin")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("plugin unload", self.commands())
        self.assertEqual(self.gtk_value.read_text(), "'Adwaita-dark'")
        self.assertFalse((self.home / ".config/gtk-4.0/gtk.css").exists())
        self.assertTrue(self.status()["dormant"])

    def test_explicit_unload_unloads_owned_plugin_and_strips_legacy_overlay(self):
        self.assertEqual(self.invoke().returncode, 0)
        self.native.write_text(BASE + "\n-- BEGIN TURBO PASCAL EXTRAS\n-- old\n-- END TURBO PASCAL EXTRAS\n")
        self.log.write_text("")
        result = self.invoke("--unload")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.native.read_text(), BASE)
        self.assertIn("plugin unload", self.commands())

    def test_other_theme_and_unload_do_not_touch_foreign_plugin(self):
        self.set_loaded(own=False)
        (self.current / "theme.name").write_text("catppuccin")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertNotIn("plugin unload", self.commands())
        self.assertEqual(self.invoke("--unload").returncode, 0)
        self.assertNotIn("plugin unload", self.commands())

    def test_foreign_loaded_plugin_is_preserved_and_reported(self):
        self.set_loaded(own=False)
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("preserving it", result.stderr)
        self.assertNotIn("make\n", self.commands())
        self.assertNotIn("plugin unload", self.commands())
        self.assertEqual(self.status()["active"], [])
        self.assertTrue(self.status()["skipped"])

    def test_commit_mismatch_skips_borders_without_load(self):
        self.env["FAKE_HEADERS"] = "different_dependencies"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("compositor commit", result.stderr)
        self.assertEqual(self.status()["active"], [])
        self.assertNotIn("plugin load", self.commands())

    def test_dependency_abi_mismatch_is_not_bypassed(self):
        self.env["FAKE_HEADERS"] = "fixture_different"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("compositor ABI", result.stderr)
        self.assertNotIn("plugin load", self.commands())

    def test_updated_dependencies_cannot_hide_behind_matching_hyprland_headers(self):
        self.env["FAKE_DEPS"] = "0.17.0\n0.14.4\n0.7.0\n0.1.14\n0.6.8"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Installed dependency versions", result.stderr)
        self.assertNotIn("plugin load", self.commands())

    def test_build_only_does_not_load_or_change_generated_theme(self):
        result = self.invoke("--build")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("make\n", self.commands())
        self.assertNotIn("plugin load", self.commands())
        self.assertEqual(self.native.read_text(), BASE)

    def test_explicit_unload_works_after_upgrade(self):
        self.set_loaded(own=True)
        self.env["FAKE_VERSION"] = "0.58.0"
        result = self.invoke("--unload")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("plugin unload", self.commands())

    def test_border_source_minor_mismatch_reports_update_needed(self):
        (self.data / "hyprland-plugins/.git").mkdir(parents=True)
        self.command("git", 'printf "v0.56.0\\n"')
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Border plugin source (v0.56.0) does not match Hyprland 0.57.2", result.stderr)
        self.assertEqual(self.status()["active"], [])
        self.assertNotIn("make\n", self.commands())
        self.assertNotIn("plugin load", self.commands())

    def test_plugin_load_failure_is_reported(self):
        self.env["FAKE_LOAD_ERROR"] = "1"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("failed to load plugin", result.stderr)
        self.assertEqual(self.status()["active"], [])
        self.assertIn("notification", self.commands())

    def test_zero_exit_textual_unload_error_is_reported(self):
        self.set_loaded(own=True)
        self.env["FAKE_UNLOAD_ERROR"] = "1"
        result = self.invoke("--unload")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("did not unload", result.stderr)

    def test_configerrors_after_reload_skips_borders_and_notifies(self):
        self.env["FAKE_PARSE_ERROR"] = "1"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("unknown plugin setting", result.stderr)
        self.assertEqual(self.status()["active"], [])
        self.assertIn("notification", self.commands())

    def test_gtk_only_activation_switching_and_reactivation(self):
        self.features(borders=False, gtk=True)
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.status()["active"], ["GTK3 styling"])
        self.assertEqual(self.gtk_value.read_text(), "'omarchy-turbo-pascal'")
        self.assertNotIn("hyprctl reload", self.commands())
        self.assertNotIn("color-scheme", self.commands())
        (self.current / "theme.name").write_text("haven")
        self.gtk_value.write_text("'Adwaita'")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertEqual(self.gtk_value.read_text(), "'Adwaita'")
        (self.current / "theme.name").write_text("turbo-pascal")
        self.gtk_value.write_text("'Adwaita-dark'")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertEqual(self.gtk_value.read_text(), "'omarchy-turbo-pascal'")
        self.assertEqual(self.invoke("--unload").returncode, 0)
        self.assertEqual(self.gtk_value.read_text(), "'Adwaita-dark'")

    def test_gtk_setting_failure_keeps_borders_and_reports_skip(self):
        self.features(borders=True, gtk=True)
        self.env["FAKE_GTK_ERROR"] = "1"
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.status()["active"], ["double borders"])
        self.assertIn("GTK theme selection did not take effect", result.stderr)
        self.assertEqual(self.gtk_value.read_text(), "'Adwaita-dark'")

    def test_failed_gtk_restore_still_unloads_owned_plugin(self):
        self.features(borders=True, gtk=True)
        self.assertEqual(self.invoke().returncode, 0)
        self.env["FAKE_GTK_ERROR"] = "1"
        result = self.invoke("--unload")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GTK theme selection did not take effect", result.stderr)
        self.assertIn("plugin unload", self.commands())
        self.assertTrue((self.data / "gtk-previous.json").exists())

    def test_gtk4_only_activation_switching_and_removal(self):
        self.features(borders=False, gtk4=True)
        styles = self.home / ".config/gtk-4.0/gtk.css"
        self.assertEqual(self.invoke().returncode, 0)
        self.assertEqual(self.status()["active"], ["GTK4/libadwaita styling"])
        self.assertIn("BEGIN TURBO PASCAL GTK4", styles.read_text())
        (self.current / "theme.name").write_text("haven")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertFalse(styles.exists())
        (self.current / "theme.name").write_text("turbo-pascal")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertTrue(styles.exists())
        self.assertEqual(self.invoke("--unload").returncode, 0)
        self.assertFalse(styles.exists())

    def test_gtk4_failure_does_not_block_gtk3_or_borders(self):
        self.features(borders=True, gtk=True, gtk4=True)
        styles = self.home / ".config/gtk-4.0/gtk.css"
        styles.parent.mkdir(parents=True)
        styles.write_text("/* BEGIN TURBO PASCAL GTK4 */\n/* user-owned */")
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.status()["active"], ["GTK3 styling", "double borders"])
        self.assertIn("GTK4 import is unrecognized", result.stderr)
        self.assertEqual(styles.read_text(),
                         "/* BEGIN TURBO PASCAL GTK4 */\n/* user-owned */")

    def test_gtk4_restore_error_still_restores_gtk3_and_unloads_plugin(self):
        self.features(borders=True, gtk=True, gtk4=True)
        self.assertEqual(self.invoke().returncode, 0)
        styles = self.home / ".config/gtk-4.0/gtk.css"
        styles.write_text(styles.read_text().replace("gtk4.css", "changed.css"))
        result = self.invoke("--unload")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("GTK4 import is unrecognized or edited", result.stderr)
        self.assertEqual(self.gtk_value.read_text(), "'Adwaita-dark'")
        self.assertIn("plugin unload", self.commands())
        self.assertTrue((self.data / "gtk4-previous.json").exists())


if __name__ == "__main__":
    unittest.main()

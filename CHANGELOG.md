# Changes

## 3.0.0

Native Hyprland border lifecycle refactor and full Omarchy 4.6 bar-widget coverage.

- Refactor double window borders to work natively through `hyprland.lua` instead
  of rewriting `~/.local/state/omarchy/current/theme/hyprland.lua` or tracking
  session ownership:
  - Inline focus fades, inactive dimming, and square `pop` window rules directly
    into `hyprland.lua` (removing `extras/borders/focus.lua`, `focus.conf`, and
    legacy `0.52`/`0.53` `.conf` rewriting).
  - Patch `borders-plus-plus` so `add_borders` defaults to `0` and recomputes
    window decoration extents dynamically on `config.reloaded`; switching to any
    other theme cleanly drops back to `0px` with zero border or gap, while
    `hl.plugin.load()` handles startup loading natively.
  - Keep live GTK3 `gsettings` switching and reversible GTK4 CSS imports on theme
    changes; explicit removal (`./uninstall.sh`) still unloads only our owned
    plugin.
- Add DOS-styled clones for all five remaining native Omarchy 4.6 bar-widget
  panels (`elsewhen`, `mv7plus`, `tailscale`, `camera`, `dropbox`) — 15
  supported stock widgets total — only activated for widgets already on the
  user's bar.
- Add `scripts/rebase-plugins.py` to reproducibly rebase all 15 bundled widget
  clones from `/usr/share/omarchy/shell/plugins/` and validate manifests.

Validation: 129 unit tests, bash syntax checks, `git diff --check`, and
`omarchy-plugin-validate` on all 16 bundled plugins passed on Omarchy 4.6.0-1
and Hyprland 0.57.2, x86_64, along with live verification of all active widgets
(including `elsewhen` and `mv7plus`), pixel-identical double borders, and full
`tokyo-night` ↔ `turbo-pascal` theme switching.

## 2.1.0

Update companion extras for Omarchy 4.6 and Hyprland 0.57.

- Update the focused-window `borders-plus-plus` patch and pinned upstream
  source to `hyprland-plugins` `v0.57.0` (`d2427d4d15b36df40468f5a58bbd67cdba19835d`),
  and accept Hyprland `0.57.x` in preflight checks.
- Report a clear update hint when an existing `hyprland-plugins` checkout does
  not match the running Hyprland minor version instead of failing inside `make`.
- Rebase the shared `DosUi` components and all ten optional shell widget clones
  onto Omarchy 4.6.0 (picking up new agent providers/collectors, menu
  keybindings/i18n/multi-select, clock `WallClock`, RTL support, and updated
  panel animations and button controls), vendoring standalone `TailscaleIcon`
  and `ReorderModel` helpers inside `turbo-pascal.agents` so cloned widgets have
  no broken cross-plugin relative imports.
- Retry shell IPC queries briefly during widget planning so automatic updates
  wait for `omarchy-shell` to finish starting after a restart.

Validation: 133 unit tests, bash syntax checks, `git diff --check`, and
`omarchy-plugin-validate` on all eleven bundled plugins passed on Omarchy
4.6.0-1 and Hyprland 0.57.2, x86_64, along with a live local activation
verifying `borders-plus-plus` compilation, loading, and GTK3/GTK4 styling.

## 2.0.0

Full styling now starts automatically after you remove the installed theme's
`.git` directory and reapply Turbo Pascal. The standard Git installation still
provides colors and wallpapers without running companion setup.

- Keep the existing widget frames, green buttons, GTK3/GTK4 styles, focus fades
  and locally built double window borders.
- Preserve the selected bar, custom widgets, positions, options and unrelated
  shell settings.
- Migrate previous extras-only installations and update owned companion files
  when the theme sources change. Preserve backups and stop on local edits.
- Serialize setup and theme-change hooks, avoid repeated installation on
  compositor reload, and build from a private source snapshot.
- Restore GTK styles and unload owned borders when switching away. Removal
  also disables automatic setup until explicitly enabled again.
- Rewrite installation, update, removal and troubleshooting instructions.

Validation: 132 tests passed in an omabox desktop on Omarchy 4.0.4-1 and
Hyprland 0.56.2, x86_64. Live checks covered Git/base installation, trusted
activation, ten styled widgets, native border compilation/loading, repeated
activation, theme switches, re-enabling and removal. All eleven bundled plugin
manifests passed the portable and installed Omarchy validators. Migration and
source-update behavior were also checked with temporary-home fixtures.
Physical hardware, older desktops and an actual machine reboot were not tested.

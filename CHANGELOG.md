# Changes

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

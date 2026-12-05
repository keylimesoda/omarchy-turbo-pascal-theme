-- TURBO PASCAL AUTOMATIC EXTRAS
-- Omarchy stages this entry point only after the theme's .git directory is removed.
local home = os.getenv("HOME")
local disabled = io.open(home .. "/.local/state/omarchy/turbo-pascal-disabled", "r")

hl.config({
  general = { col = { active_border = "rgba(ffffffff)", inactive_border = "rgba(aaaaaaff)" } },
  group = { col = { border_active = "rgba(ffffffff)", border_inactive = "rgba(aaaaaaff)" } },
})

if disabled then
  disabled:close()
else
  hl.config({
    decoration = {
      dim_inactive = true,
      dim_strength = 0.17,
    },
  })

  -- Only ordinary inactive windows get an absolute target; app opt-outs remain intact.
  hl.window_rule({
    name = "turbo-pascal-inactive-opacity",
    match = { tag = "default-opacity", focus = false, fullscreen = false },
    opacity = "0.97 override",
  })

  hl.window_rule({
    name = "turbo-pascal-pop-square",
    match = { tag = "pop" },
    rounding = 0,
  })

  hl.curve("turboPascalSettle", { type = "bezier", points = { { 0.25, 0.75 }, { 0.5, 1 } } })
  hl.animation({ leaf = "fadeSwitch", enabled = true, speed = 2.75, bezier = "turboPascalSettle" })
  hl.animation({ leaf = "fadeDim", enabled = true, speed = 2.75, bezier = "turboPascalSettle" })

  -- Double active border plugin: loaded natively on config load; its add_borders
  -- option defaults to 0 so switching to any other theme leaves zero border or gap.
  local border_plugin = home .. "/.local/share/omarchy-turbo-pascal/hyprland-plugins/borders-plus-plus/borders-plus-plus.so"
  if hl.plugin then
    local plugin_file = io.open(border_plugin, "r")
    if plugin_file then
      plugin_file:close()
      hl.plugin.load(border_plugin)
    end
    if hl.get_config("plugin.borders_plus_plus.active_only") ~= nil
      or hl.get_config("plugin.borders-plus-plus.active_only") ~= nil then
      hl.config({
        general = { border_size = 1 },
        plugin = { borders_plus_plus = {
          add_borders = 2, active_only = true, natural_rounding = false,
          border_size_1 = 1, border_size_2 = 1,
          col = { border_1 = "rgb(0000aa)", border_2 = "rgb(ffffff)" },
        }},
      })
    end
  end

  -- Build and shell setup run outside the compositor's configuration parser.
  hl.exec_cmd('mkdir -p "$HOME/.local/state/omarchy"; python3 -B "$HOME/.local/state/omarchy/current/theme/extras/activate.py" >> "$HOME/.local/state/omarchy/turbo-pascal-extras.log" 2>&1')
end

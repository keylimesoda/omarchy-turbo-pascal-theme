#!/usr/bin/env python3
"""Rebase bundled Turbo Pascal widget clones onto the installed Omarchy shell."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent
OMARCHY = Path(os.environ.get("OMARCHY_PATH", "/usr/share/omarchy"))
STOCK = OMARCHY / "shell/plugins"
TARGET = ROOT / "extras/plugins"

DIR_PLUGINS = {
    "menu": "menu",
    "agents": "agents",
    "monitor": "panels/monitor",
    "audio": "panels/audio",
    "bluetooth": "panels/bluetooth",
    "network": "panels/network",
    "power": "panels/power",
    "clock": "panels/clock",
    "weather": "panels/weather",
    "elsewhen": "panels/elsewhen",
    "mv7plus": "panels/mv7plus",
    "tailscale": "panels/tailscale",
    "camera": "panels/camera",
    "dropbox": "panels/dropbox",
}

REORDER_HELPER = """// Reorder helpers adapted from Omarchy's elsewhen/Model.js for standalone use
// inside the cloned turbo-pascal.agents plugin.

"""


def rewrite_manifest(data, module):
    author = data.get("author") or "Omarchy"
    if "keylimesoda" not in author:
        author = f"{author}; Turbo Pascal adaptations by keylimesoda"
    data["id"] = f"turbo-pascal.{module}"
    data["name"] = f"Turbo Pascal {data['name']}"
    data["author"] = author
    if "barWidget" in data and "displayName" in data["barWidget"]:
        data["barWidget"]["displayName"] = f"Turbo Pascal {data['barWidget']['displayName']}"
    data["omarchy"] = {"clonedFrom": f"omarchy.{module}"}
    return data


def apply_dosui(path):
    text = path.read_text()
    lines = text.splitlines(keepends=True)
    changed = False
    out = []
    for line in lines:
        if not line.lstrip().startswith("//"):
            new_line = re.sub(
                r"(?<!\.)\b(KeyboardPanel|PopupCard|PanelActionButton|Button)(?=\s*\{)",
                r"DosUi.\1",
                line,
            )
            if new_line != line:
                changed = True
                line = new_line
        out.append(line)
    if not changed:
        return False
    inserted = False
    final = []
    for line in out:
        final.append(line)
        if not inserted and line.strip() == "import qs.Ui":
            final.append('import "../turbo-pascal.bar/DosUi" as DosUi\n')
            inserted = True
    if not inserted:
        # Insert after the last import line if the file didn't explicitly import qs.Ui.
        last_import = max(
            (i for i, line in enumerate(out) if line.lstrip().startswith("import ")),
            default=-1,
        )
        assert last_import >= 0, f"No import statement found in {path}"
        final = out[: last_import + 1] + ['import "../turbo-pascal.bar/DosUi" as DosUi\n'] + out[last_import + 1 :]
    path.write_text("".join(final))
    return True


def extract_reorder_helpers(elsewhen_model):
    text = elsewhen_model.read_text()
    start = text.index("// Rows the pointer must travel past the held slot")
    end = text.index("\n// Opaque blend of two colors", start)
    return REORDER_HELPER + text[start:end].rstrip() + "\n"


def rebase_agents_extras(dst):
    panel = dst / "Panel.qml"
    text = panel.read_text()
    if 'import "../panels/elsewhen/Model.js" as Reorder' in text:
        (dst / "ReorderModel.js").write_text(extract_reorder_helpers(STOCK / "panels/elsewhen/Model.js"))
        text = text.replace(
            'import "../panels/elsewhen/Model.js" as Reorder',
            'import "./ReorderModel.js" as Reorder',
        )
    if 'import "../panels/tailscale" as Tailscale' in text:
        shutil.copy2(STOCK / "panels/tailscale/TailscaleIcon.qml", dst / "TailscaleIcon.qml")
        text = text.replace(
            'import "../panels/tailscale" as Tailscale',
            'import "." as Tailscale',
        )
    panel.write_text(text)


def rebase_menu_shadow(dst):
    menu_qml = dst / "Menu.qml"
    text = menu_qml.read_text()
    target = "    BorderSurface {\n      id: card\n"
    shadow = (
        "    Rectangle {\n"
        '      x: card.x + Style.space(Number(Commons.Color.pick("menu.shadow-offset", "0")))\n'
        '      y: card.y + Style.space(Number(Commons.Color.pick("menu.shadow-offset", "0")))\n'
        "      width: card.width\n"
        "      height: card.height\n"
        '      color: Commons.Color.pick("menu.shadow-color", "transparent")\n'
        "    }\n\n"
    )
    if text.count(target) != 1:
        raise RuntimeError(f"Expected unique Menu card target in {menu_qml}")
    menu_qml.write_text(text.replace(target, shadow + target, 1))


def main():
    if not STOCK.is_dir():
        raise SystemExit(f"Omarchy stock plugins not found at {STOCK}")

    for module, rel in DIR_PLUGINS.items():
        src = STOCK / rel
        dst = TARGET / f"turbo-pascal.{module}"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        manifest_path = dst / "manifest.json"
        manifest = rewrite_manifest(json.loads(manifest_path.read_text()), module)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        if module == "menu":
            rebase_menu_shadow(dst)
        else:
            for qml in sorted(dst.rglob("*.qml")):
                apply_dosui(qml)
            if module == "agents":
                rebase_agents_extras(dst)

    tray_dst = TARGET / "turbo-pascal.tray"
    if tray_dst.exists():
        shutil.rmtree(tray_dst)
    tray_dst.mkdir(parents=True)
    shutil.copy2(STOCK / "bar/widgets/Tray.qml", tray_dst / "Tray.qml")
    shutil.copy2(STOCK / "bar/widgets/TrayModel.js", tray_dst / "TrayModel.js")
    tray_manifest = rewrite_manifest(
        json.loads((STOCK / "bar/widgets/Tray.manifest.json").read_text()),
        "tray",
    )
    (tray_dst / "manifest.json").write_text(json.dumps(tray_manifest, indent=2) + "\n")
    apply_dosui(tray_dst / "Tray.qml")

    validator = shutil.which("omarchy-plugin-validate")
    if validator:
        for plugin in sorted(TARGET.glob("turbo-pascal.*")):
            subprocess.run([validator, str(plugin)], check=True)
    print(f"Rebased {len(DIR_PLUGINS) + 1} plugins from {STOCK}.")


if __name__ == "__main__":
    main()

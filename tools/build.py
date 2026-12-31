"""Build a local test installation without copying old config or account data."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, default=Path("D:/AutoGame/MaaLangrisser"))
parser.add_argument("--install", type=Path, help="Also upgrade this installed copy in place; its old files go to backup/")
args = parser.parse_args()
assets = root / "assets"
target = root / "dist/MaaLangrisser-v0.9.7"
if target.resolve() != target or args.runtime.resolve() == target:
    raise SystemExit("Unexpected build destination")
model = Path("resource/base/model/ocr")
for name in ("det.onnx", "rec.onnx", "keys.txt"):
    if not (assets / model / name).exists():
        shutil.copy2(args.runtime / model / name, assets / model / name)
subprocess.run([sys.executable, "-X", "utf8", str(root / "src/iface2.py")], check=True)
target.mkdir(parents=True, exist_ok=True)
# Leftovers of older MFAAvalonia versions. The current one neither lists nor ships them.
stale = shutil.ignore_patterns("FluentIcons.Avalonia.dll", "MaaFramework.Binding.Extensions.dll", "MFAAvalonia.resources.dll")
for folder in ("libs", "runtimes"):
    shutil.copytree(args.runtime / folder, target / folder, dirs_exist_ok=True, ignore=stale)
for name in ("MFAAvalonia.exe", "MFAAvalonia.dll", "MFAAvalonia.deps.json",
             "MFAAvalonia.runtimeconfig.json", "libloader.dll", "LICENSE"):
    shutil.copy2(args.runtime / name, target / name)
shutil.copytree(assets, target, dirs_exist_ok=True)
# MFAAvalonia applies our input method only to the tab open at first start.
# Other preset tabs fall back to plain SendMessage, which the game ignores. Seed every tab.
def seed(target):
    config = target / "config"
    if not (config / "instances").exists():
        face = json.loads((assets / "interface.json").read_text(encoding="utf8"))
        names = json.loads((assets / "locales/zh_cn.json").read_text(encoding="utf8"))
        win = next(c for c in face["controller"] if c["name"] == "Win32-Bg")["win32"]
        (config / "instances").mkdir(parents=True)
        ids = []

        def saved(key):
            """An option exactly as MFAAvalonia stores it, with our default instead of index 0."""
            option = face["option"][key]
            item = {"name": key, "index": 0}
            if option["type"] == "input":
                item["data"] = {x["name"]: x["default"] for x in option["inputs"]}
                return item
            cases = [c["name"] for c in option["cases"]]
            item["index"] = cases.index(option["default_case"])
            subs = option["cases"][item["index"]].get("option")
            if subs:
                item["sub_options"] = [saved(x) for x in subs]
            return item

        def saved_task(name, checked):
            task = dict(next(t for t in face["task"] if t["name"] == name), default_check=checked)
            if "option" in task:
                task["option"] = [saved(x) for x in task["option"]]
            return task

        for number, preset in enumerate(face["preset"], 1):
            ids.append(f"0000000{number}")
            (config / "instances" / f"{ids[-1]}.json").write_text(json.dumps({
                "CurrentControllerName": "Win32-Bg", "Resource": "TW",
                "InstanceName": names[preset["label"].lstrip("$")], "InstancePresetKey": preset["name"],
                "CurrentTasks": [t["name"] + "<|||>" + t["entry"] for x in preset["task"]
                                 for t in face["task"] if t["name"] == x["name"]],
                "TaskItems": [saved_task(x["name"], x.get("enabled", True)) for x in preset["task"]],
                "DesktopWindowClassName": "UnityWndClass", "DesktopWindowName": win["window_regex"],
                "CurrentController": "Win32", "Win32ControlMouseType": win["mouse"],
                "Win32ControlKeyboardType": win["keyboard"], "Win32ControlScreenCapType": win["screencap"],
            }, ensure_ascii=False, indent=2), encoding="utf8")
        (target / "appsettings.json").write_text(json.dumps({
            "Instances.List": ",".join(ids), "Instances.Order": ",".join(ids),
            "Instances.LastActive": ids[0]}, indent=2), encoding="utf8")


seed(target)
print(target / "MFAAvalonia.exe")

if args.install:
    home = args.install.resolve()
    old = json.loads((home / "interface.json").read_text(encoding="utf-8-sig")).get("version", "old")
    keep = home / "backup" / f"{old}-{time.strftime('%Y%m%d-%H%M%S')}"
    keep.mkdir(parents=True)
    # Back up the existing user settings without replacing them with the default presets.
    if (home / "config").exists():
        shutil.copytree(home / "config", keep / "config")
    if (home / "appsettings.json").exists():
        shutil.copy2(home / "appsettings.json", keep / "appsettings.json")
    for name in ("interface.json", "resource", "locales", "logo.ico"):
        if (home / name).exists():
            (home / name).rename(keep / name)
    shutil.copytree(assets, home, dirs_exist_ok=True)
    if (home / "Assets").exists():
        shutil.copy2(assets / "logo.ico", home / "Assets/logo.ico")
    if not (home / "appsettings.json").exists():
        seed(home)
    print("upgraded", home, "| previous version kept in", keep)

"""Replay MaaLangrisser's test2 cases using only a virtual screenshot controller."""
import argparse
import ast
import copy
from collections import Counter
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from maa.library import Library
from maa.toolkit import Toolkit
from maa.resource import Resource
from maa.tasker import Tasker


def screenshot(path):
    img = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    return cv2.resize(img, (round(w * 720 / h), 720), interpolation=cv2.INTER_AREA)


def flows(tasker, ctl, frames, nodes, out, probe):
    """Advance the screenshot after each simulated click. Never attach to Win32."""
    chains = [
        ("Collect", ["City", "City_Open", "City_Collect", "City_Gain", "City_Fin", "Done", "Done_Main"],
         [24, 15, 20, 24], {"City": {"enabled": True}}),
        ("Collect", ["Mail", "Mail_Open", "Mail_Claim", "Mail_Gain", "Mail_Fin", "Done", "Done_Main"],
         [24, 428, 434, 24], {"Mail": {"enabled": True}}),
        ("Task", ["Task_Open", "Task_Claim", "Task_ClaimGain", "Done", "Done_Main"],
         [24, 233, 434, 24], {}),
        # Neither world screenshot is available. Isolate routing by simulating matches.
        ("Event", ["Ev_OpenPanel", "Ev_Sweep"], [24, 24, 24], {
            "Ev_OpenPanel": {"recognition": "DirectHit", "target": [1, 1, 1, 1], "max_hit": 1},
            "Ev_Sweep": {"recognition": "DirectHit", "target": [1, 1, 1, 1], "next": []},
            "Ev_PanelEmpty": {"enabled": False},
        }),
    ]
    results = []
    ctl.touch_down = lambda contact, x, y, pressure: ctl.click(x, y)
    for entry, expected, ids, changes in chains:
        imgs = [screenshot(frames / f"f_{num:04d}.jpg") for num in ids]
        ctl.clicks.clear()
        ctl.screencap = lambda: imgs[min(len(ctl.clicks), len(imgs) - 1)]
        # Limit retries. The exercise tests branches only, not animation timing.
        override = {k: dict(pre_delay=0, post_delay=0, timeout=0) for k in nodes}
        override["Home_Esc"]["enabled"] = False
        for key in ("City_Open", "Mail_Open", "Task_Open", "Ev_OpenWorld"):
            override[key]["max_hit"] = 1
        for k, v in changes.items():
            override[k].update(v)
        if probe and "City" in changes:
            checks = copy.deepcopy(nodes["City_Collect"]["all_of"])
            override["City_Collect"]["all_of"] = checks
        if entry == "Event":
            if probe:
                for key in ("Event", "Ev_Loop"):
                    override[key]["next"] = [
                        "[JumpBack]Ev_OpenPanel" if n == "Ev_OpenPanel" else n
                        for n in nodes[key]["next"]
                    ]
            # Make the simulated sweep available only after the first panel click.
            override["Ev_Sweep"].update(recognition="ColorMatch", roi=[0, 0, 5, 5],
                                        lower=[0, 0, 0], upper=[0, 0, 0], count=25)
            imgs = [np.full_like(imgs[0], v) for v in (255, 0, 0)]
        job = tasker.post_task(entry, override).wait()
        detail = job.get()
        path = [n.name for n in detail.nodes] if detail else []
        passed = job.succeeded and path == [entry] + expected and len(ctl.clicks) == len(ids) - 1
        row = dict(expected=[entry] + expected, actual=path, clicks=len(ctl.clicks),
                   succeeded=job.succeeded, passed=passed)
        print(row)
        results.append(row)
    filename = "probe.json" if probe else "flows.json"
    (out / filename).write_text(json.dumps(results, indent=2), encoding="utf-8")
    return int(not all(r["passed"] for r in results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--frames", type=Path, help="Override the _dev/_rec screenshot folder")
    parser.add_argument("--flows", action="store_true", help="Check selected simulated paths instead")
    parser.add_argument("--probe", action="store_true", help="Try two in-memory fixes for simulated paths")
    parser.add_argument('--mij', action='store_true', help='Only test mystery stages')
    parser.add_argument('--extra', action='store_true', help='Arena, Summon and Fate tests')
    args = parser.parse_args()
    root = args.project.resolve()
    local = (root / "src/iface2.py").exists()
    src = root / "_dev/src"
    frames = args.frames or (Path("D:/AutoGame/MaaLangrisser") if local else root) / "_dev/_rec"
    out = Path(__file__).resolve().parents[1] / ".audit"
    out.mkdir(exist_ok=True)
    sys.path.insert(0, str(root / "tools" if local else src))
    import maatest

    tree = ast.parse((root / "tests/test2.py" if local else src / "gen/test2.py").read_text(encoding="utf-8"))
    cases = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "cases" for t in n.targets))
    if args.extra:
        cases = [x for x in cases if x[0].startswith(('Arena_', 'Summon_', 'Fate_'))]
    if args.mij:
        cases = [x for x in cases if x[0].startswith('Mij_')]
    bundle = (root / "assets" if local else root) / "resource/base"
    nodes = json.loads((bundle / "pipeline/main.json").read_text(encoding="utf-8"))
    print("MaaFramework", Library.version(), "cases", len(cases))
    Toolkit.init_option(str(out))
    res = Resource()
    res.use_cpu()
    if not res.post_bundle(str(bundle)).wait().succeeded:
        raise RuntimeError("Bundle failed to load")
    ctl = maatest.Img()
    ctl.img = np.zeros((720, 1401, 3), np.uint8)
    if not ctl.post_connection().wait().succeeded:
        raise RuntimeError("Virtual controller failed")
    tasker = Tasker()
    if not tasker.bind(res, ctl):
        raise RuntimeError("Tasker binding failed")
    if args.flows or args.probe:
        return flows(tasker, ctl, frames, nodes, out, args.probe)
    results = []
    for node, frame, expected in cases:
        row = dict(node=node, frame=frame, expected=expected)
        results.append(row)
        path = next((p for ext in (".png", ".jpg") if (p := frames / (frame + ext)).is_file()), None)
        if node not in nodes:
            row["status"] = "missing_node"
        elif not path:
            row["status"] = "missing_frame"
        else:
            ctl.img = screenshot(path)
            override = {"__Test": {"next": [node], "timeout": 0},
                        node: {"enabled": True, "next": [], "on_error": [], "action": "DoNothing",
                               "pre_delay": 0, "post_delay": 0}}
            job = tasker.post_task("__Test", override).wait()
            detail = job.get()
            names = [n.name for n in detail.nodes] if detail else []
            if "__Test" not in names:
                row["status"] = "execution_error"
            else:
                hit = node in names
                row["status"] = "pass" if hit == expected else "fail"
                if hit:
                    row["box"] = list(tasker.get_latest_node(node).recognition.box)
        if row["status"] != "pass":
            print(row)
    (out / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(Counter(row["status"] for row in results))
    return int(any(row["status"] != "pass" for row in results))


if __name__ == "__main__":
    sys.exit(main())

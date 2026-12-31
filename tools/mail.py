"""Single mail test with positive reward checks and no general navigation."""
import argparse
import json
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from connect import ROOT, OUT, connect, cv2, Input
from maa.resource import Resource
from maa.tasker import Tasker
from maa.toolkit import Toolkit


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-cursor", action="store_true", help="Use SendMessage without cursor movement")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--claim", action="store_true", help="Claim mail once in the live client")
    mode.add_argument("--offline", type=Path, help="Use archived frames only")
    parser.add_argument("--blocked", action="store_true", help="Simulate an unchanged home screen")
    parser.add_argument("--empty", type=Path, help="Offline mailbox image without claim button")
    args = parser.parse_args()
    if args.empty and (not args.offline or args.blocked):
        parser.error("--empty requires --offline without --blocked")
    if args.blocked and not args.offline:
        parser.error("--blocked requires --offline")
    if args.offline:
        from maatest import Img
        from replay import screenshot
        OUT.mkdir(exist_ok=True)
        Toolkit.init_option(str(OUT))
        ctl = Img()
        frames = [screenshot(args.offline / f"f_{n:04d}.jpg") for n in (24, 428, 434, 24)]
        if args.empty:
            frames = [frames[0], screenshot(args.empty), frames[0]]
        ctl.touch_down = lambda contact, x, y, pressure: ctl.click(x, y)
        ctl.screencap = lambda: frames[0 if args.blocked else min(len(ctl.clicks), len(frames)-1)]
        if not ctl.post_connection().wait().succeeded:
            raise RuntimeError("Virtual controller failed")
    else:
        ctl, img = connect(Input.SendMessage if args.no_cursor else Input.SendMessageWithCursorPos)
        if img.shape[:2] != (720, 1401):
            raise SystemExit("请最大化游戏窗口，当前尺寸与验证样本不符。")
    res = Resource()
    res.use_cpu()
    tasker = Tasker()
    if not res.post_bundle(str(ROOT / "assets/resource/base")).wait().succeeded or not tasker.bind(res, ctl):
        raise RuntimeError("Resource or controller failed")
    keys = ('CheckMail', 'CheckMail_Open', 'CheckMail_Claim', 'CheckMail_Gain', 'CheckMail_NoButton', 'CloseMailbox')
    route = {k: dict(timeout=0, pre_delay=0, post_delay=0) for k in keys} if args.offline else {}
    job = tasker.post_task("CheckMail", route).wait()
    detail = job.get()
    path = [n.name for n in detail.nodes if n.name] if detail else []
    print(" -> ".join(path))
    if args.blocked:
        return int(job.succeeded or len(ctl.clicks) != 1 or "CheckMail_Claim" in path)
    if not args.offline:
        frame = ctl.post_screencap().wait().get()
        if frame is not None:
            cv2.imencode(".png", frame)[1].tofile(str(OUT / "mail-last.png"))
        result = dict(timestamp=time.time(), nodes=path, job_success=job.succeeded,
                      no_button="CheckMail_NoButton" in path,
                      captured=frame is not None, reward="CheckMail_Gain" in path,
                      returned=path[-1:] == ["Done_Main"])
        (OUT / "mail-live.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    if job.succeeded and path[-1:] == ["Done_Main"] and "CheckMail_NoButton" in path:
        print("未显示一键领取按钮，已返回主城" + ("（离线）" if args.offline else ""))
        return int(bool(args.offline and (not args.empty or len(ctl.clicks) != 2)))
    if args.empty or not job.succeeded or "CheckMail_Gain" not in path or path[-1] != "Done_Main":
        print("未确认领取并回到主城，停止。请先检查邮件和奖励状态。")
        return 1
    print("已识别奖励弹窗和主城" + ("（离线）" if args.offline else ""))
    return 0


if __name__ == "__main__":
    sys.exit(run())

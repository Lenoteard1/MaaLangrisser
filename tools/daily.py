"""Run only the four collection stages, stopping on unexpected screens."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from connect import connect, ROOT, OUT, cv2
from maa.resource import Resource
from maa.tasker import Tasker
from maa.toolkit import Toolkit


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--offline", type=Path)
    parser.add_argument('--resume', choices=['DailyTask_Claim','DailyFriend_Take','DailyGod_ToKingdom','DailyCity_Back','DailyGod_Open','DailyGod_Back','DailyGod_Return','DailyFriend_Open','DailyFriend_Back','DailyTask_Open','DailyTask_Back'])
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    bundle = ROOT / 'assets/resource/base'
    nodes = json.loads((bundle / 'pipeline/main.json').read_text(encoding='utf8'))
    overrides = {}
    if args.offline:
        from replay import screenshot
        from maatest import Img
        Toolkit.init_option(str(OUT))
        ctl = Img()
        sequence = [24,15,20,15,24,222,225,225,222,24,402,402,402,24,233,434,233,24]
        frames = [screenshot(args.offline / f'f_{i:04d}.jpg') for i in sequence]
        ctl.screencap = lambda: frames[min(len(ctl.clicks),len(frames)-1)]
        ctl.touch_down = lambda contact,x,y,pressure: ctl.click(x,y)
        ctl.key_down = lambda key: ctl.click(key,0)
        ctl.click_key = ctl.key_down
        ctl.post_connection().wait()
        overrides = {k: dict(timeout=0, pre_delay=0, post_delay=0) for k in nodes if k.startswith('Daily')}
    else:
        ctl, img = connect()
        if img.shape[:2] != (720,1401):
            raise SystemExit('请将游戏窗口最大化')
    res = Resource()
    res.use_cpu()
    tasker = Tasker()
    if not res.post_bundle(str(bundle)).wait().succeeded or not tasker.bind(res, ctl):
        raise RuntimeError('资源或窗口连接失败')
    if args.resume:
        overrides['Daily'] = {'next':[args.resume]}
    job = tasker.post_task('Daily',overrides).wait()
    detail = job.get()
    path = [n.name for n in detail.nodes if n.name] if detail else []
    required = ['DailyCity_Collect','DailyGod_Collect','DailyFriend_Give','DailyFriend_Take','DailyTask_Claim']
    if args.resume:
        skip = dict(DailyTask_Claim=4, DailyFriend_Take=3, DailyGod_ToKingdom=1, DailyCity_Back=1, DailyGod_Open=1, DailyGod_Back=2, DailyGod_Return=2,
                    DailyFriend_Open=2, DailyFriend_Back=4, DailyTask_Open=4, DailyTask_Back=5)
        required = required[skip[args.resume]:]
    ok = job.succeeded and path[-1:] == ['Done_Main'] and all(path.count(k)==1 for k in required if args.offline or k not in ('DailyFriend_Give','DailyFriend_Take','DailyTask_Claim'))
    result = dict(route_completed=ok, resumed_at=args.resume, nodes=path,
                  rewards_seen=[n for n in path if n.endswith('_Gain')],
                  friend_sent_click='DailyFriend_Give' in path,
                  friend_take_click='DailyFriend_Take' in path)
    print(result)
    if args.live:
        (OUT/'daily-live.json').write_text(json.dumps(result,indent=2))
        img = ctl.post_screencap().wait().get()
        if img is not None:
            cv2.imencode('.png',img)[1].tofile(str(OUT/'daily-last.png'))
    return int(not ok)


if __name__ == '__main__':
    sys.exit(main())

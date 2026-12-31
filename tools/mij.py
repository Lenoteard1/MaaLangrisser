"""Verify Gym navigation or one free sweep."""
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
    parser.add_argument('--sweep-once', action='store_true', help='Use stamina for one free Gym sweep')
    parser.add_argument('--inspect-all', action='store_true')
    args = parser.parse_args()
    if args.inspect_all and (args.sweep_once or args.offline):
        parser.error('Use --inspect-all with --live alone')
    OUT.mkdir(exist_ok=True)
    bundle = ROOT / 'assets/resource/base'
    nodes = json.loads((bundle / 'pipeline/main.json').read_text(encoding='utf8'))
    overrides = {}
    if args.offline:
        from replay import screenshot
        from maatest import Img
        Toolkit.init_option(str(OUT))
        ctl = Img()
        sequence = [24,29,36,36,39,40,43,54,29,24]
        frames = [screenshot(args.offline / f'f_{i:04d}.jpg') for i in sequence]
        ctl.screencap = lambda: frames[min(len(ctl.clicks),len(frames)-1)]
        ctl.touch_down = lambda contact,x,y,pressure: ctl.click(x,y)
        ctl.key_down = lambda key: ctl.click(key,0)
        ctl.click_key = ctl.key_down
        ctl.post_connection().wait()
        overrides = {k: dict(timeout=0, pre_delay=0, post_delay=0) for k in nodes if k.startswith('Mij')}
    else:
        ctl, img = connect()
        if img.shape[:2] != (720,1401):
            raise SystemExit('请将游戏窗口最大化')
    res = Resource()
    res.use_cpu()
    tasker = Tasker()
    if not res.post_bundle(str(bundle)).wait().succeeded or not tasker.bind(res, ctl):
        raise RuntimeError('资源或窗口连接失败')
    def patch(name, **kw):
        overrides.setdefault(name,{}).update(kw)
    patch('Mij_Gym', enabled=True)
    patch('Mij_Gym_Again', enabled=False)
    patch('Mij_Gym_Burger', enabled=False)
    patch('Mij_Gym_Sweep', max_hit=1)
    patch('Mij_Gym_Bless', max_hit=1)
    patch('Mij_Gym_Confirm', max_hit=1)
    if args.inspect_all:
        for name in ('Gym','Train','Goddess','Bond','Temple','Law'):
            prefix = 'Mij_' + name
            patch(prefix, enabled=True)
            patch(prefix+'_Ready', next=[prefix+'_End'])
            patch(prefix+'_Sweep', enabled=False)
    elif not args.sweep_once:
        patch('Mij_Gym_Ready', next=[])
    job = tasker.post_task('Mij',overrides).wait()
    detail = job.get()
    path = [n.name for n in detail.nodes if n.name] if detail else []
    ok = job.succeeded and bool(path) and path[-1] in ('Done_Main','Mij_WorldDone','Mij_Gym_Ready')
    if args.inspect_all:
        ok = ok and sum(n.endswith(('_Ready','_Low','_NoFree','_Finished')) for n in path)==6
    states = {n.split('_')[1]:n.split('_')[2] for n in path
              if n.endswith(('_Ready','_Low','_NoFree','_Finished'))}
    labels = {'Ready':'次数、体力符合条件', 'Low':'体力低于 20', 'NoFree':'免费次数用完', 'Finished':'奖励或挑战次数用完'}
    titles = {'Gym':'兄贵健身房','Train':'特训屋','Goddess':'女神的试炼','Bond':'羁绊之地',
              'Temple':'永恒的神殿','Law':'律定之途'}
    for name, status in states.items():
        print(titles[name], labels[status])
    result = dict(completed=ok, states=states, nodes=path, settled='Mij_Gym_Result' in path)
    print('检查完成' if ok else '未完成', ' / '.join(path[-3:]))
    if args.live:
        (OUT/'mij-live.json').write_text(json.dumps(result,indent=2))
        img = ctl.post_screencap().wait().get()
        if img is not None:
            cv2.imencode('.png',img)[1].tofile(str(OUT/'mij-last.png'))
    return int(not ok)


if __name__ == '__main__':
    sys.exit(main())

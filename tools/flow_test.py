"""v0.7 hand-over tests on a virtual controller. Clicks move between recorded screens."""
import argparse
import cv2
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import screenshot, Toolkit, Resource, Tasker
from maatest import Img

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--frames', type=Path, default=Path('D:/AutoGame/MaaLangrisser/_dev/_rec'))
    ap.add_argument('--world', type=Path, default=ROOT/'.audit/flow-world.png')
    args = ap.parse_args()
    bundle = ROOT/'assets/resource/base'
    nodes = json.loads((bundle/'pipeline/main.json').read_text(encoding='utf8'))
    face = json.loads((ROOT/'assets/interface.json').read_text(encoding='utf8'))
    shot = lambda n: screenshot(args.frames/f'f_{n:04d}.jpg')
    home, world = shot(24), screenshot(args.world)
    city = shot(15)
    city[450:575, 1240:1401] = 40      # claimed: no button
    god = shot(225)
    god[580:720, 1240:1401] = 40
    no_mail = shot(428)
    no_mail[575:665, 1240:1330] = 60
    Toolkit.init_option(str(ROOT/'.audit'))
    res = Resource()
    res.use_cpu()
    if not res.post_bundle(str(bundle)).wait().succeeded:
        raise RuntimeError('Load failed')
    ctl, st = Img(), dict(i=0, seq=[home], log=[])
    ctl.img = home
    def act(*what):
        st['log'].append(what)
        st['i'] = min(st['i']+1, len(st['seq'])-1)
        return True
    ctl.screencap = lambda: st['seq'][st['i']]
    ctl.touch_down = lambda contact, x, y, pressure: act(x, y)
    ctl.key_down = ctl.click_key = lambda key: True if key == 135 else act('key', key)   # the wake-up key changes nothing
    ctl.post_connection().wait()
    t = Tasker()
    if not t.bind(res, ctl):
        raise RuntimeError('Bind failed')
    task = {x['name']: x for x in face['task']}
    burger = {c['name']: c['pipeline_override'] for c in face['option']['Mij_Burger']['cases']}
    only = task['Daily']['pipeline_override']
    law = {'Mij_Law': {'enabled': True}}
    friends = [shot(402), shot(402), shot(402)]
    cases = [
        ('已领过也能走完', 'Daily', only, [home, city, home, shot(222), god, shot(222), home, *friends, home],
         ['DailyCity_None', 'DailyGod_None', 'DailyFriend_Take', 'DailyStop_Main'], ['DailyCity_Collect', 'DailyTask_Open']),
        ('未领时正常领取', 'Daily', only, [home, shot(15), shot(20), shot(15), home, shot(222), shot(225), shot(225), shot(222), home, *friends, home],
         ['DailyCity_Collect', 'DailyGod_Collect', 'DailyStop_Main'], ['DailyCity_None', 'DailyTask_Open']),
        ('世界地图起步，先回主城', 'Daily', only, [world, home, city, home, shot(222), god, shot(222), home, *friends, home],
         ['World_Home', 'DailyCity_Open', 'DailyStop_Main'], []),
        ('世界地图起步，直达浮空', 'Daily', only, [world, city, world, shot(222), god, shot(222), world, *friends, world],
         ['World_Home', 'DailyCity_None', 'DailyGod_World', 'DailyFriend_World', 'DailyStop_World'], []),
        ('一键脚本仍领每日奖励', 'Daily', {}, [home, city, home, shot(222), god, shot(222), home, *friends, home, shot(233), shot(434), shot(233), home],
         ['DailyTask_Claim', 'DailyTask_Gain', 'Done_Main'], ['DailyStop_Main']),
        ('世界地图领每日奖励', task['Task']['entry'], {}, [world, home, shot(233), shot(434), shot(233), home],
         ['World_Home', 'DailyTask_Claim', 'Done_Main'], []),
        ('世界地图进邮件，无可领', 'CheckMail', {}, [world, home, no_mail, home], ['World_Home', 'CheckMail_NoButton', 'Done_Main'], ['CheckMail_Claim']),
        ('停在邮件页，日常先退回主城', 'Daily', only, [no_mail, home, city, home, shot(222), god, shot(222), home, *friends, home],
         ['Leave_Mail', 'DailyCity_Open', 'DailyStop_Main'], []),
        ('停在浮空，邮件先退回主城', 'CheckMail', {}, [city, home, no_mail, home], ['Leave_Page', 'CheckMail_NoButton'], []),
        ('停在好友页，领每日奖励', 'DailyClaim', {}, [shot(402), home, shot(233), shot(434), shot(233), home], ['Leave_Page', 'DailyTask_Claim'], []),
        ('停在神契页，竞技场先退回', 'Arena', {}, [shot(222), home], ['Leave_Page', 'Arena_Open'], ['Arena_Challenge']),
        ('启动游戏：世界地图回主城', 'Start', {}, [world, home], ['World_Home', 'Boot_Already'], ['Boot_Esc']),
        ('体力不足，不吃汉堡则跳过', 'Mij', {**burger['No'], **law},
         [shot(133), shot(112), home], ['Mij_Law_Low'], ['Mij_Law_Sweep', 'Mij_Law_Burger']),
    ]
    failed = 0
    fast = lambda extra: {k: {**dict(pre_delay=0, post_delay=0, timeout=0), **extra.get(k, {})} for k in nodes}
    for name, entry, extra, seq, need, ban in cases:
        st.update(i=0, seq=seq, log=[])
        job = t.post_task(entry, fast(extra)).wait()
        path = [n.name for n in job.get().nodes if n.name]
        ok = (job.succeeded or entry == 'Arena') and all(n in path for n in need) and not set(ban) & set(path) and (entry == 'Arena' or len(st['log']) == len(seq)-1)
        print('PASS' if ok else 'FAIL', name, '' if ok else (job.succeeded, len(st['log']), len(seq)-1, path))
        failed += not ok

    ctl_god = [home, shot(222), god, shot(222), home, *friends, home]
    dead = {**only, 'DailyCity_Open': {'enabled': False}, 'Home_Esc': {'enabled': False}}
    st.update(i=0, seq=ctl_god, log=[])
    job = t.post_task('Daily', fast(dead)).wait()
    path = [n.name for n in job.get().nodes if n.name]
    ok = job.succeeded and 'DailyCity_Skip' in path and 'DailyFriend_Take' in path
    print('PASS' if ok else 'FAIL', '浮空打不开时跳过并继续', '' if ok else path)
    failed += not ok

    # Shard sweeps: count comes from the white number; the yellow bonus is ignored.
    auto = {c['name']: c['pipeline_override'] for c in face['option']['Fate_Auto']['cases']}['Yes']
    def left(frame, text):
        img = shot(frame)
        img[178:216, 1262:1352] = (120, 150, 175)
        cv2.putText(img, text, (1262, 206), cv2.FONT_HERSHEY_DUPLEX, .72, (255, 255, 255), 2, cv2.LINE_AA)
        return img
    grid, ticks = shot(350), [shot(357),shot(359),shot(360)]
    one = [*ticks, shot(361), shot(363), grid]
    swept = shot(361)
    swept[630:690, 1040:1220] = 90      # grey sweep button
    eat = {c['name']: c['pipeline_override'] for c in face['option']['Fate_Burger']['cases']}
    unknown = left(361, '2+21')
    unknown[512:578,1284:1348] = 90
    for name, seq, need, ban, *extra in [
        ('碎片：勾选不清不扫', [home, shot(340), grid, unknown, grid, home],
         ['Fate_StopUnknown','Done_Main'], ['Fate_Last2Sweep','Fate_Sweep1']),
        ('碎片：9→5→2 最后补扫两次', [home, shot(340), grid, left(361, '9+21'), shot(363), grid, left(361, '5+21'), shot(363), grid, left(361, '2+21'), left(360,'2+21'), shot(363), grid, home],
         ['Fate_Result1','Fate_Result2','Fate_Last2Adjust2','Fate_Last2Sweep','Fate_LastResult','Done_Main'], ['Fate_Sweep3','Fate_Card4']),
        ('碎片：余1空选', [home, shot(340), grid, left(357,'1+21'), left(359,'1+21'), shot(363), grid, home],
         ['Fate_Last1Adjust0','Fate_Last1Sweep','Fate_LastResult','Done_Main'], ['Fate_Sweep1','Fate_Card2']),
        ('碎片：余2空选', [home, shot(340), grid, left(357,'2+21'),left(359,'2+21'),left(360,'2+21'),shot(363),grid,home],
         ['Fate_Last2Adjust0','Fate_Last2Adjust1','Fate_Last2Sweep','Done_Main'], ['Fate_Sweep1','Fate_Card2']),
        ('碎片：余1全选', [home, shot(340), grid, left(361,'1+21'), left(360,'1+21'), left(359,'1+21'), shot(363), grid, home],
         ['Fate_Last1Adjust2','Fate_Last1Adjust1','Fate_Last1Sweep','Done_Main'], ['Fate_Sweep1','Fate_Card2']),
        ('碎片：剩3次仍可扫一人', [home, shot(340), grid, left(361,'3+21'), shot(363), grid, home],
         ['Fate_Last3Sweep','Fate_LastResult','Done_Main'], ['Fate_Card2','Fate_Sweep1']),
        ('碎片：次数用完即停', [home, shot(340), grid, *one, left(357, '0 + 14'), grid, home], ['Fate_Result1', 'Fate_Spent2', 'Fate_End', 'Done_Main'], ['Fate_Sweep2', 'Fate_Card3']),
        ('碎片：活动次数 27+15 继续扫', [home, shot(340), grid, left(361, '27 + 15'), shot(363), grid, left(357, '0'), grid, home], ['Fate_Sweep1', 'Fate_Spent2'], []),
        ('碎片：已扫过的英雄跳过', [home, shot(340), grid, swept, grid, *one, left(357, '0 + 15'), grid, home], ['Fate_Close1', 'Fate_Result2', 'Fate_Spent3'], ['Fate_Sweep1']),
        ('碎片：体力不足吃汉堡再扫', [home, shot(340), grid, shot(361), shot(152), shot(153), shot(361), shot(363), grid, left(357, '0'), grid, home],
         ['Fate_Burger', 'Fate_BurgerClose', 'Fate_Result1', 'Fate_Spent2'], ['Fate_Low'], eat['Yes']),
        ('碎片：体力不足且不吃，停止', [home, shot(340), grid, shot(361), shot(152), grid, home], ['Fate_Low', 'Fate_End', 'Done_Main'], ['Fate_Burger', 'Fate_Card2'], eat['No']),
    ]:
        st.update(i=0, seq=seq, log=[])
        job = t.post_task('Fate', fast({**auto, **(extra[0] if extra else {})})).wait()
        path = [n.name for n in job.get().nodes if n.name]
        ok = job.succeeded and all(n in path for n in need) and not set(ban) & set(path)
        print('PASS' if ok else 'FAIL', name, '' if ok else (job.succeeded, len(st['log']), len(seq)-1, path))
        failed += not ok

    # 律定之途: weekday picks on a Wednesday recording, all-open event on a real screenshot.
    opts = lambda key: {c['name']: c['pipeline_override'] for c in face['option'][key]['cases']}
    wed, event = shot(133), cv2.imread(str(ROOT/'tests/frames/law_all_open.jpg'))
    def probe(node, img, over=None):
        st.update(i=0, seq=[img], log=[])
        patch = {**(over or {}).get(node, {}), 'next': [], 'on_error': [], 'timeout': 0, 'enabled': True, 'pre_delay': 0, 'post_delay': 0}
        return t.post_task(node, {node: patch}).wait().succeeded, st['log'][:1]
    checks = []
    for key, want in [('Law_G3', True), ('Law_G1', False), ('Law_G5', False)]:
        for name, over in opts(key).items():
            checks.append((f'周三 {name}', probe(f'Mij_Law_Stage{key[-2:]}', wed, over)[0] == want))
    checks.append(('周三不当作全开放', not probe('Mij_Law_SunDown', wed)[0]))
    checks.append(('活动识别为全开放', probe('Mij_Law_SunDown', event)[0]))
    seen = ('睿智之杖', '淵嶽之鎧', '輕靈之甲', '護佑之羽', '堅毅之盔')
    rows = (130, 247, 365, 482, 600)
    for name, over in opts('Law_Sun').items():
        hit, log = probe('Mij_Law_StageSun', event, over)
        if name in seen:
            checks.append((f'全开放选 {name}', hit and abs(log[0][1] - rows[seen.index(name)]) < 30))
        elif name != '迅捷之鍪':
            checks.append((f'全开放时 {name} 不在画面', not hit))
    hit, log = probe('Arena_Normal', cv2.imread(str(ROOT/'tests/frames/arena_choice.jpg')))
    checks.append(('竞技场选择页点左边', hit and log[0][0] < 460))
    bad = [n for n, good in checks if not good]
    print('FAIL' if bad else 'PASS', f'律定之途选关与竞技场入口 {len(checks)} 项', bad)
    failed += bool(bad)

    # Burger switch: synthetic positive counters, because the recording had no free Law sweeps.
    free = {n: {'all_of': [{'recognition': 'DirectHit'}] + burger['Yes'][n]['all_of'][2:], 'box_index': 0}
            for n in ('Mij_Law_Ready',)}
    bless = json.loads(json.dumps(nodes['Mij_Law_Bless']['all_of']))
    bless[1] = bless[0]
    over = {**burger['Yes'], **law, **free, 'Mij_Law_Finished': {'enabled': False},
            'Mij_Law_Bless': {'all_of': bless, 'max_hit': 2}}
    st.update(i=0, seq=[shot(149), shot(149), shot(150), shot(152), shot(153), shot(150), shot(180)], log=[])
    path = [n.name for n in t.post_task('Mij', fast(over)).wait().get().nodes if n.name]
    clicks = [c for c in st['log'] if c[0] != 'key']
    want = ['Mij_Law_Sweep', 'Mij_Law_Bless', 'Mij_Law_Burger', 'Mij_Law_BurgerClose', 'Mij_Law_Bless']
    got = [n for n in path if n in want]
    gems = [c for c in clicks if 900 < c[0] < 1090 and 440 < c[1] < 540]
    ok = got[:5] == want and not gems and 'Mij_Law_Low' not in path
    print('PASS' if ok else 'FAIL', '吃汉堡后回到扫荡', '' if ok else (path, clicks))
    failed += not ok
    on, off = burger['Yes']['Mij_Gym_Ready']['all_of'], burger['No']['Mij_Gym_Ready']['all_of']
    ok = len(on) == 1 and len(off) == 2 and off == nodes['Mij_Gym_Ready']['all_of']
    print('PASS' if ok else 'FAIL', '汉堡开关只改体力条件')
    return int(bool(failed + (not ok)))


if __name__ == '__main__':
    sys.exit(main())

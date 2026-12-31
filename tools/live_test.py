"""Check single screens saved during live runs (tests/frames). Nothing is clicked in the game."""
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from maa.resource import Resource
from maa.tasker import Tasker
from maa.toolkit import Toolkit
from maatest import Img
from replay import screenshot
import cv2

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    'arena_retreat': {'Leave_Costly': True, 'Leave_Battle': False, 'Common_BattleExit': False, 'Leave_Dialog': False, 'Common_ExitCancel': False, 'Quit_Confirm': False},
    'arena_prep': {'Arena_Manual': True, 'Leave_Costly': False, 'Leave_Battle': False, 'Arena_Quick': False},
    'arena_manual': {'Arena_Auto': True, 'Arena_Settle': False, 'Arena_Manual': False, 'Leave_Costly': False},
    'arena_auto': {'Arena_Auto': False, 'Arena_Settle': False, 'Arena_Exit2': False},
    'arena_end': {'Arena_Auto': False, 'Arena_Exit2': False},
    'trial_ready': {'Mij_Time_Page': True, 'Mij_Time_Ready': True, 'Mij_Time_Done': False},
    'trial_part': {'Mij_Time_Page': True, 'Mij_Time_Ready': True, 'Mij_Time_Done': False},
    'trial_confirm': {'Mij_Time_Confirm': True, 'Mij_Time_Paid': False, 'Mij_Time_Burger': False, 'Mij_Time_Page': False},
    'trial_result': {'Mij_Time_Result': True, 'Mij_Time_Confirm': False, 'Mij_Time_Page': False, 'Mij_Time_Paid': False},
    'trial_burger': {'Mij_Time_Burger': True, 'Mij_Time_BurgerClose': True, 'Mij_Time_Paid': False, 'Mij_Time_Page': False, 'Mij_Time_Confirm': False},
    'fate_on': {'Fate_ModeOn': True, 'Fate_Wrong': False},
    'fate_off': {'Fate_ModeOn': False, 'Fate_Mode': True},
    'fate_bond': {'Fate_Wrong': True, 'Fate_ModeOn': False, 'Fate_Card1': False},
    'signin': {'Leave_X': True, 'Leave_Page': False, 'Boot_Notice': False},
    'drill': {'Host_Tab': True, 'Host_Page': False, 'Leave_X': False},
    'drill_host': {'Host_Page': True, 'Host_Tab': False, 'Host_Dialog': False},
    'drill_dialog': {'Host_Dialog': True, 'Host_Zero': True, 'Host_Add': False, 'Host_Paid': False},
    'trial_done': {'Mij_Time_Page': True, 'Mij_Time_Done': True, 'Mij_Time_Ready': False},
    'mij_list2': {'Mij_Time_Banner': True, 'Mij_Time_Page': False},
    'bless_train': {'Mij_Train_Bless': True, 'Mij_Train_Paid': False},
    'bless_goddess': {'Mij_Goddess_Bless': True, 'Mij_Goddess_Paid': False},
    'quit_dialog': {'Quit_Confirm': True, 'Common_ExitCancel': True},
    'arena_no_title': {'Arena_Challenge': True, 'Arena_Stuck': False},
    'ev_mapback': {'Ev_MapBack': True, 'Ev_OneClose': False},
    'boot_notice': {'Boot_Notice': True, 'Boot_Title': False, 'Boot_NeedUpdate': False, 'Boot_NeedLogin': False, 'Boot_NeedAgree': False},
    # Paid summons must be refused; only 友情券 x1 may be pressed.
    'summon_gold': {'Summon_Gold': True, 'Summon_Page': False, 'Summon_Go': False},
    'summon_friend': {'Summon_Page': True, 'Summon_Gold': False, 'Summon_Paid': False},
    # 0/7 free sweeps left: go on with 掃蕩通行證.
    'law_page0': {'Mij_Law_Ready': True, 'Mij_Law_Finished': False},
    'law_ticket': {'Mij_Law_Bless': True, 'Mij_Law_Paid': False},
    # A red 0 means the daily reward is used up.
    'goddess0': {'Mij_Goddess_Finished': True, 'Mij_Goddess_Ready': False},
    'train0': {'Mij_Train_Finished': True, 'Mij_Train_Ready': False},
    'goddess_page': {'Mij_Goddess_Ready': True, 'Mij_Goddess_Finished': False, 'Mij_Goddess_Sweep': True},
    # OCR reads 「掃荡」 here.
    'gym_confirm': {'Mij_Gym_Confirm': True, 'Mij_Gym_Paid': False, 'Leave_Dialog': True},
    'fate_card7': {'Fate_Popup7': True, 'Fate_Sweep7': True, 'Fate_Spent7': False},
    'fate_burger': {'Common_Gain': True, 'Fate_Paid': False},
    'ev_dialog': {'Ev_Dialog': True, 'Ev_Confirm': False, 'Ev_NoStamina': False},
}
bundle = ROOT / 'assets/resource/base'
Toolkit.init_option(str(ROOT / '.audit'))
res = Resource(); res.use_cpu()
assert res.post_bundle(str(bundle)).wait().succeeded
ctl = Img(); ctl.touch_down = lambda contact, x, y, pressure: ctl.click(x, y); ctl.screencap = lambda: ctl.img
ctl.img = screenshot(ROOT / 'tests/frames/summon_gold.jpg')
ctl.post_connection().wait()
tasker = Tasker(); assert tasker.bind(res, ctl)
PLAIN = dict(next=[], on_error=[], timeout=0, pre_delay=0, post_delay=0, enabled=True, action='DoNothing', max_hit=999)
def hit(node):
    return any(n.recognition and n.recognition.hit for n in tasker.post_task(node, {node: PLAIN}).wait().get().nodes)
bad = 0
# Another client size as an argument, e.g. 1920x987: small text blurs differently on every screen.
SIZE = tuple(map(int, sys.argv[1].split('x'))) if len(sys.argv) > 1 else None
for frame, wants in CASES.items():
    ctl.img = screenshot(ROOT / f'tests/frames/{frame}.jpg')
    if SIZE:
        raw = cv2.imread(str(ROOT / f'tests/frames/{frame}.jpg'))
        raw = cv2.resize(raw, SIZE, interpolation=cv2.INTER_AREA if SIZE[1] < raw.shape[0] else cv2.INTER_LINEAR)
        ctl.img = cv2.resize(raw, (round(SIZE[0] * 720 / SIZE[1]), 720), interpolation=cv2.INTER_AREA if SIZE[1] > 720 else cv2.INTER_LINEAR)
    for node, want in wants.items():
        ok = hit(node) == want; bad += not ok
        print('PASS' if ok else 'FAIL', frame, node, want)
# Gems pasted into a real confirm dialog must always be answered with cancel.
import cv2
gem = screenshot(ROOT / 'tests/frames/summon_gold.jpg')[5:52, 760:806]
base = screenshot(ROOT / 'tests/frames/gym_confirm.jpg')
for scale in (0.7, 0.85, 1, 1.2, 1.4):
    g = cv2.resize(gem, None, fx=scale, fy=scale); img = base.copy()
    img[360:360+g.shape[0], 660:660+g.shape[1]] = g; ctl.img = img
    ok = hit('Mij_Gym_Paid'); bad += not ok
    print('PASS' if ok else 'FAIL', 'gem dialog', scale)
print('failed', bad); sys.exit(bool(bad))

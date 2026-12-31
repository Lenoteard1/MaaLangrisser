# -*- coding: utf-8 -*-
"""MaaLangrisser v0.7 generator: pipeline + interface + locales.
Coordinates: a 1401x720 picture. The framework scales any client area to 720 high, so only the
shape matters (about 1.945:1); emulators can use 1400x720."""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / 'assets'
P = {}
def N(name, **kw):
    assert name not in P, name
    P[name] = kw
    return name
def ocr(expected, roi=(0, 0, 0, 0), **kw):
    d = {'recognition': 'OCR', 'expected': expected, 'roi': roi if isinstance(roi, str) else list(roi)}; d.update(kw); return d
def tpl(t, roi=(0, 0, 0, 0), th=0.75, **kw):
    d = {'recognition': 'TemplateMatch', 'template': t, 'roi': list(roi), 'threshold': th}; d.update(kw); return d
def AND(*subs, box=0):
    return {'recognition': 'And', 'all_of': list(subs), 'box_index': box}
def sub(**kw): return kw
def click(target=None, **kw):
    d = {'action': 'Click'}
    if target is not None: d['target'] = target
    d.update(kw); return d
JB = lambda n: '[JumpBack]' + n
ESC = 27

# ======================= common =======================
MAIN = AND(sub(recognition='OCR', expected='^世界$', roi=[1220, 620, 181, 100]),
           sub(recognition='OCR', expected='^召喚$', roi=[0, 450, 170, 90]))
N('Main_Anchor', **MAIN)
N('Common_ExitCancel', **AND(sub(recognition='OCR', expected='(離開|退出|結束|關閉).{0,6}(遊戲|游戲|程式)'),
                             sub(recognition='OCR', expected='^取消$'), box=1), **click(), post_delay=1000)
N('Common_BattleExit', **AND(sub(recognition='OCR', expected='確認退出本次戰鬥'),
                             sub(recognition='OCR', expected='^確認$'), box=1), **click(), post_delay=2000)
N('Common_Gain', **ocr('獲得物品'), **click(), post_delay=1000)
N('Common_TapContinue', **ocr('點擊螢幕繼續'), **click(), post_delay=1200)
N('Common_Loading', **ocr('資源加載中'), post_delay=1500)
N('Home_Esc', action='ClickKey', key=ESC, post_delay=1800, max_hit=80)
COMMON = [JB('Common_Loading'), JB('Common_ExitCancel'), JB('Common_BattleExit'), JB('Common_Gain'), JB('Common_TapContinue')]
def nav_tail(): return COMMON + [JB('Home_Esc')]
def from_main(name, icon_reco):
    return N(name, **AND('Main_Anchor', icon_reco, box=1), **click(), post_delay=2500)
BACK = tpl('common/back.png', [0, 0, 180, 90])
N('Done_Main', **MAIN)
N('Done', next=['Done_Main'] + nav_tail(), timeout=60000)

# sub-flow chaining: each sub-flow X has entry X (DirectHit, enabled by option) and terminal X_Fin
CHAINS = {}  # chain name -> ordered list of sub-flow entries
def fin(x): return x + '_Fin'

# ======================= 日常收取 =======================
# 浮空之境
from_main('City_Open', sub(recognition='OCR', expected='浮空之境', roi=[1250, 470, 151, 60]))
N('City_Collect', **AND(tpl('common/city_edit.png', [1230, 550, 171, 170], th=0.85),
                        sub(recognition='OCR', expected='領取', roi=[1250, 450, 151, 120]), box=1),
  **click(), post_delay=2500, next=['City_Gain', fin('City')], max_hit=1)
N('City_Gain', **ocr('獲得物品'), **click(), post_delay=1500, next=[fin('City')])
N('City', next=['City_Collect', JB('City_Open')] + nav_tail(), timeout=60000)
# 神契 極星
from_main('God_Open', sub(recognition='TemplateMatch', template='main/god.png', roi=[850, 600, 180, 120], threshold=0.7))
N('God_ToKingdom', **ocr('極星國度', [1250, 480, 151, 100]), **click(), post_delay=3000, max_hit=3)
N('God_Collect', **AND(sub(recognition='OCR', expected='極星的國度', roi=[1050, 0, 351, 70]),
                       sub(recognition='OCR', expected='領取', roi=[1240, 580, 161, 140]), box=1),
  **click(), post_delay=4000, next=[fin('God')], max_hit=1)
N('God', next=['God_Collect', JB('God_ToKingdom'), JB('God_Open')] + nav_tail(), timeout=60000)
# 好友
from_main('Friend_Open', sub(recognition='TemplateMatch', template='main/friend.png', roi=[960, 540, 120, 80], threshold=0.7))
FRIEND = sub(recognition='OCR', expected='FRIEND', roi=[1200, 30, 201, 80])
N('Friend_Give', **AND(FRIEND, sub(recognition='OCR', expected='全部贈送', roi=[200, 600, 250, 90]), box=1),
  **click(), post_delay=2000, next=['Friend_Take'], max_hit=1)
N('Friend_Take', **ocr('全部領取', [420, 600, 250, 90]), **click(), post_delay=2000, next=[fin('Friend')], timeout=5000, on_error=[fin('Friend')])
N('Friend', next=['Friend_Give', JB('Friend_Open')] + nav_tail(), timeout=60000)
# 郵件
from_main('Mail_Open', sub(recognition='TemplateMatch', template='main/mail.png', roi=[0, 290, 110, 110], threshold=0.7))
N('Mail_Claim', **AND(sub(recognition='OCR', expected='^郵件$', roi=[600, 20, 200, 70]),
                      sub(recognition='TemplateMatch', template='common/onekey.png', roi=[1200, 530, 201, 190], threshold=0.75), box=1),
  **click(), post_delay=2500, next=['Mail_Gain', fin('Mail')], max_hit=1)
N('Mail_Gain', **ocr('獲得物品'), **click(), post_delay=1500, next=[fin('Mail')])
N('Mail', next=['Mail_Claim', JB('Mail_Open')] + nav_tail(), timeout=60000)
CHAINS['Collect'] = ['City', 'God', 'Friend', 'Mail']

# ======================= 秘境 =======================
MIJ_LIST = sub(recognition='OCR', expected='日常活動關卡|活動.卡', roi=[550, 10, 300, 60])
N('Mij_InList', **MIJ_LIST)
from_main('Mij_Open', sub(recognition='TemplateMatch', template='main/mijing.png', roi=[330, 600, 200, 120], threshold=0.7))
def zero_counter(label, vroi):
    return {'recognition': 'Or', 'any_of': [
        sub(recognition='OCR', expected=label + r'[:：]?\s*[0OoDQ]\s*/\s*\d', roi=[250, 0, 950, 50]),
        sub(recognition='OCR', expected=r'^[0OoDQ]\s*/\s*\d', roi=vroi),
        # A used-up counter shows its 0 in red, which OCR often misses.
        sub(recognition='ColorMatch', roi=vroi, lower=[130, 0, 0], upper=[255, 60, 60], count=60)]}
def opened(sub_name, regex, area):
    """a stage tab whose name matches regex and which shows 剩餘時間 below it (= open today)"""
    return [sub(sub_name=sub_name, recognition='OCR', expected=regex, roi=area),
            sub(recognition='OCR', expected=r'剩餘|剩余|小時|小时|分鐘|分钟|\d\s*天', roi=sub_name, roi_offset=[-55, 15, 130, 45])]
MODES = {
    # key: banner subtitle, page title, counter label, value roi
    'Gym':     ('士兵素材|土兵素材', '兄貴健身房|兄贵健身房', '每日獎勵', [690, 0, 150, 50]),
    'Train':   ('經驗藥劑', '特訓屋', '每日獎勵', [690, 0, 150, 50]),
    'Goddess': ('高稀有度裝備', '女神的試煉', '每日獎勵', [690, 0, 150, 50]),
    'Bond':    ('羈絆信物|羁絆信物', '羈絆之地|羈绊之地|绊之地', '每日獎勵', [690, 0, 150, 50]),
    'Temple':  ('心之羈絆|心之羁絆|永[恆恒]的?神殿', '永恆的神殿|永恒的神殿|神殿', '挑戰次數', [690, 0, 150, 50]),
    'Law':     ('鑄紋之律', '律定之途', '每日獎勵', [800, 0, 150, 50]),
}
# weekday stage groups.  Each group: (option key, label, [(case name, regex), ...])
GYM_GROUPS = [
    ('G1', '周一 / 周四', [('安東的魔鬼訓練', '安東|安束'), ('集中力！瓊斯的秘技', '瓊斯|琼斯')], 0),
    ('G2', '周二 / 周五', [('逆襲之魂—巴蘭', '巴蘭|巴兰'), ('自由的戰士—洛基', '洛基')], 0),
    ('G3', '周三 / 周六', [('疾風之薩姆森', '薩姆森|萨姆森'), ('尼姆的慈愛之間', '尼姆')], 1),
]
GYM_SUN_DEFAULT = 5  # index into all gym stages (尼姆)
# Schedule checked against player guides and the closed tabs in the game ("週五、周日開啟").
# Open stages are listed first. On Sundays and during 律定通途 all 13 are open and the list scrolls.
LAW_GROUPS = [
    ('G1', '周一', [('榮耀之劍', '榮耀|荣耀|榮燿'), ('晦暗之匕', '晦暗')], 0),
    ('G2', '周二', [('堅毅之盔', '堅毅|坚毅'), ('迅捷之鍪', '迅捷')], 0),
    ('G3', '周三', [('勢威之斧', '勢威|势威'), ('慈愛之錘', '慈愛|慈爱'), ('疾猛之弓', '疾猛')], 0),
    ('G4', '周四', [('輕靈之甲', '輕靈|轻灵|輕灵'), ('護佑之羽', '護佑|护佑')], 0),
    ('G5', '周五', [('鋒銳之槍', '鋒銳|锋锐|鋒锐'), ('睿智之杖', '睿智')], 0),
    ('G6', '周六', [('淵嶽之鎧', '淵嶽|渊岳|淵岳|淵獄'), ('虔信之冠', '虔信|虔誠')], 0),
]
STAGE_AREA = [0, 80, 520, 640]
def build_stage_nodes(M, groups, end):
    p = 'Mij_' + M
    # Sunday (or "all open" events): every group has an open stage -> use the Sunday pick
    allstages = [c for _, _, cs, _ in groups for c in cs]
    allof = opened('pick', allstages[GYM_SUN_DEFAULT if M == 'Gym' else 0][1], STAGE_AREA)
    for gk, _, cases, _ in groups:
        allof += opened('g' + gk, '|'.join(r for _, r in cases), STAGE_AREA)
    N(p + '_StageSun', **AND(*allof, box=0), **click(), post_delay=1500, next=[p + '_Sweep'])
    for gk, _, cases, d in groups:
        N(f'{p}_Stage{gk}', **AND(*opened('pick', cases[d][1], STAGE_AREA), box=0), **click(), post_delay=1500, next=[p + '_Sweep'])
    N(p + '_StageAny', **ocr('剩餘時間', STAGE_AREA), **click(target_offset=[0, -25, 0, 0]), post_delay=1500, next=[p + '_Sweep'])
    return [p + '_StageSun'] + [f'{p}_Stage{gk}' for gk, _, _, _ in groups] + [p + '_StageAny', end]

# A weekday opens at most 3 stages, so a 4th "剩餘時間" on screen means Sunday or an all-open event.
ALL_OPEN = {'recognition': 'OCR', 'expected': '剩餘時間|剩余時間|剩餘时間', 'roi': STAGE_AREA, 'index': 3}
def law_sun(regex):
    return opened('pick', regex, STAGE_AREA) + [ALL_OPEN]
def build_law_nodes(end):
    p = 'Mij_Law'
    N(p + '_StageSun', **AND(*law_sun(LAW_GROUPS[0][2][0][1]), box=0), **click(), post_delay=1500, next=[p + '_Sweep'])
    # The chosen stage may be off screen: look below, then back up.
    N(p + '_SunDown', **ALL_OPEN, action='Swipe', begin=[230, 600, 20, 10], end=[230, 260, 20, 10], duration=700, post_delay=1200, max_hit=4)
    N(p + '_SunUp', **ALL_OPEN, action='Swipe', begin=[230, 260, 20, 10], end=[230, 600, 20, 10], duration=700, post_delay=1200, max_hit=6)
    for gk, _, cases, d in LAW_GROUPS:
        N(f'{p}_Stage{gk}', **AND(*opened('pick', cases[d][1], STAGE_AREA), box=0), **click(), post_delay=1500, next=[p + '_Sweep'])
    N(p + '_StageAny', **ocr('剩餘時間', STAGE_AREA), **click(target_offset=[0, -25, 0, 0]), post_delay=1500, next=[p + '_Sweep'])
    return [p + '_StageSun', JB(p + '_SunDown'), JB(p + '_SunUp')] + [f'{p}_Stage{g[0]}' for g in LAW_GROUPS] + [p + '_StageAny', end]

MIJ_ORDER = ['Gym', 'Train', 'Goddess', 'Bond', 'Temple', 'Law']
for M in MIJ_ORDER:
    banner, title, label, vroi = MODES[M]
    p = 'Mij_' + M
    end = p + '_End'
    groups = {'Gym': GYM_GROUPS, 'Law': LAW_GROUPS}.get(M)
    first = build_law_nodes(end) if M == 'Law' else build_stage_nodes(M, groups, end) if groups else [p + '_Sweep']
    # Require both positive counters before entering a stage, including fixed counts.
    free_roi = [625, 0, 90, 50] if M == 'Law' else [460, 0, 87, 50]
    positive = r'^[1-9]\s*[/／]\s*[1-9]$'
    counters = [ocr(positive, free_roi), ocr(positive, vroi)]
    if M != 'Law':
        for i, tight in enumerate(([477,11,61,27], [724,5,61,37])):
            counters[i] = {'recognition':'Or', 'any_of':[counters[i], ocr(positive,tight,only_rec=True)]}
    else:
        counters[1] = {'recognition':'Or', 'any_of':[counters[1], ocr(positive,[838,8,48,34],only_rec=True)]}
    N(p + '_Ready', **AND(counters[1]), next=first, timeout=20000 if M == 'Law' else 6000)
    N(p + '_Page', **ocr(title, [1050, 0, 351, 75]), next=[p + '_Finished', p + '_Ready'], timeout=5000)
    N(p + '_Banner', **AND('Mij_InList', sub(recognition='OCR', expected=banner, roi=[380, 60, 400, 660]), box=1),
      **click(), post_delay=2500, next=[p + '_Page'], timeout=15000, on_error=[fin(p)])
    N(p + '_SwipeUp', **MIJ_LIST, action='Swipe', begin=[700, 600, 20, 20], end=[700, 180, 20, 20], duration=600, post_delay=1200, max_hit=4)
    N(p + '_SwipeDown', **MIJ_LIST, action='Swipe', begin=[700, 180, 20, 20], end=[700, 650, 20, 20], duration=600, post_delay=1200, max_hit=8)
    N(p, next=[p + '_Page', p + '_Banner', JB(p + '_SwipeUp'), JB(p + '_SwipeDown'), JB('Mij_Open')], timeout=12000)
    N(p + '_Finished', **zero_counter(label, vroi), next=[end])
    N(p + '_Sweep', **tpl(['mijing/sweep_icon.png', 'mijing/sweep_icon2.png'], [940, 80, 250, 640], [0.72, 0.72], order_by='Vertical', index=-1),
      **click(), post_delay=1500,
      next=[p + '_Bless', p + '_Confirm', p + '_Result', p + '_Burger', p + '_NoStamina'], timeout=8000, on_error=[end])
    AFTER = [p + '_Confirm', p + '_Result', p + '_Burger', p + '_NoStamina']
    N(p + '_Bless', **AND(sub(sub_name='t', recognition='OCR', expected='秘境的祝福'),
                          # Free sweeps left, or 掃蕩通行證 in stock. Passes add a second, right-hand button.
                          # Tiny text: 「掃蕩次數」 was read as 「掃万次敷」 in a slightly smaller window (live 2026-12-26),
                          # so the larger counter at the top of the page counts as well.
                          {'recognition': 'Or', 'any_of': [
                              ocr(r'剩.*次.{0,2}[:：]?\s*[1-9]$|(通行|行[證证]).*[:：]\s*[1-9]\d*$', [450, 340, 650, 360]), counters[0]]},
                          sub(recognition='OCR', expected='^掃', roi='t', roi_offset=[-170, 230, 340, 90], order_by='Horizontal', index=-1), box=2),
      **click(), post_delay=1500, max_hit=20, next=AFTER + [p + '_Bless'], timeout=10000, on_error=[end])
    N(p + '_Confirm', **AND(counters[1], ocr('是否確認要掃蕩'), ocr('^確認$', [650,350,350,220]), box=2),
      **click(), post_delay=2500, next=[p + '_Result', p + '_Burger', p + '_NoStamina'], timeout=15000, on_error=[end])
    N(p + '_Result', **ocr('掃蕩結算', [450, 40, 500, 120]), next=[p + '_ResultDone', p + '_Again', p + '_Cancel'], timeout=5000, on_error=[end])
    # "按每日奖励" mode: stop when the reward counter shows 0
    N(p + '_ResultDone', **AND(zero_counter(label, vroi), sub(recognition='OCR', expected='^取消$', roi=[400, 500, 600, 120]), box=1),
      **click(), post_delay=1500, next=[end])
    N(p + '_Again', **AND(counters[1], ocr('再次掃', [550, 500, 500, 120]), box=1), **click(), post_delay=2500, max_hit=12,
      next=[p + '_Result', p + '_Burger', p + '_NoStamina', p + '_Confirm', p + '_Bless'], timeout=15000, on_error=[end])
    N(p + '_Cancel', **ocr('^取消$', [400, 500, 600, 120]), **click(), post_delay=1500, next=[end])
    # stamina: optionally eat a burger (never buys stamina with gems)
    N(p + '_Burger', **AND(sub(recognition='OCR', expected='恢復體力', roi=[550, 70, 300, 70]),
                           sub(recognition='OCR', expected='使用道具恢復', roi=[650, 130, 300, 70]),
                           sub(recognition='TemplateMatch', template='common/burger_btn.png', roi=[880, 200, 200, 90], threshold=0.75), box=2),
      **click(), post_delay=2500, max_hit=6, enabled=False, next=[p + '_BurgerClose'])
    N(p + '_BurgerClose', **ocr('恢復體力', [550, 70, 300, 70]), **click(target_offset=[462, 52, -80, -6]), post_delay=1500,
      next=[p + '_Bless', p + '_Confirm', p + '_Result', p + '_Again'], timeout=6000, on_error=[end])
    N(p + '_NoStamina', **ocr('體力不足|恢復體力'), action='ClickKey', key=ESC, post_delay=1500, next=[p + '_NoStaminaAfter'], timeout=3000, on_error=[end])
    N(p + '_NoStaminaAfter', **ocr('^取消$', [300, 400, 800, 300]), **click(), post_delay=1200, next=[end], on_error=[end], timeout=3000)
    N(end, **BACK, **click([72,30,8,8]), pre_delay=800, post_delay=2300, next=[fin(p)], timeout=6000)
CHAINS['Mij'] = ['Mij_' + M for M in MIJ_ORDER] + ['Mij_Time']
# 超時空試煉 resets weekly. 委託試煉 is grey once it is done; the active button opens a stamina dialog.
def trial_button(colored):
    count = {'recognition': 'ColorMatch', 'roi': [1161, 628, 64, 64], 'method': 40, 'lower': [0, 70, 60], 'upper': [180, 255, 255], 'count': 900}
    grey = {'recognition': 'ColorMatch', 'roi': [1161, 628, 64, 64], 'method': 40, 'lower': [0, 0, 40], 'upper': [180, 50, 255], 'count': 2600}
    return count if colored else grey
TRIAL = ocr('超時空試煉|超時空', [1090, 0, 311, 75])
TRIAL_LIT = {'recognition': 'ColorMatch', 'roi': [1130, 5, 260, 55], 'method': 40, 'lower': [0, 0, 150], 'upper': [180, 255, 255], 'count': 1500}   # readable but dark behind a dialog
N('Mij_Time_Page', **AND(TRIAL, TRIAL_LIT, ocr('可委託|試煉至', [1000, 620, 140, 45])), next=['Mij_Time_Done', 'Mij_Time_Ready'], timeout=8000, on_error=['Mij_Time_End'])
N('Mij_Time_Done', **AND(TRIAL, TRIAL_LIT, trial_button(False)), next=['Mij_Time_End'], focus={'Node.Recognition.Succeeded': '超时空试炼：委托试炼是灰色，本周已做完'})
# Each delegation goes as far as the stamina reaches (seen live 2026-12-28), so: delegate, eat a burger when asked, repeat until grey.
N('Mij_Time_Ready', **AND(TRIAL, TRIAL_LIT, trial_button(True)), action='Click', target=[1185, 652, 16, 14], post_delay=1800, max_hit=24, timeout=8000,
  next=['Mij_Time_Confirm', 'Mij_Time_Burger', 'Mij_Time_BurgerClose', 'Mij_Time_Page'], on_error=['Mij_Time_End'])
N('Mij_Time_Confirm', **AND(ocr('委託試煉至', [430, 290, 540, 70]), ocr('需要消耗體力', [530, 350, 220, 70]), ocr('^確定$', [730, 430, 150, 80]), box=2),
  **click(), post_delay=2500, max_hit=12, timeout=15000, next=['Mij_Time_Result', 'Mij_Time_Page'], on_error=['Mij_Time_End'],
  focus={'Node.Recognition.Succeeded': '超时空试炼：委托试炼'})
N('Mij_Time_Result', **ocr('試煉結算', [560, 80, 290, 80]), action='Click', target=[690, 668, 20, 12], post_delay=2000, max_hit=24, timeout=8000,
  next=['Mij_Time_Result', 'Mij_Time_Page'], on_error=['Mij_Time_End'])
N('Mij_Time_Burger', **dict(P['Mij_Gym_Burger'], next=[JB('Common_Gain'), 'Mij_Time_BurgerClose', 'Mij_Time_Page'], max_hit=12, enabled=True, timeout=10000, on_error=['Mij_Time_End']))
N('Mij_Time_BurgerClose', **dict(P['Mij_Gym_BurgerClose'], next=[JB('Common_Gain'), 'Mij_Time_Page'], timeout=8000, on_error=['Mij_Time_End']))
N('Mij_Time_Banner', **AND('Mij_InList', ocr('重置時間|剩餘重置|超時空', [380, 60, 400, 660]), box=1),
  **click(), post_delay=2500, next=['Mij_Time_Page'], timeout=15000, on_error=['Mij_Time_End'])
N('Mij_Time_SwipeUp', **MIJ_LIST, action='Swipe', begin=[700, 600, 20, 20], end=[700, 180, 20, 20], duration=600, post_delay=1200, max_hit=4)
N('Mij_Time_SwipeDown', **MIJ_LIST, action='Swipe', begin=[700, 180, 20, 20], end=[700, 650, 20, 20], duration=600, post_delay=1200, max_hit=8)
N('Mij_Time_End', **BACK, **click([72,30,8,8]), pre_delay=800, post_delay=2300, next=[fin('Mij_Time')], timeout=6000, on_error=[fin('Mij_Time')])
N('Mij_Time', next=['Mij_Time_Page', 'Mij_Time_Banner', JB('Mij_Time_SwipeUp'), JB('Mij_Time_SwipeDown'), JB('Mij_Open')])

# ======================= 競技場 =======================
# The ornate title 「競技場」 is sometimes misread (「培技提」, live 2026-12-24), so plain labels count as well.
ARENA = sub(recognition='Or', any_of=[ocr('競技場', [600, 50, 260, 70]), ocr('防守陣容', [40, 630, 150, 75]), ocr('本週勝場', [900, 610, 200, 70])])
def arena_all(idx):
    return [ARENA, sub(recognition='OCR', expected='本週勝場', roi=[900, 610, 200, 70]),
            sub(recognition='TemplateMatch', template='arena/challenge.png', roi=[300, 440, 900, 140], threshold=0.7, order_by='Horizontal', index=idx),
            # The + button beside it may stick to the number: 「1/5⊕」 (live 2026-12-26).
            ocr(r'^[1-9]\s*/\s*[1-9]\D?\D?$', [470,5,110,45])]
from_main('Arena_Open', sub(recognition='TemplateMatch', template='main/arena.png', roi=[420, 600, 180, 120], threshold=0.7))
N('Arena_NoTicket', **AND(ARENA, sub(recognition='OCR', expected=r'^0\s*/\s*\d', roi=[470, 5, 110, 45])), next=['Done'])
N('Arena_Challenge', **AND(*arena_all(0), box=2), **click(), post_delay=2500, max_hit=5, next=['Arena_Quick'], timeout=10000, on_error=['Arena_Loop'])
N('Arena_Quick', **ocr('快速戰鬥', [300, 560, 260, 90]), **click(), post_delay=3000, next=['Arena_Settle'], timeout=15000, on_error=['Arena_Loop'])
N('Arena_Settle', **ocr('點擊螢幕繼續'), **click(), post_delay=2500, next=['Arena_Settle2', 'Arena_Loop'], timeout=6000, on_error=['Arena_Loop'])
N('Arena_Settle2', **ocr('點擊螢幕繼續'), **click(), post_delay=2500, next=['Arena_Settle2', 'Arena_Loop'], timeout=6000, on_error=['Arena_Loop'])
N('Arena_Loop', next=['Arena_NoTicket', 'Arena_Challenge', 'Arena_Exit', JB('Common_TapContinue'), JB('Common_Gain')], timeout=15000, on_error=['Done'])
N('Arena_Exit', **AND(ARENA), next=['Done'])
N('Arena', next=['Arena_NoTicket', 'Arena_Challenge', JB('Arena_Open')] + nav_tail(), timeout=60000)

# ======================= 任務 page =======================
TASKPAGE = sub(recognition='OCR', expected='^任務$|TASK', roi=[1200, 0, 201, 110])
N('Task_InPage', **TASKPAGE)
from_main('Task_Open', sub(recognition='TemplateMatch', template='main/task.png', roi=[590, 600, 180, 120], threshold=0.7))
N('Task_Claim', **AND('Task_InPage', sub(recognition='OCR', expected='領取', roi=[1140, 560, 120, 110]), box=1),
  **click(), post_delay=2500, next=['Task_ClaimGain', 'Done'], max_hit=2)
N('Task_ClaimGain', **ocr('獲得物品'), **click(), post_delay=1500, next=['Done'])
N('Task', next=['Task_Claim', JB('Task_Open')] + nav_tail(), timeout=60000)
N('Task_SwipeUp', **TASKPAGE, action='Swipe', begin=[650, 600, 20, 20], end=[650, 180, 20, 20], duration=700, post_delay=1200, max_hit=8)
N('Task_SwipeDown', **TASKPAGE, action='Swipe', begin=[650, 180, 20, 20], end=[650, 650, 20, 20], duration=700, post_delay=1200, max_hit=8)

# ======================= 友情券召喚 =======================
N('Summon_Go', **AND('Task_InPage', sub(sub_name='r', recognition='OCR', expected='友情券召[喚唤]'),
                     sub(recognition='OCR', expected='前往', roi='r', roi_offset=[500, -10, 450, 70]), box=2),
  **click(), post_delay=3500, next=['Summon_Page'], timeout=15000, on_error=['Done'])
N('Summon_AlreadyDone', **AND('Task_InPage', sub(sub_name='r', recognition='OCR', expected='友情券召[喚唤]'),
                              # Look only at this row: the claim-all button sits just right of the last row.
                              {'recognition': 'Or', 'any_of': [
                                  ocr('領取', 'r', roi_offset=[620, -10, -40, 45]),
                                  ocr('已完成|已領取', 'r', roi_offset=[-100, -10, 350, 45])]}), next=['Done'])
N('Summon_Page', **AND(sub(recognition='OCR', expected='友情券召', roi=[300, 330, 500, 150]),
                       sub(recognition='OCR', expected=r'友情券\s*x\s*1', roi=[300, 640, 300, 70]),
                       sub(recognition='OCR', expected=r'召[喚唤]\s*1\s*次', roi=[300, 560, 300, 90]), box=2),
  **click(), post_delay=3000, max_hit=1, next=['Summon_Lack', 'Summon_Skip', 'Summon_OK'], timeout=30000, on_error=['Done'])
N('Summon_Lack', **ocr('不足'), action='ClickKey', key=ESC, post_delay=1500, next=['Done'])
N('Summon_Skip', **ocr('SKIP', [1150, 0, 251, 70]), **click(), post_delay=2500, next=['Summon_OK', 'Summon_Skip'], timeout=20000, on_error=['Done'])
N('Summon_OK', **AND(sub(recognition='OCR', expected='獲得', roi=[550, 90, 300, 80]), sub(recognition='OCR', expected='^確定$', roi=[400, 550, 250, 110]), box=1),
  **click(), post_delay=2500, next=['Summon_Page', 'Done'], timeout=10000, on_error=['Done'])
N('Summon', next=['Summon_Page', 'Summon_Go', 'Summon_AlreadyDone', JB('Task_SwipeUp'), JB('Task_SwipeDown'), JB('Task_Open')] + nav_tail(), timeout=90000)

# ======================= 命運之扉 =======================
FETTER = sub(recognition='OCR', expected='親密度總|密度總值', roi=[900, 20, 501, 80])
from_main('Fate_Open', sub(recognition='TemplateMatch', template='main/fetter.png', roi=[770, 600, 180, 120], threshold=0.7))
# The tab is cream when chosen, dark when not. Cards open the bond page unless 碎片掃蕩 is chosen (live 2026-12-26).
FATE_ON = {'recognition': 'ColorMatch', 'roi': [765, 285, 75, 60], 'method': 40, 'lower': [0, 0, 190], 'upper': [180, 255, 255], 'count': 2000}
N('Fate_ModeOn', **AND(FETTER, FATE_ON), next=['Fate_Card1'])
N('Fate_Mode', **AND(FETTER, sub(recognition='OCR', expected='碎片', roi=[740, 260, 120, 90]), box=1),
  **click(), post_delay=2000, next=['Fate_ModeOn', 'Fate_Mode'], max_hit=4)
N('Fate_Wrong', **AND(sub(recognition='OCR', expected='羈絆|繪途|禮物|贈送', roi=[1230, 250, 171, 380]), sub(recognition='OCR', expected='告白|生平', roi=[20, 640, 240, 75])),
  **click([72, 30, 8, 8]), post_delay=2500, max_hit=5, next=['Fate_ModeOn', 'Fate_Mode'])
# Every hero panel shows 今日挑戰次數. Its doors are called 命運之扉 or, for some heroes, 天命繪途.
# Tap the crossed swords in the card corner. The portrait opens the bond page instead.
CARDS = [(x, y) for y in (305, 495, 686) for x in (967, 1092, 1217, 1338)]
for i, (x, y) in enumerate(CARDS, 1):
    nxt = [f'Fate_Card{i+1}', 'Fate_End'] if i < len(CARDS) else ['Fate_End']
    N(f'Fate_Card{i}', **FETTER, **click([x, y, 10, 10]), post_delay=2000, enabled=(i <= 3),
      next=[f'Fate_Popup{i}'], timeout=6000, on_error=nxt)
    N(f'Fate_Popup{i}', **ocr('挑戰次', [1085, 178, 170, 38]), next=[f'Fate_Tick{i}', f'Fate_Sweep{i}', f'Fate_Close{i}'], timeout=5000, on_error=[f'Fate_Close{i}'])
    N(f'Fate_Tick{i}', **tpl('fate/unchecked.png', [1250, 270, 140, 320], 0.8), **click(), post_delay=800,
      next=[f'Fate_Tick{i}', f'Fate_Sweep{i}', f'Fate_Close{i}'], max_hit=3, timeout=4000)
    N(f'Fate_Sweep{i}', **AND(sub(recognition='OCR', expected='挑戰次', roi=[1085, 178, 170, 38]),
                              sub(recognition='ColorMatch', roi=[1060, 630, 140, 60], lower=[0, 140, 190], upper=[140, 240, 255], count=800),
                              sub(recognition='OCR', expected='^掃', roi=[1030, 625, 200, 70]), box=2),
      **click(), post_delay=2500, next=[f'Fate_Result{i}'], timeout=5000, on_error=[f'Fate_Close{i}'])
    N(f'Fate_Result{i}', **ocr('掃蕩結算'), **click([450, 640, 10, 10]), post_delay=1500, next=nxt, timeout=8000, on_error=nxt)
    N(f'Fate_Close{i}', action='ClickKey', key=ESC, post_delay=1500, next=nxt)
N('Fate_End', next=['Done'])
N('Fate', next=['Fate_ModeOn', 'Fate_Mode', JB('Fate_Open')] + nav_tail(), timeout=60000)

# ======================= 地圖事件 =======================
WORLD = sub(recognition='OCR', expected='時空彼端|^故事$', roi=[1250, 400, 151, 180])
from_main('Ev_OpenWorld', sub(recognition='OCR', expected='^世界$', roi=[1220, 620, 181, 100]))
EVPANEL = sub(recognition='OCR', expected='推薦等|剩餘', roi=[980, 100, 421, 520])
N('Ev_OpenPanel', **AND(WORLD, sub(recognition='TemplateMatch', template='world/event.png', roi=[1240, 40, 161, 200], threshold=0.7), box=1),
  **click(), post_delay=2500, max_hit=200)
N('Ev_Sweep', **AND(EVPANEL, sub(recognition='TemplateMatch', template='event/sweep.png', roi=[1260, 90, 141, 560], threshold=0.75, order_by='Vertical', index=0), box=1),
  **click(), post_delay=2500, anchor={'EvSwept': 'Ev_Finish'}, max_hit=30, next=['Ev_After'], timeout=3000, on_error=['Ev_After'])
N('Ev_After', next=['Ev_Confirm', 'Ev_Result', 'Ev_Gain', 'Ev_Tap', 'Ev_Sweep', 'Ev_PanelEmpty', 'Ev_NoStamina'], timeout=15000, on_error=['Ev_Close'])
N('Ev_Confirm', **AND(sub(recognition='OCR', expected='是否|確認要|掃蕩'), sub(recognition='OCR', expected='^確認$|^確定$', roi=[500, 350, 500, 250]), box=1),
  **click(), post_delay=2500, next=['Ev_After'])
N('Ev_Result', **ocr('掃蕩結算|結算'), **click([700, 680, 10, 10]), post_delay=1500, next=['Ev_After'])
N('Ev_Gain', **ocr('獲得物品'), **click(), post_delay=1500, next=['Ev_After'])
N('Ev_Tap', **ocr('點擊螢幕繼續'), **click(), post_delay=1500, next=['Ev_After'])
N('Ev_NoStamina', **ocr('體力不足|恢復體力'), action='ClickKey', key=ESC, post_delay=1500, next=['Ev_Finish'])
N('Ev_PanelEmpty', **EVPANEL, next=['Ev_Close'])
N('Ev_Close', action='ClickKey', key=ESC, post_delay=1800, next=['[Anchor]EvSwept', 'Ev_Wait', 'Ev_Finish'])
N('Ev_Wait', pre_delay=300000, max_hit=6, next=['Ev_Loop'])
N('Ev_Finish', next=['Done'])
EV_ENTRY = ['Ev_Sweep', 'Ev_PanelEmpty', JB('Ev_OpenPanel'), JB('Ev_OpenWorld')] + nav_tail()
N('Ev_Loop', next=EV_ENTRY, timeout=60000)
N('Event', next=EV_ENTRY, timeout=60000)

N('Start', next=['Done'])

# ======================= chains =======================
for cname, steps in CHAINS.items():
    for i, x in enumerate(steps):
        N(fin(x), next=steps[i + 1:] + (['Mij_Return'] if cname == 'Mij' else ['Done']))
    N(cname, next=steps + ['Done'])  # task entry: first enabled sub-flow

# Claim once or positively identify the inactive button area. Never retry an input.
MAIL_TITLE = ocr('^郵件$', [600, 20, 200, 70])
MAIL_CLOSE = sub(recognition='ColorMatch', roi=[1237, 83, 42, 42], lower=[0, 55, 140],
                 upper=[120, 220, 255], count=350)
MAIL_EXIT = click([1253, 100, 8, 8])
N('CheckMail', next=['CheckMail_Claim', 'CheckMail_NoButton', 'CheckMail_Open'], timeout=6000)
for suffix, following in [('Open', ['CheckMail_Claim', 'CheckMail_NoButton']), ('Claim', ['CheckMail_Gain']),
                          ('Gain', ['Done_Main', 'CloseMailbox'])]:
    node = dict(P['Mail_' + suffix], next=following, timeout=6000, max_hit=1)
    N('CheckMail_' + suffix, **node)
N('CheckMail_NoButton', **AND(MAIL_TITLE, MAIL_CLOSE,
  sub(recognition='ColorMatch', roi=[1250, 590, 64, 71], lower=[0, 0, 0], upper=[100, 100, 100], count=4300)),
  **MAIL_EXIT, max_hit=1, timeout=6000, post_delay=1600, next=['Done_Main'])
N('CloseMailbox', **AND(MAIL_TITLE, MAIL_CLOSE), **MAIL_EXIT,
  max_hit=1, timeout=6000, post_delay=1500, next=['Done_Main'])

# Independent, bounded collection route. No battle handling or purchases.
def daily_copy(name, source, following):
    node = dict(P[source], next=following, max_hit=1, timeout=8000, on_error=[])
    N(name, **node)

N('Daily', next=['DailyCity_Open'], timeout=5000)
for section, chain, page, following in [
    ('City', ['City_Open', 'City_Collect'], tpl('common/city_edit.png', [1230,550,171,170], th=0.85), 'DailyGod_Open'),
    ('God', ['God_Open', 'God_ToKingdom', 'God_Collect'], ocr('極星的國度', [1050,0,351,70]), 'DailyFriend_Open'),
    ('Friend', ['Friend_Open', 'Friend_Give', 'Friend_Take'], FRIEND, 'DailyTask_Open'),
    ('Task', ['Task_Open', 'Task_Claim'], TASKPAGE, 'Done_Main'),
]:
    prefix = 'Daily' + section
    back = prefix + '_Back'
    gain = prefix + '_Gain'
    end_nodes = [following, back]
    if section == 'God':
        N('DailyGod_Return', **AND(BACK, ocr('極星國度', [1250,480,151,100])), **click(),
          post_delay=2200, next=[following], max_hit=1, timeout=8000)
        end_nodes.append('DailyGod_Return')
    N(back, **AND(BACK, page), **click(), post_delay=2400, max_hit=1,
      next=[following] + end_nodes[2:], timeout=8000)
    daily_copy(gain, 'Common_Gain', end_nodes)
    for index, source in enumerate(chain):
        after = ['Daily' + chain[index+1]] if index+1 < len(chain) else [gain] + end_nodes
        daily_copy('Daily' + source, source, after)
P['DailyGod_ToKingdom']['target'] = [1343, 490, 10, 10]
for name in ['DailyCity_Back','DailyGod_Back','DailyGod_Return','DailyFriend_Back','DailyTask_Back']:
    P[name].update(target=[72,30,8,8], pre_delay=550)
FRIEND['expected'] = '[FＦ][RＲ][IＩ][EＥ]'
def active_friend_button(x):
    return sub(recognition='ColorMatch', roi=[x,625,154,46], lower=[0,65,160], upper=[120,220,255], count=900)
P['DailyFriend_Give']['all_of'] = [FRIEND, active_friend_button(238), ocr('全部贈送',[200,600,250,90])]
P['DailyFriend_Give']['box_index'] = 2
P['DailyFriend_Take'] = dict(AND(FRIEND, active_friend_button(460), ocr('全部領取',[420,600,250,90]), box=2),
                            **click(), max_hit=1, timeout=8000, post_delay=2200, next=P['DailyFriend_Take']['next'])
P['DailyFriend_Open']['next'] = ['DailyFriend_Give','DailyFriend_Take','DailyFriend_Back']
P['DailyFriend_Give']['next'] = ['DailyFriend_Take','DailyFriend_Back']
P['DailyTask_Claim']['all_of'] = ['Task_InPage', tpl('common/onekey.png', [1130,550,140,140], th=0.77)]
P['DailyTask_Open']['next'].append('DailyTask_Back')
P['DailyTask_Claim']['all_of'][1] = {'recognition':'Or','any_of':[
    tpl('common/onekey.png',[1130,550,140,140],th=0.77),ocr('領取',[1140,560,120,110])]}
P['DailyTask_Claim']['all_of'].append(sub(recognition='ColorMatch', roi=[1158,580,76,76],
    lower=[0,55,140], upper=[120,220,255], count=450))
P['DailyTask_Claim']['target'] = [1188,612,10,10]
for section in ('City','God','Friend','Task'):
    key = 'Daily' + section + '_Back'
    P[key]['pre_delay'] = 1300
    N(key + 'Retry', **dict(P[key], pre_delay=1000))
    P[key]['next'] = P[key]['next'] + [key+'Retry']

N('Mij_Return', **AND(BACK, MIJ_LIST), **click([72,30,8,8]), post_delay=2500, next=['Done_Main'], timeout=8000)
N('Mij_WorldOpen', **AND(tpl('world/event.png',[1240,40,161,200],th=0.72),ocr('秘',[1290,230,111,55])),
  **click([1345,218,10,10]), post_delay=2600, max_hit=1)
for mode in MIJ_ORDER:
    P['Mij_'+mode]['next'].append(JB('Mij_WorldOpen'))
N('Mij_WorldDone', **AND(*P['Mij_WorldOpen']['all_of']))
P['Mij_Return']['next'].append('Mij_WorldDone')
for mode in MIJ_ORDER:
    p = 'Mij_' + mode
    # Conservative floor for unattended runs, including cheaper levels.
    stamina = [986,0,185,55] if mode == 'Law' else [885,0,123,55]
    enough = ocr(r'^(?:[2-9][0-9]|[1-9][0-9]{2,3})\s*[/／]\s*[1-9][0-9]{1,3}$', stamina)
    N(p+'_Low', **ocr(r'^(?:[0-9]|1[0-9])\s*[/／]\s*[1-9][0-9]{1,3}$', stamina), next=[p+'_End'])
    P[p+'_Page']['next'].insert(2,p+'_Low')
    P[p+'_Ready']['all_of'].append(enough)
    P[p+'_Again']['all_of'].append(enough)
# v0.6: use only known pages; never escape a battle to start another task.
for section, main, xy in [('Arena','Arena_Open',(1340,315)), ('Summon','Task_Open',(708,654)), ('Fate','Fate_Open',(906,660))]:
    world = section + '_World'
    N(world, **AND('Mij_WorldDone'), **click([*xy,8,8]), post_delay=2800, max_hit=1)
    route = P[section]
    route['next'] = route['next'][:route['next'].index(JB(main))+1] + [JB(world)]
    route['timeout'] = 8500
    P[main]['max_hit'] = 1
    N(section+'_Back', **BACK, **click([72,30,8,8]), pre_delay=850, post_delay=2300,
      next=['Done_Main','Mij_WorldDone'], timeout=8000, max_hit=1)
P['Arena_Challenge']['max_hit'] = 1
for name in ('Arena_NoTicket','Arena_Exit'):
    P[name]['next'] = ['Arena_Back']
P['Arena_Settle2']['max_hit'] = 2
P['Arena_Loop'].pop('on_error',None)
for name in ('Arena_Challenge','Arena_Quick','Arena_Settle'):
    P[name].pop('on_error',None)
P['Summon_Page']['all_of'][2]['expected'] = r'^召[喚唤]\s*1\s*次$'
# The line under the button may be read as one piece or as 「友情券」 and 「x1」. Both parts are required.
P['Summon_Page']['all_of'][1] = ocr('^友情券', [380, 655, 100, 50])
# 「x1」 is tiny and at times read as 「XI」 or 「Y」, so the spot is also read without text detection. x10 never matches.
P['Summon_Page']['all_of'].append({'recognition': 'Or', 'any_of': [
    ocr(r'[xX×]\s*[1Il]$', [380, 655, 150, 50]), ocr(r'[xX×]\s*[1Il]$', [440, 664, 80, 36], only_rec=True)]})
P['Summon_AlreadyDone']['next'] = ['Summon_Back']
P['Summon_OK']['next'] = ['Summon_Page','Summon_Back']; P['Summon_OK']['timeout'] = 25000
P['Summon_Lack'] = ocr('不足')
P['Summon_Skip']['max_hit'] = 3
for name in ('Summon_Page','Summon_Go','Summon_Skip','Summon_OK'):
    P[name].pop('on_error',None)
P['Fate_End']['next'] = ['Fate_Back']
for i in range(1,len(CARDS)+1):
    P[f'Fate_Card{i}']['enabled'] = i == 1
    for name in ('Card','Popup','Sweep','Result'):
        P[f'Fate_{name}{i}'].pop('on_error',None)
    P[f'Fate_Sweep{i}']['all_of'].extend([
        ocr(r'^1\s*/\s*1$', [885,y,145,45]) for y in (250,365,478)])
    P[f'Fate_Sweep{i}']['all_of'].append(ocr(r'^(?:[3-9]|[1-9][0-9])(?:\s*\+\s*\d+)?$', [1240,179,115,37]))
    for name in ('Popup','Tick'):
        P[f'Fate_{name}{i}']['next'].remove(f'Fate_Close{i}')
N('Arena_Normal', **AND(ocr('^競技場$', [175,260,240,100]),ocr('世界競技場',[940,260,330,105])),
  **click([275,305,18,15]), post_delay=2600,max_hit=1)
P['Arena']['next'].insert(2,JB('Arena_Normal'))
P['Arena_Back']['next'].append('Arena_CloseChoice')
N('Arena_CloseChoice', **AND(*P['Arena_Normal']['all_of']), **click([52,550,12,12]), post_delay=1800,
  next=['Done_Main','Mij_WorldDone'],timeout=6000,max_hit=1)
P['Mij_WorldDone']['all_of'][1] = {'recognition':'Or','any_of':[
    ocr('秘',[1290,230,111,55]), ocr('故事',[1290,510,111,65],only_rec=True),
    tpl('main/mijing.png',[1270,190,131,100],th=0.53)]}

# v0.7: tasks hand over from either the castle or the world map.
N('World_Home', **AND('Mij_WorldDone', ocr('浮空城', [0,670,150,50])), **click([62,625,10,10]),
  post_delay=3000, max_hit=2)
P['Home_Esc']['max_hit'] = 12
P['Done']['next'].insert(1, 'Mij_WorldDone')
P['Start']['next'] = ['Done_Main', JB('World_Home')] + nav_tail()
P['Start']['timeout'] = 20000

# Claimed pages have no claim button. Look twice, then leave instead of timing out.
for section, opener, page in [('City', 'DailyCity_Open', tpl('common/city_edit.png', [1230,550,171,170], th=0.85)),
                              ('God', 'DailyGod_ToKingdom', ocr('極星的國度', [1050,0,351,70]))]:
    claim, back = f'Daily{section}_Collect', f'Daily{section}_Back'
    N(f'Daily{section}_None', **AND(BACK, page), post_delay=1800, max_hit=1, timeout=8000, next=[claim, back])
    P[opener]['next'] = [claim, f'Daily{section}_None']
P['Daily']['next'] = ['DailyCity_Open', 'DailyCity_Collect', 'DailyCity_None', JB('World_Home')]
P['Daily']['timeout'] = 9000

# The same menus are reachable from the world map.
for section, source, xy in [('God', 'DailyGod_Open', (1002,656)), ('Friend', 'DailyFriend_Open', (42,380)),
                            ('Task', 'DailyTask_Open', (708,654)), ('Mail', 'CheckMail_Open', (42,248))]:
    name = 'CheckMail_World' if section == 'Mail' else f'Daily{section}_World'
    N(name, **AND('Mij_WorldDone'), **click([*xy,8,8]), post_delay=2800, max_hit=1,
      timeout=8000, next=list(P[source]['next']))
    for key, node in P.items():
        if source in node.get('next', []) and key != name:
            node['next'].insert(node['next'].index(source)+1, name)
# GUI collection stops before the daily mission page; one-click script keeps the old full route.
N('DailyStop_Main', **MAIN, enabled=False)
N('DailyStop_World', **AND('Mij_WorldDone'), enabled=False)
for key in ('DailyFriend_Back', 'DailyFriend_BackRetry'):
    i = P[key]['next'].index('DailyTask_World') + 1
    P[key]['next'][i:i] = ['DailyStop_Main', 'DailyStop_World']
COLLECT_ONLY = {'DailyTask_Open': {'enabled': False}, 'DailyTask_World': {'enabled': False},
                'DailyStop_Main': {'enabled': True}, 'DailyStop_World': {'enabled': True}}
N('DailyClaim', next=['DailyTask_Open', 'DailyTask_World', 'DailyTask_Claim', 'DailyTask_Back'], timeout=8000)
for key, node in P.items():
    if key.startswith(('Daily', 'CheckMail', 'CloseMailbox')) and 'Done_Main' in node.get('next', []) \
            and 'Mij_WorldDone' not in node['next']:
        node['next'].insert(node['next'].index('Done_Main')+1, 'Mij_WorldDone')

# v0.7.1, live run: the reward popup ignores taps on itself. Only a tap outside the panel closes it.
for name, node in P.items():
    if node.get('expected') == '獲得物品' and node.get('action') == 'Click':
        node['target'] = [690, 646, 20, 12]
for name in ('City_Gain', 'Mail_Gain', 'Task_ClaimGain', 'Ev_Gain', 'CheckMail_Gain',
             'DailyCity_Gain', 'DailyGod_Gain', 'DailyFriend_Gain', 'DailyTask_Gain'):
    P[name].update(max_hit=5, next=[name] + P[name]['next'])
# Shared rule: when the current page is not the one a step needs, go back to the castle
# one page at a time and enter again from the proper icon. Battles are never left this way.
N('Leave_Page', **BACK, **click([72,30,8,8]), post_delay=2500, max_hit=20)
N('Leave_Mail', **AND(MAIL_TITLE, MAIL_CLOSE), **MAIL_EXIT, post_delay=1800, max_hit=5)
# A dialog left open by a failed step swallows the back button, so close it first. Always "cancel".
N('Leave_Dialog', **AND(ocr('是否'), ocr('^取消$', [380, 380, 650, 250]), box=1), **click(), post_delay=1500, max_hit=10)
N('Leave_Popup', **ocr('秘境的祝福'), action='ClickKey', key=ESC, post_delay=1800, max_hit=10)
# Full-screen pages such as the daily sign-in ignore ESC (live 2026-12-25): only the round X at the top right closes them.
N('Leave_X', **tpl('boot/page_x.png', [1230, 0, 171, 140], th=0.75), **click(), post_delay=2000, max_hit=12)
# 戰前準備 is where 出擊 leads. In the mysteries leaving is free: 「確認退出本次戰鬥嗎？」. In the arena it is a defeat and costs the
# ticket: 「撤退將被視作戰鬥失敗，並且也會扣除競技門票。確定要退出本次戰鬥嗎？」 (live 2026-12-27). That one is only ever cancelled.
PREP = ocr('戰前準備|EMBATTLE', [560, 0, 290, 90])
COSTLY = ocr('撤退|視作|戰鬥失敗|也會扣|門票', [420, 230, 570, 170])
N('Leave_Costly', **AND(PREP, COSTLY, ocr('^取消$', [380, 380, 650, 280]), box=2), **click(), post_delay=1500, max_hit=3)
N('Leave_Battle', **AND(PREP, ocr('^確認退出本次', [420, 230, 570, 170]), ocr('^確認$', [380, 380, 650, 280]), box=2), **click(), post_delay=3000, max_hit=4)
N('Leave_Prep', **PREP, action='ClickKey', key=ESC, post_delay=1500, max_hit=4)
RECOVER = [JB(x) for x in ('Common_Loading', 'Common_TapContinue', 'Common_ExitCancel', 'Leave_Costly', 'Leave_Battle', 'Leave_Prep',
                           'Leave_Dialog', 'Leave_Popup', 'Leave_Mail', 'Leave_X', 'Leave_Page', 'World_Home', 'Home_Esc')]
P['Common_Gain']['max_hit'] = 20
P['World_Home']['max_hit'] = 6
P['Home_Esc']['max_hit'] = 12
def enter(name, core, **kw):
    P.pop(name, None)
    N(name, next=[JB('Common_Gain')] + core + RECOVER, timeout=20000, **kw)

# Daily collection: retry a failed section once from the castle, then report it and go on.
SECTIONS = [('City', '浮空之境', ['Open', 'Collect', 'None']),
            ('God', '神契', ['Open', 'Collect', 'ToKingdom', 'None']),
            ('Friend', '好友', ['Open', 'Give', 'Take', 'Back']),
            ('Task', '每日任务', ['Open', 'Claim', 'Back'])]
N('Daily_End', next=['Done_Main'] + RECOVER, timeout=20000)
for i, (section, cn, core) in enumerate(SECTIONS):
    d = 'Daily' + section
    after = [f'Daily{SECTIONS[i+1][0]}_Enter'] if i+1 < len(SECTIONS) else []
    N(d+'_Skip', next=after + ['Daily_End'], focus={'Node.Recognition.Succeeded': f'{cn}：重试后仍未完成，已跳过'})
    for key in [k for k in P if k.startswith(d+'_') and k != d+'_Skip']:
        P[key]['on_error'] = [d+'_Retry', d+'_Skip']
        P[key]['max_hit'] = max(3, P[key].get('max_hit', 3))
    enter(d+'_Enter', [f'{d}_{x}' for x in core], on_error=[d+'_Skip'])
    enter(d+'_Retry', [f'{d}_{x}' for x in core], on_error=[d+'_Skip'], max_hit=1)
P['Daily'] = dict(P['DailyCity_Enter'])
COLLECT_ONLY['DailyTask_Enter'] = {'enabled': False}

# Mail and mission claims also retry once.
for entry, core, keys in [
    ('CheckMail', ['CheckMail_Claim', 'CheckMail_NoButton', 'CheckMail_Open'], 'CheckMail_'),
    ('DailyClaim', ['DailyTask_Open', 'DailyTask_Claim', 'DailyTask_Back'], None)]:
    enter(entry, core)
    if keys:
        for key in [k for k in P if k.startswith(keys)] + ['CloseMailbox']:
            P[key]['on_error'] = ['CheckMail_Retry']
            P[key]['max_hit'] = max(3, P[key].get('max_hit', 3))
        enter('CheckMail_Retry', core, max_hit=1)
P['CheckMail_Claim']['max_hit'] = 1

# Spending tasks: recover before entering, but never repeat a spend after a failure.
for name in ('Arena', 'Summon', 'Fate'):
    core = [x for x in P[name]['next'] if 'Common_Gain' not in x]
    enter(name, core)
for key in ('Arena_Open', 'Arena_Normal', 'Task_Open', 'Fate_Open', 'Arena_World', 'Summon_World', 'Fate_World'):
    P[key]['max_hit'] = 3
# One sweep a day here by default: "1/2" means today's sweep is done, so a second run does not repeat it.
N('Mij_Train_Once', **ocr(r'^([1-9])\s*[/／]\s*(?!\1)[1-9]$', [690, 0, 150, 50]), enabled=False, next=['Mij_Train_End'])
P['Mij_Train_Page']['next'].insert(0, 'Mij_Train_Once')
for mode in MIJ_ORDER:
    # One failed step gives up this mystery only, never the ones after it.
    for key in [k for k in P if k.startswith(f'Mij_{mode}_') and not k.endswith(('_Fin', '_End'))]:
        P[key].setdefault('on_error', [f'Mij_{mode}_End'])
for mode in MIJ_ORDER:
    node = P['Mij_'+mode]
    node['next'] = [JB('Common_Gain')] + node['next'] + RECOVER
    node.update(timeout=20000, on_error=['Mij_'+mode+'_Fin'])
    P['Mij_'+mode+'_End']['on_error'] = ['Mij_'+mode+'_Fin']
P['Mij_Time'].update(next=[JB('Common_Gain')] + P['Mij_Time']['next'] + [JB('Mij_WorldOpen')] + RECOVER, timeout=20000, on_error=['Mij_Time_Fin'])
P['Mij_Law_Fin']['next'] = P['Mij_Law_Fin']['next'] + ['Done_Main', 'Mij_WorldDone'] + RECOVER
P['Mij_Time_Fin']['next'] = P['Mij_Time_Fin']['next'] + ['Done_Main', 'Mij_WorldDone'] + RECOVER
P['Mij_Open']['max_hit'] = 20
P['Mij_WorldOpen']['max_hit'] = 20
P['Mij_Return']['next'] = ['Done_Main', 'Mij_WorldDone'] + RECOVER
for name in ('Event', 'Ev_Loop'):
    P[name]['next'] = [x for x in P[name]['next'] if 'BattleExit' not in x]
    i = P[name]['next'].index(JB('Home_Esc'))
    P[name]['next'][i:i] = [JB('Leave_Mail'), JB('Leave_Page')]
for name in ('Arena_Back', 'Arena_CloseChoice', 'Summon_Back', 'Fate_Back', 'DailyTask_Back', 'DailyTask_BackRetry'):
    P[name]['next'] = P[name]['next'] + RECOVER
P['Start']['next'] = ['Done_Main', JB('Common_Gain')] + RECOVER
P['Done']['next'] = ['Done_Main', 'Mij_WorldDone', JB('Common_Gain')] + RECOVER

# The summon animation waits for a downward swipe over the sphere (seen live on 2026-12-23).
N('Summon_Swipe', **tpl('summon/robe.png', [40, 420, 220, 200], th=0.85), action='Swipe',
  begin=[690, 160, 20, 10], end=[690, 480, 20, 10], duration=500, post_delay=2500, max_hit=8,
  next=['Summon_Skip', 'Summon_OK', 'Summon_Swipe'], timeout=25000)
P['Summon_Page']['next'].append('Summon_Swipe')

# White daily budget only. The number of clicks is not the cost of a hero.
FATE_LEFT = [1240, 179, 115, 37]
def budget(pattern):
    return ocr(r'^(?:'+pattern+r')(?:\s*[+＋]\s*\d+)?$', FATE_LEFT)

def mark(row, checked):
    roi = [1284, (320,432,545)[row]-33, 64, 66]
    if checked:
        return sub(recognition='ColorMatch', roi=roi, lower=[0,165,0], upper=[180,255,115], count=180)
    return tpl('fate/unchecked.png', roi, .79)

# Re-read all three visible boxes before spending the last one to three attempts.
# Clear surplus first. Unknown states never fall through to the full sweep.
N('Fate_StopUnknown', **ocr('挑戰次', [1085,178,170,38]), timeout=2000, on_error=['Fate_End'], **click([560,640,20,12]), post_delay=1500, next=['Fate_End'],
  focus={'Node.Recognition.Succeeded': '碎片扫荡：无法确认次数或勾选状态，停止'})
N('Fate_LastResult', **dict(P['Fate_Result1'], next=['Fate_End'], on_error=['Fate_End']))
for limit in (1,2,3):
    prefix = f'Fate_Last{limit}'
    check = budget(str(limit))
    popup = ocr('挑戰次', [1085,178,170,38])
    rules = []
    for row in [*range(2,limit-1,-1), *range(limit)]:
        rules.append(N(prefix+f'Adjust{row}', **AND(mark(row,row>=limit),popup,check),
                       **click([1312,(320,432,545)[row]-4,8,8]), post_delay=850,
                       max_hit=3, next=[prefix], timeout=4500, on_error=['Fate_StopUnknown']))
    button = P['Fate_Sweep1']['all_of'][:3]
    rules.append(N(prefix+'Sweep', **AND(*button,check,*(mark(j,j<limit) for j in range(3)),box=2),
                   **click(), post_delay=2500, next=['Fate_LastResult','Fate_Burger','Fate_Low'],
                   timeout=8000,on_error=['Fate_End']))
    N(prefix, **AND(popup,check),next=rules, timeout=4000,on_error=['Fate_StopUnknown'])

for i in range(1, len(CARDS)+1):
    after = [f'Fate_Card{i+1}', 'Fate_End'] if i < len(CARDS) else ['Fate_Rest']
    popup = ocr('挑戰次', [1085, 178, 170, 38])
    full = budget(r'[4-9]|[1-9]\d')
    P[f'Fate_Sweep{i}']['all_of'].append(full)
    tick = P[f'Fate_Tick{i}']
    match = {k:tick.pop(k) for k in ('recognition','template','roi','threshold')}
    tick.update(AND(match,popup,full), max_hit=4)
    N(f'Fate_Spent{i}', **AND(popup, budget('0')),
      **click([560, 640, 20, 12]), post_delay=1500, next=['Fate_End'],
      focus={'Node.Recognition.Succeeded': '碎片扫荡：白色次数已用完，停止'})
    # Not sweepable (already swept today, doors locked): close and try the next hero.
    P[f'Fate_Close{i}'] = dict(AND(popup), **click([560, 640, 20, 12]), post_delay=1500, max_hit=3,
                               next=[f'Fate_CloseEsc{i}'] + after, timeout=6000, on_error=['Fate_End'])
    # Doors at 0/1: this hero is done today, go on at once.
    N(f'Fate_Swept{i}', **dict(P[f'Fate_Close{i}'], **AND(popup, ocr(r'^0\s*/\s*1$', [885, 262, 145, 40]))))
    N(f'Fate_CloseEsc{i}', **popup, action='ClickKey', key=ESC, post_delay=1500, max_hit=2, next=after, timeout=6000, on_error=['Fate_End'])
    P[f'Fate_Popup{i}'].update(next=[f'Fate_Spent{i}', f'Fate_Swept{i}', 'Fate_Last1', 'Fate_Last2', 'Fate_Last3', f'Fate_Tick{i}', f'Fate_Sweep{i}'], anchor={'FateHero': f'Fate_Popup{i}'}, timeout=5000, on_error=[f'Fate_Close{i}'])
    P[f'Fate_Tick{i}'].update(next=[f'Fate_Tick{i}', f'Fate_Sweep{i}'], timeout=4000, on_error=[f'Fate_Close{i}'])
    P[f'Fate_Sweep{i}'].update(next=[f'Fate_Result{i}', 'Fate_Burger', 'Fate_Low'], timeout=8000, on_error=[f'Fate_Close{i}'])
    # A tap can miss: still on the list means tap the same card again; the bond page means going back first.
    P[f'Fate_Card{i}'].update(next=[f'Fate_Popup{i}', 'Fate_Wrong', f'Fate_Card{i}'], max_hit=6, timeout=8000, on_error=['Fate_End'])
    P[f'Fate_Result{i}'].update(next=after, on_error=['Fate_End'])
N('Fate_Low', **ocr('體力不足|恢復體力'), action='ClickKey', key=ESC, post_delay=1500, next=['Fate_End'],
  focus={'Node.Recognition.Succeeded': '碎片扫荡：体力不足，已停止'})
# Same stamina dialog as the mysteries. Off by default; at most 6 burgers per run, never gems.
N('Fate_Burger', **dict(P['Mij_Gym_Burger'], next=['Fate_BurgerClose'], max_hit=6, enabled=False, timeout=6000, on_error=['Fate_End']))
N('Fate_BurgerClose', **dict(P['Mij_Gym_BurgerClose'], next=['[Anchor]FateHero'], timeout=6000, on_error=['Fate_End']))
# Eating shows 獲得物品 and closes the hero panel too (live 2026-12-24): close it, then open the same hero again.
P['Fate_Burger']['next'] = [JB('Common_Gain'), 'Fate_BurgerClose', '[Anchor]FateHero', '[Anchor]FateCard']
P['Fate_BurgerClose']['next'] = [JB('Common_Gain'), '[Anchor]FateHero', '[Anchor]FateCard']
P['Fate_Burger']['timeout'] = 10000
for i in range(1, len(CARDS)+1): P[f'Fate_Card{i}']['anchor'] = {'FateCard': f'Fate_Card{i}'}
for mode in MIJ_ORDER:
    p = 'Mij_' + mode
    back = [p+'_Bless', p+'_Confirm', p+'_Result', p+'_Again', p+'_Sweep']
    P[p+'_Burger'].update(next=[JB('Common_Gain'), p+'_BurgerClose'] + back, timeout=10000)
    P[p+'_BurgerClose']['next'] = [JB('Common_Gain')] + back
N('Fate_Rest', next=['Fate_End'], focus={'Node.Recognition.Succeeded': '碎片扫荡：前 12 位英雄已处理完'})
P['Fate_End'].update(next=['Fate_Back'] + RECOVER + ['Done_Main'], timeout=15000)

# Burger mode must reach the stamina dialog, so it drops only the stamina checks.
def burger_overrides(on):
    out = {}
    for mode in MIJ_ORDER:
        p = 'Mij_' + mode
        out[p+'_Burger'] = {'enabled': on}
        out[p+'_Low'] = {'enabled': not on}
        for key in (p+'_Ready', p+'_Again'):
            checks = P[key]['all_of']
            out[key] = {'all_of': checks[:-1] if on else list(checks)}
    return out

# Hard rule: never spend gems (彩钻) or 聖魔券. Any dialog that shows either is answered with "cancel",
# and this check comes first after every click that could lead to a spend.
DIALOG = [400, 190, 620, 330]
PAID = {'recognition': 'Or', 'any_of': [ocr('晶石|鑽|購買|聖魔', DIALOG)] +
        [tpl(f'guard/gem{i}.png', DIALOG, th=0.75, green_mask=True) for i in (1, 2, 3)]}
GUARD_END = {'Ev': 'Ev_Close', 'Fate': 'Fate_End', 'Arena': 'Arena_Back', 'Summon': 'Summon_Back'}
GUARD_END.update({'Mij_'+m: f'Mij_{m}_End' for m in MIJ_ORDER})
NO_SPEND = ('_End', '_Fin', '_Back', '_Open', '_World', '_Normal', '_CloseChoice', '_Banner', '_Cancel')
for section, end in GUARD_END.items():
    guard = section + '_Paid'
    keys = [k for k in P if k.startswith(section+'_') and not k.endswith(NO_SPEND)
            and (P[k].get('action') == 'Click' or k == 'Ev_After') and P[k].get('next')]
    N(guard, **AND(ocr('^取消$', [380, 380, 650, 250]), PAID), **click(), post_delay=1500, max_hit=3, next=[end],
      focus={'Node.Recognition.Succeeded': '检测到要花彩钻或聖魔券，已点取消'})
    for k in keys: P[k]['next'] = [guard] + P[k]['next']
# A summon page that asks for 聖魔券 is left at once; only 友情券 x1 may be pressed.
N('Summon_Gold', **ocr('聖魔券', [250, 630, 700, 90]), next=['Summon_Back'],
  focus={'Node.Recognition.Succeeded': '这个召唤要用聖魔券，已退出'})
for k in ('Summon', 'Summon_Go', 'Summon_OK', 'Summon_Skip'): P[k]['next'].insert(0, 'Summon_Gold')

# The sweep button is smaller than its template, and a tap beside it opens the event itself with 前往,
# which starts a battle (live 2026-12-24). Aim at the middle; if that dialog opens anyway, cancel it.
# Taps on the lower half of the text still opened the event twice (live 2026-12-26), so aim at the picture above it.
P['Ev_Sweep']['target_offset'] = [24, -4, -48, -42]
N('Ev_Dialog', **AND(ocr('消耗體力'), ocr('^前往$', [700, 480, 260, 110]), ocr('^取消$', [480, 480, 260, 110]), box=2),
  **click(), post_delay=2000, max_hit=5, next=['Ev_Sweep', 'Ev_PanelEmpty', 'Ev_Loop'])
P['Ev_After']['next'].insert(1, 'Ev_Dialog')
# Out of stamina: the dimmed list behind the dialog still matches, so test this before sweeping again.
P['Ev_After']['next'].remove('Ev_NoStamina')
P['Ev_After']['next'].insert(1, 'Ev_NoStamina')
P['Ev_NoStamina']['focus'] = {'Node.Recognition.Succeeded': '地图事件：体力不足，已停止'}
P['Ev_Loop']['next'].insert(0, 'Ev_Dialog')

# ======================= start game =======================
# From the title screen (announcement -> 點擊開始遊戲 -> loading -> sign-in popups) to the castle.
# On Windows the program is opened by start.ps1 -Prepare before connecting; emulators use StartApp.
P.pop('Start')
N('Start', next=['Boot_App', 'Boot_Loop'])
N('Boot_App', action='StartApp', package='com.gamebeans.mhmnz', enabled=False, post_delay=8000,
  next=['Boot_Loop'], on_error=['Boot_Loop'])
N('Boot_Notice', **AND(ocr('遊戲公告', [780, 40, 220, 80]), tpl('boot/notice_x.png', [1160, 20, 130, 120], th=0.7), box=1),
  **click(), post_delay=1800, max_hit=10)
TITLE = ocr('點擊開始遊戲', [480, 590, 460, 110])
N('Boot_Title', **TITLE, **click(), post_delay=4000, next=['Boot_In'])
N('Boot_TitleAgain', **TITLE, **click(), post_delay=5000, max_hit=3)
N('Boot_Retry', **AND(ocr('網路|網絡|連線|連接'), ocr('^重試$', [380, 380, 650, 280]), box=1), **click(), post_delay=4000, max_hit=5)
# These need a person: an account, or a download through the official launcher.
N('Boot_NeedLogin', **ocr('帳號登入|帳號登錄|賬號登錄|遊客登入|遊客登錄|選擇登入|請先登入|請輸入.{0,4}密碼'), action='StopTask',
  focus={'Node.Recognition.Succeeded': '需要登录账号，请先手动登录一次再运行'})
N('Boot_NeedUpdate', **AND(ocr('版本過低|版本過舊|需要更新|更新版本|最新版本|下載更新'), ocr('^(確認|確定|更新|下載)$', [380, 380, 650, 280])),
  action='StopTask', focus={'Node.Recognition.Succeeded': '游戏需要更新，请先用官方启动器更新'})
N('Boot_NeedAgree', **AND(ocr('同意.{0,12}(協議|條款|政策)', [380, 200, 650, 260]), ocr('^(確認|確定|同意)$', [380, 380, 650, 280])),
  action='StopTask', focus={'Node.Recognition.Succeeded': '游戏要求同意用户协议，请自己确认后再运行'})
BOOT_STOP = ['Boot_NeedLogin', 'Boot_NeedUpdate', 'Boot_NeedAgree']
N('Boot_LoggingIn', **ocr('^登入中', [560, 380, 280, 140]), post_delay=1500)
BOOT_KNOWN = [JB(x) for x in ('Boot_LoggingIn', 'Boot_Notice', 'Boot_Retry', 'Common_Loading', 'Common_Gain', 'Common_TapContinue', 'Common_ExitCancel')]
BOOT_PAGES = [JB(x) for x in ('Leave_X', 'Leave_Popup', 'Leave_Mail', 'Leave_Page', 'World_Home')]
N('Boot_Wait', post_delay=1500, max_hit=25)
N('Boot_Esc', pre_delay=2000, action='ClickKey', key=ESC, post_delay=1500, max_hit=40)
# Before the title: the game may still be opening, so wait and press no keys.
N('Boot_Loop', next=['Boot_Already'] + BOOT_STOP + BOOT_KNOWN + ['Boot_Title'] + BOOT_PAGES + [JB('Boot_Wait')],
  timeout=8000, on_error=['Boot_In'])
N('Boot_Already', **MAIN, post_delay=1500, next=['Boot_Here'], timeout=40000)
N('Boot_Here', **MAIN, focus={'Node.Recognition.Succeeded': '已在主城'})
# After the title: sign-in pages and event popups have no common text, so ESC closes them.
N('Boot_In', next=['Boot_Main'] + BOOT_STOP + BOOT_KNOWN + [JB('Boot_TitleAgain')] + BOOT_PAGES + [JB('Boot_Esc')],
  timeout=60000)
# Popups arrive a moment after the castle shows up, so look three times in a row.
POPUPS = [JB(x) for x in ('Boot_Notice', 'Common_Gain', 'Common_TapContinue', 'Common_ExitCancel', 'Leave_X', 'Leave_Page', 'Boot_Esc')]
P['Boot_Already']['next'] += POPUPS
N('Boot_Main', **MAIN, post_delay=3000, next=['Boot_Main2'] + POPUPS, timeout=40000)
N('Boot_Main2', **MAIN, post_delay=2500, next=['Boot_Done'] + POPUPS, timeout=40000)
N('Boot_Done', **MAIN, focus={'Node.Recognition.Succeeded': '已进入主城'})

# The first tap after coming back to the castle is sometimes swallowed (live 2026-12-26): tap again while the icon is still there.
for k in ('DailyGod_Open', 'DailyFriend_Open', 'DailyTask_Open', 'CheckMail_Open'): P[k]['next'] = P[k]['next'] + [k]

# ======================= drill hosting =======================
# 練兵 -> 助教 -> 託管: press + as far as it goes (24 hours each, 120 at most), then 添加.
HOST_DIALOG = ocr('選取自動機|自動機', [850, 100, 290, 75])
HOST_COUNT = dict(roi=[975, 380, 40, 34], only_rec=True)   # one lonely digit: text detection loses it in small windows
from_main('Host_Open', tpl('main/drill.png', [680, 590, 170, 130], th=0.7))
P['Host_Open']['max_hit'] = 3
N('Host_Tab', **AND(ocr('進入訓練|訓練場地', [740, 40, 220, 640]), ocr('助教', [1230, 365, 171, 85]), box=1), **click(), post_delay=2000, max_hit=4)
N('Host_Page', **AND(ocr('今日掉落|職業素材', [400, 20, 220, 60]), ocr('管', [900, 15, 200, 75]), box=1), **click(), post_delay=1500, max_hit=4,
  next=['Host_Dialog', 'Host_Page'], timeout=6000, on_error=['Host_End'])
N('Host_Dialog', **HOST_DIALOG, next=['Host_Plus'], timeout=5000, on_error=['Host_End'])
N('Host_Plus', **HOST_DIALOG, **click([1078, 392, 18, 18]), post_delay=200, rate_limit=200, max_hit=6,
  next=['Host_Plus', 'Host_Zero', 'Host_Add'], timeout=5000, on_error=['Host_End'])
N('Host_Zero', **AND(HOST_DIALOG, ocr('^[0oOD]$', **HOST_COUNT)), action='ClickKey', key=ESC, post_delay=1200, next=['Host_End'],
  focus={'Node.Recognition.Succeeded': '练兵托管：不能再加了，时间已够长或没有自动机'})
N('Host_Add', **AND(HOST_DIALOG, {'recognition': 'Or', 'any_of': [ocr('^[1-9]$', **HOST_COUNT), ocr('^[1-9]$', [950, 372, 90, 50])]}, ocr('^添加$', [930, 465, 130, 75]), box=2), **click(), post_delay=2000, max_hit=1,
  next=['Host_Still', 'Host_Added', JB('Common_Gain'), JB('Common_TapContinue')], timeout=8000, on_error=['Host_End'])
N('Host_Still', **HOST_DIALOG, action='ClickKey', key=ESC, post_delay=1200, next=['Host_End'])
N('Host_Added', **ocr('今日掉落|職業素材', [400, 20, 220, 60]), next=['Host_End'], focus={'Node.Recognition.Succeeded': '练兵托管：已补满'})
N('Host_End', next=['Done_Main'] + RECOVER, timeout=20000)
N('Host_Paid', **dict(P['Ev_Paid'], next=['Host_End']))
N('Mij_Time_Paid', **dict(P['Ev_Paid'], next=['Mij_Time_End']))
for k in ('Mij_Time_Ready', 'Mij_Time_Confirm', 'Mij_Time_Burger', 'Mij_Time_BurgerClose'): P[k]['next'].insert(0, 'Mij_Time_Paid')
for k in ('Host_Page', 'Host_Plus', 'Host_Add'): P[k]['next'].insert(0, 'Host_Paid')
enter('Host', ['Host_Dialog', 'Host_Page', JB('Host_Tab'), JB('Host_Open')])

# ======================= quit game =======================
# Back to the castle, ESC, then confirm the game's own dialog. Emulators stop the app instead.
N('Quit', next=['Quit_App', 'Quit_Confirm', 'Quit_Main'] + [x for x in RECOVER if 'ExitCancel' not in str(x)], timeout=30000)
N('Quit_App', action='StopApp', package='com.gamebeans.mhmnz', enabled=False, next=[])
N('Quit_Confirm', **AND(ocr('(離開|退出|結束|關閉).{0,6}(遊戲|游戲|程式)'), ocr('^(確認|確定|退出|離開)$', [380, 380, 650, 280]), box=1),
  **click(), post_delay=500, next=[], focus={'Node.Recognition.Succeeded': '正在退出游戏'})
N('Quit_Main', **MAIN, action='ClickKey', key=ESC, post_delay=1500, max_hit=4, next=['Quit_Confirm', 'Quit'])

# Entry icon tapped three times and still in the castle: say so and go on, instead of ESC -> cancel for a minute.
for key, name in (('Arena', '竞技场'), ('Fate', '碎片扫荡'), ('Summon', '友情券召唤')):
    N(key+'_Stuck', **MAIN, next=[], focus={'Node.Recognition.Succeeded': f'{name}：进入后认不出页面，已跳过'})
    P[key]['next'].insert(P[key]['next'].index(JB('Home_Esc')), key+'_Stuck')

# A tap can miss (seen live): as long as the button is still there no battle has started, so tap again.
P['Arena_Quick'].update(target_offset=[25, 6, -50, -12], max_hit=12, timeout=9000, on_error=['Arena_Back'])
P['Arena_Quick']['next'] = P['Arena_Quick']['next'] + ['Arena_Quick', 'Arena_Manual']
# The preparation page of a manual fight: leaving costs the ticket, so fight it out (user's choice, 2026-12-27).
# Auto starts switched off; its button is gone while it runs, so it can be tapped whenever it shows. ESC would offer a retreat.
N('Arena_Manual', **PREP, action='Click', target=[1305, 640, 40, 40], post_delay=3000, max_hit=3, timeout=15000,
  next=['Arena_Settle', JB('Leave_Costly'), 'Arena_Manual', 'Arena_Auto', 'Arena_Fight'],
  focus={'Node.Recognition.Succeeded': '竞技场：进了手动战斗，改为出击打完，不撤退'})
N('Arena_Auto', **ocr('^AUTO$', [1310, 185, 91, 65]), **click(), post_delay=1500, max_hit=20, timeout=20000,
  next=['Arena_Settle', JB('Leave_Costly'), 'Arena_Auto', 'Arena_Fight'])
N('Arena_Fight', post_delay=4000, max_hit=180, next=['Arena_Settle', JB('Leave_Costly'), 'Arena_Exit2', 'Arena_Auto', 'Arena_Fight', 'Arena_FightLong'], timeout=20000)
N('Arena_Exit2', **ARENA, next=['Arena_Loop'])
N('Arena_FightLong', next=[], focus={'Node.Recognition.Succeeded': '竞技场：战斗十几分钟还没结束，请手动看一下'})
P['Arena_Challenge']['next'] = P['Arena_Challenge']['next'] + ['Arena_Manual']
# The weekly chest pops up a moment late and swallows the tap on the next opponent: close it first.
P['Arena_Loop']['next'] = ['Arena_NoTicket', JB('Common_TapContinue'), JB('Common_Gain'), 'Arena_Challenge', 'Arena_Exit']
P['Arena_Challenge']['next'] = P['Arena_Challenge']['next'] + [JB('Common_TapContinue')]
P['Arena_Challenge']['on_error'] = ['Arena_Loop']

# After the last event the panel closes by itself and leaves the bare map.
N('Ev_MapBack', **AND('Mij_WorldDone'), next=['Ev_Finish'])
P['Ev_After']['next'].append('Ev_MapBack')
N('Ev_OneDone', next=['Ev_Paid', 'Ev_OneClose', 'Ev_MapBack'], timeout=8000, on_error=['Ev_Finish'])
N('Ev_OneClose', **ocr('推薦等|剩餘', [980, 100, 421, 520]), action='ClickKey', key=ESC, post_delay=1800, next=['Ev_Finish'])

# OCR mixes traditional and simplified forms of one character (live 2026-12-24: 「掃荡」 for 「掃蕩」).
# Every CJK character in every expected text therefore accepts all its forms.
# The table is kept in forms.json; opencc is needed only when a new character appears.
import json as _json
FORMS_FILE = Path(__file__).with_name('forms.json')
FORMS = _json.loads(FORMS_FILE.read_text(encoding='utf-8')) if FORMS_FILE.exists() else {}
def _forms(ch):
    if ch not in FORMS:
        from opencc import OpenCC      # pip install opencc-python-reimplemented
        if not hasattr(_forms, 'cc'): _forms.cc = [OpenCC(x) for x in ('t2s', 's2t', 't2tw', 'tw2s')]
        FORMS[ch] = ''.join(dict.fromkeys([ch] + [c.convert(ch) for c in _forms.cc]))
        FORMS_FILE.write_text(_json.dumps(FORMS, ensure_ascii=False, indent=0, sort_keys=True), encoding='utf-8')
    return FORMS[ch]
def loose(regex):
    out, group = [], None          # group: characters already in the open [...] class
    for i, ch in enumerate(regex):
        cjk = '\u4e00' <= ch <= '\u9fff'
        if group is None:
            if ch == '[' and regex[i-1:i] != '\\': group = ''
            f = _forms(ch) if cjk else ch
            out.append(f'[{f}]' if len(f) > 1 else f)
        elif ch == ']': group = None; out.append(ch)
        else:
            f = ''.join(c for c in (_forms(ch) if cjk else ch) if not cjk or c not in group)
            group += f; out.append(f)
    return ''.join(out)
def slash(regex):
    """「2/5」 is sometimes read as 「215」 (live 2026-12-24). Only single-digit counters accept a bar-like
    character; stamina such as 145/200 would become ambiguous."""
    if '{' in regex: return regex
    return re.sub(r'\[/／\]|(?<![\[\\])/(?!\])', '[/／1Il|]', regex) if re.search(r'\\s\*(\[/／\]|/)\\s\*', regex) else regex
_seen = set()                      # nodes share dicts; expand each text once
def loosen(x):
    if id(x) in _seen: return
    if isinstance(x, dict):
        _seen.add(id(x))
        # Counters decide spending, so a faint misread (0.33 for a "1" that was not there) must not count.
        e = x.get('expected')
        if isinstance(e, str) and '\\d' in e + '\\d' * ('[1-9]' in e or '/' in e) and not any('\u4e00' <= c <= '\u9fff' for c in e):
            x.setdefault('threshold', 0.6)
        for k, v in x.items():
            if k == 'expected': x[k] = loose(slash(v)) if isinstance(v, str) else [loose(slash(t)) for t in v]
            else: loosen(v)
    elif isinstance(x, list):
        for v in x: loosen(v)

def name_subs(nodes):
    """Give every inline text check its own name.

    MaaFramework reads all text of a `next` list in one go and files the results by name. Unnamed checks all
    share "OCR", so each one cuts up the boxes of the others. A line cut down to one pixel is then blown up to a
    picture 14000 wide, and the program dies out of memory (sign-in page, live 2026-12-25)."""
    for node, data in nodes.items():
        names, count = {}, [0]
        def walk(x):
            for key in ('all_of', 'any_of'):
                for s in x.get(key, []) if isinstance(x, dict) else []:
                    if not isinstance(s, dict): continue
                    if s.get('recognition') == 'OCR' or 'sub_name' in s:
                        old = s.get('sub_name'); s['sub_name'] = f'{node}.{old or count[0]}'; count[0] += 1
                        if old: names[old] = s['sub_name']
                    walk(s)
        def refs(x):
            for key in ('all_of', 'any_of'):
                for s in x.get(key, []) if isinstance(x, dict) else []:
                    if not isinstance(s, dict): continue
                    if isinstance(s.get('roi'), str) and s['roi'] in names: s['roi'] = names[s['roi']]
                    refs(s)
        walk(data); refs(data)
    return nodes


WAKE = 135   # F24, which the game does not use
def add_wake(nodes):
    """Synthetic touches leave the cursor alone, but the game ignores them while it believes it is in the background.

    A key press tells it that it is active (live 2026-12-27: ten taps on the map did nothing, the first ESC released
    them all). So every plain routing node, which starts a task, a page or a round, now presses an unused key."""
    for name, data in nodes.items():
        if not set(data) & {'recognition', 'action', 'all_of', 'any_of'}: data.update(action='ClickKey', key=WAKE)
    return nodes


def exit_first(nodes):
    """An ESC on the castle opens the quit dialog; the castle still reads through it and it swallows every tap
    (live 2026-12-27, right after start). So close it before anything else is tried."""
    x = '[JumpBack]Common_ExitCancel'
    for data in nodes.values():
        if x in (data.get('next') or []): data['next'] = [x] + [n for n in data['next'] if n != x]
    return nodes


def add_retry(nodes):
    """A tap is refused while an always-on-top window covers the spot, which fails the whole task (live 2026-12-27).

    So a tap or swipe that fails, or leads nowhere, is tried again as long as its own page is still there:
    a step that happens once gets a second copy of itself for that (its own max_hit is used up by the failed try),
    the others simply repeat, a few times in a straight line and more often inside a loop."""
    def names(value):
        return [re.sub(r'^(\[\w+\])+', '', x) for x in (value if isinstance(value, list) else [value] if value else [])]
    jumps = {n for d in nodes.values() for x in d.get('next', []) if '[JumpBack]' in x for n in names(x)}
    def loops(start):
        seen, todo = set(), [x for x in names(nodes[start].get('next')) if x != start]
        while todo:
            n = todo.pop()
            if n == start: return True
            if n in seen or n not in nodes: continue
            seen.add(n); todo += names(nodes[n].get('next')) + names(nodes[n].get('on_error'))
        return False
    todo = list(jumps); behind = set()                                  # what a jump leads to is met as often as the jump
    while todo:
        d = nodes.get(todo.pop(), {})
        for x in names(d.get('next')) + names(d.get('on_error')):
            if x not in behind: behind.add(x); todo.append(x)
    taps = [n for n, d in nodes.items() if d.get('action') in ('Click', 'Swipe') and set(d) & {'recognition', 'all_of', 'any_of'}]
    limit = {n: 40 if n in jumps or not nodes[n].get('next') else 20 if n in behind or loops(n) else 4 for n in taps}
    for name in taps:
        data = nodes[name]; old = [x for x in (data['on_error'] if isinstance(data.get('on_error'), list) else names(data.get('on_error'))) if x != name]
        again = name
        if data.get('max_hit') == 1 and name != 'Arena_Challenge':      # that one is counted by its option
            again = name + '_Twice'
            nodes[again] = dict(_json.loads(_json.dumps(data, ensure_ascii=False).replace(f'"{name}.', f'"{again}.')), max_hit=2, on_error=[again] + old)
        # A slow server can show the next page only after the timeout (summon, 2026-12-29): keep looking for it too.
        data['on_error'] = [again] + (old or [x for x in data.get('next', []) if not x.startswith('[') and x not in (name, again)])
        data.setdefault('max_hit', limit[name])
    return nodes

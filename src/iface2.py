# -*- coding: utf-8 -*-
"""interface.json + locales for MaaLangrisser v0.7"""
import json, os, copy
import build2 as B

ROOT = B.ROOT
LOC = {'zh_cn': {}, 'zh_tw': {}, 'en_us': {}, 'ja_jp': {}}
def L(key, cn, tw=None, en=None, ja=None):
    LOC['zh_cn'][key] = cn
    LOC['zh_tw'][key] = tw or cn
    LOC['en_us'][key] = en or cn
    LOC['ja_jp'][key] = ja or tw or cn
    return '$' + key

opt = {}
def select(key, label, cases, default, desc=None):
    o = {'type': 'select', 'label': label, 'cases': cases, 'default_case': default}
    if desc: o['description'] = desc
    opt[key] = o
def case(name, label, override=None, sub=None, desc=None):
    c = {'name': name, 'label': label}
    if override is not None: c['pipeline_override'] = override
    if sub: c['option'] = sub
    if desc: c['description'] = desc
    return c

# ---------------- 秘境 ----------------
MODE_LABEL = {
    'Gym': L('m.gym', '兄贵健身房', '兄貴健身房', 'Bro Gym', '兄貴ジム'),
    'Train': L('m.train', '安洁莉卡特训屋', '安潔莉卡特訓屋', "Angelica's Training", 'アンジェリカ特訓所'),
    'Goddess': L('m.goddess', '女神的试炼', '女神的試煉', "Goddess' Trial", '女神の試練'),
    'Bond': L('m.bond', '羁绊之地', '羈絆之地', 'Land of Bonds', '絆の地'),
    'Temple': L('m.temple', '永恒的神殿', '永恆的神殿', 'Eternal Temple', '永遠の神殿'),
    'Law': L('m.law', '律定之途', '律定之途', 'Divine Ascent', '律定の道'),
}
def own(M, key, cn, tw=None, en=None, ja=None):
    """Prefix a sub option with its mystery, so the settings panel is readable."""
    ref = MODE_LABEL[M][1:]
    vals = [cn, tw or cn, en or cn, ja or tw or cn]
    return L(key, *[LOC[k][ref] + '｜' + v for k, v in zip(('zh_cn', 'zh_tw', 'en_us', 'ja_jp'), vals)])
ICON = {M: f'icons/{M.lower()}.png' for M in MODE_LABEL}
COUNT_MODES = ['Gym', 'Train', 'Goddess', 'Bond', 'Law']
for M in COUNT_MODES:
    p = 'Mij_' + M
    cases = [case('reward', L('o.count.reward', '按每日奖励次数（推荐，自动适配「秘境的甦生」+1）', '按每日獎勵次數（推薦，自動適配「秘境的甦生」+1）',
                              'Until daily rewards are used (auto-adapts to revival events)', '日次報酬が尽きるまで（甦生イベント自動対応）'),
                  {p + '_ResultDone': {'enabled': True}, p + '_Again': {'max_hit': 12}})]
    for n in range(1, 9):
        cases.append(case(str(n), L(f'o.count.{n}', f'固定 {n} 次', f'固定 {n} 次', f'{n} sweep(s)', f'{n} 回'),
                          {p + '_ResultDone': {'enabled': False}, p + '_Again': {'enabled': n > 1, 'max_hit': max(1, n - 1)}}))
    if M == 'Train':
        for c in cases: c['pipeline_override']['Mij_Train_Once'] = {'enabled': c['name'] == '1'}
        cases.sort(key=lambda c: c['name'] != '1')      # the program falls back to the first entry
    select(f'{M}_Count', own(M, f'o.{M}.count', '扫荡次数', '掃蕩次數', 'Sweeps', '掃討回数'), cases, '1' if M == 'Train' else 'reward',
           L('o.count.desc', '只有前几次（每日奖励次数内）收益可观；「秘境的甦生」期间奖励次数会 +1。',
             '只有前幾次（每日獎勵次數內）收益可觀；「秘境的甦生」期間獎勵次數會 +1。',
             'Only the reward-count sweeps are worthwhile; revival events add +1.', '報酬回数分のみ効率的。甦生イベント中は +1。'))

def stage_allof(regex): return B.opened('pick', regex, B.STAGE_AREA)
def sun_allof(M, groups, regex):
    a = stage_allof(regex)
    for gk, _, cs, _ in groups:
        a += B.opened('g' + gk, '|'.join(r for _, r in cs), B.STAGE_AREA)
    return a
def weekday_options(M, groups):
    p = 'Mij_' + M
    keys = []
    for gk, glabel, cs, d in groups:
        k = f'{M}_{gk}'
        select(k, own(M, f'o.{k}', f'{glabel}扫', f'{glabel.replace("周", "週")}掃', f'{glabel}', f'{glabel}'),
               [case(n, n, {f'{p}_Stage{gk}': {'all_of': stage_allof(r)}}) for n, r in cs], cs[d][0])
        keys.append(k)
    allc = [c for _, _, cs, _ in groups for c in cs]
    k = f'{M}_Sun'
    select(k, own(M, f'o.{k}', '周日（及全开放活动）扫', '週日（及全開放活動）掃', 'Sunday / all-open events', '日曜・全開放イベント'),
           [case(n, n, {f'{p}_StageSun': {'all_of': B.law_sun(r) if M == 'Law' else sun_allof(M, groups, r)}}) for n, r in allc],
           allc[B.GYM_SUN_DEFAULT if M == 'Gym' else 0][0])
    keys.append(k)
    k = f'{M}_Fallback'
    select(k, own(M, f'o.{k}', '选定关卡未开放时', '選定關卡未開放時', 'If the chosen stage is closed', '選択ステージ未開放時'),
           [case('any', L('o.fallback.any', '扫当天开放的第一个', '掃當天開放的第一個', 'Sweep the first open one', '最初の開放ステージ'),
                 {f'{p}_StageAny': {'enabled': True}}),
            case('skip', L('o.fallback.skip', '跳过', '跳過', 'Skip', 'スキップ'), {f'{p}_StageAny': {'enabled': False}})], 'any')
    keys.append(k)
    return keys
SUBOPTS = {M: [] for M in B.MIJ_ORDER}
SUBOPTS['Gym'] = weekday_options('Gym', B.GYM_GROUPS)
if B.LAW_GROUPS: SUBOPTS['Law'] = weekday_options('Law', B.LAW_GROUPS)
for M in B.MIJ_ORDER:
    if M in COUNT_MODES: SUBOPTS[M].append(f'{M}_Count')
# One switch per mystery: its settings unfold right below it instead of in one mixed list.
for M in B.MIJ_ORDER:
    for key in SUBOPTS[M]: opt[key]['icon'] = ICON[M]
    opt['Mij_' + M] = {'type': 'switch', 'label': MODE_LABEL[M], 'icon': ICON[M], 'default_case': 'Yes',
                       'cases': [case('Yes', L('yes', '是', '是', 'Yes', 'はい'), {'Mij_' + M: {'enabled': True}}, SUBOPTS[M]),
                                 case('No', L('no', '否', '否', 'No', 'いいえ'), {'Mij_' + M: {'enabled': False}})]}
opt['Mij_Time'] = {'type': 'switch', 'label': L('o.trial', '超时空试炼：自动委托试炼', '超時空試煉：自動委託試煉', 'Time Trial: weekly delegation', '超時空試煉：委託を確認'),
                   'description': L('o.trial.d', '每周一次。委托按钮是灰色就跳过；可以点时一直委托到最高级，体力不够就吃汉堡（一次最多 12 个），不用彩钻。',
                                    '每週一次。委託按鈕是灰色就跳過；可以點時一直委託到最高級，體力不夠就吃漢堡（一次最多 12 個），不用彩鑽。',
                                    'Weekly. Skipped when the button is grey; otherwise delegates to the top level, eating up to 12 burgers for stamina. Never uses gems.', '週1回。灰色なら飛ばします。体力が足りない場合はハンバーガーを最大12個使います。ダイヤは使いません。'),
                   'default_case': 'No', 'cases': [case('Yes', L('yes', '是', '是', 'Yes', 'はい'), {'Mij_Time': {'enabled': True}}), case('No', L('no', '否', '否', 'No', 'いいえ'), {'Mij_Time': {'enabled': False}})]}
opt['Mij_Burger'] = {'type': 'switch', 'label': L('o.burger', '体力不足时自动吃汉堡', '體力不足時自動吃漢堡', 'Eat burgers when out of stamina', 'スタミナ不足時ハンバーガーを使用'),
                     'description': L('o.burger.desc', '每个秘境最多吃 6 个。不会用钻石买体力。', '每個秘境最多吃 6 個。不會用鑽石買體力。',
                                      'Up to 6 per mystery. Never buys stamina with gems.', '各秘境最大 6 個。ダイヤでの購入はしません。'),
                     'cases': [case('No', L('no', '否', '否', 'No', 'いいえ'), B.burger_overrides(False)),
                               case('Yes', L('yes', '是', '是', 'Yes', 'はい'), B.burger_overrides(True))],
                     'default_case': 'No'}

# ---------------- 竞技场 ----------------
select('Arena_Count', L('o.arena.count', '打几场', '打幾場', 'Battles', '戦闘回数'),
       [case(str(k), lab, {'Arena_Challenge': {'max_hit': k}}) for k, lab in [
           (5, L('o.arena.5', '用完全部次数（最多 5 场）', '用完全部次數（最多 5 場）', 'Use all tickets (max 5)', '全回数（最大5）')),
           (1, L('o.arena.1', '1 场（只做每日任务）', '1 場（只做每日任務）', '1 (daily mission only)', '1回（デイリーのみ）')),
           (3, L('o.arena.3', '3 场', '3 場', '3', '3回'))]], '1')
select('Arena_Target', L('o.arena.target', '挑战哪个对手', '挑戰哪個對手', 'Opponent', '対戦相手'),
       [case(str(i), lab, {'Arena_Challenge': {'all_of': B.arena_all(i)}}) for i, lab in [
           (0, L('o.arena.l', '左（+3 胜点）', '左（+3 勝點）', 'Left (+3)', '左（+3）')),
           (1, L('o.arena.m', '中（+2）', '中（+2）', 'Middle (+2)', '中（+2）')),
           (2, L('o.arena.r', '右（+1）', '右（+1）', 'Right (+1)', '右（+1）'))]], '0')
# ---------------- 友情券 ----------------
opt['Summon_Count'] = {'type': 'input', 'label': L('o.summon', '召唤次数', '召喚次數', 'Summons', '召喚回数'),
                       'description': L('o.summon.desc', '每次点「召喚1次」，消耗友情券 x1。每日任务已完成时整项跳过。',
                                        '每次點「召喚1次」，消耗友情券 x1。每日任務已完成時整項跳過。',
                                        'Each uses 1 friendship ticket. Skipped if the daily mission is already done.',
                                        '1回ごとに友情券1枚。デイリー達成済みならスキップ。'),
                       'inputs': [{'name': 'count', 'label': L('o.summon.n', '次数', '次數', 'Count', '回数'), 'default': '1',
                                   'pipeline_type': 'int', 'verify': '^[1-9][0-9]?$', 'pattern_msg': L('o.summon.err', '请输入 1~99', '請輸入 1~99', '1-99', '1～99')}],
                       'pipeline_override': {'Summon_Page': {'max_hit': '{count}'}}}
# ---------------- 命運之扉 ----------------
fate_cards = lambda heroes: {f'Fate_Card{i}': {'enabled': i <= heroes} for i in range(1, len(B.CARDS) + 1)}
select('Fate_Count', L('o.fate', '限制英雄数', '限制英雄數', 'Hero limit', '英雄数の上限'),
       [case(str(n), L(f'o.fate.{n}', f'前 {n // 3} 位英雄', f'前 {n // 3} 位英雄', f'First {n // 3} heroes', f'先頭{n // 3}人'),
             fate_cards(n // 3)) for n in [3, 6, 9, 12, 15, 18, 24, 27, 36]], '9')
opt['Fate_Auto'] = {'type': 'switch', 'label': L('o.fate.auto', '按白色次数扫荡，余 1～2 次按需勾选', '按白色次數掃蕩，餘 1～2 次按需勾選', 'Use white attempts, including the last 1–2', '白い残回数に合わせて選択'),
                    'description': L('o.fate.desc', '读取「今日挑戰次數」的白色数字，活动加次数时自动跟着变；黄色的 + 数字不动用。关闭后可限制英雄数。最多 12 位英雄。',
                                     '讀取「今日挑戰次數」的白色數字，活動加次數時自動跟著變；黃色的 + 數字不動用。關閉後可限制英雄數。最多 12 位英雄。',
                                     'Uses the white number of today\'s count, so event bonuses are included; the yellow + number is not touched. Turn off to limit heroes. Up to 12 heroes.',
                                     '「今日挑戰次數」の白い数字を使い切ります。黄色の + 数字は使いません。オフで英雄数の上限を選べます。最大12人。'),
                    'cases': [case('Yes', L('yes', '是', '是', 'Yes', 'はい'), fate_cards(len(B.CARDS))),
                              case('No', L('no', '否', '否', 'No', 'いいえ'), {}, ['Fate_Count'])],
                    'default_case': 'Yes'}
opt['Fate_Burger'] = {'type': 'switch', 'label': L('o.fate.burger', '体力不足时自动吃汉堡', '體力不足時自動吃漢堡', 'Eat burgers when out of stamina', 'スタミナ不足時ハンバーガーを使用'),
                      'description': L('o.fate.burger.desc', '每次运行最多吃 6 个。不会用钻石买体力。关闭时体力不足就停。', '每次執行最多吃 6 個。不會用鑽石買體力。關閉時體力不足就停。',
                                       'Up to 6 per run. Never buys stamina with gems. When off, the task stops.', '1回の実行で最大6個。ダイヤでの購入はしません。オフの場合は停止します。'),
                      'cases': [case('No', L('no', '否', '否', 'No', 'いいえ'), {'Fate_Burger': {'enabled': False}}),
                                case('Yes', L('yes', '是', '是', 'Yes', 'はい'), {'Fate_Burger': {'enabled': True}})],
                      'default_case': 'No'}
# ---------------- 地图事件 ----------------
select('Event_Max', L('o.ev.max', '每次扫几个事件', '每次掃幾個事件', 'Events to sweep', '掃討する数'),
       [case('1', L('o.ev.max1', '1 个（够每日任务）', '1 個（夠每日任務）', '1 (enough for the daily)', '1 件'), {'Ev_Result': {'next': ['Ev_Paid', 'Ev_OneDone']}}),
        case('all', L('o.ev.maxall', '全部扫完', '全部掃完', 'All', 'すべて'), {'Ev_Result': {'next': ['Ev_Paid', 'Ev_After']}})], '1',
       L('o.ev.max.desc', '每扫一个消耗 10 体力和 1 张事件扫荡券。', '每掃一個消耗 10 體力和 1 張事件掃蕩券。', 'Each costs 10 stamina and 1 ticket.', '1件ごとにスタミナ10と券1枚。'))
select('Event_Rounds', L('o.ev.rounds', '检查几次', '檢查幾次', 'Checks', '確認回数'),
       [case(str(k), L(f'o.ev.r{k}', *([f'{k} 次'] * 2 if k > 1 else ['1 次（不等待）', '1 次（不等待）']), f'{k}' if k > 1 else '1 (no waiting)', f'{k} 回' if k > 1 else '1 回（待たない）'),
             {'Ev_Wait': {'enabled': k > 1, 'max_hit': max(1, k - 1)}}) for k in [2, 1, 3, 5, 10]], '2',
       L('o.ev.rounds.desc', '没有可扫的事件时，隔一会再查，直到查满次数。扫到就结束。', '沒有可掃的事件時，隔一會再查，直到查滿次數。掃到就結束。',
         'With nothing to sweep, wait and check again up to this many times. Ends after a sweep.', '掃討対象がなければ待って再確認し、掃討したら終了します。'))
select('Event_Wait', L('o.ev.wait', '两次检查之间等', '兩次檢查之間等', 'Wait between checks', '確認の間隔'),
       [case(str(m), L(f'o.min.{m}', f'{m} 分钟', f'{m} 分鐘', f'{m} min', f'{m} 分'), {'Ev_Wait': {'pre_delay': m * 60000}}) for m in [5, 2, 10, 15, 30]], '5')

def T(name, entry, label, desc, options=None, check=False):
    t = {'name': name, 'entry': entry, 'label': label, 'description': desc, 'default_check': check}
    if options: t['option'] = options
    return t
# Queue order matters: collect first, spend, then claim daily missions last.
tasks = [
    T('Start', 'Start', L('t.start', '启动游戏', '啟動遊戲', 'Start game', 'ゲーム起動'),
      L('t.start.d', '从启动页一路走到主城：关闭公告、点击开始游戏、等待加载、关掉签到和活动弹窗。已在主城时直接通过。\n\n桌面端：游戏没开时会先自动打开。如果游戏是由官方启动器打开的，它会带有管理员身份，脚本也必须以管理员身份运行，这时会弹窗说明并帮你重开。\n模拟器：按包名启动游戏，不需要管理员身份。\n\n不会替你登录账号，也不会替你同意用户协议。',
        '從啟動頁一路走到主城：關閉公告、點擊開始遊戲、等待載入、關掉簽到和活動彈窗。已在主城時直接通過。\n\n桌面版：遊戲沒開時會先自動開啟。如果遊戲是由官方啟動器開啟的，它會帶有系統管理員身分，腳本也必須以系統管理員身分執行，這時會彈窗說明並幫你重開。\n模擬器：依套件名稱啟動遊戲，不需要系統管理員身分。\n\n不會替你登入帳號，也不會替你同意使用者協議。',
        'From the title screen to the castle. Opens the game first when it is closed. Never logs in or accepts terms for you.',
        'タイトル画面から城まで進めます。ログインや規約同意は行いません。'), ['Launch_Auto', 'Emu_Package'], check=True),
    T('Daily', 'Daily', L('t.daily', '一键日常收取', '一鍵日常收取', 'Daily collection', 'デイリー受取'),
      L('t.daily.d', '浮空、神契、好友赠领各一次，已领过的自动跳过。每日任务奖励由最后一项领取。',
        '浮空、神契、好友贈領各一次，已領過的自動跳過。每日任務獎勵由最後一項領取。',
        'Floating Realm, Polaris and friends. Claimed pages are skipped; missions are claimed by the last task.',
        '浮空・神契・フレンド。受取済みは飛ばし、任務報酬は最後の項目で受け取ります。'), check=True),
    T('CheckMail', 'CheckMail', L('t.checkmail', '邮件领取', '郵件領取', 'Mail', 'メール受取'),
      L('t.checkmail.d', '有附件时领取一次，没有领取按钮时直接返回。', '有附件時領取一次，沒有領取按鈕時直接返回。',
        'Claim once, or return when there is nothing to claim.', '一度だけ受取、対象がなければ戻ります。'), check=True),
    T('Host', 'Host', L('t.host', '练兵托管：补满自动机', '練兵託管：補滿自動機', 'Drill hosting: top up', '練兵委託：補充'),
      L('t.host.d', '练兵 → 助教 → 託管，把自动机加到不能再加为止（最多 120 小时），会消耗自动机。不领取部队奖励。',
        '練兵 → 助教 → 託管，把自動機加到不能再加為止（最多 120 小時），會消耗自動機。不領取部隊獎勵。',
        'Drill → Assistant → Hosting: adds automatons up to 120 hours. Does not collect squad rewards.', '自動機を上限（120時間）まで追加します。部隊報酬は受け取りません。')),
    T('Mijing', 'Mij', L('t.mij', '秘境扫荡', '秘境掃蕩', 'Mysteries sweep', '秘境掃討'),
      L('t.mij.d', '在右侧打开要扫的秘境，每个秘境的次数和关卡在各自下方设置，固定扫最高难度。只要每日奖励还有剩余就扫：先用每日 7 次免费扫荡，用完后改用扫荡通行证。绝不使用彩钻。',
        '在右側開啟要掃的秘境，每個秘境的次數和關卡在各自下方設定，固定掃最高難度。只要每日獎勵還有剩餘就掃：先用每日 7 次免費掃蕩，用完後改用掃蕩通行證。絕不使用彩鑽。',
        'Switch mysteries on at the right; settings unfold below each. Always the highest difficulty. Sweeps while daily rewards remain: the 7 free sweeps first, then sweep passes. Never gems.',
        '右側で秘境を選択。常に最高難易度。日次報酬が残る限り、無料7回の後は掃討通行証を使用。ダイヤは使いません。'), ['Mij_Burger'] + ['Mij_' + M for M in B.MIJ_ORDER] + ['Mij_Time']),
    T('TaskMid', 'DailyClaim', L('t.taskmid', '每日任务：先领返还体力', '每日任務：先領返還體力', 'Daily missions: reclaim stamina', 'デイリー任務：スタミナ回収'),
      L('t.taskmid.d', '秘境扫荡后先领一次任务奖励，拿回返还的体力，再去碎片扫荡。', '秘境掃蕩後先領一次任務獎勵，拿回返還的體力，再去碎片掃蕩。',
        'Claims missions right after the mysteries, so the refunded stamina is available for shard sweeps.',
        '秘境掃討の直後に任務報酬を受け取り、返還スタミナを欠片掃討に使います。')),
    T('Fate', 'Fate', L('t.fate', '命运之扉：碎片扫荡', '命運之扉：碎片掃蕩', 'Doors of Fate sweep', '運命の扉 掃討'),
      L('t.fate.d', '主城 → 羈絆 → 碎片掃蕩，按英雄顺序和白色余额勾选关卡。', '主城 → 羈絆 → 碎片掃蕩，按英雄順序和白色餘額勾選關卡。',
        'Bonds → Shard sweep, select visible doors using the white count.', '絆 → 欠片掃討、白い残回数に合わせて選択。'), ['Fate_Auto', 'Fate_Burger']),
    T('Arena', 'Arena', L('t.arena', '竞技场：快速战斗', '競技場：快速戰鬥', 'Arena: quick battle', '闘技場：クイック戦闘'),
      L('t.arena.d', '使用快速戰鬥，不会购买次数。', '使用快速戰鬥，不會購買次數。', 'Never buys tickets.', '回数購入はしません。'), ['Arena_Count', 'Arena_Target']),
    T('Summon', 'Summon', L('t.summon', '友情券召唤', '友情券召喚', 'Friendship summon', '友情券召喚'),
      L('t.summon.d', '从任务界面「前往」进入，只点「召喚1次 / 友情券x1」。遇到聖魔券或彩钻的召唤页立即退出。', '從任務介面「前往」進入，只點「召喚1次 / 友情券x1」。遇到聖魔券或彩鑽的召喚頁立即退出。',
        'Only presses "Summon x1 / Friendship ticket x1".', '「1回召喚／友情券x1」のみ。'), ['Summon_Count']),
    T('Event', 'Event', L('t.event', '地图事件：挂机等待并扫荡', '地圖事件：掛機等待並掃蕩', 'Map events: wait & sweep', 'マップイベント：待機して掃討'),
      L('t.event.d', '世界地图 → 事件。有可扫荡的事件就扫（时空行商人没有扫荡按钮，会自动跳过）；没有就等待后再查。每次消耗 10 体力和 1 张事件扫荡券，体力不足即停止。',
        '世界地圖 → 事件。有可掃蕩的事件就掃（時空行商人沒有掃蕩按鈕，會自動跳過）；沒有就等待後再查。每次消耗 10 體力和 1 張事件掃蕩券，體力不足即停止。',
        'Sweeps any sweepable event (the merchant has no sweep button), otherwise waits and checks again.',
        '掃討可能なイベントを掃討、なければ待機して再確認。'), ['Event_Max', 'Event_Rounds', 'Event_Wait']),
    T('Task', 'DailyClaim', L('t.task', '每日任务：一键领取', '每日任務：一鍵領取', 'Daily missions: claim all', 'デイリー任務：一括受取'),
      L('t.task.d', '保持在最后，前面完成的任务才能一起领取。', '保持在最後，前面完成的任務才能一起領取。',
        'Keep this last so it covers everything above.', '必ず最後に実行してください。'), check=True),
    T('Quit', 'Quit', L('t.quit', '退出游戏', '退出遊戲', 'Quit game', 'ゲーム終了'),
      L('t.quit.d', '全部做完后回到主城并退出游戏。默认不勾选；要用就放在最后一项，它后面的任务会因为游戏已关闭而失败。',
        '全部做完後回到主城並退出遊戲。預設不勾選；要用就放在最後一項，它後面的任務會因為遊戲已關閉而失敗。',
        'Returns to the castle and quits the game. Off by default; keep it last.', '城に戻ってゲームを終了します。既定はオフ。最後に置いてください。'), ['Emu_Package']),
]
next(t for t in tasks if t['name'] == 'Daily')['pipeline_override'] = B.COLLECT_ONLY
FOCUS = {   # Simplified: (Traditional, English)
    '浮空之境：重试后仍未完成，已跳过': ('浮空之境：重試後仍未完成，已跳過', 'Floating realm: skipped after a retry'),
    '神契：重试后仍未完成，已跳过': ('神契：重試後仍未完成，已跳過', 'Divine pact: skipped after a retry'),
    '好友：重试后仍未完成，已跳过': ('好友：重試後仍未完成，已跳過', 'Friends: skipped after a retry'),
    '每日任务：重试后仍未完成，已跳过': ('每日任務：重試後仍未完成，已跳過', 'Daily missions: skipped after a retry'),
    '碎片扫荡：无法确认次数或勾选状态，停止': ('碎片掃蕩：無法確認次數或勾選狀態，停止', 'Shard sweep: uncertain selection or count, stopping'),
    '碎片扫荡：白色次数已用完，停止': ('碎片掃蕩：白色次數已用完，停止', 'Shard sweep: no base attempts left, stopping'),
    '碎片扫荡：体力不足，已停止': ('碎片掃蕩：體力不足，已停止', 'Shard sweep: out of stamina'),
    '碎片扫荡：前 12 位英雄已处理完': ('碎片掃蕩：前 12 位英雄已處理完', 'Shard sweep: first 12 heroes done'),
    '检测到要花彩钻或聖魔券，已点取消': ('偵測到要花彩鑽或聖魔券，已點取消', 'Would cost gems or tickets: cancelled'),
    '这个召唤要用聖魔券，已退出': ('這個召喚要用聖魔券，已退出', 'This summon costs premium tickets: left'),
    '地图事件：体力不足，已停止': ('地圖事件：體力不足，已停止', 'Map events: out of stamina'),
    '需要登录账号，请先手动登录一次再运行': ('需要登入帳號，請先手動登入一次再執行', 'Please log in by hand first'),
    '游戏需要更新，请先用官方启动器更新': ('遊戲需要更新，請先用官方啟動器更新', 'Update the game with its launcher first'),
    '游戏要求同意用户协议，请自己确认后再运行': ('遊戲要求同意使用者協議，請自行確認後再執行', 'Please accept the terms yourself first'),
    '竞技场：进入后认不出页面，已跳过': ('競技場：進入後認不出頁面，已跳過', 'Arena: page not recognised, skipped'),
    '碎片扫荡：进入后认不出页面，已跳过': ('碎片掃蕩：進入後認不出頁面，已跳過', 'Shard sweep: page not recognised, skipped'),
    '友情券召唤：进入后认不出页面，已跳过': ('友情券召喚：進入後認不出頁面，已跳過', 'Friendship summon: page not recognised, skipped'),
    '超时空试炼：委托试炼是灰色，本周已做完': ('超時空試煉：委託試煉是灰色，本週已做完', 'Time Trial: already done this week'),
    '超时空试炼：委托试炼': ('超時空試煉：委託試煉', 'Time Trial: delegating'),
    '练兵托管：不能再加了，时间已够长或没有自动机': ('練兵託管：不能再加了，時間已夠長或沒有自動機', 'Hosting: nothing to add'),
    '竞技场：进了手动战斗，改为出击打完，不撤退': ('競技場：進了手動戰鬥，改為出擊打完，不撤退', 'Arena: in a manual battle, fighting it out instead of retreating'),
    '竞技场：战斗十几分钟还没结束，请手动看一下': ('競技場：戰鬥十幾分鐘還沒結束，請手動看一下', 'Arena: the battle is still running after many minutes, please have a look'),
    '练兵托管：已补满': ('練兵託管：已補滿', 'Hosting: topped up'),
    '正在退出游戏': ('正在退出遊戲', 'Quitting the game'),
    '已在主城': ('已在主城', 'Already in the castle'),
    '已进入主城': ('已進入主城', 'In the castle'),
}
ALL_DAILY = [t['name'] for t in tasks if t['name'] != 'Quit']
CTRL = lambda name, label, sc, mouse, kb, desc: {
    'name': name, 'label': label, 'description': desc, 'type': 'Win32',
    'win32': {'class_regex': 'UnityWndClass', 'window_regex': '夢幻模擬戰', 'screencap': sc, 'mouse': mouse, 'keyboard': kb}}
WIN = ['Win32-Bg', 'Win32-PW', 'Win32-Mouse', 'Win32-Fg']
TOUCH = '1024'   # AnchoredTouch: synthetic touch, leaves the cursor alone. MFAAvalonia 2.16 knows it only by number.
opt['Launch_Auto'] = {'type': 'switch', 'controller': WIN,
    'label': L('o.launch', '游戏没开时自动打开（桌面端）', '遊戲沒開時自動開啟（桌面版）', 'Open the game when it is closed (PC)', 'ゲームが閉じていれば起動（PC）'),
    'description': L('o.launch.desc', '连接前先检查：游戏没开就直接打开本体，找不到时改用官方启动器。', '連線前先檢查：遊戲沒開就直接開啟本體，找不到時改用官方啟動器。',
        'Checked before connecting.', '接続前に確認します。'),
    'cases': [case('Yes', L('yes', '是', '是', 'Yes', 'はい')), case('No', L('no', '否', '否', 'No', 'いいえ'))], 'default_case': 'Yes'}
opt['Emu_Package'] = {'type': 'input', 'controller': ['Emulator'],
    'label': L('o.pkg', '模拟器里的游戏包名', '模擬器裡的遊戲套件名稱', 'Package name in the emulator', 'パッケージ名'),
    'description': L('o.pkg.desc', '台服默认 com.gamebeans.mhmnz，一般不用改。', '台服預設 com.gamebeans.mhmnz，一般不用改。', 'Default for the Taiwan server.', '台湾版の既定値。'),
    'inputs': [{'name': 'package', 'label': L('o.pkg.n', '包名', '套件名稱', 'Package', 'パッケージ'), 'default': 'com.gamebeans.mhmnz',
                'pipeline_type': 'string', 'verify': r'^[A-Za-z][\w.]+(/[\w.$]+)?$', 'pattern_msg': L('o.pkg.err', '请输入正确的包名', '請輸入正確的套件名稱', 'Invalid package name', '無効です')}],
    'pipeline_override': {n: {'enabled': True, 'package': '{package}'} for n in ('Boot_App', 'Quit_App')}}
# A bare name would be looked up in the resource folder.
POWERSHELL = 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
I = {
    'interface_version': 2,
    'name': 'MaaLangrisser',
    'label': L('app', '梦幻模拟战 台服 自动日常', '夢幻模擬戰 台服 自動日常', 'Langrisser (TW) Auto Daily', 'ラングリッサー(台湾版) 自動デイリー'),
    'title': 'MaaLangrisser v0.9.7',
    'icon': 'logo.ico',
    'version': 'v0.9.7',
    'description': L('app.d', '梦幻模拟战（台服 PC 版）自动日常。基于 MaaFramework + MFAAvalonia。\n\n**本项目在 GitHub 开源。**\n\n**使用前**：直接打开本程序即可，点「开始任务」时会自动打开游戏、检查权限，并把游戏窗口调成合适的比例。运行时不要最小化游戏，其他窗口和鼠标可以照常用。界面语言可在「设置」或托盘图标右键菜单里随时切换。',
                     '夢幻模擬戰（台服 PC 版）自動日常。基於 MaaFramework + MFAAvalonia。\n\n**本專案在 GitHub 開源。**\n\n**使用前**：直接開啟本程式即可，點「開始任務」時會自動開啟遊戲、檢查權限，並把遊戲視窗調成合適的比例。執行時不要最小化遊戲，其他視窗和滑鼠可以照常用。介面語言可在「設定」或系統匣圖示右鍵選單裡隨時切換。',
                     'Auto daily for Langrisser (TW PC). Starting a task opens the game, checks that clicks can reach it and gives its window the right shape. Do not minimize it.',
                     'タスク開始時にゲームを起動し、権限を確認してウィンドウの比率を調整します。最小化しないでください。'),
    'languages': {k: f'locales/{k}.json' for k in LOC},
    'controller': [
        CTRL('Win32-Bg', L('ctl.bg', '后台（推荐）', '背景（推薦）', 'Background (recommended)', 'バックグラウンド（推奨）'), 'FramePool', TOUCH, 'SendMessageWithCursorPos',
             L('ctl.bg.d', '游戏可以放在后台，不占用鼠标，电脑可以照常用。请不要最小化游戏', '遊戲可以放在背景，不佔用滑鼠，電腦可以照常用。請不要最小化遊戲', 'Works behind other windows without touching the mouse. Do not minimize the game', 'マウスを使わずバックグラウンドで動作。最小化はしないでください')),
        CTRL('Win32-PW', L('ctl.pw', '后台（备用截图）', '背景（備用截圖）', 'Background (PrintWindow)', 'バックグラウンド（PrintWindow）'), 'PrintWindow', TOUCH, 'SendMessageWithCursorPos',
             L('ctl.pw.d', '截图不正常时换这个', '截圖不正常時換這個', 'Use if screenshots fail', 'スクショ異常時に使用')),
        CTRL('Win32-Mouse', L('ctl.mouse', '后台（借用鼠标）', '背景（借用滑鼠）', 'Background (borrows the mouse)', 'バックグラウンド（マウス使用）'), 'FramePool', 'SendMessageWithCursorPos', 'SendMessageWithCursorPos',
             L('ctl.mouse.d', '旧的点击方式，推荐的那个点不动时才换。每次点击会瞬间移动鼠标，运行时不要动鼠标，否则会点偏', '舊的點擊方式，推薦的那個點不動時才換。每次點擊會瞬間移動滑鼠，執行時不要動滑鼠，否則會點偏',
               'Old method, only if the recommended one does not click. Do not touch the mouse while it runs', '旧方式。実行中はマウスに触れないでください')),
        CTRL('Win32-Fg', L('ctl.fg', '前台', '前景', 'Foreground', 'フォアグラウンド'), 'DXGI_DesktopDup_Window', 'Seize', 'Seize',
             L('ctl.fg.d', '游戏必须在最前，运行时不要动鼠标', '遊戲必須在最前，執行時不要動滑鼠', 'Game must stay in front; do not touch the mouse', 'ゲームを最前面に、マウス操作禁止')),
        {'name': 'Emulator', 'type': 'Adb', 'attach_resource_path': ['./resource/adb'],
         'label': L('ctl.adb', '模拟器（试验）', '模擬器（試驗）', 'Emulator (experimental)', 'エミュレータ（試験）'),
         'description': L('ctl.adb.d', '未实测。请把模拟器分辨率自定义为 1400×720，普通电脑都能用。宽高比必须一致，否则位置会对不上', '未實測。請把模擬器解析度自訂為 1400×720，一般電腦都能用。寬高比必須一致，否則位置會對不上',
                          'Untested. Set the emulator to 1400x720.', '未検証。解像度を 1400×720 に設定してください。')},
    ],
    # Runs before every connection: opens the game and checks that clicks can reach it.
    'pretask': [{'name': 'Notice', 'exec': POWERSHELL,
                 'args': ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', '../../start.ps1', '-Notice']},
                {'name': 'Prepare', 'exec': POWERSHELL, 'controller': WIN, 'option': ['Launch_Auto'],
                 'args': ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', '../../start.ps1', '-Prepare', '-Options']}],
    'resource': [{'name': 'TW', 'label': L('res.tw', '台服（其他服未测试）', '台服（其他服未測試）', 'Taiwan server (others untested)', '台湾サーバー（他は未検証）'), 'path': ['./resource/base']}],
    'task': tasks,
    'preset': [
        {'name': 'Safe', 'label': L('p.safe', '只收取', '只收取', 'Collection only', '受取のみ'),
         'task': [{'name': n, 'enabled': True} for n in ('Start', 'Daily', 'CheckMail', 'Task')]},
        {'name': 'All', 'label': L('p.all', '全部日常', '全部日常', 'All dailies (spends stamina)', '全デイリー（スタミナ消費）'),
         'task': [{'name': n, 'enabled': True} for n in ALL_DAILY] + [{'name': 'Quit', 'enabled': False}]},
    ],
    'option': opt,
}

if __name__ == '__main__':
    # chain entries start disabled; options enable them
    for x in B.CHAINS['Collect'] + B.CHAINS['Mij']:
        B.P[x]['enabled'] = False
    for key, option in opt.items():
        if 'default_case' in option:
            defaults = option['default_case']
            for value in defaults if isinstance(defaults, list) else [defaults]:
                assert value in [case['name'] for case in option['cases']], (key, value)
    # validation
    import re
    for key in [k for t in tasks for k in t.get('option', [])]:
        o = opt[key]
        if o['type'] in ('select', 'switch'):
            o['cases'].sort(key=lambda c: c['name'] != o['default_case'])
    P = B.P
    for t in tasks:
        assert t['entry'] in P, t
        for n in t.get('pipeline_override', {}): assert n in P, n
    for k, o in opt.items():
        for c in o.get('cases', []):
            for n in c.get('pipeline_override', {}): assert n in P, (k, n)
            for s in c.get('option', []): assert s in opt, (k, s)
        for n in o.get('pipeline_override', {}): assert n in P, (k, n)
    for t in tasks:
        for s in t.get('option', []): assert s in opt, s
    for n, d in P.items():
        for key in ('next', 'on_error'):
            for x in d.get(key, []):
                x = re.sub(r'^\[(JumpBack|Anchor)\]', '', x)
                assert x in P or x in ('EvSwept', 'FateHero', 'FateCard'), (n, x)
    print(len(P), 'nodes;', len(tasks), 'tasks;', len(opt), 'options;', len(LOC['zh_cn']), 'strings')
    out = os.path.join(ROOT, 'resource/base/pipeline')
    os.makedirs(out, exist_ok=True)
    # Log lines follow the interface language too.
    seen = {}
    for node in P.values():
        for event, text in node.get('focus', {}).items():
            if text.startswith('$'): continue
            tw, en = FOCUS[text]
            seen.setdefault(text, L(f'f.{list(FOCUS).index(text)}', text, tw, en, en))
            node['focus'] = {event: seen[text]}
    # Emulators: Android "back" instead of ESC.
    adb = os.path.join(ROOT, 'resource/adb/pipeline'); os.makedirs(adb, exist_ok=True)
    B.loosen(B.P); B.loosen(I)
    copy = lambda x: json.loads(json.dumps(x, ensure_ascii=False))   # shared pieces must be named per node
    B.P, I = B.add_retry(B.add_wake(B.exit_first(B.name_subs(copy(B.P))))), copy(I)
    json.dump({n: {'action': 'DoNothing'} if d['key'] == B.WAKE else {'key': 4} for n, d in B.P.items() if d.get('action') == 'ClickKey'},
              open(os.path.join(adb, 'adb.json'), 'w', encoding='utf-8'), indent=2)
    for o in [*I['task'], *I['option'].values(), *[c for x in I['option'].values() for c in x.get('cases', [])]]:
        B.name_subs(o.get('pipeline_override', {}))
    json.dump(B.P, open(os.path.join(out, 'main.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    os.makedirs(os.path.join(ROOT, 'locales'), exist_ok=True)
    for k, d in LOC.items():
        json.dump(d, open(os.path.join(ROOT, f'locales/{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    json.dump(I, open(os.path.join(ROOT, 'interface.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

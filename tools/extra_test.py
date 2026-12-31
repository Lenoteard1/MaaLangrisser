"""Exercise v0.6 with recorded frames and a virtual controller only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import screenshot, Toolkit, Resource, Tasker, json
from maatest import Img

root = Path(__file__).resolve().parents[1]
frames = Path(sys.argv[1]) if len(sys.argv)>1 else Path('D:/AutoGame/MaaLangrisser/_dev/_rec')
bundle = root/'assets/resource/base'
nodes = json.loads((bundle/'pipeline/main.json').read_text(encoding='utf8'))
Toolkit.init_option(str(root/'.audit'))
res = Resource()
res.use_cpu()
if not res.post_bundle(str(bundle)).wait().succeeded:
    raise RuntimeError('Load failed')
ctl = Img()
ctl.img = screenshot(frames/'f_0024.jpg')
ctl.touch_down = lambda contact,x,y,pressure: ctl.click(x,y)
ctl.post_connection().wait()
t = Tasker()
if not t.bind(res,ctl):
    raise RuntimeError('Bind failed')
cases = [
    ('Arena',[24,243,245,249,243,24],'Arena_Settle'),
    ('Arena',[24,288,24],'Arena_NoTicket'),
    ('Summon',[24,300,306,318,329,330,306,24],'Summon_Swipe'),
    ('Summon',[24,336,24],'Summon_AlreadyDone'),
    ('Fate',[24,340,340,357,357,357,361,363,340,24],'Fate_Result1'),
]
failed = 0
for entry, ids, expected in cases:
    imgs = [screenshot(frames/f'f_{i:04d}.jpg') for i in ids]
    ctl.clicks.clear()
    ctl.screencap = lambda: imgs[min(len(ctl.clicks),len(imgs)-1)]
    ov = {n:dict(pre_delay=0,post_delay=0,timeout=0) for n in nodes}
    job = t.post_task(entry,ov).wait()
    path = [n.name for n in job.get().nodes if n.name]
    ok = job.succeeded and path[-1:] == ['Done_Main'] and path.count(expected)==1 and len(ctl.clicks)==len(ids)-1
    print(ok,expected,len(ctl.clicks),path)
    failed += not ok
sys.exit(int(bool(failed)))

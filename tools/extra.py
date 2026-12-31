"""Check v0.6 pages without spending attempts. Only menu navigation is enabled."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from connect import OUT, ROOT, connect, cv2
from maa.resource import Resource
from maa.tasker import Tasker

CHECKS = {'Arena': ['Arena_NoTicket','Arena_Challenge'],
          'Summon': ['Summon_AlreadyDone','Summon_Go','Task_InPage'],
          'Fate': ['Fate_Mode']}
OPEN = {'Arena':'Arena_Open','Fate':'Fate_Open','Summon':'Task_Open'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('pages',nargs='*')
    args = parser.parse_args()
    pages = args.pages or list(CHECKS)
    if any(p not in CHECKS for p in pages):
        parser.error('Use Arena, Summon or Fate')
    ctl,img = connect()
    if img.shape[:2] != (720,1401):
        raise SystemExit('请最大化游戏窗口')
    res = Resource()
    res.use_cpu()
    tasker = Tasker()
    if not res.post_bundle(str(ROOT/'assets/resource/base')).wait().succeeded or not tasker.bind(res,ctl):
        raise RuntimeError('资源或窗口连接失败')
    log = {}
    for section in pages:
        checks = CHECKS[section]
        ov = {k:dict(action='DoNothing',next=[],on_error=[],post_delay=0) for k in checks}
        menus = ['[JumpBack]Arena_Normal'] if section == 'Arena' else []
        ov['Inspect'] = dict(next=checks+menus+['[JumpBack]'+OPEN[section],'[JumpBack]'+section+'_World'],timeout=7000)
        job = tasker.post_task('Inspect',ov).wait()
        path = [n.name for n in job.get().nodes if n.name]
        log[section] = path
        img = ctl.post_screencap().wait().get()
        if img is not None:
            cv2.imencode('.png',img)[1].tofile(str(OUT/(section+'.png')))
        if job.succeeded and path[-1:] and path[-1] in checks:
            back = tasker.post_task('ReturnChecked',{'ReturnChecked':dict(next=[section+'_Back'],timeout=3500)}).wait()
            path.extend(n.name for n in back.get().nodes if n.name)
        print(section,path)
        (OUT/'extra-live.json').write_text(json.dumps(log,indent=2))
        if not path or path[-1] not in ('Done_Main','Mij_WorldDone'):
            return 1
    return 0


if __name__=='__main__':
    sys.exit(main())

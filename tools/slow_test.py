"""Check a 40-second server delay after a single summon using virtual input only."""
import argparse
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import Resource, Tasker, Toolkit, screenshot, np
from maatest import Img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', type=Path, default=Path('D:/AutoGame/MaaLangrisser/_dev/_rec'))
    ap.add_argument('--loading', type=Path)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = root / '.audit/slow-check'
    out.mkdir(parents=True, exist_ok=True)
    Toolkit.init_option(str(out))
    res = Resource()
    res.use_cpu()
    if not res.post_bundle(str(root / 'assets/resource/base')).wait().succeeded:
        raise RuntimeError('Resource load failed')
    page, result, home = [screenshot(args.frames/f'f_{i:04d}.jpg') for i in (306,330,24)]
    loading = screenshot(args.loading) if args.loading else np.zeros_like(page)
    ctl = Img()
    clicks = []

    def frame():
        if not clicks:
            return page
        if len(clicks) == 1:
            return result
        if time.monotonic() - clicks[1] < 40:
            return loading
        if clicks[-1] - clicks[1] < 40:
            return page
        return home

    def click(*_):
        clicks.append(time.monotonic())
        return True

    ctl.screencap = frame
    ctl.touch_down = ctl.click = click
    ctl.post_connection().wait()
    tasker = Tasker()
    if not tasker.bind(res, ctl):
        raise RuntimeError('Bind failed')
    job = tasker.post_task('TestEntry', {'TestEntry': {'next': ['Summon_Page'], 'timeout': 1000}}).wait()
    path = [n.name for n in job.get().nodes if n.name]
    elapsed = clicks[-1]-clicks[1] if len(clicks) >= 3 else 0
    print(path, len(clicks), round(elapsed, 2))
    return int(not (job.succeeded and 40 <= elapsed < 60 and path.count('Summon_OK') in (1, 2) and
                    [n for n in path if n != 'Summon_OK'] == [
        'TestEntry', 'Summon_Page', 'Summon_Back', 'Done_Main']))


if __name__ == '__main__':
    sys.exit(main())

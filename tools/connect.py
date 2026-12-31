"""Locate the Taiwan PC client and verify MaaFramework capture without sending input."""
from pathlib import Path
import cv2
from maa.controller import Win32Controller
from maa.define import MaaWin32ScreencapMethodEnum as Capture, MaaWin32InputMethodEnum as Input
from maa.toolkit import Toolkit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".audit"


def connect(mouse=Input.SendMessageWithCursorPos):
    OUT.mkdir(exist_ok=True)
    Toolkit.init_option(str(OUT))
    matches = [w for w in Toolkit.find_desktop_windows()
               if w.hwnd and w.class_name == "UnityWndClass" and w.window_name == "夢幻模擬戰"]
    if len(matches) != 1:
        raise SystemExit(f"找到 {len(matches)} 个台服游戏窗口，请保持一个游戏窗口打开。")
    for method in (Capture.FramePool, Capture.PrintWindow):
        try:
            ctl = Win32Controller(matches[0].hwnd, method, mouse, Input.SendMessage)
            if not ctl.post_connection().wait().succeeded:
                continue
            img = ctl.post_screencap().wait().get()
            if img is not None and img.size and img.std() > 5:
                print(method.name, img.shape)
                return ctl, img
        except RuntimeError as exc:
            print(method.name, exc)
    raise SystemExit("无法截图，请检查游戏窗口和运行权限。")


if __name__ == "__main__":
    controller, image = connect()
    cv2.imencode(".png", image)[1].tofile(str(OUT / "window.png"))

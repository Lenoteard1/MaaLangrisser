from maa.controller import CustomController


class Img(CustomController):
    def __init__(s): super().__init__(); s.img=None; s.clicks=[]
    def connect(s): return True
    def request_uuid(s): return "img"
    def start_app(s,i): return True
    def stop_app(s,i): return True
    def screencap(s): return s.img
    def click(s,x,y): s.clicks.append((x,y)); return True
    def swipe(s,*a): return True
    def touch_down(s,*a): return True
    def touch_move(s,*a): return True
    def touch_up(s,*a): return True
    def click_key(s,*a): return True
    def input_text(s,*a): return True
    def key_down(s,*a): return True
    def key_up(s,*a): return True

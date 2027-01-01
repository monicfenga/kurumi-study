# -*- coding: utf-8 -*-
"""胡桃的自习室 — Windows 桌面软件宿主（pywebview + WebView2）"""
import json
import io
import os
import sys
import base64
import re
import threading
import time
import urllib.request
import ctypes.wintypes as wt
import winreg

import webview

APP_NAME = 'kurumi-study'


def app_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def res_dir():
    if getattr(sys, 'frozen', False):
        return getattr(sys, '_MEIPASS', app_dir())
    return os.path.dirname(os.path.abspath(__file__))


STATE_FILE = os.path.join(app_dir(), '自习室存档.json')
CONFIG_FILE = os.path.join(app_dir(), '自习室配置.json')

DEFAULT_CONFIG = {
    'endpoint': '', 'model': 'kurumi', 'apiKey': '', 'dark': False,
    'systemPrompt': ('你是七濑胡桃（Menhera-chan），陪用户自习的少女。'
                     '回复口语化、简短（1~2句）、元气带点病娇和撒娇。'
                     '现在是自习场景，多鼓励学习、也催休息。不要提及自己是AI，不要长篇大论。'),
}

LOCAL_LINES = {
    'hello': ['你来啦！今天也一起加油♡', '哼，现在才来，罚你一个番茄钟！', '我在呢，书翻开没？'],
    'default': ['嗯嗯我在听…然后回去学习！', '现在问这个，番茄钟可不等人哦', '记下了记下了，先专注！'],
    'start': ['开始！这25分钟你的眼里只有学习！', '专注模式ON！我看着你呢♡', '冲！输了今晚不许睡！'],
    'focus_end': ['呼…完成一个！站起来动一动！', '厉害！休息5分钟，不许刷短视频！', '这个番茄归你了，喝水去！'],
    'break_end': ['休息结束！回到椅子上！', '玩够了吧？继续！', '新的一轮，冲鸭！'],
    'checkin': ['打卡✓ 一天都没落下，真行！', '又坚持了一天…你发光诶', '盖章！这个月要集满哦！'],
    'late': ['凌晨了…学这么狠，我会心疼的（真的）', '现在睡，明天我陪你早起', '熬夜学习扣分！好感度-1！'],
    'morning': ['早上好！早晨的大脑是你的了', '早安～先喝水，再开战'],
    'noon': ['中午好…午饭吃了没？不吃不许学', '吃饱了才转得动脑子！'],
    'evening': ['晚上好！今天还剩几个番茄？', '晚自习时间到！手机给我交出来！'],
}

import random
import re

REPLY_TABLE = [
    (r'(你好|哈喽|hello|hi|在吗)', 'hello'),
    (r'(早安|早上好)', 'morning'),
    (r'(中午|午饭|吃饭)', 'noon'),
    (r'(晚上|晚自习)', 'evening'),
    (r'(晚安|睡了|睡觉)', 'late'),
    (r'(打卡)', 'checkin'),
]


class Api:
    def __init__(self):
        self._win = None
        self.cfg = {**DEFAULT_CONFIG, **self._read(CONFIG_FILE, {})}

    @staticmethod
    def _read(path, fb):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return fb

    @staticmethod
    def _write(path, obj):
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(obj, f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def load_state(self):
        return self._read(STATE_FILE, {})

    def save_state(self, data):
        self._write(STATE_FILE, data if isinstance(data, dict) else json.loads(data))
        return True

    def load_config(self):
        return self.cfg

    def save_config(self, cfg):
        self.cfg = {**DEFAULT_CONFIG, **(cfg if isinstance(cfg, dict) else json.loads(cfg))}
        self._write(CONFIG_FILE, self.cfg)
        return True

    def get_autostart(self):
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r'Software\Microsoft\Windows\CurrentVersion\Run')
            winreg.QueryValueEx(k, APP_NAME)
            winreg.CloseKey(k)
            return True
        except Exception:
            return False

    def set_autostart(self, enable):
        exe = sys.executable if not getattr(sys, 'frozen', False) else sys.executable
        try:
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r'Software\Microsoft\Windows\CurrentVersion\Run',
                               0, winreg.KEY_SET_VALUE)
            if enable:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, f'"{exe}"')
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(k)
            return True
        except Exception:
            return False

    def reset_data(self):
        try:
            if os.path.exists(STATE_FILE):
                os.remove(STATE_FILE)
            return True
        except Exception:
            return False

    def open_folder(self):
        try:
            os.startfile(app_dir())
        except Exception:
            pass

    def save_share_image(self, data_url):
        """把分享图 dataURL 写进用户「下载」文件夹，返回保存路径（失败返回 ''）。"""
        try:
            m = re.match(r'^data:image/png;base64,(.+)$', (data_url or '').strip())
            if not m:
                return ''
            raw = base64.b64decode(m.group(1))
            dl = os.path.join(os.path.expanduser('~'), 'Downloads')
            if not os.path.isdir(dl):
                dl = os.path.join(os.path.expanduser('~'), 'Pictures')
            if not os.path.isdir(dl):
                dl = app_dir()
            base = os.path.join(dl, '我和胡桃的自习室_' + time.strftime('%Y-%m-%d'))
            path = base + '.png'
            i = 1
            while os.path.exists(path):
                path = '%s_%d.png' % (base, i)
                i += 1
            with open(path, 'wb') as f:
                f.write(raw)
            return path
        except Exception:
            return ''

    def face_data(self, name):
        """把贴纸读成 data URL：file:// 图片直接画进 canvas 会被判跨源污染，toDataURL 会抛错。"""
        try:
            fn = os.path.basename(str(name))
            if not fn.lower().endswith('.png'):
                return ''
            d = os.path.join(res_dir(), 'assets', 'stickers')
            if not os.path.isdir(d):
                d = self.res_base()[len('file:///'):].rstrip('/')
            with open(os.path.join(d, fn), 'rb') as f:
                return 'data:image/png;base64,' + base64.b64encode(f.read()).decode('ascii')
        except Exception:
            return ''

    def res_base(self):
        """贴纸资源目录的 file:// 前缀（打包后指向解包目录）。"""
        d = os.path.join(res_dir(), 'assets', 'stickers')
        if not os.path.isdir(d):
            d = os.path.join(os.path.dirname(res_dir()), 'assets', 'stickers')
        return 'file:///' + d.replace('\\', '/') + '/'

    def faces(self):
        d = os.path.dirname(self.res_base().replace('file:///', ''))
        try:
            files = sorted(f for f in os.listdir(os.path.join(
                res_dir(), 'assets', 'stickers'))
                if f.lower().endswith('.png'))
            return files
        except Exception:
            try:
                base = self.res_base()[len('file:///'):].rstrip('/')
                return sorted(f for f in os.listdir(base)
                              if f.lower().endswith('.png'))
            except Exception:
                return []

    _top = False

    def set_top(self):
        try:
            self._top = not self._top
            self._win.on_top = self._top
            return self._top
        except Exception:
            return False


    # ---- 窗口控制：拖动 / 系统菜单 / 最小化 ----
    def _hwnd(self):
        try:
            n=self._win.native.Handle
            try: return int(n.ToInt64())
            except Exception: return int(n)
        except Exception:
            try:
                import ctypes
                u=ctypes.windll.user32
                return int(u.FindWindowW(None,'胡桃的自习室'))
            except Exception:
                return 0

    _dragging=False

    def start_drag(self):
        if self._dragging:return
        self._dragging=True
        threading.Thread(target=self._drag_loop,daemon=True).start()

    def stop_drag(self):
        self._dragging=False

    def _drag_loop(self):
        import ctypes
        u=ctypes.windll.user32
        h=self._hwnd()
        if not h:
            self._dragging=False;return
        class PT(ctypes.Structure):
            _fields_=[('x',ctypes.c_long),('y',ctypes.c_long)]
        pt=PT(); u.GetCursorPos(ctypes.byref(pt))
        ox,oy=pt.x,pt.y
        while self._dragging:
            if not (u.GetAsyncKeyState(0x01) & 0x8000):
                self._dragging=False;break
            u.GetCursorPos(ctypes.byref(pt))
            dx,dy=pt.x-ox,pt.y-oy
            if dx or dy:
                r=wt.RECT(); u.GetWindowRect(h,ctypes.byref(r))
                u.SetWindowPos(h,0,r.left+dx,r.top+dy,0,0,0x0001|0x0004)
                ox,oy=pt.x,pt.y
            time.sleep(.008)

    def _track_menu(self):
        import ctypes
        import ctypes.wintypes as wt2
        u=ctypes.windll.user32
        h=self._hwnd()
        if not h:return
        style=u.GetWindowLongW(h,-16)
        if not (style & 0x00080000):  # 补 WS_SYSMENU，保持无边框
            u.SetWindowLongW(h,-16,style|0x00080000)
        u.SetForegroundWindow(h)
        hm=u.GetSystemMenu(h,False)
        if not hm:return
        p=wt2.POINT()
        u.GetCursorPos(ctypes.byref(p))
        # TPM_RETURNCMD(0x0100)|TPM_RIGHTBUTTON(0x0002)
        cmd=u.TrackPopupMenu(hm,0x0100|0x0002,p.x,p.y,0,h,0)
        if cmd:
            u.PostMessageW(h,0x0112,cmd,0)  # WM_SYSCOMMAND

    def sys_menu(self):
        def show():
            try:
                from System import Action
                self._win.native.Invoke(Action(self._track_menu))
            except Exception:
                try:
                    self._track_menu()
                except Exception:
                    pass
        threading.Thread(target=show,daemon=True).start()

    def install_kbd_hook(self):
        import ctypes
        def run():
            try:
                from ctypes import wintypes as wt2
                u=ctypes.windll.user32
                u.SetWindowsHookExW.restype=wt2.HHOOK
                u.GetMessageW.restype=ctypes.c_int
                u.CallNextHookEx.restype=ctypes.c_long
                u.SetWindowsHookExW.argtypes=[ctypes.c_int,ctypes.c_void_p,wt2.HINSTANCE,wt2.DWORD]
                class KBDSTRUCT(ctypes.Structure):
                    _fields_=[('vkCode',wt2.DWORD),('scanCode',wt2.DWORD),
                              ('flags',wt2.DWORD),('time',wt2.DWORD),('dwExtraInfo',ctypes.c_void_p)]
                PKBD=ctypes.POINTER(KBDSTRUCT)
                PROC=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_int,wt2.WPARAM,PKBD)
                alt=[False]
                def cb(code,wparam,lpkbd):
                    try:
                        if code==HC_ACTION:
                            k=lpkbd.contents
                            up=bool(k.flags & 0x80)  # LLKHF_UP 在 flags 里，不在 wparam
                            if k.vkCode in (0x12,0xA4,0xA5):
                                alt[0]=not up
                            elif k.vkCode==0x20 and not up and alt[0]:
                                h=self._hwnd()
                                fg=u.GetForegroundWindow()
                                root=u.GetAncestor(fg,2) if fg else 0
                                if h and (fg==h or root==h):
                                    self.sys_menu()
                                    return 1
                    except Exception:
                        pass
                    return u.CallNextHookEx(0,code,wparam,lpkbd)
                HC_ACTION=0
                proc=PROC(cb)
                self._kbd_proc=proc
                u.SetWindowsHookExW(13,proc,0,0)
                msg=wt2.MSG()
                while u.GetMessageW(ctypes.byref(msg),0,0,0)>0:
                    u.TranslateMessage(ctypes.byref(msg))
                    u.DispatchMessageW(ctypes.byref(msg))
            except Exception:
                pass
        threading.Thread(target=run,daemon=True).start()

    def minimize(self):
        try:
            self._win.minimize()
        except Exception:
            pass

    def quit(self):
        # 正常退出：webview.start() 会随之返回，由 main() 收尾后再结束进程，
        # 让 PyInstaller bootloader 能清理 _MEI 临时目录（不再弹 Warning）。
        try:
            self._win.destroy()
        except Exception:
            pass

    def chat(self, text, ctx_json):
        threading.Thread(target=self._chat_bg, args=(text, ctx_json), daemon=True).start()
        return True

    def _chat_bg(self, text, ctx_json):
        try:
            ctx = json.loads(ctx_json) if isinstance(ctx_json, str) else (ctx_json or {})
        except Exception:
            ctx = {}
        reply = None
        if self.cfg.get('endpoint'):
            try:
                msgs = [{'role': 'system', 'content': self.cfg['systemPrompt'] +
                         f"\n当前时间：{time.strftime('%Y-%m-%d %H:%M')}。"
                         f"相处 {ctx.get('days', 0) + 1} 天，好感 {ctx.get('aff', 0)}/100，"
                         f"今天完成 {ctx.get('todayPomos', 0)} 个番茄钟。"}]
                for m in (ctx.get('history') or [])[-12:]:
                    msgs.append({'role': m['role'], 'content': m['content']})
                msgs.append({'role': 'user', 'content': text})
                body = json.dumps({'model': self.cfg.get('model') or 'default',
                                   'messages': msgs, 'stream': False}).encode('utf-8')
                req = urllib.request.Request(self.cfg['endpoint'], data=body,
                                             headers={'Content-Type': 'application/json'})
                if self.cfg.get('apiKey'):
                    req.add_header('Authorization', 'Bearer ' + self.cfg['apiKey'])
                with urllib.request.urlopen(req, timeout=45) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                reply = data['choices'][0]['message']['content'].strip()[:200]
            except Exception as e:
                reply = None
                err = str(e)[:40]
        if not reply:
            for pat, key in REPLY_TABLE:
                if re.search(pat, text, flags=re.I):
                    reply = random.choice(LOCAL_LINES[key])
                    break
            else:
                h = time.localtime().tm_hour
                if h >= 23 or h < 5:
                    reply = random.choice(LOCAL_LINES['late'])
                else:
                    reply = random.choice(LOCAL_LINES['default'])
        js = 'window.onKurumiReply && window.onKurumiReply(%s)' % json.dumps(reply, ensure_ascii=False)
        try:
            self._win.evaluate_js(js)
        except Exception:
            pass


def _kill_webview_tree(timeout=6.0):
    """结束本进程派生的所有 msedgewebview2 子进程并等待其退出。

    WebView2 的浏览器进程若还活着，会锁住 PyInstaller 的 _MEI 解包目录，
    导致退出时弹「Failed to remove temporary directory」Warning。
    """
    import ctypes
    TH32CS_SNAPPROCESS = 0x2
    PROCESS_TERMINATE = 0x0001
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259

    class PE(ctypes.Structure):
        _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong),
                    ('th32ProcessID', ctypes.c_ulong), ('cntHeap', ctypes.c_ulong),
                    ('th32ModuleID', ctypes.c_ulong), ('cntThreads', ctypes.c_ulong),
                    ('th32ParentProcessID', ctypes.c_ulong), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', ctypes.c_ulong), ('szExeFile', ctypes.c_char * 260)]

    k32 = ctypes.windll.kernel32
    me = os.getpid()

    def snapshot():
        procs = {}
        snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not snap:
            return procs
        pe = PE()
        pe.dwSize = ctypes.sizeof(PE)
        ok = k32.Process32First(snap, ctypes.byref(pe))
        while ok:
            procs[pe.th32ProcessID] = (pe.th32ParentProcessID,
                                       pe.szExeFile.decode(errors='ignore').lower())
            ok = k32.Process32Next(snap, ctypes.byref(pe))
        k32.CloseHandle(snap)
        return procs

    def descendants(procs):
        found, frontier = set(), [me]
        while frontier:
            cur = frontier.pop()
            for pid, (ppid, name) in procs.items():
                if ppid == cur and pid not in found:
                    found.add(pid)
                    frontier.append(pid)
        return {pid for pid in found
                if procs[pid][1] == 'msedgewebview2.exe'}

    targets = descendants(snapshot())
    if not targets:
        return
    for pid in targets:
        h = k32.OpenProcess(PROCESS_TERMINATE, False, pid)
        if h:
            k32.TerminateProcess(h, 1)
            k32.CloseHandle(h)
    deadline = time.time() + timeout
    while targets and time.time() < deadline:
        alive = set()
        procs = snapshot()
        for pid in targets:
            if pid in procs:
                h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
                if h:
                    code = ctypes.c_ulong()
                    if k32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value == STILL_ACTIVE:
                        alive.add(pid)
                    k32.CloseHandle(h)
        targets = alive
        if targets:
            time.sleep(0.1)


def cleanup_meipass():
    try:
        p=os.path.join(app_dir(),'.kurumi_meipass')
        if os.path.exists(p):
            old=io.open(p,encoding='utf-8').read().strip()
            os.remove(p)
            if old and '_MEI' in old and os.path.isdir(old):
                import shutil
                shutil.rmtree(old,ignore_errors=True)
    except Exception:
        pass

def main():
    cleanup_meipass()
    api = Api()
    html_path = os.path.join(res_dir(), 'study.html')
    url = 'file:///' + html_path.replace('\\', '/')
    w = webview.create_window(
        '胡桃的自习室', url=url, js_api=api,
        width=460, height=780, min_size=(420, 640),
        frameless=True, easy_drag=False, on_top=False,
        background_color='#FDF3F5', text_select=True)
    api._win = w
    api.install_kbd_hook()
    webview.start(debug=False)
    # 窗口关闭后：确保 WebView2 子进程全部退出，再交还 bootloader 清理 _MEI
    _kill_webview_tree()


if __name__ == '__main__':
    main()

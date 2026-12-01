import json, os, re, socket, subprocess, sys, threading, tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
SRV = HERE if os.path.exists(os.path.join(HERE, 'deskflow-core.exe')) else os.path.join(HERE, 'deskflow-core')
INI = os.path.join(HERE, 'deskflow-settings.ini')
CONF = os.path.join(HERE, 'deskflow-server.conf')
NAME = 'WindowsPC'
EDGES = {'up': ('上', 'down'), 'down': ('下', 'up'), 'left': ('左', 'right'), 'right': ('右', 'left')}
NOWIN = 0x08000000
TRUST = os.path.join(HERE, 'trusted.json')

BG = '#F1F3F5'
CARD = '#FFFFFF'
TXT = '#182431'
MUTED = '#8A94A0'
ACCENT = '#0A59F7'
SOFT = '#E8EFFE'
ROW = '#F5F7FA'
DANGER = '#E84026'
DSOFT = '#FDE9E6'
OK = '#64BB5C'
FONT = 'Microsoft YaHei UI'


def load_trust():
    try:
        with open(TRUST, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_trust(d):
    with open(TRUST, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


core = None
gw = None
stop = threading.Event()


def current_edge():
    try:
        with open(CONF, encoding='utf-8') as f:
            m = re.search(r'WindowsPC:\s*\n\s*(up|down|left|right)\s*=\s*HarmonyPC', f.read().replace('\r', ''))
            if m:
                return m.group(1)
    except Exception:
        pass
    return 'down'


def write_conf(edge):
    opp = EDGES[edge][1]
    text = '\r\n'.join([
        'section: screens', '\tWindowsPC:', '\tHarmonyPC:', 'end', '',
        'section: links', '\tWindowsPC:', '\t\t%s = HarmonyPC' % edge, '\tHarmonyPC:', '\t\t%s = WindowsPC' % opp, 'end', '',
        'section: options', '\tclipboardSharing = true', '\trelativeMouseMoves = false', 'end', ''])
    for d in {SRV, HERE}:
        with open(os.path.join(d, 'deskflow-server.conf'), 'w', encoding='utf-8', newline='') as f:
            f.write(text)


def start_core():
    global core
    stop_core()
    core = subprocess.Popen([os.path.join(SRV, 'deskflow-core.exe'), 'server', '-s', INI], cwd=SRV, creationflags=NOWIN)


def stop_core():
    global core
    if core and core.poll() is None:
        core.kill()
    core = None


def broadcast():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    msg = ('DFDISC1|%s|24800' % NAME).encode()
    while not stop.is_set():
        try:
            s.sendto(msg, ('255.255.255.255', 24801))
        except OSError:
            pass
        stop.wait(2)


def rrect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class Card(tk.Canvas):
    def __init__(self, parent, h, title):
        super().__init__(parent, width=420, height=h, bg=BG, highlightthickness=0)
        rrect(self, 1, 1, 419, h - 1, 24, fill=CARD, outline=CARD)
        self.create_text(22, 24, text=title, anchor='w', fill=MUTED, font=(FONT, 9))


class Pill(tk.Canvas):
    def __init__(self, parent, w, h, text, cmd, bg, fg, hover, font=(FONT, 10, 'bold'), under=CARD):
        super().__init__(parent, width=w, height=h, bg=under, highlightthickness=0, cursor='hand2')
        self.w, self.h, self.cmd, self.fg, self.font, self.text = w, h, cmd, fg, font, text
        self.bg, self.hover = bg, hover
        self.bind('<Button-1>', lambda e: cmd())
        self.bind('<Enter>', lambda e: self.draw(self.hover))
        self.bind('<Leave>', lambda e: self.draw(self.bg))
        self.draw(bg)

    def draw(self, color):
        self.delete('all')
        rrect(self, 1, 1, self.w - 1, self.h - 1, self.h // 2, fill=color, outline=color)
        self.create_text(self.w // 2, self.h // 2, text=self.text, fill=self.fg, font=self.font)

    def set(self, bg, fg, hover):
        self.bg, self.fg, self.hover = bg, fg, hover
        self.draw(bg)


def main():
    global gw
    root = tk.Tk()
    root.title('键鼠共享 · 服务端')
    root.geometry('460x700')
    root.resizable(False, False)
    root.configure(bg=BG)

    tk.Label(root, text='键鼠共享', bg=BG, fg=TXT, font=(FONT, 20, 'bold')).pack(anchor='w', padx=20, pady=(22, 0))
    tk.Label(root, text='Windows 11 → HarmonyOS · 局域网安全连接', bg=BG, fg=MUTED, font=(FONT, 9)).pack(anchor='w', padx=20, pady=(2, 8))

    code = tk.StringVar(value='------')
    status = tk.StringVar(value='服务运行中')

    c1 = Card(root, 110, '配对码（首次连接时在鸿蒙端输入）')
    c1.pack(pady=(6, 0))
    codeLabel = tk.Label(root, textvariable=code, bg=CARD, fg=ACCENT, font=('Consolas', 30, 'bold'))
    c1.create_window(22, 70, window=codeLabel, anchor='w')

    c2 = Card(root, 120, '穿越边缘（鸿蒙设备位于主机桌面的哪一侧）')
    c2.pack(pady=(12, 0))
    btns = {}
    sel = {'edge': current_edge()}

    def paint():
        for k, b in btns.items():
            if k == sel['edge']:
                b.set(ACCENT, 'white', '#0847C4')
            else:
                b.set(SOFT, ACCENT, '#D4E1FD')

    def pick(e):
        sel['edge'] = e
        paint()
        write_conf(e)
        start_core()
        status.set('已切换穿越边缘：' + EDGES[e][0] + '（核心已重启）')

    for i, e in enumerate(EDGES):
        b = Pill(c2, 88, 44, EDGES[e][0], lambda e=e: pick(e), SOFT, ACCENT, '#D4E1FD', font=(FONT, 12, 'bold'))
        c2.create_window(22 + i * 96, 76, window=b, anchor='w')
        btns[e] = b
    paint()

    c3 = Card(root, 300, '已信任设备')
    c3.pack(pady=(12, 0))
    keys = []
    state = {'sel': None}
    rows = []

    def choose(i):
        state['sel'] = i
        for j, (cv, _) in enumerate(rows):
            cv.itemconfigure('bg', fill=SOFT if j == i else ROW, outline=SOFT if j == i else ROW)

    def refresh():
        for cv, _ in rows:
            cv.destroy()
        rows.clear()
        keys.clear()
        state['sel'] = None
        for k, v in load_trust().items():
            i = len(keys)
            keys.append(k)
            cv = tk.Canvas(c3, width=376, height=46, bg=CARD, highlightthickness=0, cursor='hand2')
            rrect(cv, 1, 1, 375, 45, 16, fill=ROW, outline=ROW, tags='bg')
            cv.create_text(16, 16, anchor='w', text=v.get('name', '?'), fill=TXT, font=(FONT, 10, 'bold'))
            cv.create_text(16, 33, anchor='w', text='%s · %s…' % (v.get('ip', '?'), k[:8]), fill=MUTED, font=(FONT, 8))
            cv.bind('<Button-1>', lambda e, i=i: choose(i))
            c3.create_window(22, 56 + i * 52, window=cv, anchor='nw')
            rows.append((cv, k))

    def revoke():
        i = state['sel']
        if i is None:
            status.set('请先点选要撤销的设备')
            return
        d = load_trust()
        d.pop(keys[i], None)
        save_trust(d)
        refresh()
        status.set('已撤销，该设备下次连接将被拒绝')

    Pill(c3, 96, 38, '撤销选中', revoke, DSOFT, DANGER, '#F8D2CC', font=(FONT, 9, 'bold')).place(x=302, y=250)
    Pill(c3, 76, 38, '刷新', refresh, SOFT, ACCENT, '#D4E1FD', font=(FONT, 9, 'bold')).place(x=216, y=250)
    refresh()

    foot = tk.Frame(root, bg=BG)
    foot.pack(fill='x', padx=24, pady=14)
    tk.Label(foot, text='●', fg=OK, bg=BG, font=(FONT, 10)).pack(side='left')
    tk.Label(foot, textvariable=status, fg=MUTED, bg=BG, font=(FONT, 9)).pack(side='left', padx=6)

    gw = subprocess.Popen([sys.executable, '-u', os.path.join(HERE, 'gateway.py')], cwd=HERE,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=NOWIN)

    def reader():
        for line in gw.stdout:
            line = line.strip()
            if line.startswith('PAIR CODE:'):
                v = line.split(':', 1)[1].strip()
                root.after(0, lambda v=v: code.set(v[:3] + ' ' + v[3:]))
            elif line.startswith('paired'):
                root.after(0, lambda l=line: (status.set(l), refresh()))

    threading.Thread(target=reader, daemon=True).start()
    threading.Thread(target=broadcast, daemon=True).start()
    if not os.path.exists(CONF):
        write_conf(sel['edge'])
    start_core()

    def on_close():
        stop.set()
        stop_core()
        if gw and gw.poll() is None:
            gw.kill()
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', on_close)
    root.mainloop()


main()

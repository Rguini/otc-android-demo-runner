#!/usr/bin/env python3
"""Tiny uiautomator driver (adb only). Usage from demo.py."""
import subprocess, time, re, os, sys, xml.etree.ElementTree as ET
OUT = os.environ.get('OUT_DIR', 'out'); os.makedirs(OUT + '/shots', exist_ok=True)
PKG = 'com.guiniproductions.onetapcrew'
_n = [0]
def adb(*a, check=False, timeout=60):
    r = subprocess.run(['adb', *a], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode: raise RuntimeError(r.stderr)
    return r.stdout
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def shot(name):
    _n[0] += 1
    p = f'{OUT}/shots/{_n[0]:02d}-{name}.png'
    with open(p, 'wb') as f: f.write(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True, timeout=60).stdout)
def dump():
    for _ in range(3):
        adb('shell', 'uiautomator', 'dump', '/sdcard/w.xml')
        x = adb('exec-out', 'cat', '/sdcard/w.xml')
        if '<hierarchy' in x:
            try: return ET.fromstring(x[x.index('<hierarchy'):])
            except ET.ParseError: pass
        time.sleep(1)
    return None
def nodes():
    root = dump(); out = []
    if root is None: return out
    for n in root.iter('node'):
        b = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', n.get('bounds', ''))
        if not b: continue
        x1, y1, x2, y2 = map(int, b.groups())
        out.append(dict(text=n.get('text', ''), desc=n.get('content-desc', ''), rid=n.get('resource-id', ''), cls=n.get('class', ''), pkg=n.get('package', ''), clickable=n.get('clickable') == 'true', box=(x1, y1, x2, y2), cx=(x1 + x2) // 2, cy=(y1 + y2) // 2))
    return out
def labels(ns=None):
    ns = ns if ns is not None else nodes()
    return [(n['text'] or n['desc']) for n in ns if (n['text'] or n['desc'])]
def find(sub, ns=None, exact=False, pkg=None):
    sub = sub.lower()
    for n in (ns if ns is not None else nodes()):
        if pkg and n['pkg'] != pkg: continue
        for v in (n['text'], n['desc']):
            if v and ((v.lower() == sub) if exact else (sub in v.lower())): return n
    return None
def wait_for(sub, timeout=45, exact=False, pkg=None):
    end = time.time() + timeout
    while time.time() < end:
        n = find(sub, exact=exact, pkg=pkg)
        if n: return n
        time.sleep(1.5)
    return None
def tap(n): adb('shell', 'input', 'tap', str(n['cx']), str(n['cy']))
def tap_text(sub, timeout=45, exact=False, pkg=None):
    n = wait_for(sub, timeout, exact, pkg)
    if not n:
        log('NOT FOUND:', sub, '| visible:', labels()[:40]); shot('missing-' + re.sub(r'\W+', '_', sub)[:20]); return False
    log('tap', repr(sub), 'at', n['cx'], n['cy']); tap(n); time.sleep(1.2); return True
def type_text(s): adb('shell', 'input', 'text', s)
def key(k): adb('shell', 'input', 'keyevent', k)
def swipe_up(): adb('shell', 'input', 'swipe', '540', '1500', '540', '600', '400')
def edit_fields(): return [n for n in nodes() if n['cls'].endswith('EditText')]
def shade_open():
    adb('shell', 'cmd', 'statusbar', 'expand-notifications'); time.sleep(2.5)
def shade_close():
    adb('shell', 'cmd', 'statusbar', 'collapse'); time.sleep(1.5)
def launch():
    adb('shell', 'monkey', '-p', PKG, '-c', 'android.intent.category.LAUNCHER', '1'); time.sleep(3)
def home(): key('KEYCODE_HOME'); time.sleep(1.5)

def swipe_down(): adb("shell", "input", "swipe", "540", "600", "540", "1500", "400")

#!/usr/bin/env python3
import os, sys, time, subprocess, json, re
sys.path.insert(0, os.path.dirname(__file__))
from ui import *
mode = sys.argv[1] if len(sys.argv) > 1 else 'discover'
EMAIL = os.environ['OTC_PRO_EMAIL']; PW = os.environ['OTC_PRO_PW']
JOB = [None]
rec = [None]

def prep():
    for p in ('ACCESS_FINE_LOCATION', 'ACCESS_COARSE_LOCATION', 'POST_NOTIFICATIONS'):
        adb('shell', 'pm', 'grant', PKG, 'android.permission.' + p)
    geo(-80.2500, 25.8000)
    log('permissions granted, emulator location set')

def geo(lng, lat): adb('emu', 'geo', 'fix', str(lng), str(lat))

def api(*a):
    r = subprocess.run(['node', 'scripts/api.mjs', *a], capture_output=True, text=True, timeout=240)
    return (r.stdout + r.stderr).strip()

def show(tag):
    ns = nodes(); log('SCREEN', tag, [l for l in labels(ns) if l][:70]); shot(tag); return ns

def dismiss_extras(max_loops=8):
    for _ in range(max_loops):
        ns = nodes()
        if len(edit_fields(ns) if False else [n for n in ns if n['cls'].endswith('EditText')]) >= 2: return True
        done = False
        for rid in ('benefits-tour-skip', 'benefits-tour-done'):
            n = next((n for n in ns if rid in n['rid']), None)
            if n: log('dismiss', rid); tap(n); time.sleep(1.5); done = True; break
        if done: continue
        for w in ('Skip', 'Not now', 'Maybe later', 'Close', 'Done', 'Got it', 'Allow', 'While using the app'):
            n = find(w, ns, exact=True)
            if n: log('dismiss', w); tap(n); time.sleep(1.5); done = True; break
        if done: continue
        n = find('Sign in', ns, exact=True)
        if n: tap(n); time.sleep(1.5)
        time.sleep(2)
    return False

def sign_in():
    launch(); time.sleep(8)
    show('launch')
    if not dismiss_extras(): show('no-fields'); return False
    ns = nodes(); eds = [n for n in ns if n['cls'].endswith('EditText')]
    tap(eds[0]); time.sleep(0.5); type_text(EMAIL); time.sleep(0.5)
    ns = nodes(); eds = [n for n in ns if n['cls'].endswith('EditText')]
    tap(eds[1]); time.sleep(0.5); type_text(PW); time.sleep(0.5)
    key('KEYCODE_BACK'); time.sleep(1)
    ns = nodes(); btns = [n for n in ns if (n['text'] or n['desc']).lower() == 'sign in']
    if not btns: show('no-signin-btn'); return False
    tap(max(btns, key=lambda n: n['cy'])); log('tapped sign in'); time.sleep(8)
    ns = show('after-signin')
    return not [n for n in ns if n['cls'].endswith('EditText')]

def start_rec():
    rec[0] = subprocess.Popen(['adb', 'shell', 'screenrecord', '--size', '720x1560', '--bit-rate', '3500000', '--time-limit', '175', '/sdcard/demo.mp4'])
    time.sleep(2); log('recording started')

def stop_rec():
    adb('shell', 'pkill', '-2', 'screenrecord'); time.sleep(3)
    if rec[0]:
        try: rec[0].wait(timeout=20)
        except Exception: pass
    adb('pull', '/sdcard/demo.mp4', OUT + '/demo.mp4'); log('recording pulled')

def notif_present():
    shade_open(); ns = nodes(); shot('shade')
    hit = [n for n in ns if 'on the way' in (n['text'] + n['desc']).lower() and 'onetapcrew' in (n['text'] + n['desc']).lower()]
    log('SHADE', [l for l in labels(ns) if l][:30]); shade_close()
    return bool(hit)

def flow():
    if not sign_in(): raise SystemExit('sign-in failed')
    out = api('setup'); log('setup:', re.sub(r'[A-Za-z0-9_-]{30,}', '***', out)[-200:])
    m = re.search(r'JOB_ID=(\S+)', out)
    if not m: raise SystemExit('no job created')
    JOB[0] = m.group(1)
    # wait for the picked job to appear
    n = None
    for _ in range(20):
        n = find('Repair a loose cabinet door') or find('picked')
        if n: break
        swipe_down(); time.sleep(4)
    show('home-with-job')
    if not n: raise SystemExit('job did not appear for the pro')
    start_rec(); time.sleep(2)
    tap(n); time.sleep(3); show('job-picked')
    if not tap_text('Accept &', 20): raise SystemExit('no accept button')
    time.sleep(2); ns = show('accept-sheet')
    for w in ('Just me', 'Me only', 'Accept', 'Confirm', 'Continue', 'Done'):
        cand = [n for n in ns if (n['text'] or n['desc']).lower().startswith(w.lower()) and n['cy'] > 600]
        if cand: log('sheet tap', w); tap(max(cand, key=lambda n: n['cy'])); time.sleep(3); break
    ns = show('after-accept')
    if not tap_text("I'm on my way", 25): raise SystemExit('no on-my-way button')
    time.sleep(4); show('on-the-way')
    for w in ('Allow', 'While using the app', 'OK', 'Continue'):
        n = find(w, exact=True)
        if n and n['pkg'] != PKG: tap(n)
    time.sleep(3)
    ok1 = notif_present(); log('NOTIFICATION_WHILE_OPEN', ok1)
    home(); show('home-screen')
    pts = [(-80.2450, 25.7950), (-80.2400, 25.7900), (-80.2300, 25.7820), (-80.2100, 25.7700)]
    for i, (lng, lat) in enumerate(pts):
        geo(lng, lat); time.sleep(7); log('TRACK', api('track', JOB[0]))
        if i == 1: ok2 = notif_present(); log('NOTIFICATION_WHILE_CLOSED', ok2)
    geo(-80.1918, 25.7617); time.sleep(6); log('TRACK', api('track', JOB[0]))
    launch(); time.sleep(4); show('reopened')
    if not tap_text("I've arrived", 25): raise SystemExit('no arrived button')
    time.sleep(2); show('after-arrived-tap')
    for w in ('Yes', 'Confirm', 'OK'):
        n = find(w, exact=True)
        if n and n['pkg'] == PKG: tap(n); time.sleep(2); break
    time.sleep(6)
    log('TRACK', api('track', JOB[0]))
    ok3 = notif_present(); log('NOTIFICATION_AFTER_ARRIVED', ok3)
    time.sleep(2)
    stop_rec()
    log('RESULT', json.dumps({'open': ok1, 'closed': ok2, 'after_arrived_still_shown': ok3}))

def cleanup():
    try:
        if JOB[0]: log('cancel', api('cancel', JOB[0]))
        log(api('offline'))
    except Exception as e: log('cleanup error', type(e).__name__)

if mode == 'discover':
    prep()
    try:
        ok = sign_in(); log('SIGNED_IN', ok)
        if ok:
            time.sleep(3); show('pro-home')
    finally:
        cleanup()
    sys.exit(0)
prep()
try:
    flow()
except SystemExit as e:
    log('FAILED:', e); shot('failed'); show('failed-screen')
    try: stop_rec()
    except Exception: pass
    cleanup(); sys.exit(1)
except Exception as e:
    log('ERROR', type(e).__name__, str(e)[:200]); shot('error')
    try: stop_rec()
    except Exception: pass
    cleanup(); sys.exit(1)
cleanup()

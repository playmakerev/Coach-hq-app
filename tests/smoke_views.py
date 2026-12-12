"""Smoke test: every main screen renders without page errors on the current build (fictional team). Run: python3 tests/smoke_views.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright
VIEWS = ['home','team','roster','games','game-detail','courtside-sheet','lineups','schedule','stats','awards','rankings','scouting','playbook','development','coaching','practice','practice-history','practice-review','drills','evidence','assistant','season-report','activity','more','player']
bad = []
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280):
        ctx, pg, errs, t = boot(br, w, lambda t: payload(t, plans=[plan('plan-1', t, 'x', [('Five-Spot Shooting', None, 8)])]), height=800)
        for v in VIEWS:
            n = len(errs)
            if v == 'player': pg.evaluate("(()=>{selectedPlayerId='h0';selectedJersey=null;navigate('player')})()")
            else: pg.evaluate(f"navigate('{v}')")
            pg.wait_for_timeout(250)
            txt = pg.inner_text('body')
            if len(errs) > n or len(txt.strip()) < 40: bad.append((w, v, errs[n:][:2], len(txt)))
        ctx.close()
    br.close()
for b in bad: print('FAIL', b)
print(f'{2*len(VIEWS)-len(bad)}/{2*len(VIEWS)} screens rendered without errors'); sys.exit(1 if bad else 0)

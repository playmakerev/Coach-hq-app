"""Coach HQ 5.6 'Compared with earlier practices' (fictional "Test Hawks"): two practices of Five-Spot and Free Throws.
Weighted rates, baseline, small sample, down/up vs last time, new best, partial note, pressure free throws excluded.  Run: python3 tests/bh_review.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:700]))

OPEN = "(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('%s')"
DRL = [('Five-Spot Shooting', None, 10), ('Free Throws', None, 5)]
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, lambda t: payload(t, plans=[plan('plan-1', t, 'A', DRL), plan('plan-2', t, 'B', DRL)]), height=664)
    A = pg.locator; tap = lambda s: A(s).first.tap()
    def taps(pid, act, n):
        for _ in range(n): tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"]')
    def practice(pid_plan, five, ft, cov):
        pg.evaluate(OPEN % pid_plan); pg.wait_for_timeout(500); tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300); tap('[data-bh="open"]')
        for pid, act, n in five: taps(pid, act, n)
        tap('#bh-court [data-bh="finish"]'); tap(f'[data-bh="fin"][data-v="{cov}"]'); pg.wait_for_timeout(300)
        for tab, pid, act, n in ft:
            tap(f'[data-bh="tab"][data-v="{tab}"]'); taps(pid, act, n)
        tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(2500)
        pg.fill('#v31-minutes', '30'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
    practice('plan-1', [('h0', 'catchMake', 6), ('h0', 'catchMiss', 2), ('h3', 'catchMake', 2), ('h3', 'catchMiss', 1)],
             [('Developmental', 'h0', 'make', 2), ('Developmental', 'h0', 'miss', 3)], 'complete')
    practice('plan-2', [('h0', 'catchMake', 4), ('h0', 'catchMiss', 4), ('h1', 'leftMake', 5), ('h1', 'leftMiss', 1), ('h2', 'rightMake', 3), ('h3', 'catchMake', 5)],
             [('Developmental', 'h0', 'make', 5), ('Developmental', 'h0', 'miss', 1), ('Pressure', 'h0', 'miss', 2)], 'partial')
    det = lambda name: pg.evaluate("(n=>{let c=context(),s=c.sessions.find(x=>x.planId==='plan-2'),d=s.drills.find(x=>x.name===n);return v5Detail(c,s,d,s.records[d.id])})('%s')" % name)
    h = det('Five-Spot Shooting')
    check('Comparison table appears', 'Compared with earlier practices' in h)
    check('Down vs last time (75% → 50%)', 'Avery' in h and 'Down 25 pts from last time' in h, h[h.find('Compared'):][:900])
    check('First session is a baseline', 'First tracked session — baseline' in h)
    check('Small sample flagged, not judged', 'Small sample today' in h)
    check('Not enough shots last time (3 attempts) → no comparison', 'Not enough shots last time to compare' in h)
    check('Partial drill note', 'Partially tracked drill' in h)
    f = det('Free Throws')
    check('Free throws: new best from developmental only (pressure 0/2 ignored)', 'New best rate' in f and '5/6' in f and 'developmental free throws only' in f, f[f.find('Compared'):][:700])
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

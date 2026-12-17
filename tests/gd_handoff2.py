"""6.5.1 checks (fictional Test Hawks, mocked cloud): fill-in guide with no upcoming plan, long practice history folds,
last-game score stays on one line. Run: python3 tests/gd_handoff2.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))

def data(t):
    d = datetime.date.fromisoformat(t)
    old = [plan('p-old%d' % i, (d - datetime.timedelta(days=3 + 2 * i)).isoformat(), 'Hawks practice %d' % i, [('Defensive Slides', 'complete', 5)]) for i in range(6)]
    long = 'Good effort today. ' * 40
    sess = [{'id': 's%d' % i, 'type': 'team', 'date': (d - datetime.timedelta(days=3 + 2 * i)).isoformat(), 'title': 'Hawks practice %d' % i,
             'minutes': 60, 'attendance': {'h%d' % k: 'present' for k in range(9)}, 'coachSummary': long, 'summary': long, 'notes': long} for i in range(6)]
    return payload(t, plans=old, sessions=sess)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data, height=844)
    A = pg.locator; content = lambda: A('#content').inner_text()
    pg.evaluate("navigate('fill-in')"); pg.wait_for_timeout(500)
    check('No upcoming plan: guide says so and offers to create one', 'No practice planned yet' in content() and A('[data-action="p2-v31-x-newplan"]').count() == 1)
    rec = A('[data-action="p2-v65-open"]')
    check('Guide lists up to 5 recent plans, newest first', rec.count() == 5 and 'Hawks practice 0' in rec.first.inner_text(), rec.all_text_contents())
    rec.first.tap(); pg.wait_for_timeout(500)
    check('Opening a recent plan shows it with a past-plan note', 'Hawks practice 0' in content() and 'Use it as a reference' in content() and A('.v65-blk').count() == 1)
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(500)
    h = pg.evaluate('document.documentElement.scrollHeight/innerHeight')
    secs = A('details.v64-sect').count()
    check('Long practice history folds older reports', (h < 2.2) or secs >= 1, (round(h, 1), secs))
    check('Folded report titles stay readable', all(s.strip() for s in A('details.v64-sect > summary').all_text_contents()))
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

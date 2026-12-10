"""Coach HQ 4.3 phone usability: Home and Practice lead with the next action; sign-in check recognizes the app's auth key.
Run: python3 tests/round6.py"""
import sys
from pathlib import Path
here = Path(__file__).parent
g = {'__file__': str(here / 'practice_night.py'), '__name__': 'pn'}
exec(open(here / 'practice_night.py').read().split('results=[]')[0], g)
URL, CLIENT, seed = g['URL'], g['CLIENT'], g['seed']
from playwright.sync_api import sync_playwright
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:300]))

def boot(br, width, mod):
    ctx = br.new_context(viewport={'width': width, 'height': 844})
    ctx.route('**/supabase-js@**', lambda r: r.fulfill(content_type='text/javascript', body=CLIENT))
    ctx.route('**/rest/v1/**', lambda r: r.fulfill(json=[{'scoreboard': {'record': {}, 'games': [], 'stats': {}}}]))
    ctx.route('https://**', lambda r: r.abort() if 'supabase-js' not in r.request.url else r.continue_())
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto(URL + '#home')
    today = pg.evaluate("new Intl.DateTimeFormat('en-CA',{timeZone:'America/Los_Angeles'}).format(new Date())")
    p = seed(today); mod(p, today)
    pg.evaluate("p=>{sessionStorage.setItem('mockcloud',JSON.stringify({rev:1,payload:p,prev:p}));localStorage.clear()}", p)
    pg.reload(); pg.wait_for_timeout(1200)
    return ctx, pg, errs

def order(pg):
    return pg.evaluate("[...document.querySelectorAll('#content > *')].map(e=>(e.querySelector('h2,summary')||e).textContent.trim().slice(0,30))")

def run(br, width):
    print(f'\n=== {width}px ===')
    # A: upcoming plan
    ctx, pg, errs = boot(br, width, lambda p, t: None)
    o = order(pg)
    check('Home leads with Next practice, then the game/matchup', o[1] == 'Next practice' and o.index('Team at a glance') > o.index('Next practice'), o)
    check('Home Next practice offers Start and Edit', pg.locator('#content > section').nth(0).locator('[data-action="p2-open-plan"][data-id="plan-team"]').count() == 1 and pg.locator('[data-action="p2-v31-x-edit-plan"]').count() >= 1)
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(300); o = order(pg)
    check('Practice page leads with Your next practice', o[1] == 'Your next practice', o)
    check('Create a practice plan sits right after it (closed when a plan exists)', o[2] == 'Create a practice plan' and not pg.evaluate("document.getElementById('v43-schedule').open"), o)
    check('Long proposal and preparation are folded away', 'Ideas & preparation' in o and 'Practice priorities' not in pg.locator('#content').inner_text())
    check('Sign-in flash check recognizes the app auth key', pg.evaluate("localStorage.setItem('coach-hq-v6-auth','x');let r=v41HasSession();localStorage.removeItem('coach-hq-v6-auth');r"))
    check('No page errors', not errs, errs[:2]); ctx.close()
    # B: today's plan already reported, nothing upcoming
    def done(p, t):
        p['plans'] = [p['plans'][0]]
        p['sessions'].append({'id': 'chat-1', 'teamId': 'celtics', 'date': t, 'title': 'Tonight (ChatGPT)', 'drills': [], 'records': {}, 'attendance': {}})
    ctx, pg, errs = boot(br, width, done)
    t = pg.locator('#content').inner_text()
    check('Home: report saved + Create a practice plan (no Start practice)', 'Practice report saved for today' in t and pg.locator('[data-action="p2-open-plan"]').count() == 0 and pg.locator('.btn.primary[data-action="p2-v31-x-newplan"]').count() == 1)
    pg.locator('[data-action="p2-v31-x-newplan"]').first.click(); pg.wait_for_timeout(400)
    check('Create a practice plan opens Practice with the form expanded', 'practice' in pg.url and pg.evaluate("document.getElementById('v43-schedule').open") and pg.locator('#v36-practice-date').is_visible())
    check('Completed plan is not labelled upcoming', 'UPCOMING' not in pg.locator('#content').inner_text().upper() or 'READY TO RUN' not in pg.locator('#content').inner_text())
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    check('All saved plans marks the reported plan', 'report saved' in pg.locator('#content').inner_text())
    check('No page errors (B)', not errs, errs[:2]); ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280): run(br, w)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

"""6.5 hand-off checks (fictional Test Hawks, mocked cloud): fill-in coach guide, live practice instructions, plain labels,
help panel, More practice tools, readable review box, courtside header. Run: python3 tests/gd_handoff.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))

LONG = 'Target: 3 rounds. R1 controlled, R2 more speed, R3 game speed. Stay low and balanced; do not cross feet; chest up; active hands. Rotate groups every round so nobody waits more than thirty seconds. END-OF-CUE'
def data(t):
    d = datetime.date.fromisoformat(t)
    p = plan('p-today', t, 'Hawks Thursday', [('Defensive Slides', 'complete', 3), ('Star Passing', 'star', 5), ('Backboard Form Shooting', 'notes', 5), ('Team Huddle', 'complete', 2)])
    for x in p['drills']: x['goal'] = LONG
    p['drills'][2]['curriculumId'] = '001'
    p['notes'] = 'Gym door code is with the front desk.'
    nxt = plan('p-next', (d + datetime.timedelta(days=3)).isoformat(), 'Hawks Sunday', [('Mikan Drill', None, 10)])
    return payload(t, plans=[p, nxt])

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data, height=844)
    A = pg.locator; content = lambda: A('#content').inner_text()
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400)
    g = A('[data-action="nav"][data-view="fill-in"]')
    check('Home practice card links to the fill-in coach guide', g.count() == 1 and 'fill-in coach' in g.inner_text())
    g.first.tap(); pg.wait_for_timeout(500)
    T = content()
    check('Guide shows the plan, date, total and blocks', 'Hawks Thursday' in T and '15 minutes' in T and '4 blocks' in T, T[:200])
    check('Guide shows the head coach note', 'Gym door code' in T)
    check('Guide has the 5 app steps', A('.v65-steps li').count() == 5)
    check('Guide lists every block with clock times', A('.v65-blk').count() == 4 and '0:00–0:03' in T and '0:13–0:15' in T, A('.v65-blk').count())
    check('Full instructions, never cut off', T.count('END-OF-CUE') == 4)
    check('Counter tag only on counter blocks', A('.v65-blk').nth(1).locator('.v65-tag').count() == 1 and A('.v65-blk').nth(2).locator('.v65-tag').count() == 1 and A('.v65-blk').nth(0).locator('.v65-tag').count() == 0 and A('.v65-blk').nth(3).locator('.v65-tag').count() == 0)
    check('Each block says what to record', A('.v65-blk .v65-rec').count() == 4 and 'Open courtside tracker' in A('.v65-blk').nth(2).inner_text() and 'Complete drill' in A('.v65-blk').nth(0).inner_text())
    check('Roster of 9 players with numbers', A('.v65-roster span').count() == 9 and '#2 Avery Stone' in T)
    check('Guide fits the phone', pg.evaluate('document.documentElement.scrollWidth') <= 392)
    pg.select_option('#v65-plan', 'p-next'); pg.wait_for_timeout(400)
    check('Plan picker switches to the next practice', 'Hawks Sunday' in content() and '10 minutes' in content())
    pg.select_option('#v65-plan', 'p-today'); pg.wait_for_timeout(400)
    pg.evaluate("window.__printed=0; window.print=()=>{window.__printed++};0")
    A('[data-action="p2-v65-print"]').first.tap(); pg.wait_for_timeout(300)
    check('Print opens every drill instruction and prints', pg.evaluate('window.__printed') == 1 and pg.evaluate("[...document.querySelectorAll('#content details')].every(d=>d.open)"))
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(400)
    check('Practice page lists the guide', A('[data-action="nav"][data-view="fill-in"]').count() >= 1)
    check('Standalone test button in plain words', 'Record a skills test' in content())

    # start from the guide
    pg.evaluate("navigate('fill-in')"); pg.wait_for_timeout(400)
    A('[data-action="p2-open-plan"]').first.tap(); pg.wait_for_timeout(800)
    check('Start practice from the guide opens Live practice on that plan', 'Hawks Thursday' in content() and 'Defensive Slides' in A('#v5-head').inner_text())
    check('How to run it shows the full instructions', 'END-OF-CUE' in A('.v65-howbox').inner_text())
    check('Block says what to record', 'Complete drill' in A('.v65-howbox .v65-rec').inner_text())
    help_ = A('details.v65-help')
    help_ = A('.v65-helpbox')
    check('First time: How this screen works is shown', help_.count() == 1 and help_.is_visible())
    check('Nothing new open by default that would pause background refresh (attendance fold is 6.3 behavior)', pg.evaluate("[...document.querySelectorAll('#content details[open]>summary')].filter(s=>!/^Check players in|^Attendance/.test(s.textContent)).length") == 0, pg.evaluate("[...document.querySelectorAll('#content details[open]>summary')].map(s=>s.textContent)"))
    labels = A('#content button').all_text_contents()
    check('Plain labels: Record later, Simple screen, Print plan', 'Record later' in labels and 'Simple screen' in labels and 'Print plan' in labels and 'Log later' not in labels, labels[:12])
    tools = A('details.v65-tools')
    ts = tools.locator('summary').all_text_contents() if tools.count() else []
    check('Secondary tools grouped under More practice tools', tools.count() == 1 and any(s.startswith('Timer options') for s in ts) and any(s.startswith('All blocks') for s in ts) and any(s.startswith('Readiness') for s in ts), ts)
    check('Quick observation still on the main screen', any(s.strip().startswith('Quick observation') for s in A('#content > * details > summary, #content details.detail-group > summary').all_text_contents() if not False))
    col = pg.evaluate("(()=>{let b=document.querySelector('.v4-need b');if(!b)return null;let c=getComputedStyle(b).color,bg=getComputedStyle(document.querySelector('.v4-need')).backgroundColor;return [c,bg]})()")
    def lum(s):
        v = [int(x) for x in s[s.find('(')+1:s.find(')')].split(',')[:3]]; return sum(v) / 3
    check('Still needs attention box is readable (light text on dark)', col and lum(col[0]) > 180 and lum(col[1]) < 80, col)
    A('.v65-helpbox .v65-hide').tap(); pg.wait_for_timeout(200)
    check('Got it folds the help away', A('.v65-helpbox').count() == 0 and A('details.v65-help').count() == 1)
    pg.goto(pg.url.split('#')[0] + '#home'); pg.wait_for_timeout(1500); A('[data-action="p2-open-plan"]').first.tap(); pg.wait_for_timeout(800)
    check('Got it keeps the help closed after reopening', A('details.v65-help').count() == 1 and not A('details.v65-help').evaluate('d=>d.open'))
    # Record later still stores the same status
    A('[data-action="p2-v31-all"]').first.tap(); pg.wait_for_timeout(800)
    A('.v5-later').first.click(); pg.wait_for_timeout(1200)
    lp = pg.evaluate('cloud()')['payload']['teams'][0]['coachHQ']['patch2']['livePractice']['p-today']
    check('Record later saves the same status as before', lp['blocks'].get('0') == 'Log later', lp.get('blocks'))
    check('Confirmation says which drill you are on now', 'now on: Star Passing' in A('.v5-last').inner_text() or 'now on' in pg.evaluate("document.body.innerText"), A('.v5-last').inner_text())
    # courtside header
    A('[data-action="p2-v31-x-v5end"]').first.click(); pg.wait_for_timeout(1300)
    if not A('#bh-court').count(): A('[data-bh="open"]').first.tap(); pg.wait_for_timeout(400)
    ov = pg.evaluate("(()=>{let s=document.querySelector('.bh-strip').getBoundingClientRect(),t=document.querySelector('.bh-top').getBoundingClientRect(),tg=document.querySelector('.bh-tg');return [s.bottom<=t.top+1, tg?tg.getBoundingClientRect().width>20:true]})()")
    check('Counter screen header does not overlap and keeps the target button', ov == [True, True], ov)
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

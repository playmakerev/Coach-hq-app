"""Coach HQ 4.2 items: adjust upcoming blocks, activity log, development rationale, drill type override,
player 'Now' card, structured conditions, bench reminders, demo walkthrough (in-memory only).
Synthetic fixtures; Supabase mocked in-page. Run: python3 tests/round5.py"""
import sys
from pathlib import Path
here = Path(__file__).parent
g = {'__file__': str(here / 'round4.py'), '__name__': 'r4'}
exec(open(here / 'round4.py').read().split('def run(')[0], g)
URL, CLIENT, base_fixture = g['URL'], g['CLIENT'], g['fixture']
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))

def fixture(today):
    p = base_fixture(today); p['games'][1]['date'] = today; return p

def run(br, width):
    print(f'\n=== {width}px ===')
    ctx = br.new_context(viewport={'width': width, 'height': 844})
    ctx.route('**/supabase-js@**', lambda r: r.fulfill(content_type='text/javascript', body=CLIENT))
    ctx.route('**/rest/v1/**', lambda r: r.fulfill(json=[{'scoreboard': {'record': {}, 'games': [], 'stats': {}}}]))
    ctx.route('https://**', lambda r: r.abort() if 'supabase-js' not in r.request.url else r.continue_())
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto(URL + '#home')
    today = pg.evaluate("new Intl.DateTimeFormat('en-CA',{timeZone:'America/Los_Angeles'}).format(new Date())")
    pg.evaluate("p=>{sessionStorage.setItem('mockcloud',JSON.stringify({rev:1,payload:p,prev:p}));localStorage.clear()}", fixture(today))
    pg.reload(); pg.wait_for_timeout(1200)
    A = pg.locator; cl = lambda: pg.evaluate('cloud()')['payload']; T = lambda: A('#content').inner_text()
    act = lambda sel: (A(sel).first.click(), pg.wait_for_timeout(250))
    openall = lambda: pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    hq = lambda: cl()['teams'][0]['coachHQ']
    # --- bench reminders + home card
    pg.evaluate("p2.game='g1';p2.section.game='Game plan';navigate('game-detail')"); pg.wait_for_timeout(300); openall()
    pg.fill('#v42-rem-0', 'Talk on defense'); pg.fill('#v42-rem-1', 'Box out every shot'); act('[data-action="p2-v31-x-rem"]'); pg.wait_for_timeout(300)
    g1 = [x for x in cl()['games'] if x['id'] == 'g1'][0]
    check('Bench reminders saved on the game (max 3, blanks dropped)', g1.get('reminders') == ['Talk on defense', 'Box out every shot'], g1.get('reminders'))
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(200)
    check('Home game-day card shows the reminders', 'Box out every shot' in T())
    # --- live practice: conditions + adjust
    A('[data-action="p2-open-plan"][data-id="plan-team"]').first.click(); pg.wait_for_timeout(300)
    act('[data-action="p2-v31-block"][data-value="Completed"]')
    pg.fill('#v42-dist', '15'); pg.select_option('#v42-hand', 'Left hand'); pg.select_option('#v42-press', 'Game-like pressure'); pg.wait_for_timeout(100)
    check('Structured fields compose the conditions text', pg.input_value('#v31-conditions') == '15 ft · Left hand · Game-like pressure', pg.input_value('#v31-conditions'))
    pg.fill('#v4-m-p0', '3'); pg.fill('#v4-a-p0', '5'); pg.reload(); pg.wait_for_timeout(1200)
    check('Conditions fields restored after reload', pg.input_value('#v42-dist') == '15' and pg.input_value('#v42-press') == 'Game-like pressure')
    act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(300)
    r = hq()['patch2']['livePractice']['plan-team']['sessionRecords']['1']
    check('Saved with structured condition details', r.get('conditionDetails') == {'distanceFt': 15, 'hand': 'Left hand', 'pressure': 'Game-like pressure'}, r)
    openall()
    rows = pg.evaluate("[...document.querySelectorAll('.v42-adj b')].map(b=>b.textContent)")
    check('Adjust list shows only unrecorded blocks', 'Dynamic warm-up' not in rows and 'Form shooting round' not in rows and len(rows) == 9, rows)
    A('[data-action="p2-v31-x-adjmove"][data-k="2"][data-step="-1"]').click(); pg.wait_for_timeout(200); openall()
    A('.v42-min[data-j="9"]').fill('3'); act('[data-action="p2-v31-x-adjsave"]'); pg.wait_for_timeout(400)
    pl = [x for x in cl()['plans'] if x['id'] == 'plan-team'][0]; names = [d['name'] for d in pl['drills']]
    check('Upcoming blocks reordered; recorded blocks unchanged', names[:2] == ['Dynamic warm-up', 'Form shooting round'] and names[2] == 'Partner passing' and names[3] == 'Defensive slides teach' and names[4] == 'Mikan drill', names[:5])
    check('Shortened block saved and adjustment logged', [d for d in pl['drills'] if d['name'] == 'Scrimmage'][0]['minutes'] == 3 and len(pl.get('adjustments', [])) == 1, pl.get('adjustments'))
    check('Saved results still attached to the right block', hq()['patch2']['livePractice']['plan-team']['sessionRecords']['1']['scores'] == {'p0': {'made': 3, 'attempts': 5}})
    # finish practice to put adjustments into report
    for _ in range(9): act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(80)
    pg.fill('#v31-minutes', '55'); act('[data-action="p2-v31-finish"]'); pg.wait_for_timeout(500); openall()
    check('Report shows "Adjusted during practice"', 'Adjusted during practice' in T() and 'Scrimmage minutes' in T())
    # --- effectiveness treats game-like pressure as live
    pg.evaluate("p2.section.analytics='Effectiveness';navigate('practice-stats')"); pg.wait_for_timeout(300); openall()
    check('Game-like pressure counted as live execution, not controlled drill', '3/5 in live drills' in T())
    # --- awards reorder → activity
    pg.evaluate("navigate('awards')"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelectorAll('[data-action=\"p2-v31-x-award-edit\"]')[0]?.click()") if False else None
    hqv = hq();
    pg.evaluate("p=>{let c=cloud();c.payload.teams[0].coachHQ.awards=[{name:'Most Improved',status:'Open',candidateIds:['p0','p1','p2']}];sessionStorage.setItem('mockcloud',JSON.stringify(c))}", None)
    pg.evaluate("refresh()"); pg.wait_for_timeout(500); pg.evaluate("navigate('awards')"); pg.wait_for_timeout(200)
    act('[data-action="p2-v31-x-award-edit"]'); act('[data-action="p2-v31-x-award-move"][data-i="1"][data-step="-1"]'); act('[data-action="p2-v31-x-award-save"]'); pg.wait_for_timeout(300)
    pg.evaluate("navigate('activity')"); pg.wait_for_timeout(300); t = T()
    check('Activity log shows award order change with before → after and actor', 'Award contenders · Most Improved' in t and 'Ava Lopez › Ben Ortiz › Cal Smith → Ben Ortiz › Ava Lopez › Cal Smith' in t and 'Head coach (this account)' in t, t[:500])
    check('Activity log shows plan adjustment', 'Plan adjusted during practice' in t)
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(200)
    check('Practice history links to the activity log', A('[data-view="activity"]').count() >= 1)
    # --- development list rationale
    pg.evaluate("navigate('evaluations')"); pg.wait_for_timeout(300)
    check('Player development list shows why and source for suggestions', 'Why:' in T() and 'Source:' in T() and 'Player development' in T())
    # --- drill type override
    pg.evaluate("p2.drill='neverinitiateheadcontact';navigate('drills')"); pg.wait_for_timeout(300)
    check('Drill page shows automatic type', 'Teaching card (automatic)' in T())
    act('[data-action="p2-v31-x-dtype"][data-v="Measurable"]'); pg.wait_for_timeout(300)
    check('Coach override saved', hq()['patch2'].get('drillTypes', {}).get('neverinitiateheadcontact') == 'Measurable' and 'Tracked drill (set by coach)' in T())
    act('[data-action="p2-v31-x-dtype"][data-v=""]'); pg.wait_for_timeout(300)
    check('Override can return to automatic', 'neverinitiateheadcontact' not in hq()['patch2'].get('drillTypes', {}))
    # --- player Now card
    pg.evaluate("selectedPlayerId='p0';selectedJersey=null;navigate('player')"); pg.wait_for_timeout(300); t = T()
    check('Player page leads with focus, latest evidence and next target', 'Current focus' in t and 'Latest evidence' in t and 'Form shooting round 3/5' in t and 'Next target' in t and 'Form shooting round 4/5' in t, t[:600])
    openall(); A('.v42-ptag[value="Effort"]').check(); pg.fill('#v42-pnote', 'Great hustle'); act('[data-action="p2-v31-x-pobs"]'); pg.wait_for_timeout(300)
    qo = [o for o in hq()['patch2'].get('quickObs', []) if o['playerId'] == 'p0']
    check('Quick observation from player page saved', qo and qo[-1]['tags'] == ['Effort'] and qo[-1]['note'] == 'Great hustle', qo)
    # --- demo walkthrough
    real_calls = pg.evaluate('window.rpcCalls||0'); real = cl()
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(200); pg.evaluate("document.querySelectorAll('details.v64-more').forEach(d=>d.open=true)")
    A('[data-action="p2-v31-x-demo"]').first.click(); pg.wait_for_timeout(400)
    check('Demo starts with a made-up team and a clear banner', 'Demo team · nothing is saved' in T() and A('#status').inner_text() == 'Demo · not saved')
    A('[data-action="p2-open-plan"][data-id="demo-plan"]').first.click(); pg.wait_for_timeout(300)
    act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.fill('#v4-m-demo-p0', '4'); pg.fill('#v4-a-demo-p0', '5'); pg.fill('#v31-conditions', '10 ft')
    act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(300)
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(200)
    check('Demo Home offers Resume', 'Resume practice' in T())
    A('[data-action="p2-open-plan"][data-id="demo-plan"]').first.click(); pg.wait_for_timeout(300)
    for _ in range(3): act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(80)
    pg.fill('#v31-minutes', '36'); act('[data-action="p2-v31-finish"]'); pg.wait_for_timeout(500)
    t = T()
    check('Demo walkthrough completes all four steps', 'Walkthrough complete' in t and t.count('✓') >= 4, t[:500])
    check('Demo never wrote to the real records', pg.evaluate('window.rpcCalls||0') == real_calls and cl() == real)
    act('[data-action="p2-v31-x-demoexit"]'); pg.wait_for_timeout(500)
    check('Exit demo restores the real team', 'Demo team' not in T() and pg.evaluate("context().team.players[0].name") == 'Ava Lopez')
    check('Demo drafts removed from this browser', pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('demo-plan')).length") == 0)
    # demo while signed out
    pg.evaluate("priv=null;owner=null;navigate('access')"); pg.wait_for_timeout(200)
    A('[data-action="p2-v31-x-demo"]').first.click(); pg.wait_for_timeout(300)
    check('Demo also works from the signed-out access page', 'Demo team · nothing is saved' in T())
    act('[data-action="p2-v31-x-demoexit"]'); pg.wait_for_timeout(300)
    check('Exit from signed-out demo returns to public view', pg.evaluate('priv===null'))
    check('No page errors', not errs, errs[:3]); ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280): run(br, w)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

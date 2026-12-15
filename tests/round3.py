"""Coach HQ 4.0 round 3: report corrections with audit log, post-practice review, game-day header and rotation,
Assistant quick questions, player-context drill logging. Synthetic fixtures; Supabase mocked in-page.
Run: python3 tests/round3.py"""
import sys
from pathlib import Path
src = open(Path(__file__).parent / 'practice_night.py').read().split('results=[]')[0]
g = {'__file__': str(Path(__file__).parent / 'practice_night.py'), '__name__': 'pn'}; exec(src, g)
URL, CLIENT, seed = g['URL'], g['CLIENT'], g['seed']
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:300]))

def fixture(today):
    p = seed(today); hq = p['teams'][0]['coachHQ']
    hq['drillCatalog'] = [{'name': 'Mikan drill', 'category': 'Finishing'}]
    hq['rotation'] = {'status': 'Coach-approved proposed rotation', 'reviewedOn': today,
                      'quarters': [{'playerIds': ['p0', 'p1', 'p2', 'p3', 'p4']}, {'playerIds': ['p5', 'p6', 'p7', 'p8', 'p0']}]}
    p['games'] = [{'id': 'g1', 'teamId': 'celtics', 'date': today, 'opponent': 'Automatic Buckets', 'scheduled': True, 'time': '16:00', 'venueName': 'Lemoore Gym'}]
    p['plans'] = [p['plans'][0]]
    p['sessions'] = [{'id': 'live-old', 'teamId': 'celtics', 'planId': 'old', 'date': '2026-12-07', 'title': 'Monday practice',
                      'roster': [x['id'] for x in p['teams'][0]['players']],
                      'attendance': {x['id']: 'present' for x in p['teams'][0]['players']},
                      'present': [x['id'] for x in p['teams'][0]['players']],
                      'drills': [{'id': 'd1', 'name': 'Form shooting round'}],
                      'records': {'d1': {'done': True, 'skipped': False, 'note': 'ok', 'liveUnit': 'shots', 'conditions': '12 ft',
                                         'scores': {'p0': {'made': 3, 'attempts': 5}, 'p1': {'made': 2, 'attempts': 5}}}}}]
    return p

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
    cl = lambda: pg.evaluate('cloud()')['payload']
    go = lambda v: (pg.evaluate(f"navigate('{v}')"), pg.wait_for_timeout(300))
    # home: game day + guide
    t = pg.locator('#content').inner_text()
    check('Home game-day card: opponent, arrival, tipoff, venue', 'Game day · vs Automatic Buckets' in t and 'Arrive 3:30' in t and 'Lemoore Gym' in t, t[:400])
    pg.evaluate("document.querySelectorAll('details.v64-more').forEach(d=>d.open=true)"); t = pg.locator('#content').inner_text()
    check('Home shows How to use Coach HQ guide', 'How to use Coach HQ' in t and 'Correct saved results' in t)
    pg.locator('[data-action="p2-v31-x-guide"][data-v="hide"]').click(); pg.wait_for_timeout(200); pg.reload(); pg.wait_for_timeout(1200)
    check('Guide stays hidden after reload, reopen button remains', pg.locator('[data-action="p2-v31-x-guide"][data-v="show"]').count() == 1 and 'Practice night: Home' not in pg.locator('#content').inner_text())
    pg.locator('[data-action="p2-game"][data-id="g1"]').click(); pg.wait_for_timeout(300)
    check('Game-day card opens the game', 'game-detail' in pg.url)
    # post-practice review
    go('practice-history')
    check('Quick post-practice review offered for latest practice', 'Quick post-practice review' in pg.locator('#content').inner_text())
    pg.fill('#v4rv-wentWell-live-old', 'Great energy in shooting'); pg.fill('#v4rv-attention-live-old', 'Ben: elbow alignment')
    pg.locator('[data-action="p2-v31-x-review"][data-id="live-old"]').first.click(); pg.wait_for_timeout(400)
    rv = cl()['sessions'][0].get('coachReview', {})
    check('Review saved on the session, separate from results', rv.get('wentWell') == 'Great energy in shooting' and rv.get('attention') == 'Ben: elbow alignment' and cl()['sessions'][0]['records']['d1']['scores']['p0']['made'] == 3, rv)
    check('Review prompt disappears once recorded', 'Quick post-practice review' not in pg.locator('#content').inner_text())
    # corrections
    pg.locator('[data-action="p2-v31-x-fix"][data-id="live-old"]').click(); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    m0 = pg.locator('[data-v4fx-d="d1"][data-v4fx-p="p0"][data-v4fx-k="made"]')
    m0.fill('6'); calls = pg.evaluate('window.rpcCalls||0')
    pg.fill('#v4fx-reason', 'test'); pg.locator('[data-action="p2-v31-x-fix-save"]').click(); pg.wait_for_timeout(300)
    check('Impossible correction (6/5) is blocked with a field error', pg.evaluate('window.rpcCalls||0') == calls and pg.locator('.v4-err').count() > 0)
    m0.fill('4'); pg.locator('[data-v4fx-d="d1"][data-v4fx-p="p1"][data-v4fx-k="made"]').fill(''); pg.locator('[data-v4fx-d="d1"][data-v4fx-p="p1"][data-v4fx-k="attempts"]').fill('')
    pg.select_option('[data-v4fx-att="p8"]', 'Absent'); pg.fill('#v4fx-reason', '')
    pg.locator('[data-action="p2-v31-x-fix-save"]').click(); pg.wait_for_timeout(300)
    check('Reason is required before saving a correction', pg.evaluate('window.rpcCalls||0') == calls)
    pg.fill('#v4fx-reason', 'Tally sheet: Ava 4/5, Ben not tested, Ivy absent')
    pg.locator('[data-action="p2-v31-x-fix-save"]').click(); pg.wait_for_timeout(500)
    s = cl()['sessions'][0]
    check('Correction applied: 4/5, cleared row, attendance lowercase convention kept', s['records']['d1']['scores'] == {'p0': {'made': 4, 'attempts': 5}} and s['attendance']['p8'] == 'absent' and 'p8' not in s['present'], (s['records']['d1']['scores'], s['attendance'].get('p8')))
    log = s.get('corrections', [])
    check('Correction log records reason and before → after for 3 changes', len(log) == 1 and len(log[0]['changes']) == 3 and log[0]['reason'].startswith('Tally'), log)
    n = pg.evaluate("practiceEntries(context()).length")
    check('Analytics reflect the correction (1 result)', n == 1, n)
    check('Correction log visible on the report', 'Correction log' in pg.locator('#content').inner_text())
    # game day
    pg.evaluate("p2.game='g1';p2.section.game='Game plan';navigate('game-detail')"); pg.wait_for_timeout(300)
    hdr = pg.locator('#content').inner_text()
    check('Game header shows arrival, tipoff and venue together', 'Arrive 3:30' in hdr and 'Tipoff 4:00' in hdr and 'Lemoore Gym' in hdr, hdr[:300])
    pg.evaluate("p2.section.game='Lineups';render()"); pg.wait_for_timeout(200)
    t = pg.locator('#content').inner_text()
    check('Game Lineups tab shows the approved rotation read-only', 'Approved rotation' in t and 'Period 2' in t and 'Ivy Cole' in t and 'Edit in Lineup Lab' in t)
    # assistant
    go('assistant')
    check('Assistant shows quick questions on the first screen', pg.locator('.v4-quick .btn').count() == 4)
    pg.locator('.v4-quick [data-question="What should we practice tonight?"]').click(); pg.wait_for_timeout(300)
    t = pg.locator('#content').inner_text()
    check("\"Tonight's practice\" leads to the saved plan", "Tonight's practice" in t and 'Team practice 60' in t and pg.locator('[data-action="p2-open-plan"][data-id="plan-team"]').count() == 1)
    pg.fill('#v34-question', 'what are we doing at practice today?'); pg.locator('[data-action="p2-v34-prepare"]').click(); pg.wait_for_timeout(200)
    check('Common phrasing variant recognized', pg.locator('[data-action="p2-open-plan"][data-id="plan-team"]').count() == 1)
    # player-context drill logging
    pg.evaluate("document.getElementById('content').insertAdjacentHTML('beforeend','<button id=\"tst\" data-action=\"mb-test-link\" data-player=\"p3\" data-drill=\"Mikan drill\">x</button>')")
    pg.locator('#tst').click(); pg.wait_for_timeout(300)
    t = pg.locator('#content').inner_text()
    check('Player and drill carried into the log form', 'Logging for Dee Young' in t and pg.input_value('#ux-drill') == 'Mikan drill' and pg.locator('.ux-bulkrow.v4-current').count() == 1)
    pg.locator('[data-action="p2-v31-x-player-clear"]').click(); pg.wait_for_timeout(200)
    check('Change player clears the preset', 'Logging for' not in pg.locator('#content').inner_text())
    check('No page errors', not errs, errs[:2]); ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280): run(br, w)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

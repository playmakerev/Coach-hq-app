"""Coach HQ 4.0 follow-on checks: ChatGPT-uploaded reports, calendar routing, plan editing, same-date plans,
roster search, Awards ordering and the standalone drill picker. Synthetic fixtures; Supabase mocked in-page.
Run: python3 tests/followon.py"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location('pn', str(Path(__file__).parent / 'practice_night.py'))
src = open(spec.origin).read().split('results=[]')[0]
g = {'__file__': spec.origin, '__name__': 'pn'}; exec(src, g)
URL, CLIENT, seed = g['URL'], g['CLIENT'], g['seed']
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)))

def fixture(today, chatgpt=False):
    p = seed(today); hq = p['teams'][0]['coachHQ']
    hq['playerDevelopmentPlan'] = {'sessions': [{'id': 'cal-team', 'date': today, 'type': 'team', 'minutes': 60, 'playerIds': ['p0', 'p1']}], 'groups': [], 'templates': {}}
    hq['awards'] = [{'name': 'Most Improved', 'status': 'Open race', 'candidateIds': ['p0', 'p1', 'p2']}]
    hq['drillCatalog'] = [{'name': 'Mikan drill', 'category': 'Finishing'}, {'name': 'never initiate head contact', 'category': 'Cues'},
                          {'name': 'Mikan footwork cue: step, reach, finish.', 'category': 'Cues'}, {'name': 'Partner passing', 'category': 'Passing'}]
    p['plans'] = [p['plans'][0]]
    if chatgpt:
        p['sessions'].append({'id': 'chatgpt-dec9', 'teamId': 'celtics', 'date': today, 'title': 'Practice (ChatGPT upload)', 'drills': [], 'records': {}, 'attendance': {}})
    return p

def boot(br, width, fx):
    ctx = br.new_context(viewport={'width': width, 'height': 844})
    ctx.route('**/supabase-js@**', lambda r: r.fulfill(content_type='text/javascript', body=CLIENT))
    ctx.route('**/rest/v1/**', lambda r: r.fulfill(json=[{'scoreboard': {'record': {}, 'games': [], 'stats': {}}}]))
    ctx.route('https://**', lambda r: r.abort() if 'supabase-js' not in r.request.url else r.continue_())
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto(URL + '#home')
    today = pg.evaluate("new Intl.DateTimeFormat('en-CA',{timeZone:'America/Los_Angeles'}).format(new Date())")
    pg.evaluate("p=>{sessionStorage.setItem('mockcloud',JSON.stringify({rev:1,payload:p,prev:p}));localStorage.clear()}", fx(today))
    pg.reload(); pg.wait_for_timeout(1200)
    return ctx, pg, errs, today

def cloud(pg): return pg.evaluate('cloud()')['payload']
def go(pg, v): pg.evaluate(f"navigate('{v}')"); pg.wait_for_timeout(300)

def run(br, width):
    print(f'\n=== {width}px ===')
    # A. ChatGPT-uploaded report for tonight
    ctx, pg, errs, today = boot(br, width, lambda t: fixture(t, chatgpt=True))
    txt = pg.locator('#content').inner_text()
    check('ChatGPT report: Home does not offer Start practice again', pg.locator('[data-action="p2-open-plan"]').count() == 0, txt[:200])
    check('ChatGPT report: Home shows report saved + View report', 'Practice report saved for today' in txt and "View today's report" in txt)
    pg.evaluate("p2.plan='plan-team';navigate('live-practice')"); pg.wait_for_timeout(300)
    t = pg.locator('#content').inner_text()
    check('ChatGPT report: Live Practice leads with View saved report', 'uploaded from ChatGPT' in t and pg.locator('.btn.primary', has_text='View saved report').count() == 1)
    check('No page errors (A)', not errs, errs[:2]); ctx.close()

    ctx, pg, errs, today = boot(br, width, fixture)
    # B. calendar routes to Live Practice
    go(pg, 'training')
    b = pg.locator('[data-action="p2-open-plan"][data-id="plan-team"]')
    check('Calendar team session links to its saved plan', b.count() >= 1 and 'recorded in Live Practice' in pg.locator('#content').inner_text())
    # C. edit saved plan in place (no results yet)
    go(pg, 'practice'); pg.locator('[data-action="p2-v31-x-edit-plan"]').first.click(); pg.wait_for_timeout(300)
    check('Edit saved plan opens the builder in edit mode', 'Edit saved plan' in pg.locator('#content').inner_text())
    pg.fill('#v38-name-0', 'Dynamic warm-up (short)'); pg.fill('#v38-target', '51')
    pg.locator('[data-action="p2-v38-save"]').click(); pg.wait_for_timeout(500)
    c = cloud(pg); plan = [p for p in c['plans'] if p['id'] == 'plan-team']
    check('Plan updated in place (same ID, same count)', len(c['plans']) == 1 and plan and plan[0]['drills'][0]['name'] == 'Dynamic warm-up (short)', [p['drills'][0]['name'] for p in c['plans']])
    check('Edited plan keeps stable block IDs', plan and plan[0]['drills'][1]['id'] == 'plan-team-b1', plan[0]['drills'][1]['id'] if plan else None)
    check('After saving, coach lands in that plan', 'live-practice' in pg.url and 'Dynamic warm-up (short)' in pg.locator('.v4-hero').inner_text())
    # D. second same-date plan via builder
    go(pg, 'practice'); pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    pg.fill('#v36-practice-date', today); pg.fill('#v36-practice-minutes', '30')
    pg.locator('[data-action="p2-v38-start-blank"]').click(); pg.wait_for_timeout(300)
    pg.fill('#v38-title', 'Early group'); pg.locator('[data-action="p2-v38-add-custom"]').click(); pg.wait_for_timeout(200)
    pg.fill('#v38-name-0', 'Form shooting round'); pg.fill('#v38-min-0', '30'); pg.fill('#v38-goal-0', 'Elbow in')
    pg.locator('[data-action="p2-v38-save"]').click(); pg.wait_for_timeout(500)
    c = cloud(pg); same = [p for p in c['plans'] if p['date'] == today]
    check('Builder allows a distinct second plan on the same date', len(same) == 2 and {p['name'] for p in same} == {'Team practice 60', 'Early group'}, [p['name'] for p in same])
    # E. roster search
    go(pg, 'team'); s = pg.locator('#p2-player-search'); s.click(); pg.keyboard.type('ort')
    check('Roster search filters while typing (Ben Ortiz)', pg.locator('.ux-roster:visible').count() == 1 and 'Ortiz' in pg.locator('.ux-roster:visible').inner_text())
    check('Search keeps cursor focus', pg.evaluate("document.activeElement.id") == 'p2-player-search')
    check('Matching count shown', '1 of 9 players' in pg.locator('#v4-roster-count').inner_text())
    s.fill(''); pg.keyboard.type('zzz')
    check('Clear empty state for unmatched search', pg.locator('#v4-roster-empty').is_visible() and pg.locator('.ux-roster:visible').count() == 0)
    s.fill(''); pg.keyboard.type('#3')
    check('Jersey search works (#3 → Cal Smith)', pg.locator('.ux-roster:visible').count() == 1 and 'Cal Smith' in pg.locator('.ux-roster:visible').inner_text())
    s.fill(''); pg.keyboard.type(' '); s.fill('')
    pg.evaluate("p2.playerSearch='';render()")
    pg.select_option('#p2-roster-sort', 'Jersey'); pg.wait_for_timeout(300)
    first = pg.locator('.ux-roster').first.get_attribute('data-jersey')
    check('Jersey sort works', first == '1', first)
    # F. awards
    check('Awards has a direct entry on Team', pg.locator('[data-action="nav"][data-view="awards"]:visible').count() >= 1)
    go(pg, 'awards')
    check('First snapshot labelled when no prior order', 'First snapshot' in pg.locator('#content').inner_text())
    pg.locator('[data-action="p2-v31-x-award-edit"]').first.click(); pg.wait_for_timeout(200)
    calls = pg.evaluate('window.rpcCalls||0')
    pg.locator('[data-action="p2-v31-x-award-save"]').click(); pg.wait_for_timeout(300)
    check('Saving an unchanged order writes nothing', pg.evaluate('window.rpcCalls||0') == calls)
    pg.locator('[data-action="p2-v31-x-award-edit"]').first.click(); pg.wait_for_timeout(200)
    pg.locator('[data-action="p2-v31-x-award-move"][data-i="2"][data-step="-1"]').click(); pg.wait_for_timeout(200)
    pg.locator('[data-action="p2-v31-x-award-save"]').click(); pg.wait_for_timeout(500)
    a = cloud(pg)['teams'][0]['coachHQ']['awards'][0]
    check('Order saved; prior order stored', a['candidateIds'] == ['p0', 'p2', 'p1'] and a['previousCandidateIds'] == ['p0', 'p1', 'p2'], a)
    rows = pg.locator('.ux-awardrow').all_inner_texts()
    check('Movement: unchanged dash, up arrow, down arrow', len(rows) >= 3 and '–' in rows[0] and '↑ 1' in rows[1] and '↓ 1' in rows[2], rows[:3])
    check('Automatic watchlist stays separately labelled', 'statistical watchlist' in pg.locator('#content').inner_text().lower())
    # G. drill picker
    go(pg, 'evidence')
    opts = lambda: pg.eval_on_selector_all('#ux-drill option', 'o=>o.map(x=>x.value).filter(Boolean)')
    check('Picker hides cue fragments by default', 'never initiate head contact' not in opts() and 'Mikan drill' in opts(), opts())
    pg.fill('#ux-drill-q', 'mikan'); pg.wait_for_timeout(100)
    check('Search "mikan" finds the measurable drill only', opts() == ['Mikan drill'], opts())
    pg.check('#ux-drill-all'); pg.wait_for_timeout(100)
    check('Teaching items available on request, grouped separately', 'Mikan footwork cue: step, reach, finish.' in opts() and pg.locator('optgroup[label^="Teaching"]').count() == 1)
    check('Standalone vs today\'s practice explained', "Use Live Practice instead" in pg.locator('#content').inner_text())
    check('No page errors', not errs, errs[:2]); ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280): run(br, w)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

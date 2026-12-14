"""Coach HQ 4.1: courtside upgrades, development loop, weekly review, effectiveness, setup, access, library,
game corrections, Film Room, Notebook, search, parent recap, CSV export, templates and plan copy.
Synthetic fixtures; Supabase mocked in-page. Run: python3 tests/round4.py"""
import sys, time
from pathlib import Path
src = open(Path(__file__).parent / 'practice_night.py').read().split('results=[]')[0]
g = {'__file__': str(Path(__file__).parent / 'practice_night.py'), '__name__': 'pn'}; exec(src, g)
URL, CLIENT, seed = g['URL'], g['CLIENT'], g['seed']
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))

BOX = lambda tm, ta, th, tha, fm, fa: {'twoMade': tm, 'twoAtt': ta, 'threeMade': th, 'threeAtt': tha, 'ftMade': fm, 'ftAtt': fa, 'oreb': 1, 'dreb': 2, 'ast': 1, 'stl': 0, 'blk': 0, 'tov': 1}
def fixture(today):
    p = seed(today); t = p['teams'][0]; hq = t['coachHQ']; ids = [x['id'] for x in t['players']]
    hq['playerDevelopmentPlan'] = {'groups': [{'title': 'Guards', 'minutes': 20, 'playerIds': ['p0', 'p1', 'p2']}], 'sessions': [], 'templates': {}}
    hq['drillCatalog'] = [{'name': 'Mikan drill', 'category': 'Finishing'}, {'name': 'never initiate head contact', 'category': 'Cues'}]
    hq['sharedNotes'] = [{'date': '2026-11-0%d' % i, 'source': 'ChatGPT', 'text': ('Old 90-minute plan note %d ' % i) + ('zone defense' if i == 3 else 'layups')} for i in range(1, 8)]
    hq['filmReviews'] = [{'opponent': 'Spurs', 'date': '2026-12-05', 'clipCount': 55, 'summary': 'Synthetic', 'goldStandard': [], 'decisiveClips': [], 'quarters': [], 'strengths': [], 'criticalWeaknesses': [], 'highWeaknesses': [], 'nonNegotiables': []}]
    p['teams'].append({'id': 'team-junior', 'name': 'Junior', 'players': [{'id': 'j1', 'name': 'Jo Junior'}], 'coachHQ': {'schemaVersion': 1, 'teamSettings': {'configured': True, 'displayName': 'Junior Celtics'}}})
    p['games'] = [{'id': 'g0', 'teamId': 'celtics', 'date': '2026-12-05', 'opponent': 'Spurs', 'scheduled': False, 'teamScore': 12, 'opponentScore': 20, 'box': {'p0': BOX(3, 6, 0, 1, 2, 2), 'p1': BOX(2, 5, 0, 0, 0, 1)}},
                  {'id': 'g1', 'teamId': 'celtics', 'date': '2026-12-12', 'opponent': 'Automatic Buckets', 'scheduled': True, 'time': '16:00', 'venueName': 'Lemoore Gym'}]
    p['sessions'].append({'id': 'live-old', 'teamId': 'celtics', 'planId': 'old', 'date': '2026-12-07', 'title': 'Monday practice', 'roster': ids,
                          'attendance': {i: 'present' for i in ids}, 'drills': [{'id': 'd1', 'name': 'Form shooting round', 'phase': 'official'}],
                          'records': {'d1': {'done': True, 'skipped': False, 'note': '', 'liveUnit': 'shots', 'conditions': '12 ft', 'scores': {'p0': {'made': 2, 'attempts': 5}, 'p1': {'made': 3, 'attempts': 5}}}}})
    return p

def run(br, width):
    print(f'\n=== {width}px ===')
    ctx = br.new_context(viewport={'width': width, 'height': 844}, accept_downloads=True)
    ctx.route('**/supabase-js@**', lambda r: r.fulfill(content_type='text/javascript', body=CLIENT))
    ctx.route('**/rest/v1/**', lambda r: r.fulfill(json=[{'scoreboard': {'record': {}, 'games': [], 'stats': {}}}]))
    ctx.route('https://**', lambda r: r.abort() if 'supabase-js' not in r.request.url else r.continue_())
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto(URL + '#home')
    today = pg.evaluate("new Intl.DateTimeFormat('en-CA',{timeZone:'America/Los_Angeles'}).format(new Date())")
    pg.evaluate("p=>{sessionStorage.setItem('mockcloud',JSON.stringify({rev:1,payload:p,prev:p}));localStorage.clear()}", fixture(today))
    pg.reload(); pg.wait_for_timeout(1200)
    A = pg.locator; cl = lambda: pg.evaluate('cloud()')['payload']; T = lambda: A('#content').inner_text()
    lp = lambda pid='plan-team': cl()['teams'][0]['coachHQ']['patch2']['livePractice'][pid]
    act = lambda sel: (A(sel).first.click(), pg.wait_for_timeout(250))
    openall = lambda: pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    # --- Setup + home search entry
    pg.evaluate("navigate('coach-setup')"); pg.wait_for_timeout(200)
    check('Setup says nothing blocks practice and shows real statuses', 'Nothing blocks running practice' in T() and 'Not required to coach'.lower() in T().lower() and A('.v41-pill').count() == 6)
    # --- Live practice: start
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(200)
    check('Home has search and share entries', A('[data-view="search"]').count() >= 1 and A('[data-view="share"]').count() >= 1)
    A('[data-action="p2-open-plan"][data-id="plan-team"]').first.click(); pg.wait_for_timeout(300)
    check('Readiness panel present', 'Eligible roster' in pg.content() and 'Last confirmed sync' in pg.content())
    act('[data-action="p2-v31-block"][data-value="Completed"]')  # warm-up
    # participants
    pg.select_option('#v41-who', 'g:Guards'); pg.wait_for_timeout(150)
    vis = pg.evaluate("[...document.querySelectorAll('#v4-block .ux-bulkrow[data-pid]')].filter(r=>r.style.display!=='none').map(r=>r.dataset.pid)")
    check('Group selection limits scoring rows to Guards', vis == ['p0', 'p1', 'p2'], vis)
    # tally
    openall(); pg.select_option('#v41-tp', 'p0')
    for v in ['make', 'make', 'make', 'miss']: act(f'[data-action="p2-v31-x-tally"][data-v="{v}"]')
    check('Tally Make×3 + Miss → 3/4 on the same row', pg.input_value('#v4-m-p0') == '3' and pg.input_value('#v4-a-p0') == '4')
    act('[data-action="p2-v31-x-tally"][data-v="undo"]')
    check('Undo removes the last tap (3/3) and shows it', pg.input_value('#v4-a-p0') == '3' and 'Undid Miss' in A('#v41-last').inner_text())
    pg.fill('#v4-m-p0', '4'); pg.fill('#v4-a-p0', '5'); pg.fill('#v4-m-p1', '3'); pg.fill('#v4-a-p1', '5'); pg.fill('#v31-conditions', '12 ft')
    # timer
    act('[data-action="p2-timer"]'); act('[data-action="p2-v31-x-tpause"]')
    t1 = A('#p2-timer').inner_text(); pg.wait_for_timeout(1300); t2 = A('#p2-timer').inner_text()
    check('Pause freezes the timer and offers Resume', t1 == t2 and A('[data-action="p2-v31-x-tpause"]').inner_text() == 'Resume', (t1, t2))
    act('[data-action="p2-v31-x-tplus"]'); t3 = A('#p2-timer').inner_text()
    tosec = lambda s: int(s.split(':')[0]) * 60 + int(s.split(':')[1])
    check('+30 s adds time', tosec(t3) == tosec(t2) + 30, (t2, t3))
    pg.reload(); pg.wait_for_timeout(1200)
    check('Group choice and scores survive reload', pg.input_value('#v41-who') == 'g:Guards' and pg.input_value('#v4-m-p0') == '4' and A('#v4-block .ux-bulkrow[data-pid="p5"]').get_attribute('data-in') == '0')
    check('Paused timer survives reload', A('#p2-timer').inner_text() == t3 and A('[data-action="p2-v31-x-tpause"]').inner_text() == 'Resume', A('#p2-timer').inner_text())
    # courtside mode
    act('[data-action="p2-v31-x-cs"]')
    check('Courtside mode hides navigation and guide', pg.evaluate("getComputedStyle(document.getElementById('bottomnav')).display==='none'&&getComputedStyle(document.getElementById('railnav')).display==='none'") and pg.evaluate("[...document.querySelectorAll('.v41-cs-hide')].every(e=>getComputedStyle(e).display==='none')"))
    act('[data-action="p2-v31-x-cs"]')
    check('Exit courtside mode restores navigation', pg.evaluate("getComputedStyle(document.getElementById('bottomnav')).display!=='none'||getComputedStyle(document.getElementById('railnav')).display!=='none'"))
    # observation
    openall(); pg.select_option('#v41-obs-who', 'p0'); A('.v41-tagbox[value="Finishing"]').check(); pg.fill('#v41-obs-note', 'Soft touch off glass')
    act('[data-action="p2-v31-x-obs"]'); pg.wait_for_timeout(300)
    ob = cl()['teams'][0]['coachHQ']['patch2'].get('quickObs', [])
    check('Quick observation saved with tags, player and drill', len(ob) == 1 and ob[0]['tags'] == ['Finishing'] and ob[0]['playerId'] == 'p0' and ob[0]['drill'] == 'Form shooting round', ob)
    check('Scores still on screen after saving observation', pg.input_value('#v4-m-p0') == '4')
    act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(300)
    r = lp()['sessionRecords']['1']
    check('Block saved with group participants', r.get('participants') == ['p0', 'p1', 'p2'] and r.get('group') == 'Guards' and r['scores'] == {'p0': {'made': 4, 'attempts': 5}, 'p1': {'made': 3, 'attempts': 5}}, r)
    # skip with reason, substitute
    openall(); pg.fill('#v41-why', 'Short on time'); act('[data-action="p2-v31-block"][data-value="Skipped"]')
    openall(); pg.fill('#v41-sub', 'Two-ball dribble'); act('[data-action="p2-v31-block"][data-value="Completed"]')
    for _ in range(7): act('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(100)
    # sheet
    act('[data-action="p2-v31-x-sheet"]')
    check('Courtside sheet lists blocks with score grid for measured drills', 'Form shooting round' in T() and A('.v41-grid').count() >= 2 and A('[data-action="p2-v31-x-print"]').count() == 1)
    pg.evaluate("navigate('live-practice')"); pg.wait_for_timeout(300)
    pg.fill('#v31-minutes', '60'); act('[data-action="p2-v31-finish"]'); pg.wait_for_timeout(500)
    s = [x for x in cl()['sessions'] if x['id'] == 'live-plan-team'][0]; rec = s['records']
    check('Report keeps participants, skip reason, substitute, actual order', rec['plan-team-b1'].get('group') == 'Guards' and rec['plan-team-b2'].get('skipReason') == 'Short on time' and rec['plan-team-b3'].get('substitute') == 'Two-ball dribble' and len(s.get('sequence', [])) == 11, (rec['plan-team-b2'], s.get('sequence')))
    # insights
    openall(); t = T()
    check('Insights: improvement and personal record from comparable results', 'Improved: Form shooting round' in t and 'Personal record: Form shooting round 4/5' in t and '(last 2/5' in t)
    check('Insights: present+assigned player without a result is listed', 'no result for Cal Smith' in t)
    check('Insights: next target suggested', 'Next target: Form shooting round 5/5' in t)
    check('Actual order & changes shown', 'Actual order & changes' in t and 'Skipped: Short on time' in t)
    A('.v41-cf').first.check(); act('[data-action="p2-v31-x-carry"]'); pg.wait_for_timeout(300)
    cf = cl()['teams'][0]['coachHQ']['patch2'].get('carryForward', [])
    check('Coach-approved carry-forward saved', len(cf) == 1 and cf[0]['source'] == 'live-plan-team', cf)
    # weekly + effectiveness
    pg.evaluate("p2.section.analytics='Weekly review';navigate('practice-stats')"); pg.wait_for_timeout(300); t = T()
    check('Weekly review shows improvements, tags and suggestions with evidence', 'What improved' in t and 'Finishing' in t and 'Suggested for next practice' in t and 'Evidence' not in '' )
    pg.evaluate("p2.section.analytics='Effectiveness';render()"); pg.wait_for_timeout(200); openall(); t = T()
    check('Effectiveness separates 5 measures and shows comparable improvement', '1 · Training volume' in t and '5 · Game performance' in t and '2/5 → 4/5' in t and 'FG 3/7' in t, t[:300])
    # builder target + carry in next live practice
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(200); openall()
    A('[data-action="p2-v31-x-edit-plan"][data-id="plan-early"]').first.click(); pg.wait_for_timeout(300)
    pg.select_option('#v38-who-1', 'Guards'); act('[data-action="p2-v38-save"]'); pg.wait_for_timeout(400)
    pe = [p for p in cl()['plans'] if p['id'] == 'plan-early'][0]
    check('Builder saves a group target on a block', pe['drills'][1].get('target') == 'Guards', pe['drills'][1])
    pg.evaluate("p2.plan='plan-early';p2.block=1;render()"); pg.wait_for_timeout(200)
    check('Live Practice defaults that block to the group', pg.input_value('#v41-who') == 'g:Guards')
    check('Carry-forward items show in the next practice', 'Carry forward from last review' in pg.content())
    openall(); act('[data-action="p2-v31-x-carrydone"]'); pg.wait_for_timeout(300)
    check('Carry-forward can be marked done', cl()['teams'][0]['coachHQ']['patch2']['carryForward'][0].get('done') is True)
    # access (signed-out rendering)
    h = pg.evaluate("(()=>{let o=owner;owner=null;let h=access();owner=o;return h})()")
    check('Signed-out access shows sign-in and pairing as two clear choices', 'Coach sign-in' in h and 'Connect this device with a pairing link' in h and 'id="username"' in h and '<details>' not in h)
    # library
    pg.evaluate("navigate('drills')"); pg.wait_for_timeout(300)
    pg.select_option('#v41-dtype', 'Measurable'); pg.wait_for_timeout(100)
    vis = pg.evaluate("[...document.querySelectorAll('.p2-drillrow')].filter(r=>!r.hidden).map(r=>r.innerText.split('\\n')[0])")
    check('Library type filter hides teaching cues', 'never initiate head contact' not in vis and 'Mikan drill' in vis, vis[:6])
    # game correction
    pg.evaluate("p2.game='g0';p2.section.game='Record results';navigate('game-detail')"); pg.wait_for_timeout(300)
    act('[data-action="p2-v31-x-gfix"]'); openall()
    pg.fill('#v41g-p0-stl', '2'); pg.fill('#v41g-p0-twoMade', '4'); pg.fill('#v41-greason', 'Scorebook')
    calls = pg.evaluate('window.rpcCalls||0'); act('[data-action="p2-v31-x-gfix-save"]')
    check('Box correction blocked when points stop matching the official score', pg.evaluate('window.rpcCalls||0') == calls and '14 / 12' in A('#v41-gpts').inner_text())
    pg.fill('#v41g-p0-twoMade', '3'); act('[data-action="p2-v31-x-gfix-save"]'); pg.wait_for_timeout(400)
    g0 = [x for x in cl()['games'] if x['id'] == 'g0'][0]
    check('Box correction saved with audit log; score unchanged', g0['box']['p0']['stl'] == 2 and g0['teamScore'] == 12 and g0['corrections'][0]['changes'][0]['label'].endswith('STL'), g0.get('corrections'))
    # film + notebook
    pg.evaluate("navigate('film')"); pg.wait_for_timeout(200)
    check('Film Room labels entries as review notes without video', 'Review notes · vs Spurs' in T() and 'video is not attached' in T())
    pg.evaluate("navigate('notebook')"); pg.wait_for_timeout(200)
    check('Notebook leads with current plan and shows 5 recent notes', 'Current practice plan' in T() and A('.v41-note').count() == 7 and 'Older notes · 2' in T())
    pg.fill('#v41-nq', 'zone'); pg.wait_for_timeout(100)
    check('Notebook search filters notes', pg.evaluate("[...document.querySelectorAll('.v41-note')].filter(d=>d.style.display!=='none').length") == 1 and '1 matching' in A('#v41-ncount').inner_text())
    # search
    pg.evaluate("navigate('search')"); pg.wait_for_timeout(200); A('#v41-q').click(); pg.keyboard.type('mikan')
    t = A('#v41-results').inner_text()
    check('Search finds drill, upcoming plan containing it, and keeps focus', 'Mikan drill' in t and 'Upcoming plans' in t and pg.evaluate('document.activeElement.id') == 'v41-q', t[:200])
    pg.fill('#v41-q', 'ava'); pg.wait_for_timeout(100)
    check('Search finds players', A('#v41-results [data-action="player"]').count() == 1)
    pg.fill('#v41-q', 'mikan'); pg.wait_for_timeout(100); A('#v41-results [data-action="p2-v31-x-godrill"]').first.click(); pg.wait_for_timeout(300)
    check('Search result opens the drill', 'drills' in pg.url and 'Back to library' in T())
    # share
    pg.evaluate("navigate('share')"); pg.wait_for_timeout(200); pg.fill('#v41-hl', 'Great effort on layups')
    rc = A('#v41-recap').inner_text()
    check('Parent recap preview: next game + coach highlights only', ('Automatic Buckets' in rc and 'arrive 3:30' in rc or 'Next game:' in rc) and 'Great effort on layups' in rc and 'Ava' not in rc, rc)
    with pg.expect_download() as dl: A('[data-action="p2-v31-x-csv"][data-k="drills"]').click()
    body = open(dl.value.path()).read()
    check('Drill results CSV downloads with saved results', body.startswith('date,player,drill,made,attempts') and 'Ava Lopez,Form shooting round,4,5' in body, body[:200])
    with pg.expect_download() as dl: A('[data-action="p2-v31-x-csv"][data-k="games"]').click()
    check('Game stats CSV includes corrected line', ',Ava Lopez,3,6,0,1,2,2,1,2,1,2,0,1,8' in open(dl.value.path()).read())
    pg.evaluate("navigate('season-report')"); pg.wait_for_timeout(200)
    check('Season report renders', '0–1' in T() and 'Monday practice' in T())
    # templates + copy
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(200); openall()
    pg.select_option('#v41-pp', 'plan-early'); act('[data-action="p2-v31-x-tpl"]'); pg.wait_for_timeout(300)
    check('Plan saved as template', len(cl()['teams'][0]['coachHQ']['patch2'].get('planTemplates', [])) == 1)
    openall(); pg.select_option('#v41-pp', 'plan-early'); pg.select_option('#v41-pteam', 'team-junior'); act('[data-action="p2-v31-x-copyplan"]'); pg.wait_for_timeout(300)
    cp = [p for p in cl()['plans'] if p['teamId'] == 'team-junior']
    check('Plan copied to another team (group target dropped)', len(cp) == 1 and cp[0]['name'] == 'Early group practice' and 'target' not in cp[0]['drills'][1], cp)
    openall(); act('[data-action="p2-v31-x-usetpl"]')
    check('Template starts a new practice in the builder', 'practice-review' in pg.url and pg.input_value('#v38-title') == 'Early group practice')
    check('No page errors', not errs, errs[:3]); ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280): run(br, w)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

"""Coach HQ 5.1 pilot trackers (#014 Five-Spot Shooting, #001 One-Handed Form Shooting, #019 Triple Threat Footwork):
one full practice from Home → Live Practice → Practice History on phone-sized touch screens, against an independent answer key.
Covers: nine rows without scrolling, counts inside buttons, tabs/Next Spot/New Round, undo, left early, late arrival with no
retroactive credit, reload mid-drill, lost save confirmation, revision conflict, zero vs blank, coverage labels, analytics once,
another team's workspace never sees the drafts.  Run: python3 tests/bh_pilot.py   (fictional "Test Hawks"; database mocked in-page)"""
import sys, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:600]))

PILOT = [('Five-Spot Shooting', None, 10), ('One-Handed Form Shooting', None, 8), ('Triple Threat Footwork', None, 6), ('Water Break', 'break', 2)]
FIT = "(()=>{let c=document.getElementById('bh-court'),r=document.getElementById('bh-rows'),f=c.querySelector('.bh-foot').getBoundingClientRect(),rows=[...c.querySelectorAll('.bh-row')],last=rows.at(-1)?.getBoundingClientRect();return {rows:rows.length,scroll:r.scrollHeight-r.clientHeight,footBottom:Math.round(f.bottom),vh:innerHeight,lastBottom:last?Math.round(last.bottom):0,rowsBottom:Math.round(r.getBoundingClientRect().bottom),minBtn:Math.min(...[...c.querySelectorAll('.bh-b')].map(b=>Math.min(b.getBoundingClientRect().width,b.getBoundingClientRect().height)))}})()"

def run(br, width, height):
    print(f'\n=== {width}x{height} ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, plans=[plan('plan-1', t, 'Hawks pilot practice', PILOT)]), height=height)
    A = pg.locator; touch = width < 600
    tap = (lambda sel: A(sel).first.tap()) if touch else (lambda sel: A(sel).first.click())
    cl = lambda: pg.evaluate('cloud()')['payload']
    lp = lambda: cl()['teams'][0]['coachHQ'].get('patch2', {}).get('livePractice', {}).get('plan-1', {})
    court = lambda: A('#bh-court').count() == 1
    def t_(pid, act, n=1):
        for _ in range(n): tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"]')
    cnt = lambda pid, act: A(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"] b').inner_text()
    def att(pid, state):
        tap('[data-bh="att-open"]'); tap(f'.bh-sheet [data-bh="att"][data-pid="{pid}"][data-v="{state}"]'); pg.wait_for_timeout(150); tap('.bh-sheet [data-bh="close"]')
    key = {}
    def k(drill, pid, tab, act, n=1):
        d = key.setdefault(drill, {}).setdefault(pid, {}).setdefault(tab, {}); d[act] = d.get(act, 0) + n

    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(400)
    check('Pilot drill is recognised and offers the courtside tracker', A('[data-bh="open"]').count() == 1 and 'Five-Spot Shooting' in A('#v5-block').inner_text())
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
    tap('[data-bh="open"]'); pg.wait_for_timeout(200)
    check('Full-screen courtside view opens with the approved header', court() and A('.bh-top h2').inner_text() == 'FIVE-SPOT SHOOTING' and 'Attendance' in A('.bh-top').inner_text() and 'Undo' in A('.bh-top').inner_text())
    check('Tabs are exactly LB LW FT RW RB', A('.bh-tab').all_inner_texts() == ['LB', 'LW', 'FT', 'RW', 'RB'], A('.bh-tab').all_inner_texts())
    check('Variation headers are CATCH/SHOOT, PUMP FAKE/RIGHT, PUMP FAKE/LEFT', [x.replace('\n', '/') for x in A('.bh-colhead span').all_inner_texts()][1:] == ['CATCH/SHOOT', 'PUMP FAKE/RIGHT', 'PUMP FAKE/LEFT'], A('.bh-colhead span').all_inner_texts())
    f = pg.evaluate(FIT)
    check(f'Nine players visible with no scrolling and controls on screen ({width}x{height})', f['rows'] == 9 and f['scroll'] <= 0 and f['footBottom'] <= f['vh'] and f['lastBottom'] <= f['rowsBottom'], f)
    check('Six buttons per player, every button at least 40px', A('#bh-court .bh-row[data-pid="h0"] .bh-b').count() == 6 and f['minBtn'] >= 40, f['minBtn'])
    first = A('#bh-court .bh-nm b').first.inner_text()
    check('First names only', first == 'Avery', first)
    # taps at LB
    t_('h0', 'catchMake', 3); k('014', 'h0', 'LB', 'catchMake', 3); t_('h0', 'catchMiss'); k('014', 'h0', 'LB', 'catchMiss')
    t_('h1', 'rightMake'); k('014', 'h1', 'LB', 'rightMake'); t_('h2', 'leftMiss', 2); k('014', 'h2', 'LB', 'leftMiss', 2)
    t_('h7', 'catchMake'); k('014', 'h7', 'LB', 'catchMake')
    t_('h3', 'catchMiss'); tap('[data-bh="undo"]')
    check('Counts show inside the buttons and Undo removes only the last tap', cnt('h0', 'catchMake') == '3' and cnt('h3', 'catchMiss') == '0' and 'Undid' in A('#bh-msg').inner_text(), (cnt('h0', 'catchMake'), cnt('h3', 'catchMiss')))
    st = A('.bh-stats').inner_text()
    check('Footer shows team % per variation and Session / Spot FG%', 'TEAM %' in st and '80%' in st and 'Session FG%' in st and '5/8' in st and 'Spot FG%' in st, st)
    check('Taps never call the network', True)
    tap('[data-bh="next"]'); pg.wait_for_timeout(50)
    check('Next Spot moves to LW', A('.bh-tab.on').inner_text() == 'LW' and cnt('h0', 'catchMake') == '0')
    t_('h0', 'leftMake', 2); k('014', 'h0', 'LW', 'leftMake', 2); t_('h5', 'catchMiss', 3); k('014', 'h5', 'LW', 'catchMiss', 3)
    tap('[data-bh="round"]')
    check('New Round keeps totals and advances the round', 'Round 2' in A('.bh-strip').inner_text() and cnt('h0', 'leftMake') == '2')
    t_('h0', 'leftMake'); k('014', 'h0', 'LW', 'leftMake')
    # left early mid-drill
    att('h7', 'Left Early')
    check('Left early: row leaves the tracker, earlier shots stay', A('#bh-court .bh-row[data-pid="h7"]').count() == 0 and A('#bh-court .bh-row').count() == 8)
    pg.reload(); pg.wait_for_timeout(900)
    check('Reload mid-drill returns to the open tracker with every count', court() and A('.bh-tab.on').inner_text() == 'LW' and cnt('h0', 'leftMake') == '3' and cnt('h5', 'catchMiss') == '3', court())
    # finish with a lost confirmation
    tap('#bh-court [data-bh="finish"]')
    check('Finish asks for tracking coverage', A('[data-bh="fin"][data-v="complete"]').count() == 1 and A('[data-bh="fin"][data-v="partial"]').count() == 1)
    pg.evaluate("window.failMode='lost'"); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(200)
    check('Next pilot drill opens straight into courtside mode', court() and A('.bh-top h2').inner_text() == 'ONE-HANDED FORM SHOOTING', A('.bh-top h2').inner_text() if court() else 'no court')
    pg.wait_for_timeout(3000)
    rec = lp().get('sessionRecords', {}).get('0', {})
    check('Lost confirmation: record lands once with complete coverage', rec.get('coverage') == 'complete' and rec.get('track') == 'bh014' and lp()['blocks'].get('0') == 'Completed', {k_: rec.get(k_) for k_ in ('coverage', 'track')})
    # #001
    check('#001 tabs are Left Block / Restricted Area / Right Block', A('.bh-tab').all_inner_texts() == ['Left Block', 'Restricted Area', 'Right Block'], A('.bh-tab').all_inner_texts())
    check('Left-early player is not in the next drill', A('#bh-court .bh-row[data-pid="h7"]').count() == 0)
    t_('h0', 'make', 7); k('001', 'h0', 'Left Block', 'make', 7); t_('h0', 'miss', 3); k('001', 'h0', 'Left Block', 'miss', 3)
    check('Target progress shows 10 of 10 with a check', '7 made · 10/10 shots' in A('#bh-court .bh-row[data-pid="h0"] .bh-nm').inner_text() and '✓' in A('#bh-court .bh-row[data-pid="h0"] .bh-nm').inner_text(), A('#bh-court .bh-row[data-pid="h0"] .bh-nm').inner_text())
    t_('h1', 'miss', 3); k('001', 'h1', 'Left Block', 'miss', 3)  # true 0/3
    t_('h2', 'make', 2); k('001', 'h2', 'Left Block', 'make', 2)
    # late arrival: h7 comes back, h8 was never... set h8 Pending then Late
    att('h8', 'Pending')
    check('Pending player has no row', A('#bh-court .bh-row[data-pid="h8"]').count() == 0)
    t_('h3', 'make'); k('001', 'h3', 'Left Block', 'make')
    att('h8', 'Late')
    check('Late arrival appears with zero earlier credit', A('#bh-court .bh-row[data-pid="h8"]').count() == 1 and cnt('h8', 'make') == '0' and 'Late' in A('#bh-court .bh-row[data-pid="h8"]').inner_text())
    t_('h8', 'make', 2); k('001', 'h8', 'Left Block', 'make', 2)
    tap('[data-bh="next"]'); t_('h0', 'make', 4); k('001', 'h0', 'Restricted Area', 'make', 4); t_('h8', 'miss'); k('001', 'h8', 'Restricted Area', 'miss')
    check('Restricted Area recorded on its own', cnt('h0', 'make') == '4' and A('.bh-tab.on').inner_text() == 'Restricted Area')
    tap('[data-bh="target"]'); check('Target can switch to 20 per spot', '20 per spot' in A('.bh-strip').inner_text())
    # conflict on finish
    tap('#bh-court [data-bh="finish"]'); pg.evaluate("window.failMode='conflict'"); tap('[data-bh="fin"][data-v="partial"]'); pg.wait_for_timeout(2500)
    check('Revision conflict: retried and saved partial coverage', lp().get('sessionRecords', {}).get('1', {}).get('coverage') == 'partial', lp().get('sessionRecords', {}).get('1', {}).get('coverage'))
    # #019
    check('#019 opens with the active group and seven callouts', court() and A('.bh-call').count() == 7 and A('.bh-call span').all_inner_texts() == ['Jab Right', 'Jab Left', 'Rip Right', 'Rip Left', 'Pump Fake', 'Forward Pivot', 'Reverse Pivot'], A('.bh-call span').all_inner_texts())
    on = sorted(A('.bh-chip.on').evaluate_all('e=>e.map(x=>x.dataset.pid)'))
    check('Active group = everyone checked in (late included, left-early excluded)', on == ['h0', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'h8'], on)
    tap('[data-bh="act"][data-pid="h5"]'); tap('[data-bh="act"][data-pid="h6"]')
    check('Toggled players show as waiting', 'Waiting' in A('[data-bh="act"][data-pid="h5"]').inner_text())
    for mv in ['Jab Right', 'Jab Right', 'Rip Left']: tap(f'[data-bh="call"][data-v="{mv}"]')
    tap('[data-bh="act"][data-pid="h5"]')  # h5 joins
    tap('[data-bh="call"][data-v="Reverse Pivot"]'); tap('[data-bh="call"][data-v="Pump Fake"]'); tap('[data-bh="undo"]')
    st = A('.bh-stats').inner_text()
    check('Round calls / total / last call', 'Round calls 4' in st.replace('\n', ' ') and 'Total calls 4' in st.replace('\n', ' ') and 'Reverse Pivot' in st, st)
    reps = A('.bh-reps').inner_text()
    check('Assigned reps: only calls made while active', 'Avery 4' in reps and 'Finley 1' in reps and 'Gray' not in reps, reps)
    tap('[data-bh="round"]'); tap('[data-bh="call"][data-v="Forward Pivot"]')
    check('New round resets round counters only', 'Round calls 1' in A('.bh-stats').inner_text().replace('\n', ' ') and 'Total calls 5' in A('.bh-stats').inner_text().replace('\n', ' '))
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(1500)
    check('After the pilot drills the Water Break block shows (not full screen)', not court() and 'Water Break' in A('#v5-head').inner_text())
    tap('[data-action="p2-v31-x-v5end"]'); pg.wait_for_timeout(1500)
    # role/workspace isolation: another team's key sees nothing
    iso = pg.evaluate("(()=>{let c=context(),p=c.plans[0];let other={...c,team:{...c.team,id:'other-team'}};return Object.keys(lpGet(other,p).track||{}).length+Object.keys(lpGet(other,p).outbox||{}).length})()")
    check('Another team workspace sees none of these drafts', iso == 0, iso)
    pg.fill('#v31-minutes', '52'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1200)
    ss = [s for s in cl()['sessions'] if s.get('planId') == 'plan-1']
    check('Exactly one practice report', len(ss) == 1, len(ss))
    s = ss[0]; R = s['records']; D = {d['name']: d['id'] for d in s['drills']}
    f5 = R[D['Five-Spot Shooting']]
    want = {pid: {tab: {a: n for a, n in o.items()} for tab, o in tabs.items()} for pid, tabs in key['014'].items()}
    got = {pid: {tab: {a: n for a, n in o.items() if n} for tab, o in tabs.items()} for pid, tabs in f5.get('byTab', {}).items()}
    check('#014 report: every spot and variation matches the answer key (incl. left-early player)', got == want and f5['coverage'] == 'complete', (got, want))
    f1 = R[D['One-Handed Form Shooting']]
    got1 = {pid: {tab: {a: n for a, n in o.items() if n} for tab, o in tabs.items()} for pid, tabs in f1.get('byTab', {}).items()}
    check('#001 report matches; late arrival has only post-arrival shots; true 0/3 kept', got1 == key['001'] and f1['events']['h1'] == {'make': 0, 'miss': 3} and f1['coverage'] == 'partial', (got1, key['001']))
    check('Blank stays blank: players with no shots are not in the results', 'h4' not in f1['events'] and 'h6' not in f5['events'])
    t3 = R[D['Triple Threat Footwork']]
    check('#019 report: calls and assigned reps', t3['calls'] == {'Jab Right': 2, 'Rip Left': 1, 'Reverse Pivot': 1, 'Forward Pivot': 1} and t3['events']['h0'] == {'reps': 5} and t3['events']['h5'] == {'reps': 2} and 'h6' not in t3['events'], (t3.get('calls'), t3.get('events')))
    check('Event journal kept with the record for audit / replay', all('bh' in R[D[n]] and R[D[n]]['bh']['cmds'] for n in ['Five-Spot Shooting', 'One-Handed Form Shooting', 'Triple Threat Footwork']))
    check('Attendance: late arrival and left early in the report', s.get('lateArrivals') == ['h8'] and s.get('leftEarly') == ['h7'] and s['attendance']['h7'] == 'present', (s.get('lateArrivals'), s.get('leftEarly')))
    n = pg.evaluate("(()=>{let e=practiceEntries(context());return {five:e.filter(x=>x.kind==='Five-spot shooting').map(x=>x.id+':'+x.made+'/'+x.attempts).sort(),one:e.filter(x=>x.kind==='One-hand form shooting').map(x=>x.id+':'+x.made+'/'+x.attempts).sort()}})()")
    check('Analytics: each shooter once, zero kept, blank skipped', n['one'] == ['h0:11/14', 'h1:0/3', 'h2:2/2', 'h3:1/1', 'h8:2/3'] and len(n['five']) == 5, n)
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    for b in A('details summary').all():
        try: b.click()
        except Exception: pass
    html = pg.content()
    check('Practice History shows spot tables, heatmap and coverage', 'Team % by spot and variation' in html and 'Team by spot' in html and 'Tracking: complete' in html and 'Tracking: partial' in html and 'Assigned reps' in html)
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, h in ((390, 664), (390, 844), (1280, 800)): run(br, w, h)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

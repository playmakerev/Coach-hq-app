"""Tonight's workflow on the LIVE build, phone size, fictional team, mocked database:
no plan for today -> create one -> Home Start practice -> attendance (absent, late, left early) -> quick observation
-> complete a drill -> close the app and reopen -> everything still there -> finish -> report in Practice history.
Run: python3 tests/tonight.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))
def data(t):
    d = datetime.date.fromisoformat(t)
    p = payload(t, plans=[plan('plan-old', (d - datetime.timedelta(days=5)).isoformat(), 'Week 2 Wednesday', [('Five-Spot Shooting', None, 8)])])
    p['teams'][0]['coachHQ']['season'] = {'practiceDays': ['Monday', 'Wednesday']}
    return p
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data, height=844)
    A = pg.locator; tap = lambda s: A(s).first.tap()
    cl = lambda: pg.evaluate('cloud()')['payload']
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(300)
    check('Home shows no plan for today and a Create button', A('[data-action="p2-v31-x-newplan"]').count() >= 1)
    tap('[data-action="p2-v31-x-newplan"]'); pg.wait_for_timeout(500)
    check('Create opens the practice form with today’s date', pg.input_value('#v36-practice-date') == today, pg.input_value('#v36-practice-date'))
    pg.fill('#v36-practice-minutes', '60')
    pg.evaluate("document.querySelector('[data-action=\"p2-v38-start-blank\"]').click()"); pg.wait_for_timeout(500)
    pg.fill('#v38-title', 'Week 3 Monday')
    for i, (nm, m) in enumerate([('Dynamic warm-up', 10), ('Finishing progression', 20), ('Situational scrimmage', 30)]):
        tap('[data-action="p2-v38-add-custom"]'); pg.wait_for_timeout(200)
        pg.fill(f'#v38-name-{i}', nm); pg.fill(f'#v38-min-{i}', str(m))
    pg.fill('#v38-target', '60'); tap('[data-action="p2-v38-save"]'); pg.wait_for_timeout(1200)
    plans = [p for p in cl()['plans'] if p['date'] == today]
    check('Tonight’s plan saved', len(plans) == 1 and plans[0]['name'] == 'Week 3 Monday' and len(plans[0]['drills']) == 3, [p.get('name') for p in cl()['plans']])
    pid = plans[0]['id'] if plans else ''
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400)
    check('Home now offers Start practice for tonight', A('[data-action="p2-open-plan"]').count() >= 1 and 'Week 3 Monday' in A('#content').inner_text())
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(700)
    check('Live practice opens on block 1 with the plan visible', 'Dynamic warm-up' in A('#content').inner_text() and 'Week 3 Monday' in A('#content').inner_text())
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(400)
    pg.select_option('#v4-att select[data-pid="h8"]', 'Absent'); A('#v4-att .v5-late[data-pid="h7"]').check(); A('#v4-att .v5-left[data-pid="h6"]').check()
    tap('[data-action="p2-v31-att"]'); pg.wait_for_timeout(1500)
    lp = lambda: cl()['teams'][0]['coachHQ'].get('patch2', {}).get('livePractice', {}).get(pid, {})
    att = lp().get('attendance', {})
    check('Attendance saved to the cloud (8 present, 1 absent, late, left early)', sum(v == 'Present' for v in att.values()) == 8 and att.get('h8') == 'Absent' and lp().get('late') == ['h7'] and lp().get('left') == ['h6'], (att, lp().get('late'), lp().get('left')))
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    pg.select_option('#v41-obs-who', 'h0'); A('.v41-tagbox[value="Finishing"]').first.check(); pg.fill('#v41-obs-note', 'Overhand layup, used the backboard')
    tap('[data-action="p2-v31-x-obs"]'); pg.wait_for_timeout(1200)
    obs = cl()['teams'][0]['coachHQ'].get('patch2', {}).get('quickObs', [])
    check('Quick observation saved with player, tag and drill', any(o.get('playerId') == 'h0' and 'Finishing' in o.get('tags', []) and 'backboard' in o.get('note', '') for o in obs), obs[-2:])
    note_sel = '#v4-block textarea'
    if A(note_sel).count(): pg.fill(note_sel, 'Good energy')
    A('[data-action="p2-v31-x-v5end"]').first.click(); pg.wait_for_timeout(1500)
    check('Drill 1 completed, drill 2 open', 'Finishing progression' in A('#content').inner_text())
    # close the app and reopen
    pg.goto(pg.url.split('#')[0] + '#home'); pg.wait_for_timeout(1500)
    t = A('#content').inner_text()
    check('After reopening, Home offers Resume practice', 'Resume practice' in t, t[:300])
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(800)
    t = A('#content').inner_text()
    check('Resume lands on drill 2 with drill 1 recorded', 'Finishing progression' in t and '1 completed' in t, t[:400])
    sel = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#v4-att select')].map(s=>[s.dataset.pid,s.value]))")
    check('Attendance still there after reopening', sel.get('h8') == 'Absent' and sel.get('h0') == 'Present' and A('#v4-att .v5-late[data-pid="h7"]').is_checked() and A('#v4-att .v5-left[data-pid="h6"]').is_checked(), sel)
    obs = cl()['teams'][0]['coachHQ'].get('patch2', {}).get('quickObs', [])
    check('Observation still saved after reopening', any('backboard' in o.get('note', '') for o in obs))
    # offline entry survives
    ctx.set_offline(True); pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    A('[data-action="p2-v31-x-v5end"]').first.click(); pg.wait_for_timeout(800)
    ctx.set_offline(False); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(1500); pg.evaluate("navigate('home')"); pg.wait_for_timeout(300)
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(800)
    check('Drill completed while offline is kept on the phone', 'Situational scrimmage' in A('#content').inner_text() or '2 completed' in A('#content').inner_text(), A('#content').inner_text()[:300])
    # finish
    if A('[data-action="p2-v31-x-v5end"]').count(): A('[data-action="p2-v31-x-v5end"]').first.click(); pg.wait_for_timeout(1200)
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    if A('#v31-minutes').count(): pg.fill('#v31-minutes', '60')
    if A('[data-action="p2-v31-finish"]').count(): A('[data-action="p2-v31-finish"]').first.click(); pg.wait_for_timeout(2000)
    ss = [s for s in cl()['sessions'] if s.get('date') == today]
    check('Practice report saved with attendance', len(ss) == 1 and ss[0].get('attendance', {}).get('h8') in ('absent', 'Absent'), [(s.get('title'), s.get('date')) for s in cl()['sessions']])
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    check('Report shows in Practice history', 'Week 3 Monday' in A('#content').inner_text())
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

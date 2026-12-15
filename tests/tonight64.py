"""Tonight's practice workflow on the 6.4 build, phone size, fictional "Test Hawks", mocked database.
The plan mirrors the SHAPE of a real 11-block, 75-minute practice (custom blocks + Star Passing + library trackers set by
curriculumId #001/#008/#010/#009) but uses only fictional names and generic text.
Home opens the right plan (older and future plans present) -> 6.4 attendance chips + late/left -> drill results in
Star Passing and #001 -> player observation -> close and reopen -> Resume keeps everything -> finish every block -> report.
Run: python3 tests/tonight64.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

BLOCKS = [('Defensive Slides', 'complete', 3, None), ('Star Passing', 'star', 5, None), ('Jump Stop & Pivot', 'complete', 5, None),
          ('Backboard Form Shooting', 'notes', 5, '001'), ('Layup Progression', 'complete', 12, None), ('Outlet & Finish', 'complete', 7, None),
          ('Pass, Cut & Replace', 'complete', 5, None), ('King of the Court — Pressure', 'notes', 8, '008'), ('Press vs. Press Break', 'complete', 17, None),
          ('Full-Court Finishing Check', 'notes', 5, '010'), ('Free Throws & Huddle', 'notes', 3, '009')]
PID = 'plan-tonight'

def data(t):
    d = datetime.date.fromisoformat(t)
    tonight = plan(PID, t, 'Week 3 Monday test', [(n, ty, m) for n, ty, m, _ in BLOCKS])
    for blk, (_, _, _, cid) in zip(tonight['drills'], BLOCKS):
        if cid: blk['curriculumId'] = cid
    old = plan('plan-old', (d - datetime.timedelta(days=5)).isoformat(), 'Week 2 Wednesday', [('Five-Spot Shooting', None, 8)])
    nxt = plan('plan-next', (d + datetime.timedelta(days=2)).isoformat(), 'Week 3 Wednesday', [('Mikan Drill', None, 8)])
    p = payload(t, plans=[old, tonight, nxt])
    p['teams'][0]['coachHQ']['season'] = {'practiceDays': ['Monday', 'Wednesday']}
    return p

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data, height=844)
    A = pg.locator; tap = lambda s: A(s).first.tap()
    cl = lambda: pg.evaluate('cloud()')['payload']
    lp = lambda: cl()['teams'][0]['coachHQ'].get('patch2', {}).get('livePractice', {}).get(PID, {})
    court = lambda: A('#bh-court').count() == 1
    content = lambda: A('#content').inner_text()
    hero = lambda: A('#v5-head').inner_text() if A('#v5-head').count() else ''
    plan_total = sum(m for _, _, m, _ in BLOCKS)
    check('Fixture plan adds up to 75 minutes', plan_total == 75, plan_total)
    types = pg.evaluate("ids=>context().plans.find(p=>p.id===ids).drills.map(d=>v5TypeOf(d))", PID)
    check('Counters: Star + #001/#008/#010/#009, custom blocks stay plain', types == ['complete', 'star', 'complete', 'bh001', 'complete', 'complete', 'complete', 'bh008', 'complete', 'bh010', 'bh009'], types)

    # 1 Home opens the right plan
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400)
    btn = A('[data-action="p2-open-plan"]')
    ids = btn.evaluate_all('e=>e.map(x=>x.dataset.id)')
    check('Home Start practice points at tonight’s plan only', btn.count() >= 1 and set(ids) == {PID}, ids)
    check('Home names tonight’s plan, not the old or next one', 'Week 3 Monday test' in content(), content()[:300])
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(700)
    check('Live practice opens tonight’s plan on block 1', 'Week 3 Monday test' in content() and 'Defensive Slides' in hero(), hero())

    # 2 attendance with 6.4 chips
    check('Nine attendance chips', A('#v4-att .v64-att').count() == 9, A('#v4-att .v64-att').count())
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(600)
    A('#v4-att .v64-att').nth(8).tap(); pg.wait_for_timeout(200)
    check('Tapping a chip after Mark all present makes that player Absent', 'Absent' in A('#v4-att .v64-att').nth(8).inner_text(), A('#v4-att .v64-att').nth(8).inner_text())
    pg.evaluate("document.querySelectorAll('details.v64-attdet').forEach(d=>d.open=true)")
    A('#v4-att .v5-late[data-pid="h7"]').check(); A('#v4-att .v5-left[data-pid="h6"]').check(); pg.wait_for_timeout(200)
    check('Chips show late and left', 'late' in A('#v4-att .v64-att').nth(7).inner_text() and 'left' in A('#v4-att .v64-att').nth(6).inner_text())
    if A('[data-action="p2-v31-att"]').count() and A('[data-action="p2-v31-att"]').first.is_visible(): tap('[data-action="p2-v31-att"]')
    pg.wait_for_timeout(1600)
    att = lp().get('attendance', {})
    check('Attendance saved to the cloud (8 present, 1 absent, late, left early)', sum(v == 'Present' for v in att.values()) == 8 and att.get('h8') == 'Absent' and lp().get('late') == ['h7'] and lp().get('left') == ['h6'], (att, lp().get('late'), lp().get('left')))

    def end(): A('[data-action="p2-v31-x-v5end"]').first.click(); pg.wait_for_timeout(1300)
    # 3 block 1 custom
    end()
    check('Block 2 Star Passing with the four counters', 'Star Passing' in hero() and A('.v5-row[data-pid="h0"] .v5-ct').count() == 4, hero())
    for pid_, code, n in [('h0', 'gp', 3), ('h1', 'lm', 2), ('h2', 'bp', 1)]:
        for _ in range(n): tap(f'.v5-ct[data-pid="{pid_}"][data-code="{code}"]')
    check('Absent player has no Star row', A('.v5-row[data-pid="h8"]').count() == 0)
    end()
    rec = lp().get('sessionRecords', {}).get('1', {})
    check('Star Passing results saved', bool(rec) and 'h0' in str(rec), str(rec)[:300])
    check('Block 3 open', 'Jump Stop' in hero(), hero())
    end(); pg.wait_for_timeout(400)
    # 4 #001 courtside
    if not court() and A('[data-bh="open"]').count(): tap('[data-bh="open"]'); pg.wait_for_timeout(300)
    check('#001 courtside tracker opens for Backboard Form Shooting', court(), content()[:200])
    if court():
        for _ in range(4): tap('#bh-court .bh-b[data-pid="h0"][data-act="make"]')
        tap('#bh-court .bh-b[data-pid="h1"][data-act="miss"]')
        tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(1800)
    rec = lp().get('sessionRecords', {}).get('3', {})
    check('#001 results saved with complete coverage', rec.get('coverage') == 'complete' and rec.get('track') == 'bh001', {k: rec.get(k) for k in ('coverage', 'track')})
    check('Block 5 Layup Progression open (custom, no tracker)', 'Layup Progression' in hero() and not court(), hero())

    # 5 observation
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    pg.select_option('#v41-obs-who', 'h0'); A('.v41-tagbox[value="Finishing"]').first.check(); pg.fill('#v41-obs-note', 'Overhand finish, used the backboard')
    tap('[data-action="p2-v31-x-obs"]'); pg.wait_for_timeout(1300)
    obs = cl()['teams'][0]['coachHQ'].get('patch2', {}).get('quickObs', [])
    check('Player observation saved with player, tag and note', any(o.get('playerId') == 'h0' and 'Finishing' in o.get('tags', []) and 'backboard' in o.get('note', '') for o in obs), obs[-2:])

    # 6 close and reopen
    pg.goto(pg.url.split('#')[0] + '#home'); pg.wait_for_timeout(1600)
    check('After reopening, Home offers Resume practice', 'Resume practice' in content(), content()[:300])
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(900)
    check('Resume lands on block 5 with 4 recorded', 'Layup Progression' in hero() and '4 completed' in content(), (hero(), content()[:300]))
    chips = A('#v4-att .v64-att').all_text_contents()
    check('Attendance chips still right after reopening', len(chips) == 9 and 'Absent' in chips[8] and 'late' in chips[7] and 'left' in chips[6], chips)
    obs = cl()['teams'][0]['coachHQ'].get('patch2', {}).get('quickObs', [])
    check('Observation still saved after reopening', any('backboard' in o.get('note', '') for o in obs))
    check('Earlier drill results still saved', bool(lp().get('sessionRecords', {}).get('1')) and bool(lp().get('sessionRecords', {}).get('3')))

    # 7 rest of the blocks (library trackers finish as complete)
    seen = []; fins = []
    for _ in range(12):
        pg.wait_for_timeout(300)
        if sum(v == 'Completed' for v in lp().get('blocks', {}).values()) == 11: break
        if A('[data-bh="open"]').count() and not court(): tap('[data-bh="open"]'); pg.wait_for_timeout(300)
        if court():
            seen.append(A('.bh-top h2').inner_text())
            if 'KING' in seen[-1]:
                tap('[data-bh="kcr"][data-v="score"]'); tap('[data-bh="kcr"][data-v="stop"]'); pg.wait_for_timeout(150)
            tap('#bh-court [data-bh="finish"]'); pg.wait_for_timeout(200)
            if A('[data-bh="fin"][data-v="complete"]').count(): tap('[data-bh="fin"][data-v="complete"]')
            elif A('[data-bh="fin"][data-v="untracked"]').count():
                fins.append(seen[-1]); tap('[data-bh="fin"][data-v="untracked"]')
            else: break
            pg.wait_for_timeout(1500)
        elif A('[data-action="p2-v31-x-v5end"]').count():
            end()
        else:
            break
    check('#008, #010 and #009 trackers opened along the way', len(seen) == 3, seen)
    check('King of the Court possessions saved as complete', lp().get('sessionRecords', {}).get('7', {}).get('coverage') == 'complete', lp().get('sessionRecords', {}).get('7', {}).get('coverage'))
    check('Trackers left untouched are saved as "ran it, no results" (not zeros)', all('KING' not in f for f in fins) and all(lp().get('sessionRecords', {}).get(i, {}).get('coverage') in ('untracked', None) for i in ('9', '10')), [(i, lp().get('sessionRecords', {}).get(i, {}).get('coverage')) for i in ('9', '10')])
    blocks = lp().get('blocks', {})
    check('All 11 blocks completed', sum(v == 'Completed' for v in blocks.values()) == 11, blocks)

    # 8 report
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    if A('#v31-minutes').count(): pg.fill('#v31-minutes', '75')
    check('Finish & save practice report is offered', A('[data-action="p2-v31-finish"]').count() >= 1, content()[:300])
    if A('[data-action="p2-v31-finish"]').count(): A('[data-action="p2-v31-finish"]').first.click(); pg.wait_for_timeout(2200)
    ss = [s for s in cl()['sessions'] if s.get('date') == today]
    check('One practice report saved with attendance', len(ss) == 1 and ss[0].get('attendance', {}).get('h8') in ('absent', 'Absent'), [(s.get('title'), s.get('date')) for s in cl()['sessions']])
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(500)
    check('Report shows in Practice history', 'Week 3 Monday test' in content())
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400)
    check('Home no longer offers Start practice for a finished plan', 'Resume practice' not in content())
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

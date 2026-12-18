"""6.5.2 new-team checks (fictional, mocked cloud): a coach creates a second team and uses it like a new coach would.
Run: python3 tests/gd_newteam.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))
LEAK = ['Celtics', 'Lemoore', 'Avery Stone', 'Blake Rivera']

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, lambda t: payload(t, plans=[plan('p-hawks', t, 'Hawks only plan')]), height=844)
    A = pg.locator; content = lambda: A('#content').inner_text()
    cl = lambda: pg.evaluate('cloud()')['payload']
    pg.evaluate("navigate('workspaces')"); pg.wait_for_timeout(300)
    pg.fill('#v37-name', 'Test Falcons'); A('[data-action="p2-v37-create"]').tap(); pg.wait_for_timeout(1500)
    tid = pg.evaluate('context().team.id')
    check('New team created and selected', tid.startswith('team-') and pg.evaluate('view') == 'coach-setup')
    for n, j in [('Quinn Avila', 4), ('Reese Doyle', 7), ('Sky Ferris', 9), ('Tate Gomez', 12), ('Uma Hale', 15)]:
        pg.evaluate("navigate('roster-edit')"); pg.wait_for_timeout(250)
        pg.fill('#v35-name', n); pg.fill('#v35-jersey', str(j)); A('[data-action="p2-v35-save"], button:has-text("Review & add player")').first.tap(); pg.wait_for_timeout(900)
    check('Five players added to the new team', len(cl()['teams'][-1]['players']) == 5, len(cl()['teams'][-1]['players']))
    pg.evaluate("navigate('schedule')"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    pg.fill('#v36-opp', 'Hornets'); pg.fill('#v36-date', today); pg.fill('#v36-time', '23:30'); pg.fill('#v36-venue', 'Rec Gym')
    A('button:has-text("Review & add game")').first.tap(); pg.wait_for_timeout(1200)
    check('Game added', any(g.get('teamId') == tid for g in cl()['games']))
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    A('[data-action="p2-v38-generate"], button:has-text("Generate & customize practice")').first.tap(); pg.wait_for_timeout(900)
    pg.fill('#v38-title', 'Falcons Monday'); A('button:has-text("Approve & save practice")').first.tap(); pg.wait_for_timeout(1500)
    fp = [p for p in cl()['plans'] if p['teamId'] == tid]
    check('Generated plan saved to the new team', len(fp) == 1 and fp[0]['date'] == today, [(p['teamId'][:8], p['date']) for p in cl()['plans']])

    pg.reload(); pg.wait_for_timeout(1500)
    check('Reopening the app stays on the new team', pg.evaluate('context().team.id') == tid, pg.evaluate('context().team.id'))
    for v in ['fill-in', 'courtside-sheet', 'season-report', 'habits', 'search', 'activity', 'practice', 'games']:
        pg.evaluate(f"navigate('{v}')"); pg.wait_for_timeout(450)
        t = content()
        check(f'{v}: opens for the new team', 'Not configured for this team' not in t, t[:160])
        check(f'{v}: no Celtics or other-team data', not any(x in t for x in LEAK), [x for x in LEAK if x in t])
    pg.evaluate("navigate('fill-in')"); pg.wait_for_timeout(400)
    check('Fill-in guide shows the Falcons plan and roster', 'Falcons Monday' in content() and A('.v65-roster span').count() == 5)
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(300)
    check('Practice page lists the fill-in guide', A('[data-action="nav"][data-view="fill-in"]').count() >= 1)
    pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    tomorrow = (datetime.date.fromisoformat(today) + datetime.timedelta(days=2)).isoformat()
    check('Plan tools with Copy plan available', A('[data-action="p2-v31-x-copyplan"]').count() == 1)
    pg.fill('#v41-pdate', tomorrow); pg.fill('#v41-pname', 'Falcons Wednesday'); A('[data-action="p2-v31-x-copyplan"]').tap(); pg.wait_for_timeout(1300)
    fp = [p for p in cl()['plans'] if p['teamId'] == tid]
    check('Copy plan creates next practice for the new team', any(p['name'] == 'Falcons Wednesday' and p['date'] == tomorrow and len(p['drills']) == len(fp[0]['drills']) for p in fp), [(p['name'], p['date']) for p in fp])
    check('Hawks plans untouched', [p['name'] for p in cl()['plans'] if p['teamId'] == 'celtics'] == ['Hawks only plan'])

    # live game from Home
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400)
    b = A('[data-action="p2-v39-live"], button:has-text("Start live game")')
    check('Home offers Start live game', b.count() >= 1)
    b.first.tap(); pg.wait_for_timeout(900)
    check('Live game opens for the new team', pg.evaluate('view') == 'live-game' and 'Not configured' not in content(), content()[:200])
    t = pg.inner_text('body')
    check('Live game setup shows the new team, not Celtics', 'Celtics' not in t and 'Lemoore' not in t, [x for x in LEAK if x in t])
    A('[data-v60="mode"]', has_text='Full stats').first.tap(); pg.wait_for_timeout(200)
    for k in range(5): A('[data-v60="pick"]').nth(k).tap(); pg.wait_for_timeout(100)
    A('[data-v60="start"]').first.tap(); pg.wait_for_timeout(700)
    sc = A('[data-v60="act"][data-k="2"][data-m="1"]')
    bt = pg.inner_text('#content')
    check('Scoreboard and buttons use the new team name', 'TEST FALCONS' in bt and 'CELTICS' not in bt.upper().replace('TEST FALCONS', ''), bt[:200])
    check('Score buttons available', sc.count() >= 1, pg.inner_text('body')[:300])
    if sc.count():
        sc.first.tap(); pg.wait_for_timeout(200)
        if A('.v60-sheet [data-v60="who"]').count(): A('.v60-sheet [data-v60="who"]').first.tap(); pg.wait_for_timeout(200)
        if A('.v60-sheet [data-v60="ast"]').count(): A('.v60-sheet [data-v60="ast"]').last.tap(); pg.wait_for_timeout(200)
        for _ in range(12):
            if A('[data-v60="finish"]').count(): break
            if A('[data-v60="endp"]').count(): A('[data-v60="endp"]').first.tap(); pg.wait_for_timeout(250)
            if A('[data-v60="finish"]').count(): break
            if A('[data-v60="nextp"]').count(): A('[data-v60="nextp"]').first.tap(); pg.wait_for_timeout(250)
        check('Finish game reachable', A('[data-v60="finish"]').count() == 1)
        if A('[data-v60="finish"]').count():
            A('[data-v60="finish"]').tap(); pg.wait_for_timeout(300)
            A('[data-v60="final"]').first.tap(); pg.wait_for_timeout(1800)
            g = [x for x in cl()['games'] if x.get('teamId') == tid][0]
            check('Final saved from live scoring', g.get('scheduled') is False and g.get('teamScore') == 2, {k: g.get(k) for k in ('scheduled', 'teamScore', 'opponentScore')})
    pg.evaluate("navigate('season-report')"); pg.wait_for_timeout(500)
    check('Season report shows the new team record', '1–0' in content() or '1-0' in content(), content()[:300])
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

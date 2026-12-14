"""Coach HQ 6.3: combined Q4+Q5 period from an external scorer, source note, opponent box, new film categories,
Habit Academy (quality reps, separate technique vs make, coach-approved stages). Fictional data.  Run: python3 tests/gd_habits.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:600]))
Z = {'twoMade': 0, 'twoAtt': 0, 'threeMade': 0, 'threeAtt': 0, 'ftMade': 0, 'ftAtt': 0, 'oreb': 0, 'dreb': 0, 'ast': 0, 'stl': 0, 'blk': 0, 'tov': 0, 'pf': 0}
def data(t):
    p = payload(t); d = datetime.date.fromisoformat(t)
    g2 = (d - datetime.timedelta(days=2)).isoformat()
    p['games'] = [{'id': 'g2', 'teamId': 'celtics', 'date': g2, 'opponent': 'Test Owls', 'scheduled': False, 'teamScore': 24, 'opponentScore': 11,
                   'periodScores': {'1': [4, 2], '2': [4, 4], '3': [10, 1], '4+5': [6, 4]}, 'periodNote': 'Q4 and Q5 combined by the external scorer.', 'statSource': 'Test export',
                   'opponentBox': {'7': {'pts': 4, 'fgm': 2, 'fga': 11, 'tpm': 0, 'tpa': 4, 'ftm': 0, 'fta': 0, 'tov': 1, 'oreb': 1, 'dreb': 0, 'pf': 1}, 'unassigned': {'pts': 0, 'fgm': 0, 'fga': 3, 'tpm': 0, 'tpa': 0, 'ftm': 0, 'fta': 0, 'tov': 32, 'oreb': 1, 'dreb': 9, 'pf': 1}},
                   'box': {'h0': {**Z, 'twoMade': 8, 'twoAtt': 30, 'ftMade': 4, 'ftAtt': 10, 'tov': 20, 'ast': 8, 'oreb': 10}, 'h1': {**Z, 'twoMade': 2, 'twoAtt': 24, 'tov': 13}}}]
    hq = p['teams'][0]['coachHQ']; hq['rules'] = {'totalQuarters': 5, 'onCourt': 5, 'mandatoryQuarters': 4, 'minQuarters': 2, 'minRestQuarters': 1, 'neverTogether': []}
    hq['season'] = {'league': 'NJB Division 2 · test'}
    return p
def tap(pg, a, **kw):
    pg.locator('[data-v63="%s"]' % a + ''.join('[data-%s="%s"]' % (k, v) for k, v in kw.items())).first.click(); pg.wait_for_timeout(80)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data)
    pg.evaluate("p2.game='g2';p2.section.game='Box score';navigate('game-detail')"); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Box: combined Q4+Q5 column, no OT', 'Q4+Q5' in body and 'OT' not in body.split('Box score')[1][:400], body[:900])
    check('Box: period note and source', 'combined by the external scorer' in body and 'Source: Test export' in body)
    pg.locator('summary', has_text='by jersey').click(); pg.wait_for_timeout(150)
    check('Opponent by jersey table', '#7' in pg.inner_text('body') and 'Unassigned' in pg.inner_text('body'))
    pg.evaluate("p2.section.game='Recap';render()"); pg.wait_for_timeout(300); body = pg.inner_text('body')
    check('Recap shows Q4+Q5 and note', 'Q4+Q5 6–4' in body and 'Note: Q4 and Q5 combined' in body, body[:1200])
    pg.evaluate("p2.section.game='Insights';render()"); pg.wait_for_timeout(300); body = pg.inner_text('body')
    check('Insights: finished strong in Q4+Q5, turnovers flagged', 'Finished strong: Q4+Q5 6–4' in body and '33 turnovers' in body, body[:1200])
    pg.evaluate("p2.section.game='Video';render()"); pg.wait_for_timeout(300)
    opts = pg.evaluate("[...document.querySelectorAll('#v60-fc option')].map(o=>o.value)")
    check('Film categories include finishing and turnover coaching', 'Finishing · Contested finish' in opts and 'Turnover coaching · Negated by ruling' in opts)
    pg.evaluate("navigate('games')"); pg.wait_for_timeout(300)
    check('Trends show combined period', '4–2 · 4–4 · 10–1 · 6–4' in pg.inner_text('body'))
    # Habit Academy
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(300)
    check('Practice screen links Habit Academy', 'Open Habit Academy' in pg.inner_text('body'))
    pg.evaluate("navigate('habits')"); pg.wait_for_timeout(300)
    check('Habit Academy opens', 'Habit Academy' in pg.inner_text('body') and 'Finishing & layups' in pg.inner_text('body'))
    tap(pg, 'pid', pid='h0'); tap(pg, 'pid', pid='h1')
    for _ in range(8): tap(pg, 'okmake', pid='h0')
    tap(pg, 'okmiss', pid='h0'); tap(pg, 'badmiss', pid='h0'); tap(pg, 'badmake', pid='h0'); tap(pg, 'undo', pid='h0')
    txt = pg.inner_text('body')
    check('Correct reps vs makes tracked separately', '9/10 correct reps here' in txt and '9 correct · 1 fix · 8/10 made' in txt, txt[txt.find('Avery'):][:400])
    tap(pg, 'hand', h='L'); tap(pg, 'okmake', pid='h0'); tap(pg, 'cue', pid='h1')
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("navigate('habits')"); pg.wait_for_timeout(300)
    check('Unsaved taps survive reload', '10 correct · 1 fix' in pg.inner_text('body'))
    pg.locator('[data-action="p2-v39-hsave"]').click(); pg.wait_for_timeout(900)
    S = pg.evaluate("window.cloud().payload.teams[0].coachHQ.patch2.habits.sessions")
    check('Session saved per player with setting', len(S) == 1 and S[0]['pid'] == 'h0' and S[0]['ok'] == 10 and S[0]['bad'] == 1 and S[0]['make'] == 9 and S[0]['setting'] == 'Tuesday academy', S)
    for _ in range(10): tap(pg, 'okmake', pid='h0')
    pg.locator('[data-action="p2-v39-hsave"]').click(); pg.wait_for_timeout(900)
    rows = pg.evaluate("[...document.querySelectorAll('table tr')].map(r=>r.textContent)")
    check('Ready prompt after two sessions ≥80%', any('Avery' in r and '✓ 2 sessions' in r for r in rows), rows[:4])
    pg.locator('summary', has_text='Set stage and mastery').click(); pg.select_option('#v63-p', 'h0'); pg.select_option('#v63-st', '1'); pg.select_option('#v63-ms', '2')
    pg.locator('[data-action="p2-v39-hset"]').click(); pg.wait_for_timeout(900)
    P = pg.evaluate("window.cloud().payload.teams[0].coachHQ.patch2.habits.players.h0.finish")
    check('Coach-approved stage saved', P['stage'] == 1 and P['state'] == 2, P)
    check('Board shows new stage', any('2. One-step finish' in r and 'Learning (assisted)' in r for r in pg.evaluate("[...document.querySelectorAll('table tr')].map(r=>r.textContent)")))
    tap(pg, 'track', k='form'); tap(pg, 'spot', i='2')
    for _ in range(10): tap(pg, 'okmake', pid='h0')
    check('Form shooting counts makes per spot', '10/10 makes here' in pg.inner_text('body') and '1/5 spots done' in pg.inner_text('body'))
    pg.evaluate("selectedPlayerId='h0';navigate('player');profileTab='Development';render()"); pg.wait_for_timeout(300)
    check('Player profile shows Habit Academy', 'Habit Academy' in pg.inner_text('body') and 'One-step finish' in pg.inner_text('body'))
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

"""Coach HQ 6.0 live game, play feed, reconciliation, participation, recap, film tags (fictional "Test Hawks").
Run: python3 tests/gd_live.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:600]))

RULES = {'totalQuarters': 5, 'onCourt': 5, 'mandatoryQuarters': 4, 'minQuarters': 2, 'minRestQuarters': 1, 'neverTogether': [], 'defenseNotes': []}
PLAN = [['h0','h1','h2','h3','h4'], ['h5','h6','h7','h8','h0'], ['h1','h2','h3','h5','h6'], ['h4','h7','h8','h0','h1'], ['h0','h1','h2','h3','h4']]
def data(t):
    p = payload(t)
    d = datetime.date.fromisoformat(t)
    past = (d - datetime.timedelta(days=3)).isoformat()
    p['games'] = [
        {'id': 'g-past', 'teamId': 'celtics', 'date': past, 'opponent': 'Test Foxes', 'scheduled': True, 'time': '10:00'},
        {'id': 'g-today', 'teamId': 'celtics', 'date': t, 'opponent': 'Test Bears', 'scheduled': True, 'time': '16:00', 'venueName': 'Test Gym'}]
    hq = p['teams'][0]['coachHQ']
    hq['rules'] = RULES; hq['season'] = {'league': 'NJB Division 2 · test'}
    hq['rotation'] = {'status': 'Proposed', 'quarters': [{'number': i + 1, 'playerIds': q} for i, q in enumerate(PLAN)]}
    return p

def tap(pg, act, **kw):
    sel = '[data-v60="%s"]' % act + ''.join('[data-%s="%s"]' % (k, v) for k, v in kw.items())
    pg.locator(sel).first.click(); pg.wait_for_timeout(120)
def board(pg): return pg.inner_text('.v60-sc')
def game(pg, gid='g-today'): return pg.evaluate("id=>window.cloud().payload.games.find(g=>g.id===id)", gid)
def lineup(pg, ids):
    while pg.locator('[data-v60="pick"].on').count(): pg.locator('[data-v60="pick"].on').first.click(); pg.wait_for_timeout(60)
    for i in ids: tap(pg, 'pick', pid=i)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data)
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400)
    check('Home game-day card offers Start live game', pg.locator('[data-action="p2-v39-live"]').count() >= 1)
    pg.locator('[data-action="p2-v39-live"]').first.click(); pg.wait_for_timeout(500)
    body = pg.inner_text('body')
    check('Setup screen shows mode, availability and Q1 lineup', 'Start live game · vs Test Bears' in body and 'Q1 lineup · 5 selected' in body, body[:500])
    check('Q1 lineup loaded from plan', sorted(pg.evaluate("[...document.querySelectorAll('[data-v60=pick].on')].map(b=>b.dataset.pid)")) == sorted(PLAN[0]))
    tap(pg, 'present', pid='h8')  # h8 not here at start
    tap(pg, 'start'); pg.wait_for_timeout(600)
    check('Scoreboard shows 0–0 Q1', '0' in board(pg) and 'Q1' in board(pg), board(pg))
    check('Q1 press rule banner', 'No backcourt pressure' in pg.inner_text('.v60-rule'))
    for _ in range(3): tap(pg, 'u2')
    tap(pg, 'o3'); tap(pg, 'ufoul'); tap(pg, 'ofoul')
    check('Score updates immediately', board(pg).split('\n')[1].strip() == '6' if '\n' in board(pg) else '6' in board(pg), board(pg))
    tap(pg, 'undo')
    check('Undo removes last play (opponent foul)', 'Team fouls 1 | 0' in pg.inner_text('.v60-meta'), pg.inner_text('.v60-meta'))
    tap(pg, 'uto')
    check('Timeouts left 0/1 after one first-half timeout', 'Timeouts left 0/1' in pg.inner_text('.v60-meta'), pg.inner_text('.v60-meta'))
    pg.wait_for_timeout(3200)
    g = game(pg)
    check('Plays synced to cloud with live status', len(g.get('events', [])) >= 6 and g['live']['status'] == 'live' and g['scheduled'] is True, g.get('live'))
    # reload keeps game
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("p2.game='g-today';navigate('live-game')"); pg.wait_for_timeout(500)
    check('Reload restores live game and score', '6' in board(pg) and '3' in board(pg), board(pg))
    # late arrival
    pg.locator('summary', has_text='Availability').click(); tap(pg, 'arrive', pid='h8')
    # full stats
    tap(pg, 'mode', m='full')
    tap(pg, 'act', k='2', m='1'); check('Who sheet lists on-court players first', pg.locator('.v60-sheet [data-v60="who"]').count() >= 5)
    tap(pg, 'who', pid='h0'); check('Assist prompt after made basket', 'Assist?' in pg.inner_text('.v60-sheet'))
    tap(pg, 'ast', pid='h1')
    tap(pg, 'act', k='3', m='0'); tap(pg, 'who', pid='h2')
    tap(pg, 'act', k='dreb'); tap(pg, 'who', pid='h3')
    tap(pg, 'act', k='pf'); tap(pg, 'who', pid='h4')
    S = pg.evaluate("v60S.events.filter(e=>!e.void)")
    mk = [e for e in S if e['k'] == '2' and e.get('pid') == 'h0']
    check('Made 2 attributed with assist', mk and mk[0].get('ast') == 'h1', mk)
    # end Q1
    tap(pg, 'endp'); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Between periods: Q2 lineup loaded from plan', sorted(pg.evaluate("[...document.querySelectorAll('[data-v60=pick].on')].map(b=>b.dataset.pid)")) == sorted(PLAN[1]), body[:400])
    tap(pg, 'pick', pid='h5')  # drop h5 (sat Q1, must play Q2)
    check('Must-play warning for player who sat Q1', 'must play Q2' in pg.inner_text('body'))
    tap(pg, 'pick', pid='h5'); tap(pg, 'nextp'); pg.wait_for_timeout(400)
    tap(pg, 'act', k='2', m='1'); tap(pg, 'who', pid='h5'); tap(pg, 'ast', pid='')
    tap(pg, 'o2')
    tap(pg, 'endp'); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Halftime summary after Q2', 'Halftime · 10–5' in body and 'Team fouls' in body and 'Second-half timeouts' in body, body[:900])
    lineup(pg, ['h0','h1','h2','h3','h5']); tap(pg, 'nextp'); pg.wait_for_timeout(300)
    check('Q3 rule banner allows press', 'Full-court pressure allowed' in pg.inner_text('.v60-rule'))
    tap(pg, 'endp'); pg.wait_for_timeout(300)
    tags = pg.evaluate("Object.fromEntries([...document.querySelectorAll('[data-v60=pick]')].map(b=>[b.dataset.pid,b.textContent]))")
    check('Q4: player who played Q1–Q3 must sit', 'must sit' in tags.get('h0', '') and 'must sit' not in tags.get('h1', ''), tags)
    check('Q4: player without Q3 or Q4 must play', all('must play' in tags.get(x, '') for x in ['h4','h6','h7']), tags)
    lineup(pg, ['h4','h6','h7','h8','h1']); tap(pg, 'nextp'); pg.wait_for_timeout(300); tap(pg, 'endp'); pg.wait_for_timeout(300)
    lineup(pg, PLAN[4]); tap(pg, 'nextp'); pg.wait_for_timeout(300)
    tap(pg, 'act', k='sub' if False else 'stl'); tap(pg, 'who', pid='h0')
    tap(pg, 'subopen'); tap(pg, 'subpick', pid='h4'); tap(pg, 'subpick', pid='h6'); tap(pg, 'subok')
    tap(pg, 'endp'); pg.wait_for_timeout(300)
    check('After Q5: finish and overtime options', pg.locator('[data-v60="finish"]').count() == 1 and 'Start overtime' in pg.inner_text('body'))
    tap(pg, 'finish'); pg.wait_for_timeout(300)
    check('Finish screen prefilled with recorded score', pg.input_value('#v60-ts') == '10' and pg.input_value('#v60-os') == '5', (pg.input_value('#v60-ts'), pg.input_value('#v60-os')))
    pg.fill('#v60-ts', '12'); tap(pg, 'final'); pg.wait_for_timeout(500)
    check('Different official score needs a reason', game(pg)['scheduled'] is True)
    pg.fill('#v60-ts', '10'); tap(pg, 'final'); pg.wait_for_timeout(1800)
    g = game(pg)
    check('Final saved: score, period scores, live final', g['scheduled'] is False and g['teamScore'] == 10 and g['opponentScore'] == 5 and g['live']['status'] == 'final' and g['periodScores']['1'] == [8, 3], {k: g.get(k) for k in ['teamScore', 'opponentScore', 'periodScores', 'live', 'statStatus']})
    check('Unassigned points -> no box, status incomplete', not g.get('box') and g.get('statStatus') == 'Statistics incomplete', g.get('statStatus'))
    body = pg.inner_text('body')
    check('Postgame: scoring by quarter, participation, recap', 'Scoring by quarter' in body and 'Actual participation' in body and 'beat the Test Bears 10–5' in body, body[:1500])
    check('Participation: subbed-in player gets part period mark', '◐' in body)
    # Play feed: assign the three unassigned baskets
    pg.evaluate("p2.game='g-today';p2.section.game='Play feed';navigate('game-detail')"); pg.wait_for_timeout(500)
    body = pg.inner_text('body')
    check('Reconciliation shows 6 unassigned points', 'Unassigned Celtics points\t6' in body or 'Unassigned Celtics points 6' in body.replace('\t', ' '), body[:800])
    pg.select_option('#v60-fk', 'un'); pg.wait_for_timeout(400)
    for pid in ['h1', 'h2', 'h3']:
        ids = pg.evaluate("[...document.querySelectorAll('.v60-fe [data-v60=fedit]')].map(b=>b.dataset.id)")
        ev = pg.evaluate("ids=>window.cloud().payload.games.find(g=>g.id==='g-today').events.filter(e=>ids.includes(e.id)&&e.k==='2'&&!e.void).map(e=>e.id)", ids)
        pg.locator('[data-v60="fedit"][data-id="%s"]' % ev[0]).click(); pg.wait_for_timeout(300)
        pg.select_option('#v60-ep', pid); pg.locator('[data-v60="fsave"]').click(); pg.wait_for_timeout(900)
    g = game(pg)
    check('Assigning baskets keeps the team score', g['teamScore'] == 10 and sum(int(e['k']) for e in g['events'] if not e.get('void') and e.get('m') and e.get('team', 'us') == 'us' and e['k'] in '123') == 10)
    # assign the unassigned foul too (allowed to stay team), then insert a steal before the first basket
    pg.select_option('#v60-fk', 'all'); pg.wait_for_timeout(400)
    first2 = pg.evaluate("window.cloud().payload.games.find(g=>g.id==='g-today').events.find(e=>e.k==='2'&&!e.void).id")
    pg.locator('[data-v60="fedit"][data-id="%s"]' % first2).click(); pg.wait_for_timeout(300)
    pg.locator('[data-v60="fadd"][data-pos="before"]').click(); pg.wait_for_timeout(300)
    pg.select_option('#v60-ek', 'stl'); pg.select_option('#v60-ep', 'h4'); pg.locator('[data-v60="fsave"]').click(); pg.wait_for_timeout(900)
    ev = game(pg)['events']; i_st = next(i for i, e in enumerate(ev) if e['k'] == 'stl' and e.get('pid') == 'h4'); i_2 = next(i for i, e in enumerate(ev) if e['id'] == first2)
    check('Inserted steal sits right before the basket', i_st == i_2 - 1, (i_st, i_2))
    pg.locator('[data-v60="fundo"]').click(); pg.wait_for_timeout(900)
    check('Undo last change removes the inserted steal', not any(e['k'] == 'stl' and e.get('pid') == 'h4' for e in game(pg)['events']))
    # remove + restore a play
    opp3 = pg.evaluate("window.cloud().payload.games.find(g=>g.id==='g-today').events.find(e=>e.team==='them'&&e.k==='3').id")
    pg.locator('[data-v60="fedit"][data-id="%s"]' % opp3).click(); pg.wait_for_timeout(300); pg.locator('[data-v60="fdel"]').click(); pg.wait_for_timeout(900)
    check('Removed play stays in history and shows mismatch', any(e['id'] == opp3 and e.get('void') for e in game(pg)['events']) and 'do not match the official final' in pg.inner_text('body'))
    pg.locator('[data-v60="fedit"][data-id="%s"]' % opp3).click(); pg.wait_for_timeout(300); pg.locator('[data-v60="frest"]').click(); pg.wait_for_timeout(900)
    check('Restored play', not any(e['id'] == opp3 and e.get('void') for e in game(pg)['events']) and 'Plays match the official final.' in pg.inner_text('body'))
    # apply to box
    pg.locator('summary', has_text='Update the player box score').click(); pg.wait_for_timeout(200)
    pg.locator('[data-action="p2-v39-feedbox"]').click(); pg.wait_for_timeout(1200)
    g = game(pg)
    check('Box score built from plays with correction log', g.get('box') and g['box']['h0']['twoMade'] == 1 and g['box']['h1']['ast'] == 1 and g['box']['h4']['pf'] == 1 and len(g.get('corrections', [])) == 1 and g['statStatus'] == 'Complete', g.get('box', {}).get('h0'))
    check('Box reconciles (mbCompleteBox)', pg.evaluate("mbCompleteBox(context().games.find(g=>g.id==='g-today'))"))
    # Film tags
    pg.evaluate("p2.section.game='Film';render()"); pg.wait_for_timeout(300)
    pg.locator('summary', has_text='Add a film tag').click(); pg.select_option('#v60-fc', 'Defense · Steal'); pg.fill('#v60-ft', '03:15'); pg.locator('.v60-fpl[data-pid="h0"]').check(); pg.fill('#v60-fn', 'Great anticipation')
    pg.locator('[data-action="p2-v39-filmadd"]').click(); pg.wait_for_timeout(900)
    check('Film tag saved and listed', len(game(pg).get('filmTags', [])) == 1 and 'Defense · Steal' in pg.inner_text('body'))
    pg.locator('[data-action="p2-v39-filmdel"]').click(); pg.wait_for_timeout(900)
    check('Film tag deleted', len(game(pg).get('filmTags', [])) == 0)
    # Reconstruct the past game from film (no live scoring)
    pg.evaluate("p2.game='g-past';p2.section.game='Play feed';navigate('game-detail')"); pg.wait_for_timeout(400)
    check('Past game: empty feed explains film rebuild', 'No plays recorded yet' in pg.inner_text('body'))
    for k, team, pid in [('2', 'us', 'h0'), ('3', 'us', 'h1'), ('2', 'them', '')]:
        pg.locator('[data-v60="fadd"][data-pos="start"], [data-v60="fadd"][data-at="end"]').first.click(); pg.wait_for_timeout(300)
        pg.select_option('#v60-et', team); pg.select_option('#v60-ek', k)
        if pid: pg.select_option('#v60-ep', pid)
        pg.locator('[data-v60="fsave"]').click(); pg.wait_for_timeout(900)
    check('Feed score 5–2 before final', 'Play feed score\t5–2' in pg.inner_text('body') or '5–2' in pg.inner_text('body'))
    pg.locator('[data-action="p2-v39-feedfinal"]').click(); pg.wait_for_timeout(1200)
    g = game(pg, 'g-past')
    check('Final saved from plays', g['scheduled'] is False and g['teamScore'] == 5 and g['opponentScore'] == 2)
    # Offline live scoring keeps plays on phone
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

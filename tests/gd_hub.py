"""Coach HQ 6.2: completed-game hub, full box score (+/-, leaders, sort, CSV), recap, insights, game-to-practice focus,
quick team stats mode and practice scorekeeping (fictional data).  Run: python3 tests/gd_hub.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:600]))
Z = {'twoMade': 0, 'twoAtt': 0, 'threeMade': 0, 'threeAtt': 0, 'ftMade': 0, 'ftAtt': 0, 'oreb': 0, 'dreb': 0, 'ast': 0, 'stl': 0, 'blk': 0, 'tov': 0}
def line(**k): return {**Z, **k}
def data(t):
    p = payload(t); d = datetime.date.fromisoformat(t)
    old = (d - datetime.timedelta(days=7)).isoformat(); nxt = (d + datetime.timedelta(days=5)).isoformat()
    ev = [{'id': 'l1', 'k': 'lineup', 'p': 1, 'team': 'us', 'ids': ['h0', 'h1', 'h2', 'h3', 'h4']},
          {'id': 'e1', 'k': '2', 'm': True, 'p': 1, 'team': 'us', 'pid': 'h0'},
          {'id': 'e2', 'k': '3', 'm': True, 'p': 1, 'team': 'them'},
          {'id': 'l2', 'k': 'lineup', 'p': 2, 'team': 'us', 'ids': ['h5', 'h6', 'h7', 'h8', 'h0']},
          {'id': 'e3', 'k': '1', 'm': True, 'p': 2, 'team': 'us', 'pid': 'h5'}]
    p['games'] = [
        {'id': 'g-old', 'teamId': 'celtics', 'date': old, 'opponent': 'Test Owls', 'scheduled': False, 'teamScore': 3, 'opponentScore': 3, 'events': ev,
         'periodScores': {'1': [2, 3], '2': [1, 0]},
         'box': {'h0': line(twoMade=1, twoAtt=6, tov=5, ftAtt=4, dreb=3, stl=2, blk=1, pf=2), 'h5': line(ftMade=1, ftAtt=2, ast=1, tov=4), 'h1': line(oreb=1, tov=4)}},
        {'id': 'g-next', 'teamId': 'celtics', 'date': nxt, 'opponent': 'Test Bulls', 'scheduled': True}]
    hq = p['teams'][0]['coachHQ']
    hq['rules'] = {'totalQuarters': 5, 'onCourt': 5, 'mandatoryQuarters': 4, 'minQuarters': 2, 'minRestQuarters': 1, 'neverTogether': []}
    hq['season'] = {'league': 'NJB Division 2 · test'}
    hq['rotation'] = {'status': 'Proposed', 'quarters': [{'number': i + 1, 'playerIds': q} for i, q in enumerate([['h0','h1','h2','h3','h4'], ['h5','h6','h7','h8','h0'], ['h1','h2','h3','h5','h6'], ['h4','h7','h8','h0','h1'], ['h0','h1','h2','h3','h4']])]}
    return p
def game(pg, gid): return pg.evaluate("id=>window.cloud().payload.games.find(g=>g.id===id)", gid)
def tap(pg, act, **kw):
    pg.locator('[data-v60="%s"]' % act + ''.join('[data-%s="%s"]' % (k, v) for k, v in kw.items())).first.click(); pg.wait_for_timeout(120)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data)
    pg.evaluate("navigate('games')"); pg.wait_for_timeout(300)
    pg.evaluate("p2.game='g-old';p2.section.game='Postgame';navigate('game-detail')"); pg.wait_for_timeout(400)
    tabs = pg.evaluate("[...document.querySelectorAll('[data-action=p2-tab][data-section=game]')].map(b=>b.dataset.tab)")
    check('Completed game hub tabs (max four)', tabs[:4] == ['Recap', 'Box score', 'Plays', 'More'], tabs)
    check('Old tab names map to new (Postgame → Recap)', pg.locator('[data-action="p2-tab"].current').first.get_attribute('data-tab') == 'Recap')
    body = pg.inner_text('body')
    check('Recap: leaders, toughest quarter, next game', 'Avery Stone led the scoring with 2' in body and 'Toughest quarter: Q1' in body and 'Next: Test Bulls' in body, body[:1500])
    check('Partial lineups: rule not judged', 'not recorded for every quarter' in body and 'Pending' not in body.split('Actual participation')[-1][:400])
    pg.locator('summary', has_text='coach’s note').click(); pg.fill('#v62-note', 'Great energy off the bench.'); pg.locator('[data-action="p2-v39-note"]').click(); pg.wait_for_timeout(900)
    check('Coach note saved and in recap', game(pg, 'g-old').get('recapNote') == 'Great energy off the bench.' and 'Coach’s note: Great energy off the bench.' in pg.inner_text('body'))
    # Box score
    pg.evaluate("p2.section.game='Box score';render()"); pg.wait_for_timeout(300)
    hdr = pg.evaluate("[...document.querySelectorAll('table')].map(t=>[...t.querySelectorAll('th')].map(x=>x.textContent)).find(h=>h.includes('FG%'))")
    check('Box score columns incl. 3P%, FT%, PF, +/-', hdr and all(x in hdr for x in ['PER', 'FG%', '3P%', 'FT%', 'REB', 'PF', '+/-']), hdr)
    rows = pg.evaluate("[...document.querySelectorAll('table')].find(t=>t.textContent.includes('FG%')).querySelectorAll('tbody tr').length")
    txt = pg.evaluate("document.body.textContent")
    check('Team totals + opponent rows and leader star', 'Team totals' in txt and 'Test Owls (team)' in txt and '★2' in txt, txt[:1200])
    pm = pg.evaluate("Object.fromEntries([...[...document.querySelectorAll('table')].find(t=>t.textContent.includes('+/-')).querySelectorAll('tbody tr')].map(tr=>[tr.children[0].textContent,tr.lastElementChild.textContent]))")
    check('+/- from lineups (h0 −1 → 2−3 then +1 = 0, h5 +1)', pm.get('#2 Avery Stone') == '0' and pm.get('#7 Finley Brooks') == '+1', pm)
    pg.select_option('#v62-sort', 'tov'); pg.wait_for_timeout(300)
    first = pg.evaluate("[...document.querySelectorAll('table')].find(t=>t.textContent.includes('FG%')).querySelector('tbody tr td').textContent")
    check('Sort by turnovers', first == '#2 Avery Stone', first)
    with pg.expect_download() as dl: pg.locator('[data-action="p2-v39-csv"]').click()
    path = dl.value.path(); csv = open(path).read()
    check('CSV export', csv.startswith('Player,Jersey,PTS') and 'Avery Stone' in csv and 'Final,3-3,Test Owls' in csv, csv[:200])
    # Insights + focus
    pg.evaluate("p2.section.game='Insights';render()"); pg.wait_for_timeout(300)
    body = pg.inner_text('body')
    check('Insights sections', all(x in body for x in ['Areas for improvement', 'Key observations', 'Recommended coaching adjustments', 'Player development opportunities']) and '13 turnovers' in body, body[:1500])
    check('Player development line', 'Avery Stone: 5 turnovers' in body and 'free throws 0/4' in body)
    pg.locator('[data-action="p2-v39-focus"][data-area="tov"]').click(); pg.wait_for_timeout(900)
    F = pg.evaluate("window.cloud().payload.teams[0].coachHQ.patch2.gameFocus")
    check('Approved focus saved', F and F[0]['area'] == 'tov' and F[0]['gameId'] == 'g-old', F)
    check('Shows approved', '✓ Approved for practice' in pg.inner_text('body'))
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Practice screen lists focus with trend', 'Practice focus from games' in body and 'Ball security' in body and '13 TO vs Test Owls' in body, body[-1500:])
    pg.locator('[data-action="p2-v39-focusdel"]').click(); pg.wait_for_timeout(900)
    check('Focus removed', pg.evaluate("window.cloud().payload.teams[0].coachHQ.patch2.gameFocus.length") == 0)
    # Practice scorekeeping
    rev0 = pg.evaluate("window.cloud().rev")
    pg.evaluate("navigate('games')"); pg.wait_for_timeout(300)
    pg.locator('[data-action="p2-v39-practice"]').click(); pg.wait_for_timeout(400)
    tap(pg, 'mode', m='quick'); tap(pg, 'start'); pg.wait_for_timeout(400)
    check('Practice banner', 'PRACTICE GAME' in pg.inner_text('body'))
    tap(pg, 'act', k='2', m='1'); tap(pg, 'act', k='tov'); tap(pg, 'o2')
    check('Quick team stats: no player prompt', pg.locator('.v60-sheet').count() == 0 and pg.evaluate("v60S.events.filter(e=>e.k==='2'&&e.team==='us')[0].pid") is None)
    tap(pg, 'mode', m='full'); tap(pg, 'act', k='3', m='1'); tap(pg, 'who', pid='h1'); tap(pg, 'ast', pid='')
    tap(pg, 'endp'); pg.wait_for_timeout(300)
    for _ in range(4):
        tap(pg, 'nextp'); pg.wait_for_timeout(250); tap(pg, 'endp'); pg.wait_for_timeout(250)
    tap(pg, 'finish'); pg.wait_for_timeout(300); tap(pg, 'final'); pg.wait_for_timeout(500)
    body = pg.inner_text('body')
    check('Practice final summary with box and feed', 'Practice game · final 5–2' in body and 'Play feed' in body and 'Blake Rivera' in body, body[:1200])
    # assign the team basket to h0 in practice feed
    eid = pg.evaluate("v60S.events.find(e=>e.k==='2'&&e.team==='us').id")
    pg.locator('[data-v60="fedit"][data-id="%s"]' % eid).click(); pg.wait_for_timeout(300); pg.select_option('#v60-ep', 'h0'); pg.locator('[data-v60="fsave"]').click(); pg.wait_for_timeout(500)
    check('Practice correction updates the practice box', 'Avery Stone' in pg.inner_text('body') and pg.evaluate("v60S.events.find(e=>e.id===%r).pid" % eid) == 'h0')
    check('Practice game never touched the cloud', pg.evaluate("window.cloud().rev") == rev0 and not any(g['id'] == 'practice' for g in pg.evaluate("window.cloud().payload.games")))
    tap(pg, 'pdiscard'); pg.wait_for_timeout(400)
    check('Discard clears practice game', pg.evaluate("Object.keys(localStorage).filter(k=>k.includes(':practice')).length") == 0 and pg.evaluate("view") == 'games')
    pg.evaluate("selectedPlayerId='h0';navigate('player');profileTab='Statistics';render()"); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Player profile game log', 'Game log' in body and 'Test Owls' in body and 'Complete' in body, body[-800:])
    pg.evaluate("""()=>{let s=JSON.parse(sessionStorage.getItem('mockcloud'));let g=s.payload.games.find(g=>g.id==='g-old');g.filmTags=[{id:'t1',cat:'Defense · Steal',p:1,time:'2:10',pids:['h0'],note:'Jumped the lane'}];g.filmUrl='https://youtu.be/xyz';s.rev++;sessionStorage.setItem('mockcloud',JSON.stringify(s))}""")
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("selectedPlayerId='h0';navigate('player');profileTab='Film';render()"); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Player profile film tags with video link', 'Defense · Steal' in body and 'Jumped the lane' in body and 't=130s' in (pg.locator('a.v60-sc2').first.get_attribute('href') or ''), body[-600:])
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

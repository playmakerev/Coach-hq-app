"""Coach HQ 5.8 Game Day P0 (fictional "Test Hawks"): NJB half rule in validator/generator, compliance table,
rules toggle, Game Day cheat sheet, optional personal fouls in entry/corrections/stats.  Run: python3 tests/gd_p0.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:700]))

RULES = {'totalQuarters': 5, 'onCourt': 5, 'mandatoryQuarters': 4, 'minQuarters': 2, 'minRestQuarters': 1, 'neverTogether': [], 'defenseNotes': ['Test note']}
GOOD = [['h0','h1','h2','h3','h4'], ['h5','h6','h7','h8','h0'], ['h1','h2','h3','h5','h6'], ['h4','h7','h8','h0','h1'], ['h0','h1','h2','h3','h4']]
def data(t):
    p = payload(t)
    d = datetime.date.fromisoformat(t)
    past = (d - datetime.timedelta(days=3)).isoformat(); old = (d - datetime.timedelta(days=10)).isoformat()
    box = {'h0': {'twoMade': 2, 'twoAtt': 5, 'threeMade': 0, 'threeAtt': 1, 'ftMade': 0, 'ftAtt': 0, 'oreb': 1, 'dreb': 2, 'ast': 1, 'stl': 1, 'blk': 0, 'tov': 1},
           'h1': {'twoMade': 1, 'twoAtt': 3, 'threeMade': 0, 'threeAtt': 0, 'ftMade': 0, 'ftAtt': 0, 'oreb': 0, 'dreb': 1, 'ast': 0, 'stl': 0, 'blk': 0, 'tov': 0}}
    p['games'] = [
        {'id': 'g-old', 'teamId': 'celtics', 'date': old, 'opponent': 'Test Owls', 'scheduled': False, 'teamScore': 6, 'opponentScore': 4, 'box': box},
        {'id': 'g-past', 'teamId': 'celtics', 'date': past, 'opponent': 'Test Foxes', 'scheduled': True, 'time': '10:00'},
        {'id': 'g-today', 'teamId': 'celtics', 'date': t, 'opponent': 'Test Bears', 'scheduled': True, 'time': '16:00', 'venueName': 'Test Gym', 'reminders': ['Talk on defense']}]
    hq = p['teams'][0]['coachHQ']
    hq['rules'] = RULES
    hq['season'] = {'league': 'NJB Division 2 · test'}
    hq['rotation'] = {'status': 'Proposed', 'quarters': [{'number': i + 1, 'playerIds': q} for i, q in enumerate(GOOD)]}
    hq['scouting'] = [{'opponent': 'Test Bears', 'observations': ['Bears guard pushes in transition'], 'recommendation': 'Stop the ball early', 'confidence': 'One game observed'}]
    hq['pregamePlans'] = [{'id': 'pp1', 'date': t, 'opponent': 'Test Bears', 'blocks': [{'start': '15:30', 'name': 'Arrive & stretch', 'minutes': 10, 'goal': 'Loose'}]}]
    return p

JSF = "(()=>{let c=context(),r=v39Rules(c),ids=c.team.players.map(p=>p.id),Q=a=>a.map((p,i)=>({number:i+1,playerIds:p}));%s})()"
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data)
    ev = lambda body: pg.evaluate(JSF % body)
    good = str(GOOD)
    # h0 plays Q1,Q2,Q5 only -> misses Q3-Q4 ; h8 plays Q3,Q4 only -> misses Q1-Q2
    bad34 = str([['h0','h1','h2','h3','h4'], ['h0','h5','h6','h7','h8'], ['h1','h2','h3','h5','h6'], ['h4','h7','h8','h1','h2'], ['h0','h1','h2','h3','h4']])
    check('Saved good plan passes full rule', ev('return v39Validate(ids,r,Q(%s))' % good))
    check('Violating plan passed the OLD check (bug reproduced)', ev('return v39ValidateBase(ids,r,Q(%s))' % bad34))
    check('Violating plan now rejected', ev('return v39Validate(ids,r,Q(%s))' % bad34) is False)
    why = ev('return v58Why(c,ids,r,Q(%s))' % bad34)
    check('Reason names the player and missing half', 'Avery Stone: no full period in Q3–Q4' in why, why)
    noq12 = str([['h1','h2','h3','h4','h5'], ['h1','h6','h7','h2','h3'], ['h0','h4','h5','h6','h7'], ['h0','h8','h1','h2','h3'], GOOD[0]])
    check('Missing Q1–Q2 rejected', ev('return v39Validate(ids,r,Q(%s))' % noq12) is False and 'no full period in Q1–Q2' in ev('return v58Why(c,ids,r,Q(%s))' % noq12))
    norest = str([['h0','h1','h2','h3','h4'], ['h0','h5','h6','h7','h8'], ['h0','h1','h2','h3','h5'], ['h0','h4','h6','h7','h8'], GOOD[0]])
    check('No rest before Q5 rejected with reason', ev('return v39Validate(ids,r,Q(%s))' % norest) is False and 'rest period before Q5' in ev('return v58Why(c,ids,r,Q(%s))' % norest))
    check('Explicit empty windows disables half rule', ev('return v39Validate(ids,{...r,playWindows:[]},Q(%s))' % bad34))
    check('NJB season gets half windows by default', ev('return JSON.stringify(r.playWindows)') == '[[1,2],[3,4]]')
    check('Non-NJB season gets no default windows', ev("let s=c.hq.season;c.hq.season={league:'Other league'};let x=v39Rules(c);c.hq.season=s;return !('playWindows' in x)&&v39Validate(ids,x,Q(%s))" % bad34))
    gen = ev("""let ok=0,bad=0,inf=0,seed=7,rnd=()=>(seed=seed*16807%2147483647)/2147483647;
      for(let t=0;t<160;t++){let n=6+Math.floor(rnd()*4),pool=ids.slice().sort(()=>rnd()-.5).slice(0,n),rr={...r,neverTogether:t%3===0?[[pool[0],pool[1]]]:[]};
        let x=v39Generate(pool,rr);if(x.status!=='ok'){inf++;continue}ok++;if(!v39Validate(pool,rr,x.quarters)||!v58WindowsOk(pool,rr,x.quarters))bad++}
      return {ok,bad,inf}""")
    check('Generator: every generated plan meets the half rule', gen['bad'] == 0 and gen['ok'] > 100, gen)
    # Lineup Lab compliance table
    pg.evaluate("navigate('lineups')"); pg.wait_for_timeout(400)
    body = pg.inner_text('#app') if pg.locator('#app').count() else pg.inner_text('body')
    check('Lineup Lab shows half columns and status', 'Q1–Q2' in body and 'Q3–Q4' in body and '✓ Meets' in body and 'One full period required in each of: Q1–Q2, Q3–Q4' in body, body[:600])
    pg.evaluate("(q=>{let s=JSON.parse(sessionStorage.getItem('mockcloud'));s.payload.teams[0].coachHQ.rotation.quarters=q.map((p,i)=>({number:i+1,playerIds:p}));sessionStorage.setItem('mockcloud',JSON.stringify(s))})(%s)" % bad34)
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("navigate('lineups')"); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Lineup Lab flags the failing player', '✗ no full period in Q3–Q4' in body and 'Needs review' in body, body[:800])
    # Rules toggle
    pg.evaluate("navigate('league-rules')"); pg.wait_for_timeout(400)
    check('Rules view: half rule checkbox on by default', pg.is_checked('#v58-halves'))
    pg.uncheck('#v58-halves'); pg.check('#v39-confirm'); pg.locator('[data-action="p2-v39-rules"]').first.click(); pg.wait_for_timeout(1200)
    check('Unchecking saves empty windows', pg.evaluate("window.cloud().payload.teams[0].coachHQ.rules.playWindows") == [])
    pg.evaluate("navigate('league-rules')"); pg.wait_for_timeout(400); pg.check('#v58-halves'); pg.check('#v39-confirm'); pg.locator('[data-action="p2-v39-rules"]').first.click(); pg.wait_for_timeout(1200)
    check('Re-checking saves halves', pg.evaluate("window.cloud().payload.teams[0].coachHQ.rules.playWindows") == [[1, 2], [3, 4]])
    # restore good rotation
    pg.evaluate("(q=>{let s=JSON.parse(sessionStorage.getItem('mockcloud'));s.payload.teams[0].coachHQ.rotation.quarters=q.map((p,i)=>({number:i+1,playerIds:p}));sessionStorage.setItem('mockcloud',JSON.stringify(s))})(%s)" % good)
    pg.reload(); pg.wait_for_timeout(900)
    # Cheat sheet from Home
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(400); rev0 = pg.evaluate("window.cloud().rev")
    check('Home game-day card has cheat sheet button', pg.locator('[data-action="p2-v39-sheet"]').count() == 1)
    pg.locator('[data-action="p2-v39-sheet"]').first.click(); pg.wait_for_timeout(600)
    body = pg.inner_text('body')
    for label, needle in [('header', 'Game Day cheat sheet · vs Test Bears'), ('pregame timeline', 'Arrive & stretch'), ('equipment', 'Earrings and all jewelry removed'),
                          ('rotation ok', '✓ passes the configured checks'), ('rules table', 'No backcourt pressure'), ('timeouts', 'First half: 1 timeout'),
                          ('bonus', '10th team foul'), ('zone allowed', 'Zone and man-to-man'), ('verify note', 'Verify against the official rulebook'), ('scouting', 'Bears guard pushes in transition'), ('reminders card above', 'Talk on defense')]:
        check('Cheat sheet: ' + label, needle in body, body[:900])
    check('Cheat sheet tab is current', pg.locator('[data-action="p2-tab"].current').first.inner_text().strip().lower() == 'cheat sheet')
    check('Cheat sheet saved nothing', pg.evaluate("window.cloud().rev") == rev0)
    # past scheduled game banner
    pg.evaluate("p2.game='g-past';p2.section.game='Cheat sheet';navigate('game-detail')"); pg.wait_for_timeout(400)
    check('Past unscored game shows enter-score banner', 'This game date has passed' in pg.inner_text('body'))
    # PF entry on the past game
    pg.evaluate("p2.section.game='Record results';render()"); pg.wait_for_timeout(400)
    check('Entry grid has PF inputs', pg.locator('#v32-0-pf').count() == 1)
    pg.fill('#v32-team', '5'); pg.fill('#v32-opp', '3')
    pg.evaluate("document.querySelectorAll('details.v32-player').forEach(d=>d.open=true)")
    for k, v in {'twoMade': 1, 'twoAtt': 2, 'threeMade': 1, 'threeAtt': 1, 'ftMade': 0, 'ftAtt': 0, 'oreb': 0, 'dreb': 1, 'ast': 0, 'stl': 0, 'blk': 0, 'tov': 0}.items():
        pg.fill('#v32-0-' + k, str(v))
    pg.fill('#v32-0-pf', '12'); pg.check('#v32-confirm'); pg.locator('[data-action="p2-v32-save"][data-mode="box"]').click(); pg.wait_for_timeout(500)
    check('Invalid PF blocked', pg.evaluate("window.cloud().payload.games.find(g=>g.id==='g-past').scheduled") is True)
    pg.fill('#v32-0-pf', '3'); pg.locator('[data-action="p2-v32-save"][data-mode="box"]').click(); pg.wait_for_timeout(1500)
    g = pg.evaluate("window.cloud().payload.games.find(g=>g.id==='g-past')")
    check('Box saved with PF', g['scheduled'] is False and g['box']['h0']['pf'] == 3 and g['teamScore'] == 5, g)
    pg.evaluate("p2.game='g-past';p2.section.game='Box score';navigate('game-detail')"); pg.wait_for_timeout(400)
    check('Box score shows PF column and value', pg.evaluate("[...document.querySelectorAll('th')].some(t=>t.textContent==='PF')") and pg.evaluate("[...document.querySelectorAll('tr')].some(tr=>tr.textContent.includes('Avery')&&[...tr.children].some(td=>td.textContent==='3'))"))
    check('Old game without PF still complete', pg.evaluate("mbCompleteBox(context().games.find(g=>g.id==='g-old'))"))
    pg.evaluate("p2.game='g-old';p2.section.game='Box score';navigate('game-detail')"); pg.wait_for_timeout(400)
    check('Old game PF shows — (not 0)', pg.evaluate("[...document.querySelectorAll('tr')].some(tr=>tr.textContent.includes('Avery')&&[...tr.children].some(td=>td.textContent==='—'))"))
    # Correction: add PF to the old game
    pg.evaluate("p2.game='g-old';p2.section.game='Record results';navigate('game-detail')"); pg.wait_for_timeout(400)
    pg.locator('[data-action="p2-v31-x-gfix"]').first.click(); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    check('Correction card has PF fields, blank for old lines', pg.input_value('#v41g-h0-pf') == '')
    pg.fill('#v41g-h0-pf', '2'); pg.fill('#v41-greason', 'Scorebook fouls'); pg.locator('[data-action="p2-v31-x-gfix-save"]').click(); pg.wait_for_timeout(1500)
    g = pg.evaluate("window.cloud().payload.games.find(g=>g.id==='g-old')")
    check('Correction saved PF only for that line', g['box']['h0'].get('pf') == 2 and 'pf' not in g['box']['h1'] and len(g.get('corrections', [])) == 1, g)
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

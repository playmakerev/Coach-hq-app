"""Coach HQ 6.1: watched opponent numbers, second-phone merge, season trends, film video links (fictional data).
Run: python3 tests/gd_more.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:600]))

PLAN = [['h0','h1','h2','h3','h4'], ['h5','h6','h7','h8','h0'], ['h1','h2','h3','h5','h6'], ['h4','h7','h8','h0','h1'], ['h0','h1','h2','h3','h4']]
def data(t):
    p = payload(t)
    d = datetime.date.fromisoformat(t)
    old = (d - datetime.timedelta(days=7)).isoformat()
    p['games'] = [
        {'id': 'g-old', 'teamId': 'celtics', 'date': old, 'opponent': 'Test Owls', 'scheduled': False, 'teamScore': 20, 'opponentScore': 26},
        {'id': 'g-today', 'teamId': 'celtics', 'date': t, 'opponent': 'Test Bears', 'scheduled': True, 'time': '16:00'}]
    hq = p['teams'][0]['coachHQ']
    hq['rules'] = {'totalQuarters': 5, 'onCourt': 5, 'mandatoryQuarters': 4, 'minQuarters': 2, 'minRestQuarters': 1, 'neverTogether': []}
    hq['season'] = {'league': 'NJB Division 2 · test'}
    hq['rotation'] = {'status': 'Proposed', 'quarters': [{'number': i + 1, 'playerIds': q} for i, q in enumerate(PLAN)]}
    hq['scouting'] = [{'opponent': 'Test Bears', 'observations': ['Bears #1 drives right every time'], 'recommendation': 'Chase #1'}]
    return p

def tap(pg, act, **kw):
    pg.locator('[data-v60="%s"]' % act + ''.join('[data-%s="%s"]' % (k, v) for k, v in kw.items())).first.click(); pg.wait_for_timeout(120)
def game(pg, gid='g-today'): return pg.evaluate("id=>window.cloud().payload.games.find(g=>g.id===id)", gid)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data)
    pg.evaluate("p2.game='g-today';navigate('live-game')"); pg.wait_for_timeout(500)
    check('Setup suggests watched number from scouting', pg.input_value('#v61-watch') == '1', pg.input_value('#v61-watch'))
    pg.fill('#v61-watch', '1, 5')
    tap(pg, 'start'); pg.wait_for_timeout(500)
    check('Scoreboard shows watched numbers', '#1: 0 pts' in pg.inner_text('.v60-board') and '#5: 0 pts' in pg.inner_text('.v60-board'), pg.inner_text('.v60-board'))
    tap(pg, 'jn', n='1'); tap(pg, 'o2'); tap(pg, 'o3'); tap(pg, 'jn', n='1'); tap(pg, 'ofoul')
    check('Tagged opponent points and fouls counted', '#1: 2 pts · 1 PF' in pg.inner_text('.v60-board'), pg.inner_text('.v60-board'))
    ev = pg.evaluate("v60S.events.filter(e=>e.team==='them').map(e=>[e.k,e.jn||null])")
    check('Untagged opponent basket has no number', ev == [['2', '1'], ['3', None], ['pf', '1']], ev)
    pg.wait_for_timeout(3000)
    check('Watch list synced', game(pg)['live'].get('watch') == ['1', '5'])
    # a second phone adds a play: simulate in the shared cloud, then refresh
    pg.evaluate("""()=>{let s=JSON.parse(sessionStorage.getItem('mockcloud'));let g=s.payload.games.find(g=>g.id==='g-today');g.events.push({id:'other1',u:Date.now(),p:1,team:'us',k:'3',m:true,pid:null});s.rev++;sessionStorage.setItem('mockcloud',JSON.stringify(s))}""")
    pg.evaluate("refresh(false)"); pg.wait_for_timeout(900)
    check('Second phone play merged into this phone', pg.evaluate("v60S.events.some(e=>e.id==='other1')") and pg.inner_text('.v60-sc').split('\n')[1].strip() == '3', pg.inner_text('.v60-sc'))
    tap(pg, 'u2'); pg.wait_for_timeout(3200)
    ids = [e['id'] for e in game(pg)['events']]
    check('Next sync keeps both phones\' plays', 'other1' in ids and len([e for e in game(pg)['events'] if e['k'] == '2' and e.get('team', 'us') == 'us']) == 1, ids)
    tap(pg, 'endp'); pg.wait_for_timeout(300); tap(pg, 'nextp'); pg.wait_for_timeout(300); tap(pg, 'jn', n='5'); tap(pg, 'o1'); tap(pg, 'endp'); pg.wait_for_timeout(400)
    body = pg.inner_text('body')
    check('Halftime shows watched opponents table', 'Watched opponents · Test Bears' in body and '#5' in body, body[:1200])
    for _ in range(3):
        tap(pg, 'nextp'); pg.wait_for_timeout(300); tap(pg, 'endp'); pg.wait_for_timeout(300)
    tap(pg, 'finish'); pg.wait_for_timeout(300); tap(pg, 'final'); pg.wait_for_timeout(1800)
    g = game(pg)
    check('Game final', g['scheduled'] is False and g['teamScore'] == 5 and g['opponentScore'] == 6, (g.get('teamScore'), g.get('opponentScore')))
    check('Postgame shows watched opponents', 'Watched opponents' in pg.inner_text('body'))
    # feed: tag untagged opponent 3 as #5
    pg.evaluate("p2.section.game='Play feed';render()"); pg.wait_for_timeout(400)
    o3 = [e['id'] for e in g['events'] if e.get('team') == 'them' and e['k'] == '3'][0]
    pg.locator('[data-v60="fedit"][data-id="%s"]' % o3).click(); pg.wait_for_timeout(300); pg.fill('#v61-ej', '5'); pg.locator('[data-v60="fsave"]').click(); pg.wait_for_timeout(900)
    check('Feed edit tags opponent jersey', any(e['id'] == o3 and e.get('jn') == '5' for e in game(pg)['events']) and 'Test Bears #5 · made 3PT' in pg.inner_text('body'))
    # season trends
    pg.evaluate("navigate('games')"); pg.wait_for_timeout(500)
    body = pg.inner_text('body')
    check('Season trends on Games screen', 'Season trends' in body and 'L 20–26' in body and 'W 5–6' not in body and 'L 5–6' in body, body[-1200:])
    check('Trends show — for games without box', 'assists / game*' in body.lower() and '0 of 2' in body, [l for l in body.split(chr(10)) if 'game' in l.lower()][-6:])
    # film link
    pg.evaluate("p2.game='g-today';p2.section.game='Film';navigate('game-detail')"); pg.wait_for_timeout(400)
    pg.fill('#v61-url', 'http://example.com/x'); pg.locator('[data-action="p2-v39-filmurl"]').click(); pg.wait_for_timeout(500)
    check('Non-https link refused', not game(pg).get('filmUrl'))
    pg.fill('#v61-url', 'https://www.youtube.com/watch?v=abc123'); pg.locator('[data-action="p2-v39-filmurl"]').click(); pg.wait_for_timeout(900)
    check('Video link saved', game(pg).get('filmUrl') == 'https://www.youtube.com/watch?v=abc123')
    pg.locator('summary', has_text='Add a film tag').click(); pg.fill('#v60-ft', '1:05'); pg.locator('[data-action="p2-v39-filmadd"]').click(); pg.wait_for_timeout(900)
    href = pg.locator('a.v60-sc2').first.get_attribute('href') if pg.locator('a.v60-sc2').count() else ''
    check('Tag time opens video at that moment', 't=65s' in (href or ''), href)
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

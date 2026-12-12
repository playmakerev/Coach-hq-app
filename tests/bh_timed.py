"""Coach HQ 5.3 timed active-group trackers: #005 Mikan and #018 Daily 5 (fictional "Test Hawks").
Mikan: basket groups, on deck, taps vs final count (final replaces taps, real zero), timer, late arrival queued at the end, waiting never credited,
best/average from an earlier practice with the same timer. Daily 5: 5 active / 4 waiting, automatic 30-second movements, pause, split credit when the
group changes mid-movement, next group, report seconds per movement.  Run: python3 tests/bh_timed.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

P1 = [('Mikan Drill', None, 8), ('Daily 5', None, 5)]
P2 = [('Mikan Drill', None, 8)]
OPEN = "(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('%s')"

def run(br, width, height):
    print(f'\n=== {width}x{height} ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, plans=[plan('plan-1', t, 'Hawks A', P1), plan('plan-2', t, 'Hawks B', P2)]), height=height)
    A = pg.locator; touch = width < 600
    tap = (lambda s: A(s).first.tap()) if touch else (lambda s: A(s).first.click())
    rows = lambda: A('#bh-court .bh-row').evaluate_all('e=>e.map(x=>x.dataset.pid)')
    q = lambda: A('.bh-mkq').inner_text().replace('\n', ' | ')
    def att(pid, state):
        tap('[data-bh="att-open"]'); tap(f'.bh-sheet [data-bh="att"][data-pid="{pid}"][data-v="{state}"]'); pg.wait_for_timeout(150); tap('.bh-sheet [data-bh="close"]')
    pg.evaluate(OPEN % 'plan-1'); pg.wait_for_timeout(500)
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
    check('Mikan opens the approved tracker', A('[data-bh="open"]').count() == 1 and 'Mikan' in A('#v5-block').inner_text())
    tap('[data-bh="open"]')
    check('Mikan header, 1-minute timer, 2 baskets default', A('.bh-top h2').inner_text() == 'MIKAN' and A('#bh-clock').inner_text() == '01:00' and A('[data-bh="mkb"].on').inner_text() == '2')
    check('Only the active group has rows; on deck shown', rows() == ['h0', 'h1'] and 'Active Avery, Blake' in q() and 'On deck Casey, Drew' in q(), (rows(), q()))
    att('h8', 'Pending')
    tap('[data-bh="clk"]')
    for _ in range(5): tap('#bh-court .bh-b[data-pid="h0"][data-act="makes"]')
    for _ in range(3): tap('#bh-court .bh-b[data-pid="h1"][data-act="makes"]')
    tap('#bh-court [data-bh="mkf"][data-pid="h1"]'); tap('.bh-sheet [data-bh="mkset"][data-v="7"]')
    check('Final count replaces taps (shows Final 7, taps hidden)', A('#bh-court [data-bh="mkf"][data-pid="h1"] b').inner_text() == '7' and A('#bh-court .bh-b[data-pid="h1"][data-act="makes"] b').inner_text() == '—')
    tap('[data-bh="undo"]'); check('Undo removes the final count first', A('#bh-court .bh-b[data-pid="h1"][data-act="makes"] b').inner_text() == '3')
    tap('#bh-court [data-bh="mkf"][data-pid="h1"]'); tap('.bh-sheet [data-bh="mkset"][data-v="7"]')
    pg.evaluate("(()=>{let x=bhCur();x.t.clk.run=Date.now()-61000})()"); pg.wait_for_timeout(700)
    check('Time up at 00:00', A('#bh-clock').inner_text() == '00:00')
    tap('[data-bh="mkn"]')
    check('Next Group: Casey and Drew active, timer reset', rows() == ['h2', 'h3'] and A('#bh-clock').inner_text() == '01:00', rows())
    tap('#bh-court [data-bh="mkf"][data-pid="h2"]'); tap('.bh-sheet [data-bh="mkset"][data-v="0"]')
    check('Real zero final count', A('#bh-court [data-bh="mkf"][data-pid="h2"] b').inner_text() == '0')
    att('h8', 'Late')
    tap('[data-bh="mkn"]'); check('Next group: Emery, Finley', rows() == ['h4', 'h5'], rows())
    tap('[data-bh="mkb"][data-v="4"]')
    check('Baskets → 4 refills the untouched group', rows() == ['h4', 'h5', 'h6', 'h7'], rows())
    tap('[data-bh="mkn"]'); check('Late arrival is queued at the end of the round', rows() == ['h8'], rows())
    tap('#bh-court .bh-b[data-pid="h8"][data-act="makes"]'); tap('[data-bh="mkn"]')
    check('Round done message', 'Everyone has gone this round' in A('#bh-rows').inner_text())
    tap('[data-bh="round"]'); check('New Round restarts the queue', rows() == ['h0', 'h1', 'h2', 'h3'] and 'Round 2' in A('.bh-strip').inner_text(), rows())
    tap('#bh-court .bh-b[data-pid="h0"][data-act="makes"]')
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="partial"]'); pg.wait_for_timeout(400)
    # Daily 5
    check('Daily 5 opens with five movements', A('.bh-top h2').inner_text() == 'DAILY 5' and A('.bh-d5seq span').all_inner_texts() == ['Right Pound', 'Left Pound', 'Right Low', 'Left Low', 'Crossovers'] and A('#bh-d5clock').inner_text() == '00:30')
    for pid in ['h5', 'h6', 'h7', 'h8']: tap(f'[data-bh="act"][data-pid="{pid}"]')
    check('Five active, four waiting', A('.bh-chip.on').count() == 5 and 'Waiting 4' in A('.bh-stats').inner_text().replace('\n', ' '))
    tap('[data-bh="d5s"]')
    pg.evaluate("(()=>{let x=bhCur();x.t.d5.run=Date.now()-31000})()"); pg.wait_for_timeout(700)
    check('After 30 s it advances to Left Pound and keeps running', 'Left Pound' in A('.bh-d5now').inner_text() and 'Pause' in A('[data-bh="d5s"]').inner_text())
    pg.evaluate("(()=>{let x=bhCur();x.t.d5.run=Date.now()-12000})()")
    tap('[data-bh="act"][data-pid="h4"]')   # h4 leaves mid-movement: credited 12 s so far
    pg.evaluate("(()=>{let x=bhCur();x.t.d5.run=Date.now()-8000})()")
    tap('[data-bh="d5s"]')                  # pause: remaining four get +8
    tap('[data-bh="d5n"]'); check('Next Movement → Right Low', 'Right Low' in A('.bh-d5now').inner_text())
    tap('[data-bh="d5g"]'); check('Next Group activates the waiting players', sorted(A('.bh-chip.on').evaluate_all('e=>e.map(x=>x.dataset.pid)')) == ['h4', 'h5', 'h6', 'h7', 'h8'] and 'Right Pound' in A('.bh-d5now').inner_text())
    tap('[data-bh="d5s"]'); pg.evaluate("(()=>{let x=bhCur();x.t.d5.run=Date.now()-20000})()")
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(2500)
    pg.fill('#v31-minutes', '30'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
    cl = pg.evaluate('cloud()')['payload']; ss = [s for s in cl['sessions'] if s.get('planId') == 'plan-1']
    check('One report', len(ss) == 1)
    if ss:
        s = ss[0]; R = s['records']; D = {d['name']: d['id'] for d in s['drills']}
        m = R[D['Mikan Drill']]
        check('Mikan events: taps, final replaces taps, real zero, late arrival, no credit to players with nothing recorded',
              m.get('events') == {'h0': {'makes': 6, 'turns': 2}, 'h1': {'makes': 7, 'turns': 1}, 'h2': {'makes': 0, 'turns': 1}, 'h8': {'makes': 1, 'turns': 1}}, m.get('events'))
        t1 = m['turns'][0]
        check('Mikan turn log: group, timer, seconds run', t1['players'] == ['h0', 'h1'] and t1['dur'] == 60 and t1['secs'] == 60 and t1['makes'] == {'h0': 5, 'h1': 7}, t1)
        check('Mikan coverage partial; no shooting %', m.get('coverage') == 'partial' and 'byTab' not in m)
        d5 = R[D['Daily 5']].get('d5', {}).get('perPlayer', {})
        check('Daily 5 seconds: 30 Right Pound, split credit on Left Pound, second group 20 s',
              d5.get('h0') == {'Right Pound': 30, 'Left Pound': 20} and d5.get('h4') == {'Right Pound': 50, 'Left Pound': 12} and d5.get('h8') == {'Right Pound': 20}, d5)
        check('Daily 5 mode recorded', R[D['Daily 5']]['d5']['mode'] == 'developmental')
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    for b in A('details summary').all():
        try: b.click()
        except Exception: pass
    html = pg.content()
    check('Practice History shows Mikan turns and Daily 5 time table', 'Makes (all turns)' in html and 'not a skill score' in html)
    pg.evaluate(OPEN % 'plan-2'); pg.wait_for_timeout(600)
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300); tap('[data-bh="open"]')
    sub = A('#bh-court .bh-row[data-pid="h0"] .bh-nm span').inner_text()
    check('Next practice: best and average from same timer', 'Best 5' in sub and 'Avg 5' in sub, sub)
    tap('[data-bh="dur"][data-v="30"]'); sub = A('#bh-court .bh-row[data-pid="h0"] .bh-nm span').inner_text()
    check('Different timer: no comparison', 'Best' not in sub, sub)
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, h in ((390, 664), (1280, 800)): run(br, w, h)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

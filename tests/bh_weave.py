"""Coach HQ 5.4 #016 Three-Man Weave (fictional "Test Hawks"): group of three, Clean/Error rep, bad pass/drop forces an error rep,
missed layup does not, later attribution or unassigned error, undo of a rep, next group rotation, rep-level report.  Run: python3 tests/bh_weave.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

OPEN = "(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('%s')"

def run(br, width, height):
    print(f'\n=== {width}x{height} ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, plans=[plan('plan-1', t, 'Hawks weave', [('Three-Man Weave', None, 8)])]), height=height)
    A = pg.locator; touch = width < 600
    tap = (lambda s: A(s).first.tap()) if touch else (lambda s: A(s).first.click())
    rows = lambda: A('#bh-court .bh-row').evaluate_all('e=>e.map(x=>x.dataset.pid)')
    cnt = lambda v: A(f'[data-bh="wvrep"][data-v="{v}"] b').inner_text()
    pg.evaluate(OPEN % 'plan-1'); pg.wait_for_timeout(500)
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300); tap('[data-bh="open"]')
    check('Weave: active three, on deck three, clean/error buttons', A('.bh-top h2').inner_text() == 'THREE-MAN WEAVE' and rows() == ['h0', 'h1', 'h2'] and 'On deck Drew / Emery / Finley' in A('.bh-mkq').inner_text().replace('\n', ' '), A('.bh-mkq').inner_text())
    tap('#bh-court [data-bh="wvt"][data-pid="h0"][data-act="miss"]'); tap('[data-bh="wvrep"][data-v="clean"]')
    check('Missed layup does not stop a clean rep', cnt('clean') == '1' and 'REP 2' in A('.bh-gh').inner_text())
    tap('#bh-court [data-bh="wvt"][data-pid="h1"][data-act="badPass"]'); (A('[data-bh="wvrep"][data-v="clean"]').first.tap(force=True) if touch else A('[data-bh="wvrep"][data-v="clean"]').first.click(force=True))
    check('Bad pass blocks Clean', cnt('clean') == '1' and 'already makes this an error' in A('#bh-msg').inner_text())
    tap('[data-bh="wvrep"][data-v="error"]'); check('Error rep counted once', cnt('error') == '1' and A('[data-bh="wvat"]').count() == 0)
    tap('[data-bh="wvrep"][data-v="error"]'); check('Error without a player offers later attribution', A('[data-bh="wvat"]').count() == 7)
    tap('[data-bh="wvat"][data-pid="h2"][data-v="drop"]'); check('Attributed drop does not add another error rep', cnt('error') == '2' and A('[data-bh="wvat"]').count() == 0)
    tap('[data-bh="wvrep"][data-v="error"]'); tap('[data-bh="wvat"][data-v=""]')
    tap('[data-bh="undo"]'); check('Undo removes the last rep', cnt('error') == '2' and 'REP 4' in A('.bh-gh').inner_text(), A('.bh-gh').inner_text())
    tap('[data-bh="wvg"]'); check('Next group rotates in', rows() == ['h3', 'h4', 'h5'], rows())
    tap('[data-bh="wvrep"][data-v="clean"]')
    tap('[data-bh="wvg"]'); tap('[data-bh="wvg"]'); check('Rotation wraps to the first group', rows() == ['h0', 'h1', 'h2'], rows())
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(2500)
    pg.fill('#v31-minutes', '15'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
    cl = pg.evaluate('cloud()')['payload']; ss = [s for s in cl['sessions'] if s.get('planId') == 'plan-1']
    check('One report', len(ss) == 1)
    if ss:
        r = list(ss[0]['records'].values())[0]; w = r.get('weave', {})
        check('Rep-level results', [z['result'] for z in w.get('reps', [])] == ['clean', 'error', 'error', 'clean'] and w.get('clean') == 2 and w.get('errors') == 2 and w['reps'][3]['players'] == ['h3', 'h4', 'h5'], w)
        e = r.get('events', {})
        check('Individual events and group-rep credit', e['h0'] == {'miss': 1, 'reps': 3, 'cleanReps': 1} and e['h2'].get('drop') == 1 and e['h3'] == {'reps': 1, 'cleanReps': 1} and 'h6' not in e, e)
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    for bt in A('details summary').all():
        try: bt.click()
        except Exception: pass
    check('Practice History shows the rep table', 'Group reps' in pg.content() and 'Clean reps' in pg.content())
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, h in ((390, 664), (1280, 800)): run(br, w, h)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

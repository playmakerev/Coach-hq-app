"""Coach HQ 5.7: approved drill card in the Drill Library (Overview, Diagram, Live tracker, Results). Run: python3 tests/bh_drills.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280):
        ctx, pg, errs, t = boot(br, w, lambda t: payload(t, plans=[plan('plan-1', t, 'x', [('Five-Spot Shooting', None, 8), ('Water Break', 'break', 2)])]), height=844)
        A = pg.locator; tap = (lambda s: A(s).first.tap()) if w < 600 else (lambda s: A(s).first.click())
        tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(400); tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300); tap('[data-bh="open"]')
        for _ in range(3): tap('#bh-court .bh-b[data-pid="h0"][data-act="catchMake"]')
        tap('#bh-court .bh-b[data-pid="h1"][data-act="leftMiss"]'); tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(500)
        tap('[data-action="p2-v31-x-v5end"]'); pg.wait_for_timeout(2500); pg.fill('#v31-minutes', '20'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
        pg.evaluate("v64AllDrills=true;navigate('drills')"); pg.wait_for_timeout(400)
        tap('[data-action="p2-drill"][data-id="fivespotshooting"]'); pg.wait_for_timeout(300)
        check(f'{w}: approved drill card with four tabs', A('.bh-dcard').count() == 1 and A('.bh-dtabs button').all_inner_texts() == ['Overview', 'Diagram', 'Live tracker', 'Results'] and 'approved tracker #014' in A('.bh-dcard').inner_text().lower())
        check(f'{w}: overview', '15-foot midrange' in A('.bh-dcard').inner_text())
        tap('[data-bhd="Diagram"]'); check(f'{w}: diagram renders', A('.bh-dcard svg').count() == 1)
        tap('[data-bhd="Live tracker"]'); check(f'{w}: tracker summary', 'CATCH/SHOOT' in A('.bh-dcard').inner_text())
        tap('[data-bhd="Results"]'); r = A('.bh-dcard').inner_text()
        check(f'{w}: results from the tracked session', 'complete' in r and '3/4' in r and '75%' in r, r[:300])
        check(f'{w}: original drill page still below', A('.bh-dcard ~ *').count() > 0 or 'Back to li' in pg.inner_text('body'))
        check(f'{w}: no page errors', not errs, errs[:3])
        ctx.close()
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

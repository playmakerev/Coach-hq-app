"""Coach HQ 5.7: 'Left early' on the main attendance screen, shared with the courtside trackers and the report (fictional team).
Run: python3 tests/bh_att.py"""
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
        ctx, pg, errs, t = boot(br, w, lambda t: payload(t, plans=[plan('plan-1', t, 'x', [('Water Break', 'break', 2), ('Five-Spot Shooting', None, 8)])]), height=844)
        A = pg.locator; tap = (lambda s: A(s).first.tap()) if w < 600 else (lambda s: A(s).first.click())
        draft = lambda: pg.evaluate("cloud()")['payload']['teams'][0]['coachHQ'].get('patch2', {}).get('livePractice', {}).get('plan-1', {})
        tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(400); tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
        check(f'{w}: main attendance shows Late and Left early for every player', A('#v4-att .v5-left').count() == 9 and A('#v4-att .v5-late').count() == 9)
        if A('#v4-att .v5-left[data-pid="h3"]').is_visible() is False: tap('#v4-att summary') if A('#v4-att summary').count() else None
        A('#v4-att .v5-left[data-pid="h3"]').first.check(); pg.wait_for_timeout(1800)
        check(f'{w}: left early autosaves to the cloud draft', draft().get('left') == ['h3'], draft())
        tap('[data-action="p2-v31-x-v5end"]'); pg.wait_for_timeout(1200)
        if A('#bh-court').count() == 0: tap('[data-bh="open"]')
        check(f'{w}: left-early player is not in the tracker rows', A('#bh-court .bh-row[data-pid="h3"]').count() == 0 and A('#bh-court .bh-row').count() == 8)
        tap('[data-bh="att-open"]')
        check(f'{w}: tracker attendance sheet shows Left Early', 'on' in (A('.bh-sheet [data-bh="att"][data-pid="h3"][data-v="Left Early"]').get_attribute('class') or ''))
        tap('.bh-sheet [data-bh="att"][data-pid="h5"][data-v="Left Early"]'); pg.wait_for_timeout(1800); tap('.bh-sheet [data-bh="close"]')
        check(f'{w}: tracker change saves to the same list', sorted(draft().get('left', [])) == ['h3', 'h5'], draft().get('left'))
        tap('#bh-court [data-bh="exit"]'); pg.wait_for_timeout(300)
        check(f'{w}: main form reflects the tracker change', A('#v4-att .v5-left[data-pid="h5"]').is_checked())
        tap('[data-bh="open"]'); tap('#bh-court .bh-b[data-pid="h0"][data-act="catchMake"]'); tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(2500)
        pg.fill('#v31-minutes', '30'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
        s = [x for x in pg.evaluate("cloud()")['payload']['sessions'] if x.get('planId') == 'plan-1']
        check(f'{w}: report lists both as left early and still present', s and sorted(s[0].get('leftEarly', [])) == ['h3', 'h5'] and s[0]['attendance']['h3'] == 'present', s and s[0].get('leftEarly'))
        check(f'{w}: no page errors', not errs, errs[:3])
        ctx.close()
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

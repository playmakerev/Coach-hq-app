"""Coach HQ 5.7: printable courtside sheet matches each tracker's columns. Run: python3 tests/bh_sheet.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:300]))
P = [('Five-Spot Shooting', None, 8), ('Block-to-Block 1v1', None, 8), ('Star Passing', None, 6), ('Triple Threat Footwork', None, 5), ('Three-Man Weave', None, 6), ('Box Passing', None, 6), ('Water Break', 'break', 2)]
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, t = boot(br, 1280, lambda t: payload(t, plans=[plan('plan-1', t, 'x', P)]), height=900)
    pg.evaluate("(()=>{p2.sheet='plan-1';navigate('courtside-sheet')})()"); pg.wait_for_timeout(500)
    blocks = pg.locator('.v41-sheetblock')
    heads = lambda i: [x.strip() for x in blocks.nth(i).locator('th').all_text_contents()]
    check('One block per drill, order kept', blocks.count() == 7 and 'Water Break' in blocks.nth(6).inner_text())
    check('Five-Spot: variation columns', heads(0)[1:] == ['C/S M', 'C/S A', 'PF-R M', 'PF-R A', 'PF-L M', 'PF-L A'], heads(0))
    check('Block-to-Block: result columns', heads(1)[1:] == ['Score', 'Stop', 'Block', 'Foul', 'Owed (coach)'], heads(1))
    check('Star Passing keeps the four live counters', heads(2)[1:] == ['Made layup', 'Missed layup', 'Bad pass', 'Good pass'], heads(2))
    check('Triple Threat Footwork: callout tally row', heads(3) == ['Jab Right', 'Jab Left', 'Rip Right', 'Rip Left', 'Pump Fake', 'Forward Pivot', 'Reverse Pivot'], heads(3))
    check('Weave: rep log', heads(4) == ['Rep', 'Group', 'Clean / Error', 'Who (if known)'])
    check('Box Passing: grouped columns + owed', heads(5)[1:] == ['Pass Good', 'Pass Bad', 'Footwork Feet', 'Receive Drop', 'Owed (coach)'], heads(5))
    check('Nine player rows on player grids', blocks.nth(0).locator('tr').count() == 10)
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

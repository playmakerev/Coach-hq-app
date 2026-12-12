"""Coach HQ 5.5 drill guide: every approved tracker opens Overview + Diagram, proposed setups are labelled, flipping sides works,
and returning to the tracker keeps counts.  Run: python3 tests/bh_guide.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:300]))

DR = [('One-Handed Form Shooting', '001', False), ('Box Passing', '002', True), ('Step Through', '003', False), ('Mikan Drill', '005', False), ('Block-to-Block 1v1', '006', False),
      ('CP3 Triangle Cone', '007', True), ('King of the Court', '008', False), ('Free Throws', '009', False), ('Full-Court Layups', '010', False), ('Partner Dribble & Pass', '011', True),
      ('Continuous 3-on-2', '012', True), ('4-3-2-1 Ball Handling', '013', True), ('Five-Spot Shooting', '014', False), ('Zig-Zag 1v1', '015', False), ('Three-Man Weave', '016', False),
      ('Triple Threat Attack', '017', False), ('Daily 5', '018', False), ('Triple Threat Footwork', '019', False), ('2v2 Pick & Roll', '020', False)]
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, lambda t: payload(t, plans=[plan('plan-1', t, 'Guide check', [(n, None, 5) for n, _, _ in DR])]), height=664)
    A = pg.locator; tap = lambda s: A(s).first.tap()
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(400); tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
    check('Block card offers the guide before the drill', A('[data-bh="guide-open"]').count() == 1)
    for n, (name, d, prop) in enumerate(DR):
        pg.evaluate(f"(()=>{{p2.block={n};render()}})()"); pg.wait_for_timeout(150)
        if A('#bh-court').count() == 0: tap('[data-bh="open"]')
        tap('#bh-court [data-bh="guide"]')
        try: pg.wait_for_selector('.bh-guide svg', timeout=3000)
        except Exception: tap('#bh-court [data-bh="guide"]'); pg.wait_for_timeout(300)
        ok = A('.bh-guide svg').count() == 1 and A('.bh-guide .bh-ov dt').count() == 5 and (A('.bh-guide .bh-prop').count() == 1) == prop
        check(f'#{d} {name}: diagram + overview' + (' + proposed label' if prop else ''), ok, (A('.bh-guide svg').count(), A('.bh-guide .bh-prop').count()))
        tap('.bh-guide [data-bh="close"]')
    pg.evaluate("(()=>{p2.block=12;render()})()"); pg.wait_for_timeout(150)
    if A('#bh-court').count() == 0: tap('[data-bh="open"]')
    tap('#bh-court .bh-b[data-pid="h0"][data-act="catchMake"]'); tap('#bh-court [data-bh="guide"]')
    before = A('.bh-guide svg').inner_html(); tap('[data-bh="gmir"]'); after = A('.bh-guide svg').inner_html()
    check('Flip sides mirrors the diagram', before != after)
    tap('.bh-guide [data-bh="close"]')
    check('Back to tracker keeps the count', A('#bh-court .bh-b[data-pid="h0"][data-act="catchMake"] b').inner_text() == '1')
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

"""Coach HQ 5.7: approved drills missing from the coach's library are offered as built-in entries (Drill Library + Build practice),
never written into saved library data; a plan built with one opens its approved tracker. Run: python3 tests/bh_library.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, t = boot(br, 390, lambda t: payload(t, plans=[plan('plan-1', t, 'x', [('Box Passing — Stop, Turn & Pass', None, 8)])]), height=844)
    A = pg.locator; tap = lambda s: A(s).first.tap()
    names = pg.evaluate("drillEntries(context()).map(d=>d.name)")
    check('Built-in approved drills are listed', 'Three-Man Weave' in names and 'Daily 5' in names and '2v2 Pick & Roll' in names)
    check('No duplicate when the coach already has a version (Box Passing)', 'Box Passing' not in names and 'Box Passing — Stop, Turn & Pass' in names, [n for n in names if 'Box' in n])
    before = pg.evaluate("JSON.stringify(cloud().payload.teams[0].coachHQ.offensiveDevelopment||null)")
    pg.evaluate("v64AllDrills=true;navigate('drills')"); pg.wait_for_timeout(300)
    check('Drill Library shows them with their source', 'Built-in approved drill' in pg.inner_text('body') and 'Three-Man Weave' in pg.inner_text('body'))
    tap('[data-action="p2-drill"][data-id="threemanweave"]'); pg.wait_for_timeout(300)
    check('Built-in drill opens the approved card', A('.bh-dcard').count() == 1)
    pg.evaluate("navigate('practice')"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('[data-action=\"p2-v38-start-blank\"]').click()"); pg.wait_for_timeout(600)
    opts = A('#v38-library option').all_inner_texts()
    check('Build practice offers the built-in drills', any(o.startswith('Three-Man Weave') for o in opts), opts[:6])
    pg.fill('#v38-title', 'Weave test'); A('#v38-library').select_option('Three-Man Weave'); tap('[data-action="p2-v38-add-library"]'); pg.wait_for_timeout(300)
    pg.fill('#v38-target', '30'); pg.fill('#v38-min-0', '30'); tap('[data-action="p2-v38-save"]'); pg.wait_for_timeout(1500)
    pl = [p for p in pg.evaluate("context().plans") if p['name'] == 'Weave test']
    check('Plan saved with the built-in drill', pl and pl[0]['drills'][0]['name'] == 'Three-Man Weave', pl and pl[0]['drills'])
    after = pg.evaluate("JSON.stringify(cloud().payload.teams[0].coachHQ.offensiveDevelopment||null)")
    check('Saved library data unchanged', before == after)
    if pl:
        pg.evaluate("(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('%s')" % pl[0]['id']); pg.wait_for_timeout(500)
        if A('[data-action="p2-v31-all"]').count(): tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
        check('Live Practice opens the weave tracker', A('[data-bh="open"]').count() == 1 and 'Three-Man Weave' in A('#v5-block').inner_text())
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

"""Coach HQ 6.4 phone-first layout: Today screen, attendance chips, four game tabs + More, phone box cards,
drill categories, collapsed long screens, courtside sheet plan choice, habit cards, live-game nav hidden. Fictional data.
Run: python3 tests/gd_phone.py"""
import sys, datetime
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, plan
from playwright.sync_api import sync_playwright
src = open(str(__import__('pathlib').Path(__file__).parent / 'gd_hub.py')).read()
exec(src.split("with sync_playwright() as pw:")[0].replace("results = []", ""), globals())
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))
def data2(t):
    p = data(t); d = datetime.date.fromisoformat(t)
    p['plans'] = [plan('plan-old', (d - datetime.timedelta(days=5)).isoformat(), 'Old practice', [('Five-Spot Shooting', None, 8)]), plan('plan-1', t, 'Monday practice', [('Five-Spot Shooting', None, 8), ('Star Passing', None, 10)])]
    return p
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx, pg, errs, today = boot(br, 390, data2, height=844)
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(300)
    t = pg.inner_text('#content')
    check('Today screen leads with tonight', t.split('\n')[1].strip() == 'Today' and 'Practice tonight' in t and 'Monday practice' in t, t[:300])
    check('Today: practice game button', pg.locator('#content [data-action="p2-v39-practice"]').count() == 1)
    check('Today: next game and last game', 'Next game' in t and 'Last game' in t and 'T 3–3' in t)
    check('Old home is folded under More', pg.locator('details.v64-more').count() == 1 and not pg.evaluate("document.querySelector('details.v64-more').open"))
    # practice attendance chips
    pg.locator('[data-action="p2-open-plan"]').first.click(); pg.wait_for_timeout(600)
    check('Dark courtside practice screen', pg.evaluate("document.body.dataset.view") == 'live-practice' and pg.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(14, 25, 19)')
    check('Attendance chips replace dropdowns', pg.locator('.v64-att').count() == 9 and not pg.locator('#v4-att select').first.is_visible())
    chip = pg.locator('.v64-att').nth(1)
    chip.click(); pg.wait_for_timeout(100)
    check('Tap 1 = Present', chip.get_attribute('data-s') == 'Present' and pg.evaluate("document.querySelectorAll('#v4-att select')[1].value") == 'Present')
    chip.click(); chip.click(); pg.wait_for_timeout(100)
    check('Tap 3 = Excused', chip.get_attribute('data-s') == 'Excused')
    # game tabs
    pg.evaluate("p2.game='g-old';p2.section.game=null;navigate('game-detail')"); pg.wait_for_timeout(300)
    tabs = pg.evaluate("[...document.querySelectorAll('.subtabs [data-section=game]')].map(b=>b.textContent)")
    check('Finished game: four tabs', tabs == ['Recap', 'Box score', 'Plays', 'More'], tabs)
    t = pg.inner_text('#content')
    check('Recap: key numbers, insights summary, folded old report', '3–3 · Tie' in t and 'All insights and practice focus' in t and pg.locator('details.v64-more summary', has_text='Detailed postgame report').count() == 1)
    pg.locator('[data-tab="More"]').first.click(); pg.wait_for_timeout(300)
    check('More lists the other sections', all(x in pg.inner_text('#content') for x in ['Insights', 'Video', 'Record results', 'Scouting']))
    pg.locator('.v64-row[data-tab="Insights"]').click(); pg.wait_for_timeout(300)
    check('More → Insights keeps More highlighted', 'Insights · vs Test Owls' in pg.inner_text('#content') and pg.locator('.subtabs .current').first.get_attribute('data-tab') == 'More')
    pg.evaluate("p2.section.game='Box score';render()"); pg.wait_for_timeout(300)
    check('Box score: phone cards, wide table hidden', pg.locator('.v64-cards .v64-pc').first.is_visible() and not pg.locator('.v64-wide').first.is_visible())
    pg.evaluate("p2.game='g-next';p2.section.game=null;navigate('game-detail')"); pg.wait_for_timeout(300)
    tabs = pg.evaluate("[...document.querySelectorAll('.subtabs [data-section=game]')].map(b=>b.textContent)")
    check('Upcoming game: Plan, Cheat sheet, Results, More', tabs == ['Plan', 'Cheat sheet', 'Results', 'More'], tabs)
    # drills
    pg.evaluate("navigate('drills')"); pg.wait_for_timeout(300)
    check('Drill Library opens on categories', pg.locator('.v64-cat').count() >= 3 and not pg.locator('#p2-drill-list').is_visible())
    pg.locator('.v64-cat').first.click(); pg.wait_for_timeout(300)
    check('Category shows its drills and a back button', pg.locator('#p2-drill-list').is_visible() and pg.locator('.v64-back').count() == 1)
    pg.locator('.v64-back').click(); pg.wait_for_timeout(300); pg.fill('#p2-drill-search', 'shoot'); pg.wait_for_timeout(200)
    check('Typing a search shows the list', pg.locator('#p2-drill-list').is_visible())
    # courtside sheet chooses today's plan, past banner on old plan
    pg.evaluate("p2.sheet='';p2.plan=null;navigate('courtside-sheet')"); pg.wait_for_timeout(300)
    check('Courtside sheet shows today’s plan', 'Monday practice' in pg.inner_text('#content') and 'was for' not in pg.inner_text('#content'))
    check('Courtside sheet fits the phone', pg.evaluate("document.documentElement.scrollWidth") <= 392)
    pg.evaluate("p2.sheet='plan-old';navigate('courtside-sheet')"); pg.wait_for_timeout(300)
    check('Old plan shows a past-date banner', 'This plan was for' in pg.inner_text('#content'))
    # long screen collapse
    pg.set_viewport_size({'width': 390, 'height': 300}); pg.evaluate("navigate('stats')"); pg.wait_for_timeout(400)
    check('Long screens fold later sections', pg.locator('details.v64-sect').count() >= 1)
    pg.set_viewport_size({'width': 390, 'height': 844})
    # habit cards
    pg.evaluate("navigate('habits')"); pg.wait_for_timeout(300)
    check('Habit progress as phone cards', pg.locator('.v64-cards .v64-pc').first.is_visible() and not pg.locator('.v64-wide table').first.is_visible())
    # live game hides bottom nav
    pg.evaluate("p2.game='g-next';navigate('live-game')"); pg.wait_for_timeout(300)
    check('Live game hides the bottom nav', not pg.locator('#bottomnav').is_visible())
    check('No page errors', not errs, errs[:3])
    ctx.close(); br.close()
fl = [r for r in results if not r[1]]
print(f'\n{len(results)-len(fl)}/{len(results)} checks passed'); sys.exit(1 if fl else 0)

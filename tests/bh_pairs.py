"""Coach HQ 5.4 partner drills: #011 Partner Dribble & Pass and #015 Zig-Zag 1v1 (fictional "Test Hawks").
Locked partner order (three pairs + trio), late arrival joins the last group, coach-assigned Owed, Shadow vs Competitive columns,
head-to-head inferred for fixed pairs only.  Run: python3 tests/bh_pairs.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

P1 = [('Partner Dribble & Pass', None, 6), ('Zig-Zag 1v1', None, 6)]
OPEN = "(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('%s')"
FIT = "(()=>{let c=document.getElementById('bh-court'),r=document.getElementById('bh-rows'),f=c.querySelector('.bh-foot').getBoundingClientRect(),rows=[...c.querySelectorAll('.bh-row')];return {rows:rows.length,scroll:r.scrollHeight-r.clientHeight,foot:Math.round(f.bottom),vh:innerHeight}})()"

def run(br, width, height):
    print(f'\n=== {width}x{height} ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, plans=[plan('plan-1', t, 'Hawks pairs', P1)]), height=height)
    A = pg.locator; touch = width < 600
    tap = (lambda s: A(s).first.tap()) if touch else (lambda s: A(s).first.click())
    names = lambda: [x.split('\n')[0] for x in A('#bh-court .bh-nm b').all_inner_texts()]
    btns = lambda pid: [x.split('\n')[0] for x in A(f'#bh-court .bh-row[data-pid="{pid}"] .bh-b').all_inner_texts()]
    def att(pid, state):
        tap('[data-bh="att-open"]'); tap(f'.bh-sheet [data-bh="att"][data-pid="{pid}"][data-v="{state}"]'); pg.wait_for_timeout(150); tap('.bh-sheet [data-bh="close"]')
    pg.evaluate(OPEN % 'plan-1'); pg.wait_for_timeout(500)
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300); tap('[data-bh="open"]')
    check('#011 tabs and columns', A('.bh-top h2').inner_text() == 'PARTNER DRIBBLE & PASS' and A('.bh-tab').all_inner_texts() == ['Right Hand', 'Left Hand'] and btns('h0') == ['Good', 'Bad', 'Lost', 'Drop', 'Owed'], btns('h0'))
    check('Rows in partner groups: three pairs and a trio', names() == ['G1Avery', 'Blake', 'G2Casey', 'Drew', 'G3Emery', 'Finley', 'G4Gray', 'Harper', 'Indy'], names())
    f = pg.evaluate(FIT); check('Nine grouped rows fit without scrolling', f['rows'] == 9 and f['scroll'] <= 0 and f['foot'] <= f['vh'], f)
    att('h8', 'Pending'); check('Without Indy: four pairs', names()[-2:] == ['G4Gray', 'Harper'] and len(names()) == 8, names())
    att('h8', 'Late'); check('Late arrival joins the last group (trio)', names()[-3:] == ['G4Gray', 'Harper', 'Indy'], names())
    for pid, a, n in [('h0', 'goodPass', 2), ('h1', 'drop', 1), ('h8', 'badPass', 1)]:
        for _ in range(n): tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{a}"]')
    check('No automatic owed from a bad pass', A('#bh-court [data-bh="owed"][data-pid="h8"] b').inner_text() == '0')
    tap('#bh-court [data-bh="owed"][data-pid="h8"]')
    tap('[data-bh="next"]'); check('Switch Hand keeps group order', A('.bh-tab.on').inner_text() == 'Left Hand' and names()[0] == 'G1Avery')
    tap('#bh-court .bh-b[data-pid="h0"][data-act="goodPass"]')
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="partial"]'); pg.wait_for_timeout(300)
    check('#015 Shadow: Lost Ball / Bad Feet', A('.bh-top h2').inner_text() == 'ZIG-ZAG 1V1' and btns('h0') == ['Lost Ball', 'Bad Feet'])
    tap('#bh-court .bh-b[data-pid="h2"][data-act="lostBall"]')
    tap('[data-bh="tab"][data-v="Competitive"]'); check('Competitive replaces the two columns', btns('h0') == ['Off Win', 'Def Win'] and names()[0] == 'G1Avery')
    for pid, a, n in [('h0', 'offWin', 2), ('h1', 'defWin', 1), ('h6', 'offWin', 1)]:
        for _ in range(n): tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{a}"]')
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(2500)
    pg.fill('#v31-minutes', '20'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
    cl = pg.evaluate('cloud()')['payload']; ss = [s for s in cl['sessions'] if s.get('planId') == 'plan-1']
    check('One report', len(ss) == 1)
    if ss:
        s = ss[0]; R = s['records']; D = {d['name']: d['id'] for d in s['drills']}
        r1 = R[D['Partner Dribble & Pass']]
        check('#011 groups, tallies by hand, owed', r1.get('groups') == [['h0', 'h1'], ['h2', 'h3'], ['h4', 'h5'], ['h6', 'h7', 'h8']] and r1['byTab']['h0'] == {'Right Hand': {'goodPass': 2}, 'Left Hand': {'goodPass': 1}} and r1.get('owed') == {'h8': {'assigned': 1, 'done': 0, 'waived': 0}}, (r1.get('groups'), r1.get('byTab', {}).get('h0')))
        r2 = R[D['Zig-Zag 1v1']]
        check('#015 Shadow and Competitive kept separate', r2['byTab']['h2'] == {'Shadow': {'lostBall': 1}} and r2['byTab']['h0'] == {'Competitive': {'offWin': 2}}, r2.get('byTab'))
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    for bt in A('details summary').all():
        try: bt.click()
        except Exception: pass
    html = pg.content()
    check('Head to head for the fixed pair only', 'Avery 2 – Blake 1' in html and 'Gray' not in html.split('Competitive head to head')[-1].split('</table>')[0], html.count('Competitive head to head'))
    e = pg.evaluate("(()=>{let o={};for(const x of practiceEntries(context()))(o[x.kind]=o[x.kind]||[]).push(x.id+':'+x.made+'/'+x.attempts);return o})()")
    check('Partner passes in analytics once (own kind)', sorted(e.get('Partner passes', [])) == ['h0:3/3', 'h8:0/1'] and 'Box passing passes' not in e, e)
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, h in ((390, 664), (1280, 800)): run(br, w, h)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

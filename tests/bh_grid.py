"""Coach HQ 5.2 all-row trackers: #002 Box Passing, #003 Step Through, #007 CP3 Triangle Cone, #009 Free Throws, #010 Full-Court Team Layups,
#013 4-3-2-1 Ball Handling, #017 Triple Threat Attack. Two practices (fictional "Test Hawks"), answer key, phone sizes, coach-assigned Owed,
pressure pairs, timed rounds with comparable record, report + analytics once.  Run: python3 tests/bh_grid.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

P1 = [('Box Passing — Stop, Turn & Pass', None, 6), ('Fundamental Step-Through Finish', None, 6), ('CP3 Triangle Cone Drill', None, 8), ('Free Throws', None, 5),
      ('Full-Court Layups', None, 6), ('4-3-2-1 Handling', None, 6), ('Triple-Threat Read & Attack', None, 8)]
P2 = [('Full-Court Game-Speed Layups', None, 6)]
FIT = "(()=>{let c=document.getElementById('bh-court'),r=document.getElementById('bh-rows'),f=c.querySelector('.bh-foot').getBoundingClientRect(),rows=[...c.querySelectorAll('.bh-row')],last=rows.at(-1)?.getBoundingClientRect();return {rows:rows.length,scroll:r.scrollHeight-r.clientHeight,foot:Math.round(f.bottom),vh:innerHeight,last:last?Math.round(last.bottom):0,rb:Math.round(r.getBoundingClientRect().bottom),minBtn:Math.round(Math.min(...[...c.querySelectorAll('.bh-row .bh-b')].map(b=>Math.min(b.getBoundingClientRect().width,b.getBoundingClientRect().height))))}})()"

def run(br, width, height):
    print(f'\n=== {width}x{height} ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, plans=[plan('plan-1', t, 'Hawks practice A', P1), plan('plan-2', t, 'Hawks practice B', P2)]), height=height)
    A = pg.locator; touch = width < 600
    tap = (lambda s: A(s).first.tap()) if touch else (lambda s: A(s).first.click())
    court = lambda: A('#bh-court').count() == 1
    def t_(pid, act, n=1):
        for _ in range(n): tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"]')
    cnt = lambda pid, act: A(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"] b').inner_text()
    heads = lambda: [x.strip() for x in A('#bh-court .bh-gh span').all_inner_texts()]
    btns = lambda pid: [x.split('\n')[0] for x in A(f'#bh-court .bh-row[data-pid="{pid}"] .bh-b').all_inner_texts()]
    def fit(label):
        f = pg.evaluate(FIT); check(f'{label}: nine rows, no scrolling, controls on screen, buttons ≥40px', f['rows'] == 9 and f['scroll'] <= 0 and f['foot'] <= f['vh'] and f['last'] <= f['rb'] and f['minBtn'] >= 40, f)
    def finish(cov='complete'):
        tap('#bh-court [data-bh="finish"]'); tap(f'[data-bh="fin"][data-v="{cov}"]'); pg.wait_for_timeout(250)
    key = {}
    def k(d, pid, tab, act, n=1):
        x = key.setdefault(d, {}).setdefault(pid, {}).setdefault(tab, {}); x[act] = x.get(act, 0) + n

    pg.evaluate("(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('plan-1')"); pg.wait_for_timeout(500)
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
    check('Box Passing opens the approved tracker', A('[data-bh="open"]').count() == 1 and 'Box Passing' in A('#v5-block').inner_text(), A('#v5-block').inner_text()[:200] if A('#v5-block').count() else 'no block')
    tap('[data-bh="open"]')
    # ---- #002
    check('#002 header, tabs Chest/Bounce/Overhead', A('.bh-top h2').inner_text() == 'BOX PASSING' and A('.bh-tab').all_inner_texts() == ['Chest', 'Bounce', 'Overhead'])
    check('#002 groups PASS / FOOTWORK / RECEIVE / OWED', heads() == ['', 'PASS', 'FOOTWORK', 'RECEIVE', 'OWED'], heads())
    check('#002 buttons Good Bad Feet Drop Owed', btns('h0') == ['Good', 'Bad', 'Feet', 'Drop', 'Owed'], btns('h0'))
    fit('#002')
    t_('h0', 'goodPass', 3); k('002', 'h0', 'Chest', 'goodPass', 3); t_('h0', 'badPass'); k('002', 'h0', 'Chest', 'badPass'); t_('h1', 'drop'); k('002', 'h1', 'Chest', 'drop'); t_('h2', 'feet'); k('002', 'h2', 'Chest', 'feet')
    check('#002 no automatic Owed from errors', cnt('h0', 'goodPass') == '3' and A('#bh-court .bh-b[data-pid="h1"][data-bh="owed"] b').inner_text() == '0')
    tap('#bh-court [data-bh="owed"][data-pid="h1"]'); tap('#bh-court [data-bh="owed"][data-pid="h1"]'); tap('#bh-court [data-bh="owed"][data-pid="h0"]')
    tap('[data-bh="undo"]')
    check('#002 Undo removes the last owed add first', A('#bh-court [data-bh="owed"][data-pid="h0"] b').inner_text() == '0' and A('#bh-court [data-bh="owed"][data-pid="h1"] b').inner_text() == '2')
    tap('[data-bh="next"]'); check('#002 Next Type → Bounce, owed carries across types', A('.bh-tab.on').inner_text() == 'Bounce' and A('#bh-court [data-bh="owed"][data-pid="h1"] b').inner_text() == '2')
    t_('h3', 'badPass', 2); k('002', 'h3', 'Bounce', 'badPass', 2)
    tap('[data-bh="owed-open"]'); tap('.bh-sheet [data-bh="odone"][data-pid="h1"]'); tap('.bh-sheet [data-bh="owaive"][data-pid="h1"]')
    check('#002 Owed sheet: done and waive', '0 open · 1 done · 1 waived' in A('.bh-sheet').inner_text(), A('.bh-sheet').inner_text())
    tap('.bh-sheet [data-bh="close"]')
    st = A('.bh-stats').inner_text()
    check('#002 footer: measured pass % only from tapped passes', 'Passes 50% good' in st and '3/6' in st and 'Feet 1' in st and 'Drops 1' in st, st)
    finish()
    # ---- #003
    check('#003 tabs and groups', A('.bh-top h2').inner_text() == 'STEP THROUGH' and A('.bh-tab').all_inner_texts() == ['Left Side', 'Right Side'] and heads() == ['', 'FOOTWORK', 'FINISH'] and btns('h0') == ['Good Feet', 'Bad Feet', 'Make', 'Miss'], (heads(), btns('h0')))
    fit('#003')
    t_('h0', 'badFeet'); k('003', 'h0', 'Left Side', 'badFeet'); t_('h0', 'make'); k('003', 'h0', 'Left Side', 'make')
    t_('h4', 'goodFeet', 2); k('003', 'h4', 'Left Side', 'goodFeet', 2); t_('h4', 'miss', 2); k('003', 'h4', 'Left Side', 'miss', 2)
    tap('[data-bh="next"]'); t_('h0', 'make', 2); k('003', 'h0', 'Right Side', 'make', 2)
    check('#003 footwork never changes the finish', cnt('h0', 'make') == '2' and cnt('h0', 'badFeet') == '0')
    finish('partial')
    # ---- #007
    check('#007 tabs', A('.bh-top h2').inner_text() == 'CP3 TRIANGLE CONE' and A('.bh-tab').all_inner_texts() == ['Right Hand', 'Left Hand', 'Floater', 'Step Through'])
    check('#007 first three tabs: Make / Miss only', btns('h0') == ['Make', 'Miss'])
    fit('#007 Right Hand')
    t_('h5', 'make', 3); k('007', 'h5', 'Right Hand', 'make', 3)
    tap('[data-bh="tab"][data-v="Step Through"]')
    check('#007 Step Through adds FOOTWORK + FINISH', heads() == ['', 'FOOTWORK', 'FINISH'] and btns('h0') == ['Good Feet', 'Bad Feet', 'Make', 'Miss'], (heads(), btns('h0')))
    fit('#007 Step Through')
    t_('h5', 'goodFeet'); k('007', 'h5', 'Step Through', 'goodFeet'); t_('h5', 'miss'); k('007', 'h5', 'Step Through', 'miss')
    finish()
    # ---- #009
    check('#009 tabs Developmental / Pressure', A('.bh-top h2').inner_text() == 'FREE THROWS' and A('.bh-tab').all_inner_texts() == ['Developmental', 'Pressure'])
    check('#009 no Owed in Developmental', btns('h0') == ['Make', 'Miss'])
    t_('h0', 'make', 3); k('009', 'h0', 'Developmental', 'make', 3); t_('h0', 'miss', 2); k('009', 'h0', 'Developmental', 'miss', 2)
    tap('[data-bh="tab"][data-v="Pressure"]')
    check('#009 Pressure shows Owed column', btns('h0') == ['Make', 'Miss', 'Owed'], btns('h0'))
    fit('#009 Pressure')
    t_('h0', 'make'); k('009', 'h0', 'Pressure', 'make'); t_('h0', 'make'); k('009', 'h0', 'Pressure', 'make')
    t_('h1', 'miss'); k('009', 'h1', 'Pressure', 'miss')
    t_('h2', 'miss', 2); k('009', 'h2', 'Pressure', 'miss', 2)
    sub = lambda pid: A(f'#bh-court .bh-row[data-pid="{pid}"] .bh-nm span').inner_text()
    check('#009 pair status: 2/2, shot 2 next, 0/2', sub('h0') == '2/2' and sub('h1') == 'shot 2 next' and sub('h2') == '0/2' and sub('h3') == 'shot 1 next', (sub('h0'), sub('h1'), sub('h2'), sub('h3')))
    tap('#bh-court [data-bh="owed"][data-pid="h2"]')
    finish()
    # ---- #010 timed
    check('#010 tabs, timer and Make/Miss', A('.bh-top h2').inner_text() == 'FULL-COURT LAYUPS' and A('.bh-tab').all_inner_texts() == ['Right Hand', 'Left Hand'] and A('#bh-clock').inner_text() == '02:00' and btns('h0') == ['Make', 'Miss'])
    fit('#010')
    check('#010 first time: no comparable record', 'No comparable record yet' in A('.bh-stats').inner_text())
    tap('[data-bh="dur"][data-v="60"]'); check('#010 timer length 1 min', A('#bh-clock').inner_text() == '01:00')
    tap('[data-bh="clk"]')
    for pid in ['h0', 'h1', 'h2', 'h3', 'h4']: t_(pid, 'make'); k('010', pid, 'Right Hand', 'make')
    t_('h5', 'miss'); k('010', 'h5', 'Right Hand', 'miss')
    pg.evaluate("(()=>{let x=bhCur();x.t.clk.run=Date.now()-61000})()"); pg.wait_for_timeout(700)
    check('#010 time up shows 00:00 and stops', A('#bh-clock').inner_text() == '00:00' and 'Time' in A('#bh-msg').inner_text(), A('#bh-msg').inner_text())
    t_('h6', 'make'); k('010', 'h6', 'Right Hand', 'make')
    check('#010 team line: makes / attempts / FG%', 'Team 6 makes' in A('.bh-stats').inner_text().replace('\n', ' ') and '6/7' in A('.bh-stats').inner_text(), A('.bh-stats').inner_text())
    tap('[data-bh="next"]'); check('#010 Switch Hand resets the timer', A('.bh-tab.on').inner_text() == 'Left Hand' and A('#bh-clock').inner_text() == '01:00')
    t_('h0', 'make', 2); k('010', 'h0', 'Left Hand', 'make', 2)
    finish()
    # ---- #013 no tabs
    check('#013 no tabs, BALL HANDLING + SHOOTING', A('.bh-top h2').inner_text() == '4-3-2-1 BALL HANDLING' and A('.bh-tab').count() == 0 and heads() == ['', 'BALL HANDLING', 'SHOOTING'] and btns('h0') == ['Clean', 'Lost', 'Make', 'Miss'], heads())
    fit('#013')
    t_('h7', 'clean', 3); k('013', 'h7', '_', 'clean', 3); t_('h7', 'lostBall'); k('013', 'h7', '_', 'lostBall'); t_('h7', 'make', 2); k('013', 'h7', '_', 'make', 2); t_('h7', 'miss'); k('013', 'h7', '_', 'miss')
    check('#013 footer handle and FG separately', 'Handle 75% clean' in A('.bh-stats').inner_text() and '67%' in A('.bh-stats').inner_text(), A('.bh-stats').inner_text())
    finish()
    # ---- #017
    check('#017 four move tabs, FOOTWORK/LAYUP/PULL UP 15 FT, six buttons', A('.bh-top h2').inner_text() == 'TRIPLE THREAT ATTACK' and A('.bh-tab').all_inner_texts() == ['Jab Right', 'Jab Left', 'Rip Right', 'Rip Left'] and heads() == ['', 'FOOTWORK', 'LAYUP', 'PULL UP 15 FT'] and btns('h0') == ['Good', 'Bad', 'Make', 'Miss', 'Make', 'Miss'], heads())
    fit('#017')
    t_('h8', 'goodFeet'); k('017', 'h8', 'Jab Right', 'goodFeet'); t_('h8', 'layupMake'); k('017', 'h8', 'Jab Right', 'layupMake'); t_('h8', 'pullupMiss', 2); k('017', 'h8', 'Jab Right', 'pullupMiss', 2)
    tap('[data-bh="next"]'); t_('h8', 'pullupMake'); k('017', 'h8', 'Jab Left', 'pullupMake')
    finish()
    pg.wait_for_timeout(2500)
    pg.fill('#v31-minutes', '60'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
    cl = pg.evaluate('cloud()')['payload']
    ss = [s for s in cl['sessions'] if s.get('planId') == 'plan-1']
    check('Practice A: one report', len(ss) == 1, len(ss))
    if ss:
        s = ss[0]; R = s['records']; D = {d['name']: d['id'] for d in s['drills']}
        names = {'002': P1[0][0], '003': P1[1][0], '007': P1[2][0], '009': P1[3][0], '010': P1[4][0], '013': P1[5][0], '017': P1[6][0]}
        for dr, nm in names.items():
            r = R[D[nm]]; got = {pid: {tab: {a: n for a, n in o.items() if n} for tab, o in tabs.items()} for pid, tabs in r.get('byTab', {}).items()}
            check(f'#{dr} report matches answer key', r.get('track') == 'bh' + dr and got == key[dr], (got, key.get(dr)))
        check('#002 owed in report: assigned 2, done 1, waived 1', R[D[names['002']]].get('owed') == {'h1': {'assigned': 2, 'done': 1, 'waived': 1}}, R[D[names['002']]].get('owed'))
        check('#003 coverage partial', R[D[names['003']]].get('coverage') == 'partial')
        pr = R[D[names['009']]].get('pressure', {})
        check('#009 pressure pairs; unfinished pair kept open, not 0/2', pr.get('h0') == {'pairs': [2], 'open': 0} and pr.get('h1') == {'pairs': [], 'open': 1} and pr.get('h2') == {'pairs': [0], 'open': 0}, pr)
        check('#009 owed only where coach added it', R[D[names['009']]].get('owed') == {'h2': {'assigned': 1, 'done': 0, 'waived': 0}})
        rs = R[D[names['010']]].get('roundStats')
        check('#010 round stats: hand, timer, ran full minute, team makes', rs and rs[0]['tab'] == 'Left Hand' and rs[1] == {'round': 1, 'tab': 'Right Hand', 'makes': 6, 'attempts': 7, 'players': 7, 'dur': 60, 'secs': 60}, rs)
        e = pg.evaluate("(()=>{let o={};for(const x of practiceEntries(context()))(o[x.kind]=o[x.kind]||[]).push(x.id+':'+x.made+'/'+x.attempts);for(const k in o)o[k].sort();return o})()")
        check('Analytics kinds once each: FT dev vs pressure separate, passes, handles, pull-ups, layups',
              e.get('Free throws') == ['h0:3/5'] and e.get('Free throws (pressure)') == ['h0:2/2', 'h1:0/1', 'h2:0/2'] and e.get('Box passing passes') == ['h0:3/4', 'h3:0/2']
              and e.get('4-3-2-1 clean handles') == ['h7:3/4'] and e.get('Pull-up jumpers') == ['h7:2/3', 'h8:1/3'] and e.get('Triple threat layups') == ['h8:1/1'] and 'h0:3/3' in e.get('Layups', []) and e.get('CP3 finishes') == ['h5:3/4'] and e.get('Step-through finishes') == ['h0:3/3', 'h4:0/2'], e)
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    for b in A('details summary').all():
        try: b.click()
        except Exception: pass
    html = pg.content()
    check('Practice History shows Owed (coach), pressure pairs and timed rounds', 'Owed (coach)' in html and 'not counted as 0/2' in html and 'Team makes' in html and 'Team by hand' in html)
    # ---- practice B: comparable record
    pg.evaluate("(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('plan-2')"); pg.wait_for_timeout(500)
    if A('[data-bh="open"]').count():
        tap('[data-action="p2-v31-all"]') if A('[data-action="p2-v31-all"]').count() else None; pg.wait_for_timeout(1300); tap('[data-bh="open"]')
        tap('[data-bh="dur"][data-v="60"]')
        st = A('.bh-stats').inner_text()
        check('Practice B: Right Hand 1-min record from practice A = 6', 'Record Right Hand 1m 6' in st.replace('\n', ' '), st)
        tap('[data-bh="dur"][data-v="120"]')
        check('Different timer is not comparable', 'No comparable record yet' in A('.bh-stats').inner_text())
    else:
        check('Practice B opened', False, 'could not open plan-2')
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, h in ((390, 664), (390, 844), (1280, 800)): run(br, w, h)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

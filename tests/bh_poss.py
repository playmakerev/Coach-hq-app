"""Coach HQ 5.4 possession drills (#006 Block-to-Block 1v1, #008 King of the Court, #020 2v2 Pick & Roll) and #012 Continuous 3-on-2 / 2-on-1.
Fictional "Test Hawks". One result per possession, roles and rotation, live block separate, coach-assigned Owed for the actual loser, undo restores the
rotation, defense→offense→back of line, outcome derived without duplicate stats, head-to-head only for known matchups.  Run: python3 tests/bh_poss.py"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright

results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

P1 = [('Block-to-Block 1v1', None, 8), ('King of the Court', None, 8), ('2v2 Pick & Roll', None, 10), ('3-on-2, 2-on-1 Transition', None, 8)]
OPEN = "(id=>{p2.plan=id;p2.block=v4FirstOpen(context(),id);p2.timer=null;navigate('live-practice')})('%s')"
FIT = "(()=>{let c=document.getElementById('bh-court'),r=document.getElementById('bh-rows'),f=c.querySelector('.bh-foot').getBoundingClientRect();return {scroll:r.scrollHeight-r.clientHeight,foot:Math.round(f.bottom),vh:innerHeight}})()"

def run(br, width, height):
    print(f'\n=== {width}x{height} ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, plans=[plan('plan-1', t, 'Hawks P', P1)]), height=height)
    A = pg.locator; touch = width < 600
    tap = (lambda s: A(s).first.tap()) if touch else (lambda s: A(s).first.click())
    line = lambda g: A(f'.bh-pcard[data-g="{g}"] .bh-pline span').inner_text()
    st = lambda: pg.evaluate("(()=>{let x=bhCur();return JSON.parse(JSON.stringify({bb:x.t.bb,kc:x.t.kc&&{o:x.t.kc.o,d:x.t.kc.d,q:x.t.kc.q},pr:x.t.pr&&{o:x.t.pr.o,d:x.t.pr.d,line:x.t.pr.line},owed:x.t.owed||{}}))})()")
    pg.evaluate(OPEN % 'plan-1'); pg.wait_for_timeout(500)
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(1300)
    check('Block-to-Block opens the tracker', A('[data-bh="open"]').count() == 1)
    tap('[data-bh="open"]')
    check('#006 header, one basket, G1 Avery O vs Blake D, four result buttons', A('.bh-top h2').inner_text() == 'BLOCK-TO-BLOCK 1V1' and A('.bh-pcard').count() == 1 and 'Avery O — Blake D' in line(0) and A('.bh-pcard .bh-pres .bh-b span').all_inner_texts() == ['Score', 'Stop', 'Block', 'Foul'], line(0))
    check('#006 nine players → three pairs and a trio', len(pg.evaluate("bhBBGroups(bhCur().t.bb)")) == 4 and pg.evaluate("bhBBGroups(bhCur().t.bb).at(-1).length") == 3)
    tap('.bh-pcard[data-g="0"] [data-bh="bbr"][data-v="score"]')
    check('Score: offense wins, roles switch automatically', 'Blake O — Avery D' in line(0) and 'Avery wins' in A('#bh-msg').inner_text(), line(0))
    check('Owed chip offered for the actual loser only (not automatic)', A('.bh-pcard[data-g="0"] .bh-owchip').inner_text() == '+ Owed Blake' and st()['owed'] == {})
    tap('.bh-pcard[data-g="0"] .bh-owchip'); check('Coach adds owed', st()['owed'].get('h1', {}).get('add') == 1)
    tap('.bh-pcard[data-g="0"] [data-bh="bbr"][data-v="stop"]')
    check('Stop: defense (Avery) wins', 'Avery wins' in A('#bh-msg').inner_text() and 'Avery O — Blake D' in line(0))
    tap('.bh-pcard[data-g="0"] [data-bh="bblive"]'); check('Live block is a separate event, possession continues', 'possession continues' in A('#bh-msg').inner_text())
    tap('[data-bh="undo"]'); tap('[data-bh="undo"]')
    check('Undo removes live block, then the last possession and restores roles', 'Blake O — Avery D' in line(0) and A('.bh-pcard[data-g="0"] [data-bh="bbr"][data-v="stop"] b').inner_text() == '0', line(0))
    tap('[data-bh="bbb"][data-v="2"]'); check('Two baskets: two groups at once', A('.bh-pcard').count() == 2 and 'Casey O — Drew D' in line(1))
    tap('.bh-pcard[data-g="1"] [data-bh="bbr"][data-v="foul"]'); check('Defensive foul = offense win', 'Casey wins' in A('#bh-msg').inner_text())
    tap('[data-bh="bbgrp"]'); check('Next Group: G3 and the trio', A('.bh-pcard').count() == 2 and 'Emery O — Finley D' in line(2) and 'Gray O — Harper D' in line(3) and 'next Indy' in line(3), (line(2), line(3)))
    tap('.bh-pcard[data-g="3"] [data-bh="bbr"][data-v="block"]'); check('Trio rotation: defense → offense, waiting → defense', 'Harper O — Indy D' in line(3) and 'next Gray' in line(3), line(3))
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(300)
    # #008
    kc = lambda: st()['kc']
    check('#008 King of the Court: O Avery, D Blake, rest on deck', A('.bh-top h2').inner_text() == 'KING OF THE COURT' and kc()['o'] == 'h0' and kc()['d'] == 'h1' and len(kc()['q']) == 7)
    tap('[data-bh="kcr"][data-v="score"]'); k1 = kc()
    check('Score: winner stays on offense, loser to the back, next up on defense', k1['o'] == 'h0' and k1['d'] == 'h2' and k1['q'][-1] == 'h1', k1)
    tap('[data-bh="kcr"][data-v="stop"]'); k2 = kc()
    check('Stop: defender wins and plays offense next (proposed setting)', k2['o'] == 'h2' and k2['d'] == 'h3' and k2['q'][-1] == 'h0', k2)
    tap('[data-bh="kcn"]'); k3 = kc(); check('Next Possession (untracked): both to the line', k3['o'] == 'h4' and k3['d'] == 'h5' and k3['q'][-2:] == ['h2', 'h3'], k3)
    tap('[data-bh="undo"]'); k4 = kc(); check('Undo restores the matchup before that possession', k4['o'] == 'h2' and k4['d'] == 'h3', k4)
    tap('[data-bh="kcq"]'); tap('.bh-sheet [data-bh="kcup"][data-pid="h8"]'); check('Override queue: Indy up on defense', kc()['d'] == 'h8' and kc()['q'][0] == 'h3', kc())
    tap('[data-bh="kcd"][data-v="5"]'); tap('[data-bh="kcr"][data-v="foul"]')
    check('Foul by defense → offense win; owed chip for the loser', kc()['o'] == 'h2' and A('.bh-owchip').inner_text() == '+ Owed Indy', A('.bh-owchip').all_inner_texts())
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="partial"]'); pg.wait_for_timeout(300)
    # #020
    pr = lambda: st()['pr']
    check('#020: two offense, two defense, tabs', A('.bh-top h2').inner_text() == '2V2 PICK & ROLL' and pr()['o'] == ['h0', 'h1'] and pr()['d'] == ['h2', 'h3'] and A('.bh-tab').all_inner_texts() == ['Left Wing', 'Top', 'Right Wing'], pr())
    f = pg.evaluate(FIT); check('#020 fits without scrolling', f['scroll'] <= 0 and f['foot'] <= f['vh'], f)
    check('Offense rows: Make Miss AST TO Good Bad; defense rows: Stop Steal Block Foul', [x.split('\n')[0] for x in A('#bh-court .bh-row[data-pid="h0"] .bh-b').all_inner_texts()] == ['Make', 'Miss', 'AST', 'TO', 'Good', 'Bad'] and [x.split('\n')[0] for x in A('#bh-court .bh-row[data-pid="h2"] .bh-b').all_inner_texts()] == ['Stop', 'Steal', 'Block', 'Foul'])
    tap('[data-bh="tab"][data-v="Top"]')
    for pid, act in [('h0', 'make'), ('h1', 'assist'), ('h1', 'goodScreen'), ('h2', 'foul')]: tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"]')
    tap('[data-bh="prn"]'); p1 = pr()
    check('Next Possession: offense scored; defense → offense, next two → defense, offense → back', p1['o'] == ['h2', 'h3'] and p1['d'] == ['h4', 'h5'] and p1['line'][-2:] == ['h0', 'h1'] and 'Offense scored' in A('#bh-msg').inner_text(), p1)
    tap('#bh-court .bh-b[data-pid="h4"][data-act="steal"]'); tap('[data-bh="prn"]'); check('Steal → defense won', 'Defense won' in A('#bh-msg').inner_text() and pr()['o'] == ['h4', 'h5'])
    tap('[data-bh="prn"]'); check('Nothing tapped → untracked', 'untracked' in A('#bh-msg').inner_text())
    tap('[data-bh="undo"]'); check('Undo restores the line', pr()['o'] == ['h4', 'h5'] and pr()['d'] == ['h6', 'h7'], pr())
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="complete"]'); pg.wait_for_timeout(300)
    # #012
    check('#012 one combined table: Make Miss AST TO STOP', A('.bh-top h2').inner_text() == '3-ON-2 / 2-ON-1' and [x.split('\n')[0] for x in A('#bh-court .bh-row[data-pid="h0"] .bh-b').all_inner_texts()] == ['Make', 'Miss', 'AST', 'TO', 'STOP'])
    f = pg.evaluate(FIT); check('#012 nine rows fit', A('#bh-court .bh-row').count() == 9 and f['scroll'] <= 0 and f['foot'] <= f['vh'], f)
    for pid, act in [('h3', 'make'), ('h3', 'miss'), ('h5', 'assist'), ('h6', 'stop'), ('h7', 'turnover')]: tap(f'#bh-court .bh-b[data-pid="{pid}"][data-act="{act}"]')
    tap('#bh-court [data-bh="finish"]'); tap('[data-bh="fin"][data-v="partial"]'); pg.wait_for_timeout(2500)
    pg.fill('#v31-minutes', '45'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(1500)
    cl = pg.evaluate('cloud()')['payload']; ss = [s for s in cl['sessions'] if s.get('planId') == 'plan-1']
    check('One report', len(ss) == 1)
    if ss:
        s = ss[0]; R = s['records']; D = {d['name']: d['id'] for d in s['drills']}
        b = R[D['Block-to-Block 1v1']]; ps = b.get('possessions', [])
        check('#006 possessions: score, foul, block (undone ones gone), roles and side kept', [p['detail'] for p in ps] == ['score', 'foul', 'block'] and ps[0]['offense'] == ['h0'] and ps[0]['defense'] == ['h1'] and ps[0]['side'] == 'Left', ps)
        check('#006 per-player W–L and credited results', b['events']['h0'].get('oWins') == 1 and b['events']['h0'].get('score') == 1 and b['events']['h3'].get('foul') == 1 and b['events']['h7'].get('block') == 1 and b['events']['h7'].get('dWins') == 1, b['events'])
        check('#006 owed: Blake assigned 1 by coach', b.get('owed') == {'h1': {'assigned': 1, 'done': 0, 'waived': 0}})
        k = R[D['King of the Court']]; kp = k.get('possessions', [])
        check('#008 possessions: score, stop, foul; untracked undone; dribble rule recorded', [p['detail'] for p in kp] == ['score', 'stop', 'foul'] and kp[2].get('rules', {}).get('dribbleLimit') == 5 and k.get('coverage') == 'partial', kp)
        q = R[D['2v2 Pick & Roll']]; qp = q.get('possessions', [])
        check('#020 outcomes offense then defense; no duplicate score/stop tallies', [p['result'] for p in qp] == ['offense', 'defense'] and qp[0]['tab'] == 'Top' and 'score' not in str(q.get('byTab')) and q['events']['h0'].get('make') == 1 and q['events']['h4'].get('steal') == 1, (qp, q.get('byTab')))
        t12 = R[D['3-on-2, 2-on-1 Transition']]
        check('#012 combined table saved', t12.get('track') == 'bh012' and t12['byTab']['h3']['_'] == {'make': 1, 'miss': 1} and t12['events']['h6'].get('stop') == 1, t12.get('byTab'))
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(400)
    for bt in A('details summary').all():
        try: bt.click()
        except Exception: pass
    html = pg.content()
    check('Practice History: W–L table and head to head', 'Off W–L' in html and 'Head to head' in html)
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w, h in ((390, 664), (1280, 800)): run(br, w, h)
    br.close()
f = [r for r in results if not r[1]]
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

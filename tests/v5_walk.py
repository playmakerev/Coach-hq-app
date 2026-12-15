"""Coach HQ 5.0 core walkthrough: one complete practice coached from Home on a phone-sized touch browser using the
on-screen controls, with an independent answer key, tap-timing measurements, a failed save, a lost confirmation,
reload mid-drill, Log Later recovery, a true 0/5, a blank, an unscored block, a skipped drill, and the reopened report.
Run: python3 tests/v5_walk.py   (fictional "Test Hawks" workspace; the database is mocked in-page)"""
import sys, time, json, statistics
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

results = []; timings = {}
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:500]))

def run(br, width):
    print(f'\n=== {width}px ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t))
    A = pg.locator; T = lambda: A('#content').inner_text()
    tap = (lambda sel: A(sel).first.tap()) if width < 600 else (lambda sel: A(sel).first.click())
    cl = lambda: pg.evaluate('cloud()')['payload']
    lp = lambda: cl()['teams'][0]['coachHQ'].get('patch2', {}).get('livePractice', {}).get('plan-1', {})
    hero = lambda: A('#v5-head').inner_text() if A('#v5-head').count() else ''
    def end(): tap('[data-action="p2-v31-x-v5end"]'); pg.wait_for_timeout(250)
    def ct(pid, code, n=1):
        for _ in range(n): tap(f'.v5-ct[data-pid="{pid}"][data-code="{code}"]')
    key = {}
    def k(drill, pid, code, n=1): key.setdefault(drill, {}).setdefault(pid, {}); key[drill][pid][code] = key[drill][pid].get(code, 0) + n
    # 1 Home → Start practice
    check('Home shows Start practice', A('[data-action="p2-open-plan"]').count() >= 1)
    tap('[data-action="p2-open-plan"]'); pg.wait_for_timeout(400)
    check('Attendance opens first when nobody is checked in', pg.evaluate("document.querySelector('.v5-attfold')?.open===true"))
    tap('[data-action="p2-v31-all"]'); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('details.v64-attdet').forEach(d=>d.open=true)")
    pg.select_option('#v4-att select[data-pid="h8"]', 'Absent'); A('#v4-att .v5-late[data-pid="h7"]').check(); pg.wait_for_timeout(1300)
    att = lp().get('attendance', {})
    check('Mark all present + exceptions auto-save (8 present, 1 absent, 1 late)', sum(v == 'Present' for v in att.values()) == 8 and att.get('h8') == 'Absent' and lp().get('late') == ['h7'], (att, lp().get('late')))
    # 2 Star Passing: exact four-counter layout
    check('Star Passing opens first with the four counters', 'Star Passing' in hero() and A('.v5-row[data-pid="h0"] .v5-ct').all_inner_texts() == ['0\nMade Layup', '0\nMissed Layup', '0\nBad Pass', '0\nGood Pass'], A('.v5-row[data-pid="h0"] .v5-ct').all_inner_texts())
    check('Absent player has no row; 8 rows shown', A('.v5-row[data-pid="h8"]').count() == 0 and A('.v5-row[data-pid]').count() == 8)
    # timing: three players, three taps
    pg.wait_for_timeout(900); rpc0 = pg.evaluate('window.rpcCalls')
    seq = [('h0', 'gp'), ('h1', 'lm'), ('h2', 'bp')]
    ms_app = []
    for rep in range(5):
        t = pg.evaluate("seq=>{let t0=performance.now();for(const [p,c] of seq){document.querySelector(`.v5-ct[data-pid=\"${p}\"][data-code=\"${c}\"]`).click()}let ok=seq.every(([p,c])=>document.querySelector(`.v5-ct[data-pid=\"${p}\"][data-code=\"${c}\"] .v5-n`).textContent!=='');return performance.now()-t0}", seq)
        ms_app.append(t)
        for p_, c_ in seq: k('star', p_, c_)
    ms_wall = []
    for rep in range(5):
        t0 = time.perf_counter()
        for p_, c_ in seq: ct(p_, c_)
        A(f'.v5-ct[data-pid="h2"][data-code="bp"] .v5-n').inner_text()
        ms_wall.append((time.perf_counter() - t0) * 1000)
        for p_, c_ in seq: k('star', p_, c_)
    pg.evaluate('window.netDelay=3000')
    ms_slow = []
    for rep in range(5):
        t0 = time.perf_counter()
        for p_, c_ in seq: ct(p_, c_)
        A(f'.v5-ct[data-pid="h2"][data-code="bp"] .v5-n').inner_text()
        ms_slow.append((time.perf_counter() - t0) * 1000)
        for p_, c_ in seq: k('star', p_, c_)
    pg.evaluate('window.netDelay=0')
    timings[width] = {'app_ms': ms_app, 'tap_wall_ms': ms_wall, 'slow_net_wall_ms': ms_slow}
    exp = lambda p_, c_: str(key['star'][p_][c_])
    check('Three-player taps land on the right players exactly once (15 rounds)', all(A(f'.v5-ct[data-pid="{p_}"][data-code="{c_}"] .v5-n').inner_text() == exp(p_, c_) for p_, c_ in seq), [A(f'.v5-ct[data-pid="{p_}"][data-code="{c_}"] .v5-n').inner_text() for p_, c_ in seq])
    check('Taps never call the network', pg.evaluate('window.rpcCalls') == rpc0)
    ct('h3', 'lm', 2); k('star', 'h3', 'lm', 2)  # two deliberate quick taps
    check('Two quick deliberate taps both count', A('.v5-ct[data-pid="h3"][data-code="lm"] .v5-n').inner_text() == '2')
    ct('h4', 'lx'); tap('[data-v5="undo"]')
    check('Undo last tap removes exactly the last tap', A('.v5-ct[data-pid="h4"][data-code="lx"] .v5-n').inner_text() == '0' and 'Undid' in A('#v5-last').inner_text())
    ct('h7', 'gp'); k('star', 'h7', 'gp'); ct('h5', 'lx'); k('star', 'h5', 'lx')
    y0 = pg.evaluate('scrollY'); ct('h6', 'bp'); k('star', 'h6', 'bp'); y1 = pg.evaluate('scrollY')
    check('Tapping never scrolls the page', y0 == y1, (y0, y1))
    pg.reload(); pg.wait_for_timeout(900)
    check('Reload mid-drill returns to the same drill with every count', 'Star Passing' in hero() and A('.v5-ct[data-pid="h3"][data-code="lm"] .v5-n').inner_text() == '2' and A('.v5-ct[data-pid="h0"][data-code="gp"] .v5-n').inner_text() == exp('h0', 'gp'))
    # End drill with a slow network: next drill must open immediately
    pg.evaluate('window.netDelay=2500'); t0 = time.perf_counter(); end(); hero_txt = hero(); t_next = (time.perf_counter() - t0) * 1000
    timings.setdefault('end_drill_ms', []).append(round(t_next))
    check('End drill opens Form Shooting immediately on a slow connection', 'Form Shooting' in hero_txt and A('.v5-spot').count() > 0, hero_txt)
    check('Status says saved on this phone while syncing', 'Saved on this phone' in A('#v5-status').inner_text(), A('#v5-status').inner_text())
    pg.wait_for_timeout(3500); pg.evaluate('window.netDelay=0')
    check('Background sync completes', '✓ Synced' in A('#v5-status').inner_text(), A('#v5-status').inner_text())
    # 3 Form Shooting: spots, true 0/5, blank, extra work separate
    def spot(pid, sp, v): tap(f'.v5-spot[data-pid="{pid}"][data-spot="{sp}"]'); tap(f'.v5-pad[data-v5="spotset"][data-v="{v}"]')
    tap('.v5-spot[data-pid="h0"][data-spot="left"]'); tap('.v5-pad[data-v="3"]'); tap('.v5-pad[data-v="0"]'); tap('.v5-pad[data-v="5"]')
    check('Spot pad auto-advances left → right → restricted', A('.v5-row[data-pid="h0"] .v5-tot').inner_text() == '8/15', A('.v5-row[data-pid="h0"] .v5-tot').inner_text())
    spot('h1', 'left', 4); spot('h1', 'right', 2)  # pad moves to restricted; leave it blank
    spot('h2', 'left', 0); spot('h2', 'right', 0); spot('h2', 'restricted', 0)
    tap('[data-v5="round"][data-v="extra"]'); spot('h3', 'left', 5)
    check('Extra work kept separate from the official round', A('.v5-row[data-pid="h3"] .v5-tot').inner_text() == '5/5')
    tap('[data-v5="round"][data-v="official"]')
    check('Official totals unaffected by extra work', A('.v5-row[data-pid="h3"] .v5-tot').inner_text() == '—')
    end()
    # 4 Full-court layups
    check('Layups opens with made / missed / lost control', 'Layups' in hero() and A('.v5-row[data-pid="h0"] .v5-ct').count() == 3)
    ct('h0', 'lm', 4); ct('h0', 'lx', 1); ct('h0', 'loss', 1); ct('h1', 'lm', 2); end()
    # 5 Mikan
    check('Mikan opens with left/right and duration', 'Mikan' in hero() and A('.v5-ct[data-code="lMade"]').count() > 0 and A('#v5-seconds').count() == 1)
    pg.fill('#v5-seconds', '30'); pg.fill('#v5-setup', 'Under the rim')
    ct('h0', 'lMade', 5); ct('h0', 'rMade', 4); ct('h0', 'rMiss', 1); end()
    # 6 Two-ball: Log Later with partial
    ct('h0', 'clean', 2); tap('[data-action="p2-v31-x-v5later"]'); pg.wait_for_timeout(250)
    # 7 Free throws with attempts 3, a true 0/3, a blank
    check('Free throws opens with round and attempts', 'Free Throws' in hero() and A('[data-v5="ftatt"]').count() == 2)
    tap('[data-v5="ftatt"][data-v="1"]'); tap('.v5-pad[data-v5="ftset"][data-pid="h0"][data-v="2"]'); tap('.v5-pad[data-v5="ftset"][data-pid="h1"][data-v="0"]'); tap('.v5-pad[data-v5="ftset"][data-pid="h2"][data-v="3"]')
    # network failure on End drill: work stays on the phone, coaching continues
    pg.evaluate("window.failMode='network';window.failSticky=true"); end(); pg.wait_for_timeout(600)
    check('Failed save: next drill opens and the result is kept on the phone', 'Protect' in hero() and 'Saved on this phone' in A('#v5-status').inner_text(), (hero(), A('#v5-status').inner_text()))
    # 8 Protect / box-out (still offline)
    tap('.v5-ct[data-code="prot"]'); tap('.v5-ct[data-code="prot"]'); tap('.v5-ct[data-code="stol"]'); end()
    pg.evaluate("window.failMode=null;window.failSticky=false;v5Sync()"); pg.wait_for_timeout(1500)
    check('Reconnect: queued drills sync', '✓ Synced' in A('#v5-status').inner_text() and lp()['blocks'].get('5') == 'Completed' and lp()['blocks'].get('6') == 'Completed', (A('#v5-status').inner_text(), lp().get('blocks')))
    # 9 Zone
    check('Zone shows five spots and rotate', A('select[data-v5z]').count() == 5 and A('[data-v5="rotate"]').count() == 1)
    for j, pid in enumerate(['h0', 'h1', 'h2', 'h3', 'h4']): pg.select_option(f'select[data-v5z="{j}"]', pid)
    tap('[data-v5="rotate"]'); tap('.v5-ct[data-v5="team"][data-code="stop"]'); end()
    # 10 Horns: live reps
    tap('[data-v5="mode"][data-v="live"]'); tap('.v5-ct[data-code="exec"]'); tap('.v5-ct[data-code="exec"]'); tap('.v5-ct[data-code="broke"]'); tap('[data-v5="where"][data-code="screen"]')
    # lost confirmation on this save: server commits, phone never hears back
    pg.evaluate("window.failMode='lost'"); end(); pg.wait_for_timeout(1200)
    pg.evaluate("v5Sync()"); pg.wait_for_timeout(1200)
    check('Lost confirmation: retried, stored once, synced', lp()['blocks'].get('8') == 'Completed' and lp()['sessionRecords']['8']['teamEvents'] == {'exec': 2, 'broke': 1} and '✓ Synced' in A('#v5-status').inner_text())
    # 11 Scrimmage: skip with reason
    pg.evaluate("document.querySelectorAll('#v5-block details').forEach(d=>d.open=true)"); pg.fill('#v41-why', 'Short on time'); tap('[data-action="p2-v31-x-v5skip"]'); pg.wait_for_timeout(250)
    # 12 Water break, team clap: unscored completes
    check('Water break is a quick complete', 'Water Break' in hero() and A('[data-action="p2-v31-x-v5end"]').inner_text().startswith('Complete'))
    end(); end()
    # 13 Review: exact items needing attention
    t = T()
    check('Review lists Log Later drill and the blank spot by player', 'Two-Ball Handling' in t and 'Blank spots: Blake Rivera (Restricted area)' in t, t[t.find('Still needs attention'):][:400])
    A('.v4-need [data-action="p2-v31-goto"][data-block="4"]').first.tap() if width < 600 else A('.v4-need [data-action="p2-v31-goto"][data-block="4"]').first.click()
    pg.wait_for_timeout(300)
    check('Log Later recovered with partial taps', 'Two-Ball' in hero() and A('.v5-ct[data-pid="h0"][data-code="clean"] .v5-n').inner_text() == '2')
    ct('h0', 'clean', 1); ct('h0', 'failed', 1); ct('h1', 'loss', 1); end()
    pg.evaluate("document.querySelector('.v4-need [data-block=\"1\"]').scrollIntoView()")
    A('.v4-need [data-action="p2-v31-goto"][data-block="1"]').first.click(); pg.wait_for_timeout(300)
    spot('h1', 'restricted', 1); end()
    t = T()
    pg.wait_for_timeout(1500); t = T(); sec = t[t.find('Still needs attention'):t.find('Still needs attention') + 400] if 'Still needs attention' in t else ''
    check('Review is clear after fixing both items', 'Blank spots' not in sec and 'Two-Ball' not in sec and 'Not recorded' not in sec, sec)
    # 14 Finish with a lost confirmation, then retry
    pg.fill('#v31-minutes', '58'); pg.evaluate("window.failMode='lost'"); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(900)
    pg.evaluate("refresh(true)"); pg.wait_for_timeout(600)
    if 'practice-history' not in pg.url:
        pg.evaluate("p2.plan='plan-1';navigate('live-practice')"); pg.wait_for_timeout(300)
        if A('[data-action="p2-v31-finish"]').count(): pg.fill('#v31-minutes', '58'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(800)
    ss = [s for s in cl()['sessions'] if s.get('planId') == 'plan-1']
    check('Exactly one report after a lost confirmation on Finish', len(ss) == 1, len(ss))
    # 15 Reopen and compare to the answer key
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(300)
    s = [x for x in cl()['sessions'] if x.get('planId') == 'plan-1'][0]; R = s['records']; D = {d['name']: d for d in s['drills']}
    star = R[D['Signature Warm-Up — Star Passing']['id']]
    want = {pid: {c: key['star'].get(pid, {}).get(c, 0) for c in ['lm', 'lx', 'bp', 'gp']} for pid in ['h%d' % i for i in range(8)]}
    check('Star Passing: all four totals for every participating player match the answer key', star['events'] == want and 'dp' not in json.dumps(star['events']), (star.get('events'), want))
    check('Star drill saved with its historical type code', D['Signature Warm-Up — Star Passing'].get('type') == 'star')
    fs = R[D['Form Shooting']['id']]['rounds']
    off = [r for r in fs if not r.get('extra')][0]; ex = [r for r in fs if r.get('extra')][0]
    check('Form Shooting: exact spots, true 0/5 kept, extra separate', off['attempts'] == 5 and off['locations']['h0'] == {'left': 3, 'right': 0, 'restricted': 5} and off['locations']['h2'] == {'left': 0, 'right': 0, 'restricted': 0} and off['locations']['h1'] == {'left': 4, 'right': 2, 'restricted': 1} and ex['locations'] == {'h3': {'left': 5}}, fs)
    lay = R[D['Full-Court Game-Speed Layups']['id']]['events']
    check('Layups: made, missed and lost control separate', lay['h0'] == {'lm': 4, 'lx': 1, 'loss': 1} and lay['h1'] == {'lm': 2, 'lx': 0, 'loss': 0}, lay)
    mk = R[D['Mikan Drill']['id']]
    check('Mikan: left/right, duration and setup saved', mk['events']['h0'] == {'lMade': 5, 'lMiss': 0, 'rMade': 4, 'rMiss': 1} and mk['seconds'] == 30 and mk['conditions'] == 'Under the rim', mk)
    tb = R[D['Two-Ball Handling']['id']]['events']
    check('Two-Ball recovered from Log Later with exact counts', tb['h0'] == {'clean': 3, 'failed': 1, 'loss': 0} and tb['h1'] == {'clean': 0, 'failed': 0, 'loss': 1}, tb)
    ft = R[D['Free Throws']['id']]['rounds'][0]
    check('Free throws: attempts 3, true 0/3 kept, blanks unrecorded', ft['attempts'] == 3 and ft['results'] == {'h0': {'made': 2}, 'h1': {'made': 0}, 'h2': {'made': 3}}, ft)
    pb = R[D['Protect the Ball / Box-Out']['id']]
    check('Protect the ball: Protected credited to handler, Stolen to defender', pb['events']['h0']['prot'] == 2 and pb['events']['h1']['stol'] == 1, pb.get('events'))
    zn = R[D['1-3-1 Zone Defense']['id']]
    check('Zone: rotated assignments and team stop saved', zn['zone']['assign'] == {'0': 'h4', '1': 'h0', '2': 'h1', '3': 'h2', '4': 'h3'} and zn['teamEvents'] == {'stop': 1}, zn.get('zone'))
    check('Scrimmage skipped with reason', R[D['5-on-5 Scrimmage']['id']].get('skipped') and R[D['5-on-5 Scrimmage']['id']].get('skipReason') == 'Short on time')
    check('Unscored blocks completed with no fake results', R[D['Water Break']['id']]['done'] and 'events' not in R[D['Water Break']['id']])
    check('Attendance and late arrival in the report', s['attendance']['h8'] == 'absent' and s.get('lateArrivals') == ['h7'] and s['actualMinutes'] == 58)
    t = T()
    check('Reopened report shows the Star Passing table', 'Good pass' in pg.content() and 'Made layup' in pg.content())
    n = pg.evaluate("(()=>{let e=practiceEntries(context());return {fs:e.filter(x=>x.kind==='Form shooting').map(x=>x.id+':'+x.made+'/'+x.attempts).sort(),ft:e.filter(x=>x.kind==='Free throws').length,lay:e.filter(x=>x.kind==='Layups').map(x=>x.id+':'+x.made+'/'+x.attempts).sort(),extra:e.filter(x=>x.kind==='Extra individual work').length}})()")
    check('Analytics: each result once, blanks not zeroes, extra work separate', n['fs'] == ['h0:8/15', 'h1:7/15', 'h2:0/15'] and n['ft'] == 3 and n['lay'] == ['h0:4/5', 'h1:2/2'] and n['extra'] == 1, n)
    check('No page errors', not errs, errs[:3])
    ctx.close()

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    for w in (390, 1280): run(br, w)
    br.close()
f = [r for r in results if not r[1]]
print('\nTIMINGS (ms):')
for k_, v in timings.items():
    if isinstance(v, dict):
        for kk, vv in v.items(): print(f'  {k_}px {kk}: ' + ', '.join(f'{x:.1f}' for x in vv) + f'  (median {statistics.median(vv):.1f})')
    else: print(f'  {k_}: {v}')
print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

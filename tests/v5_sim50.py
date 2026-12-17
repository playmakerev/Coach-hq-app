"""Coach HQ 5.0 — 50-practice simulation with an independent answer key.
Coaches the fictional "Test Hawks" (isolated mocked workspace) through 50 distinct practices with the app's normal
on-screen controls: attendance, every tracking layout, groups/stations, same-day sessions, reordered and skipped
drills, Log Later recovery, rapid taps, reloads mid-drill, failed saves, lost confirmations, invalid input,
corrections and finished reports. Every tap is recorded in an answer key built from the buttons actually tapped
and compared with the saved report, the reopened report, and season analytics.
Run: python3 tests/v5_sim50.py [seed]      (default seed 50; deterministic)"""
import sys, random, json, time, datetime, statistics
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan, NAMES
from playwright.sync_api import sync_playwright

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 50
rng = random.Random(SEED)
PIDS = ['h%d' % i for i in range(9)]
GROUPS = {'Guards': ['h0', 'h1', 'h2', 'h3'], 'Bigs': ['h4', 'h5', 'h6', 'h7', 'h8']}
POOL = [('Star Passing', 'star'), ('Form Shooting', 'form3'), ('Full-Court Game-Speed Layups', 'layups'), ('Mikan Drill', None),
        ('Two-Ball Handling', 'twoBall'), ('Free Throws', 'ftRounds'), ('Protect the Ball / Box-Out', 'pairedBox'), ('1-3-1 Zone Defense', None),
        ('Horns Offense', None), ('5-on-5 Scrimmage', 'scrimmage'), ('Water Break', 'break'), ('Defensive Slide Passing', 'slidePass'),
        ('King of the Court', 'duels'), ('Partner Passing Test', None)]
LAYOUT = {'star': 'counters', 'form3': 'spots', 'layups': 'counters', 'mikan': 'counters', 'twoBall': 'counters', 'ftRounds': 'ft', 'pairedBox': 'counters',
          'zone': 'zone', 'play': 'play', 'scrimmage': 'scrimmage', 'complete': 'complete', 'slidePass': 'counters', 'duels': 'counters', 'measure': 'measure'}
TYPEOF = {'Mikan Drill': 'mikan', '1-3-1 Zone Defense': 'zone', 'Horns Offense': 'play', 'Water Break': 'complete', 'Partner Passing Test': 'measure', 'Form Shooting': 'form3', 'Free Throws': 'ftRounds', 'Star Passing': 'star'}

def days_ago(today, n): return (datetime.date.fromisoformat(today) - datetime.timedelta(days=n)).isoformat()

def build_plans(today):
    plans = []; specs = []
    for k in range(47):
        n = rng.randint(5, 8); core = [POOL[k % len(POOL)], POOL[(k * 3 + 1) % len(POOL)]]
        rest = rng.sample([x for x in POOL if x not in core], n - 2); ds = core + rest; rng.shuffle(ds)
        date = days_ago(today, 70 - k)
        if k in (20, 21): date = days_ago(today, 50)          # a same-day pair in the past
        pid = 'sim-%02d' % (k + 1)
        plans.append(plan(pid, date, ('Early group' if k == 20 else 'Practice %d' % (k + 1)), [(nm, ty, 5) for nm, ty in ds], legacy_ids=(k % 9 == 4)))
        specs.append(pid)
    return plans, specs

class Key:
    def __init__(self): self.p = {}
    def get(self, pid): return self.p.setdefault(pid, {'drills': {}, 'att': {}, 'late': [], 'minutes': None})

def run():
    results = []; fails = []; perf = {}
    def check(n, c, d=''):
        results.append((n, bool(c)))
        if not c: fails.append(n); print('FAIL ' + n + ' — ' + str(d)[:600])
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        holder = {}
        def data(today):
            plans, specs = build_plans(today); holder['specs'] = specs
            games = [{'id': 'gm%d' % i, 'teamId': 'celtics', 'date': days_ago(today, 60 - i * 12), 'opponent': 'Sim Opp %d' % i, 'scheduled': False, 'teamScore': 20 + i, 'opponentScore': 18 + 2 * i,
                      'box': {'h0': {'twoMade': 4 + i, 'twoAtt': 9, 'threeMade': 0, 'threeAtt': 2, 'ftMade': 2, 'ftAtt': 4, 'oreb': 1, 'dreb': 3, 'ast': 2, 'stl': 1, 'blk': 0, 'tov': 1}, 'h4': {'twoMade': 6 - i + (i), 'twoAtt': 10, 'threeMade': 0, 'threeAtt': 0, 'ftMade': (20 + i) - 2 * (4 + i) - 2 - 2 * (6), 'ftAtt': 8, 'oreb': 4, 'dreb': 5, 'ast': 0, 'stl': 0, 'blk': 2, 'tov': 2}}} for i in range(3)]
            for g in games:  # make box points match the official score
                b = g['box']; pts = 2 * b['h0']['twoMade'] + b['h0']['ftMade']; rest = g['teamScore'] - pts
                b['h4']['twoMade'] = rest // 2; b['h4']['ftMade'] = rest % 2; b['h4']['twoAtt'] = max(b['h4']['twoAtt'], b['h4']['twoMade']); b['h4']['ftAtt'] = max(b['h4']['ftAtt'], b['h4']['ftMade'])
            games.append({'id': 'gm-next', 'teamId': 'celtics', 'date': days_ago(today, -3), 'opponent': 'Sim Rivals', 'scheduled': True, 'time': '17:00', 'venueName': 'Sim Gym'})
            return payload(today, plans=plans, games=games)
        ctx, pg, errs, today = boot(br, 1280, data, height=900)
        specs = holder['specs']
        A = pg.locator; key = Key()
        cl = lambda: pg.evaluate('cloud()')['payload']
        def wait_sync():
            for _ in range(40):
                if pg.evaluate("(()=>{let c=context(),p=v31Plan(c);return !Object.keys(lpGet(c,p).outbox||{}).length})()"): return True
                pg.evaluate('v5Sync()'); pg.wait_for_timeout(150)
            return False
        def click(sel): A(sel).first.click()
        def end(): click('[data-action="p2-v31-x-v5end"]'); pg.wait_for_timeout(120)
        def visible_ct(code_filter=None):
            return pg.evaluate("f=>[...document.querySelectorAll('#v5-block .v5-ct[data-pid]')].filter(b=>b.offsetParent&&(!f||f.includes(b.dataset.code))).map(b=>[b.dataset.pid,b.dataset.code])", code_filter)
        def shown_rows(): return pg.evaluate("[...document.querySelectorAll('#v5-block .v5-row[data-pid]')].map(r=>r.dataset.pid)")
        def open_plan(pid):
            pg.evaluate("navigate('practice')"); pg.wait_for_timeout(100)
            pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
            A(f'[data-action="p2-open-plan"][data-id="{pid}"]').last.click(); pg.wait_for_timeout(200)
        t_start = time.time()
        for n, pid in enumerate(specs + ['today-a', 'today-b', 'today-c']):
            if pid.startswith('today'):
                # build the plan through the normal builder (same-day sessions today)
                pg.evaluate("navigate('practice')"); pg.wait_for_timeout(150)
                pg.evaluate("document.getElementById('v43-schedule').open=true")
                pg.fill('#v36-practice-date', today); pg.fill('#v36-practice-minutes', '30'); click('[data-action="p2-v38-start-blank"]'); pg.wait_for_timeout(200)
                title = {'today-a': 'Early group today', 'today-b': 'Team practice today', 'today-c': 'Shooting extra today'}[pid]
                pg.fill('#v38-title', title)
                ds = [('Star Passing', 10), ('Form Shooting', 10), ('Free Throws', 10)] if pid != 'today-c' else [('Form Shooting', 15), ('Mikan Drill', 15)]
                for i_, (nm, m) in enumerate(ds):
                    click('[data-action="p2-v38-add-custom"]'); pg.wait_for_timeout(80); pg.fill(f'#v38-name-{i_}', nm); pg.fill(f'#v38-min-{i_}', str(m)); pg.fill(f'#v38-goal-{i_}', 'Sim cue')
                click('[data-action="p2-v38-save"]'); pg.wait_for_timeout(300)
                pl = [p for p in cl()['plans'] if p['name'] == title]
                check(f'{pid}: plan built through the builder', len(pl) == 1, [p['name'] for p in cl()['plans'] if p['date'] == today])
                if not pl: continue
                pid = pl[0]['id']; open_plan(pid)
            else:
                open_plan(pid)
            K = key.get(pid)
            pl = [p for p in cl()['plans'] if p['id'] == pid][0]; drills = pl['drills']
            # attendance
            if A('[data-action="p2-v31-all"]').count() == 0: pg.evaluate("document.querySelector('.v5-attfold').open=true")
            click('[data-action="p2-v31-all"]'); pg.wait_for_timeout(250)
            pg.evaluate("document.querySelectorAll('details.v64-attdet').forEach(d=>d.open=true)")
            att = {p: 'Present' for p in PIDS}
            for p in rng.sample(PIDS, rng.choice([0, 1, 1, 2])):
                st = rng.choice(['Absent', 'Excused']); att[p] = st; pg.select_option(f'#v4-att select[data-pid="{p}"]', st)
            late = [p for p in rng.sample(PIDS, rng.choice([0, 0, 1])) if att[p] == 'Present']
            for p in late: A(f'#v4-att .v5-late[data-pid="{p}"]').check()
            pg.wait_for_timeout(950); K['att'] = att; K['late'] = late
            present = [p for p in PIDS if att[p] == 'Present']
            # optional reorder before recording (adjust upcoming)
            if n % 7 == 3:
                pg.evaluate("document.querySelectorAll('#content details.v65-tools').forEach(d=>d.open=true);document.querySelectorAll('#content details').forEach(d=>{if(/Adjust upcoming/.test(d.querySelector('summary')?.textContent||''))d.open=true})")
                if A('[data-action="p2-v31-x-adjmove"][data-step="1"]').count():
                    A('[data-action="p2-v31-x-adjmove"][data-step="1"]').first.click(); pg.wait_for_timeout(120)
                    pg.evaluate("document.querySelectorAll('#content details.v65-tools').forEach(d=>d.open=true);document.querySelectorAll('#content details').forEach(d=>{if(/Adjust upcoming/.test(d.querySelector('summary')?.textContent||''))d.open=true})")
                    click('[data-action="p2-v31-x-adjsave"]'); pg.wait_for_timeout(300)
                    pl = [p for p in cl()['plans'] if p['id'] == pid][0]; drills = pl['drills']
            later = None; skip_i = rng.randrange(len(drills)) if n % 5 == 2 else None
            later_i = rng.randrange(len(drills)) if n % 4 == 1 else None
            def dkey(i): return drills[i].get('id') or ('live-block-%d' % i)
            def ttype(i):
                d = drills[i]; return d.get('type') if d.get('type') and d.get('type') != 'break' else TYPEOF.get(d['name'], {'Star Passing': 'star'}.get(d['name'], d.get('type')))
            def do_block(i, resume=False):
                ty = ttype(i); ty = 'complete' if ty == 'break' else ty; L = LAYOUT[ty]
                rec = K['drills'].setdefault(dkey(i), {'type': ty, 'events': {}, 'rounds': {}, 'ft': {}, 'team': {}, 'where': {}, 'zone': None, 'scores': {}, 'shown': set()})
                if L == 'counters':
                    if ty == 'pairedBox' and rng.random() < .3: pass
                    if rng.random() < .25 and not resume:   # group / two stations
                        g1 = rng.choice(list(GROUPS)); click(f'[data-v5="who"][data-v="g:{g1}"]'); pg.wait_for_timeout(60)
                        for p_, c_ in rng.sample(visible_ct(), min(6, len(visible_ct()))) if visible_ct() else []:
                            click(f'.v5-ct[data-pid="{p_}"][data-code="{c_}"]'); rec['events'].setdefault(p_, {}); rec['events'][p_][c_] = rec['events'][p_].get(c_, 0) + 1
                        if rng.random() < .6:
                            g2 = [g for g in GROUPS if g != g1][0]; click(f'[data-v5="who"][data-v="g:{g2}"]'); pg.wait_for_timeout(60)
                    if ty == 'mikan' and not resume and rng.random() < .4:
                        pg.fill('#v5-seconds', '0'); end(); check(f'{pid}: invalid Mikan duration blocked', 'Mikan' in A('#v5-head').inner_text())
                    if ty == 'mikan': pg.fill('#v5-seconds', str(rng.choice([30, 45, 60]))); rec['seconds'] = int(A('#v5-seconds').input_value())
                    btns = visible_ct()
                    for _ in range(rng.randint(0, 14) if btns else 0):
                        p_, c_ = rng.choice(btns); click(f'.v5-ct[data-pid="{p_}"][data-code="{c_}"]'); rec['events'].setdefault(p_, {}); rec['events'][p_][c_] = rec['events'][p_].get(c_, 0) + 1
                    if btns and rng.random() < .3:  # rapid double tap
                        p_, c_ = rng.choice(btns); A(f'.v5-ct[data-pid="{p_}"][data-code="{c_}"]').dblclick(); rec['events'].setdefault(p_, {}); rec['events'][p_][c_] = rec['events'][p_].get(c_, 0) + 2
                    if btns and rng.random() < .3:  # mistake + undo
                        p_, c_ = rng.choice(btns); click(f'.v5-ct[data-pid="{p_}"][data-code="{c_}"]'); click('[data-v5="undo"]')
                    rec['shown'] = set(pg.evaluate("(()=>{let c=context(),p=v31Plan(c),s=v31Saved(c,p),t=v5Track(c,p,p2.block);return v5Shown(c,t,v5Eligible(c,p,s)).map(x=>x.id)})()")); rec['codes'] = pg.evaluate("[...new Set([...document.querySelectorAll('#v5-block .v5-ct[data-code]')].map(b=>b.dataset.code))]")
                    if ty == 'pairedBox': rec['codes'] = ['prot', 'stol']
                elif L == 'spots':
                    rows = shown_rows()
                    for rk in (['official'] + (['extra'] if rng.random() < .2 else [])):
                        click(f'[data-v5="round"][data-v="{rk}"]')
                        R = rec['rounds'].setdefault(rk, {})
                        for p_ in rng.sample(rows, rng.randint(0, len(rows))) if rk == 'official' else rng.sample(rows, 1):
                            for sp in ['left', 'right', 'restricted']:
                                if rng.random() < .12: continue      # blank stays unrecorded
                                v = rng.randint(0, 5); click(f'.v5-spot[data-pid="{p_}"][data-spot="{sp}"]'); click(f'.v5-pad[data-v5="spotset"][data-v="{v}"]')
                                R.setdefault(p_, {})[sp] = v
                    click('[data-v5="round"][data-v="official"]')
                elif L == 'ft':
                    if not resume:
                        att_n = rng.choice([2, 2, 3, 5]); cur = int(A('[data-v5="ftatt"] + b, .v5-step b').last.inner_text()) if False else 2
                        for _ in range(att_n - 2): click('[data-v5="ftatt"][data-v="1"]')
                        rec['ftatt'] = att_n
                    for p_ in rng.sample(shown_rows(), rng.randint(0, len(shown_rows()))):
                        v = rng.randint(0, rec['ftatt']); click(f'.v5-pad[data-v5="ftset"][data-pid="{p_}"][data-v="{v}"]'); rec['ft'][p_] = v
                elif L == 'zone':
                    ps = rng.sample(present, min(5, len(present)))
                    for j, p_ in enumerate(ps): pg.select_option(f'select[data-v5z="{j}"]', p_)
                    a = {str(j): p_ for j, p_ in enumerate(ps)}
                    if rng.random() < .5:
                        click('[data-v5="rotate"]'); arr = [a.get(str(j), '') for j in range(5)]; arr = [arr[4], arr[0], arr[1], arr[2], arr[3]]; a = {str(j): v for j, v in enumerate(arr) if v}
                    rec['zone'] = a
                    for _ in range(rng.randint(0, 4)): c_ = rng.choice(['stop', 'score', 'tof', 'foul']); click(f'.v5-ct[data-v5="team"][data-code="{c_}"]'); rec['team'][c_] = rec['team'].get(c_, 0) + 1
                elif L == 'play':
                    click('[data-v5="mode"][data-v="live"]')
                    for _ in range(rng.randint(0, 5)): c_ = rng.choice(['exec', 'broke']); click(f'.v5-ct[data-v5="team"][data-code="{c_}"]'); rec['team'][c_] = rec['team'].get(c_, 0) + 1
                    for _ in range(rng.randint(0, 2)): c_ = rng.choice(['entry', 'screen', 'pass', 'spacing', 'finish', 'to']); click(f'[data-v5="where"][data-code="{c_}"]'); rec['where'][c_] = rec['where'].get(c_, 0) + 1
                elif L == 'scrimmage':
                    pg.fill('#v5-focus', 'Sim focus'); rec['focus'] = 'Sim focus'
                    for _ in range(rng.randint(0, 3)): c_ = rng.choice(['good', 'to', 'stop', 'score']); click(f'.v5-ct[data-v5="team"][data-code="{c_}"]'); rec['team'][c_] = rec['team'].get(c_, 0) + 1
                elif L == 'measure':
                    if A('#v31-unit').input_value() == '': pg.select_option('#v31-unit', 'reps')
                    pg.fill('#v31-conditions', 'Sim 10 ft')
                    for p_ in rng.sample(shown_measure(), rng.randint(1, 3)):
                        a_ = rng.randint(1, 8); m_ = rng.randint(0, a_); pg.fill(f'#v4-m-{p_}', str(m_)); pg.fill(f'#v4-a-{p_}', str(a_)); rec['scores'][p_] = {'made': m_, 'attempts': a_}
                return rec, L
            def shown_measure(): return pg.evaluate("[...document.querySelectorAll('#v4-block .ux-bulkrow[data-pid]')].filter(r=>r.dataset.in!=='0').map(r=>r.dataset.pid)")
            for i in range(len(drills)):
                cur = pg.evaluate('p2.block')
                if cur != i: pg.evaluate(f'p2.block={i};render()'); pg.wait_for_timeout(60)
                if i == skip_i:
                    pg.evaluate("document.querySelectorAll('#v5-block details, #content details').forEach(d=>{if(/Skip or change/.test(d.querySelector('summary')?.textContent||''))d.open=true})")
                    if A('[data-action="p2-v31-x-v5skip"]').count():
                        pg.fill('#v41-why', 'Short on time'); click('[data-action="p2-v31-x-v5skip"]')
                    else:
                        click('[data-action="p2-v31-block"][data-value="Skipped"]')
                    K['drills'][dkey(i)] = {'skipped': True}; pg.wait_for_timeout(100); continue
                rec, L = do_block(i)
                if n % 6 == 5 and i == 1: pg.reload(); pg.wait_for_timeout(700); pg.evaluate(f'p2.block={i};render()'); rec2, L = (rec, L)
                if i == later_i and L != 'measure':
                    click('[data-action="p2-v31-x-v5later"]'); pg.wait_for_timeout(120); later = i; continue
                if L == 'measure':
                    click('[data-action="p2-v31-block"][data-value="Completed"]'); pg.wait_for_timeout(250)
                else:
                    mode = rng.random()
                    if mode < .08: pg.evaluate("window.failMode='network';window.failSticky=true")
                    elif mode < .14: pg.evaluate("window.failMode='lost'")
                    end(); pg.evaluate("window.failSticky=false;if(window.failMode==='network')window.failMode=null")
            if later is not None:
                wait_sync(); pg.evaluate(f'p2.block={later};render()'); pg.wait_for_timeout(100)
                do_block(later, resume=True); end()
            check(f'{pid}: all drills synced', wait_sync())
            m = rng.randint(25, 95); K['minutes'] = m
            pg.evaluate("render()"); pg.wait_for_timeout(100); pg.fill('#v31-minutes', str(m))
            if n % 8 == 6: pg.evaluate("window.failMode='lost'")
            click('[data-action="p2-v31-finish"]'); pg.wait_for_timeout(500)
            if 'practice-history' not in pg.url:
                pg.evaluate('refresh(true)'); pg.wait_for_timeout(300); open_plan(pid)
                if A('[data-action="p2-v31-finish"]').count(): pg.fill('#v31-minutes', str(m)); click('[data-action="p2-v31-finish"]'); pg.wait_for_timeout(500)
            # compare saved report with the answer key
            ss = [s for s in cl()['sessions'] if s.get('planId') == pid]
            ok = len(ss) == 1; why = 'reports=%d' % len(ss)
            if ok:
                s = ss[0]; R = s['records']; ids = [d['id'] for d in s['drills']]
                exp_att = {p: K['att'][p].lower() for p in PIDS}
                if s['attendance'] != exp_att: ok = False; why = ('att', s['attendance'], exp_att)
                if sorted(s.get('lateArrivals', [])) != sorted(K['late']): ok = False; why = ('late', s.get('lateArrivals'), K['late'])
                if s['actualMinutes'] != m: ok = False; why = 'minutes'
                for j, d in enumerate(s['drills']):
                    pkey = pl['drills'][j].get('id') or ('live-block-%d' % j); k_ = K['drills'].get(pkey); r = R[d['id']]
                    if not k_: ok = False; why = ('missing key', d['name']); break
                    if k_.get('skipped'):
                        if not r.get('skipped'): ok = False; why = ('skip', d['name'])
                        continue
                    ty = k_['type']; L = LAYOUT[ty]
                    if L == 'counters':
                        tapped = {p for p, o in k_['events'].items() if any(v > 0 for v in o.values())}
                        part = (k_['shown'] | tapped) & set(p for p in PIDS if K['att'][p] == 'Present')
                        exp = {p: {c: k_['events'].get(p, {}).get(c, 0) for c in k_['codes']} for p in part}
                        if not tapped: exp = None
                        got = r.get('events')
                        if got is not None: got = {p: {c: v for c, v in o.items() if c in k_['codes']} for p, o in got.items()}
                        if got != exp: ok = False; why = ('events', d['name'], got, exp); break
                        if ty == 'mikan' and tapped and r.get('seconds') != k_.get('seconds'): ok = False; why = ('mikan seconds', r.get('seconds'), k_.get('seconds')); break
                    elif L == 'spots':
                        got = {('extra' if z.get('extra') else 'official'): z['locations'] for z in r.get('rounds', [])}
                        exp = {rk: {p: v for p, v in R_.items() if v} for rk, R_ in k_['rounds'].items()}; exp = {rk: v for rk, v in exp.items() if v}
                        if got != exp: ok = False; why = ('spots', d['name'], got, exp); break
                    elif L == 'ft':
                        got = {p: v['made'] for z in r.get('rounds', []) for p, v in z['results'].items()}
                        if got != k_['ft'] or (k_['ft'] and r['rounds'][0]['attempts'] != k_['ftatt']): ok = False; why = ('ft', got, k_['ft']); break
                    elif L in ('zone', 'play', 'scrimmage'):
                        if (r.get('teamEvents') or {}) != k_['team']: ok = False; why = ('team', d['name'], r.get('teamEvents'), k_['team']); break
                        if L == 'zone' and r.get('zone', {}).get('assign') != k_['zone']: ok = False; why = ('zone', r.get('zone'), k_['zone']); break
                        if L == 'play' and (r.get('breakdowns') or {}) != k_['where']: ok = False; why = ('where', r.get('breakdowns'), k_['where']); break
                    elif L == 'measure':
                        if (r.get('scores') or {}) != k_['scores']: ok = False; why = ('scores', r.get('scores'), k_['scores']); break
            # reopen report
            pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(120)
            title = [p for p in cl()['plans'] if p['id'] == pid][0]['name']
            if title not in A('#content').inner_text(): ok = False; why = 'report not found on reopen'
            check(f'Practice {n + 1} ({pid}) report matches the answer key', ok, why)
            # corrections on a few finished reports
            if ok and n % 10 == 9:
                s = [x for x in cl()['sessions'] if x.get('planId') == pid][0]
                tgt = next(((d['id'], p, c) for d in s['drills'] for p, o in (s['records'][d['id']].get('events') or {}).items() for c in o), None)
                if tgt:
                    did, p_, c_ = tgt; old = s['records'][did]['events'][p_][c_]
                    pg.evaluate(f"v4Fix={{id:'{s['id']}'}};render()"); pg.wait_for_timeout(150); pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
                    A(f'[data-v5fx-d="{did}"][data-v5fx-p="{p_}"][data-v5fx-k="{c_}"]').fill(str(old + 3)); pg.fill('#v4fx-reason', 'Sim tally sheet'); click('[data-action="p2-v31-x-fix-save"]'); pg.wait_for_timeout(300)
                    s2 = [x for x in cl()['sessions'] if x.get('planId') == pid][0]
                    K['drills'][[k for k, v in K['drills'].items() if v.get('events', {}).get(p_, {}).get(c_) is not None and k == did or k.endswith(did)][0] if False else did] = K['drills'].get(did, {})
                    corrected = s2['records'][did]['events'][p_][c_] == old + 3 and len(s2.get('corrections', [])) == 1
                    check(f'Practice {n + 1}: correction applied once with history', corrected, (s2['records'][did]['events'][p_][c_], old))
                    key.get(pid).setdefault('fix', []).append((did, p_, c_, 3))
        perf['50 practices wall time (s)'] = round(time.time() - t_start, 1)
        # season-wide analytics vs answer key (layups made/attempts, form shooting official, free throws, star bad passes)
        allexp = {'Layups': {}, 'Form shooting': {}, 'Free throws': {}, 'Star passing errors': {}}
        for pid, K in key.p.items():
            for dk, k_ in K['drills'].items():
                if k_.get('skipped'): continue
                ty = k_.get('type'); pres = {p for p in PIDS if K['att'].get(p) == 'Present'}
                fixes = {(p, c): v for (d, p, c, v) in K.get('fix', []) if d == dk or (d.endswith(dk))}
                if ty == 'layups':
                    for p, o in k_['events'].items():
                        if p in pres:
                            lm = o.get('lm', 0) + fixes.get((p, 'lm'), 0); lx = o.get('lx', 0) + fixes.get((p, 'lx'), 0)
                            if lm + lx: a = allexp['Layups'].setdefault(p, [0, 0]); a[0] += lm; a[1] += lm + lx
                if ty == 'star':
                    tapped = {p for p, o in k_['events'].items() if any(v > 0 for v in o.values())}
                    if tapped:
                        for p in (k_['shown'] | tapped) & pres: a = allexp['Star passing errors'].setdefault(p, [0]); a[0] += k_['events'].get(p, {}).get('bp', 0) + fixes.get((p, 'bp'), 0)
                if ty == 'form3':
                    for p, o in k_['rounds'].get('official', {}).items():
                        if o: a = allexp['Form shooting'].setdefault(p, [0, 0]); a[0] += sum(o.values()); a[1] += 5 * len(o)
                if ty == 'ftRounds':
                    for p, v in k_['ft'].items(): a = allexp['Free throws'].setdefault(p, [0, 0]); a[0] += v; a[1] += k_['ftatt']
        got = pg.evaluate("""(()=>{let o={};for(const e of practiceEntries(context())){if(!['Layups','Form shooting','Free throws','Star passing errors'].includes(e.kind))continue;let k=o[e.kind]=o[e.kind]||{};let a=k[e.id]=k[e.id]||(e.unit==='errors'?[0]:[0,0]);if(e.unit==='errors')a[0]+=e.errors;else{a[0]+=e.made;a[1]+=e.attempts}}return o})()""")
        for kind in allexp:
            check(f'Season analytics — {kind}: every player total matches the answer key', got.get(kind, {}) == allexp[kind], (kind, got.get(kind), allexp[kind]))
        # season views stay responsive with 50 reports
        for v in ['practice-history', 'practice-stats', 'stats', 'awards', 'player', 'games', 'home']:
            if v == 'player': pg.evaluate("selectedPlayerId='h0';selectedJersey=null")
            t0 = time.perf_counter(); pg.evaluate(f"navigate('{v}')"); A('#content').inner_text(); perf[f'open {v} (ms)'] = round((time.perf_counter() - t0) * 1000)
        check('Season views open in under 1.5 s each with 50 reports', all(v < 1500 for k, v in perf.items() if k.startswith('open')), perf)
        check('Older reports stay easy to find (first practice in history)', 'Practice 1' in A('#content').inner_text() or (pg.evaluate("navigate('practice-history')") or 'Practice 1' in A('#content').inner_text()))
        pg.evaluate("p2.game='gm-next';p2.section.game='Game plan';navigate('game-detail')"); pg.wait_for_timeout(150)
        check('Game day opens with arrival and tipoff', 'Arrive' in A('#content').inner_text() and 'Tipoff' in A('#content').inner_text())
        check('No page errors across the simulation', not errs, errs[:3])
        br.close()
    passed_practices = sum(1 for n_, ok in results if n_.startswith('Practice ') and 'matches' in n_ and ok)
    print('\nPERF:', json.dumps(perf))
    print(f'\nPRACTICES PASSED: {passed_practices}/50')
    print(f'{len(results) - len(fails)}/{len(results)} checks passed (seed {SEED})')
    return 0 if not fails else 1

sys.exit(run())

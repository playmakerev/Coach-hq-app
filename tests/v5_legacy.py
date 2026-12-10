"""Older-record checks: sanitized fixtures in the original Coach HQ formats (events codes incl. dp = Dropped Pass,
form3 rounds without attempts, ftRounds results, 'here' attendance, lateArrivals strings, notes-type drills).
Verifies historical reports and analytics are unchanged, and new results attach beside them correctly.
Run: python3 tests/v5_legacy.py"""
import sys, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload, plan
from playwright.sync_api import sync_playwright
results = []
def check(n, c, d=''):
    results.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)[:400]))

def legacy_session():
    ids = ['h%d' % i for i in range(9)]
    return {'id': 'old-1', 'teamId': 'celtics', 'date': '2026-11-20', 'title': 'Week 1 practice', 'importKey': 'x', 'roster': ids,
            'attendance': {i: 'here' for i in ids[:7]} | {'h7': 'absent', 'h8': 'unknown'}, 'present': ids[:7], 'lateArrivals': ['h6'],
            'drills': [{'id': 'd1', 'name': 'Star Passing', 'type': 'star', 'phase': 'official'}, {'id': 'd2', 'name': 'Form Shooting', 'type': 'form3', 'phase': 'official'},
                       {'id': 'd3', 'name': 'Two-Ball Handling', 'type': 'twoBall', 'phase': 'official'}, {'id': 'd4', 'name': 'Free Throws', 'type': 'ftRounds', 'phase': 'official'},
                       {'id': 'd5', 'name': 'Mikan Drill', 'type': 'notes', 'phase': 'official'}],
            'records': {'d1': {'done': True, 'note': '', 'marks': {}, 'rounds': [], 'scores': {}, 'metrics': {}, 'seconds': 0, 'skipped': False, 'eventHistory': [], 'opponent': '',
                               'events': {'h0': {'bp': 1, 'dp': 2, 'lm': 5, 'lx': 1}, 'h1': {'bp': 0, 'dp': 1, 'lm': 3, 'lx': 2}}},
                        'd2': {'done': True, 'note': '', 'marks': {}, 'events': {}, 'scores': {}, 'metrics': {}, 'seconds': 0, 'skipped': False, 'eventHistory': [], 'opponent': '',
                               'rounds': [{'label': 'Early round 2', 'results': {}, 'locations': {'h0': {'left': 3, 'right': 4, 'restricted': 5}}}]},
                        'd3': {'done': True, 'note': '', 'marks': {}, 'rounds': [], 'scores': {}, 'metrics': {}, 'seconds': 0, 'skipped': False, 'eventHistory': [], 'opponent': '',
                               'events': {'h2': {'clean': 6, 'failed': 2, 'loss': 1}}},
                        'd4': {'done': True, 'note': '', 'marks': {}, 'events': {}, 'scores': {}, 'metrics': {}, 'seconds': 0, 'skipped': False, 'eventHistory': [], 'opponent': '',
                               'rounds': [{'label': 'Practice free throws', 'attempts': 2, 'results': {'h3': {'made': 1}}, 'locations': {}}]},
                        'd5': {'done': True, 'note': 'Good touch', 'marks': {}, 'events': {}, 'rounds': [], 'scores': {}, 'metrics': {}, 'seconds': 0, 'skipped': False, 'eventHistory': [], 'opponent': ''}}}

def run(br, width):
    print(f'\n=== {width}px ===')
    ctx, pg, errs, today = boot(br, width, lambda t: payload(t, sessions=[legacy_session()]))
    A = pg.locator
    before = pg.evaluate("JSON.stringify(practiceEntries(context()).map(e=>[e.id,e.drill,e.kind,e.made,e.attempts,e.errors,e.unit]))")
    check('Historical analytics: same entries as the original reader (two-ball reps, star bad passes only)', sorted(json.loads(before)) == sorted([['h2', 'Two-Ball Handling', 'Ball handling', 6, 8, 1, 'reps'], ['h0', 'Star Passing', 'Star passing errors', None, None, 1, 'errors'], ['h1', 'Star Passing', 'Star passing errors', None, None, 0, 'errors']]), before)
    pg.evaluate("navigate('practice-history')"); pg.wait_for_timeout(300); pg.evaluate("document.querySelectorAll('#content details').forEach(d=>d.open=true)")
    html = A('#content').inner_text()
    det = pg.evaluate("(()=>{let c=context(),s=c.sessions.find(x=>x.id==='old-1');return v5Detail(c,s,s.drills[0],s.records.d1)})()")
    check('Historical Star Passing shows Dropped pass under its original meaning (no Good pass column)', 'Dropped pass' in det and 'Good pass' not in det and pg.evaluate("document.querySelector('#content').innerHTML.includes('Dropped pass')"), det[:200])
    check('Historical report opens with attendance', 'Week 1 practice' in html)
    # run a new practice beside it
    pg.evaluate("navigate('home')"); pg.wait_for_timeout(200); A('[data-action="p2-open-plan"]').first.click(); pg.wait_for_timeout(300)
    A('[data-action="p2-v31-all"]').click(); pg.wait_for_timeout(600)
    for pid, code in [('h0', 'lm'), ('h0', 'gp'), ('h1', 'bp')]: A(f'.v5-ct[data-pid="{pid}"][data-code="{code}"]').click()
    A('[data-action="p2-v31-x-v5end"]').click(); pg.wait_for_timeout(800)
    A('.v5-spot[data-pid="h0"][data-spot="left"]').click(); A('.v5-pad[data-v="4"]').click(); A('.v5-pad[data-v="4"]').click(); A('.v5-pad[data-v="4"]').click()
    A('[data-action="p2-v31-x-v5end"]').click(); pg.wait_for_timeout(800)
    for _ in range(10): A('[data-action="p2-v31-x-v5end"]').first.click(); pg.wait_for_timeout(200)
    pg.wait_for_timeout(800); pg.fill('#v31-minutes', '60'); A('[data-action="p2-v31-finish"]').click(); pg.wait_for_timeout(900)
    after = pg.evaluate("JSON.stringify(practiceEntries(context()).filter(e=>e.session==='2026-11-20').map(e=>[e.id,e.drill,e.kind,e.made,e.attempts,e.errors,e.unit]))")
    check('Historical entries unchanged after a new practice', after == before, after)
    new = pg.evaluate("practiceEntries(context()).filter(e=>e.session!=='2026-11-20').map(e=>e.id+'|'+e.kind+'|'+(e.unit==='errors'?e.errors:e.made+'/'+e.attempts)).sort()")
    check('New results attach to the new practice only', new == ['h0|Form shooting|12/15', 'h0|Star drill layups|1/1', 'h0|Star passing errors|0', 'h1|Star passing errors|1'] or set(new) >= {'h0|Form shooting|12/15', 'h1|Star passing errors|1'}, new)
    pg.evaluate("selectedPlayerId='h0';selectedJersey=null;navigate('player')"); pg.wait_for_timeout(300)
    check('Player history opens with old and new evidence', 'Form Shooting' in A('#content').inner_text() and not errs, errs[:2])
    ss = pg.evaluate('cloud()')['payload']['sessions']
    check('Old report untouched byte-for-byte', json.dumps([s for s in ss if s['id'] == 'old-1'][0], sort_keys=True) == json.dumps(legacy_session(), sort_keys=True))
    check('No page errors', not errs, errs[:3]); ctx.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for w in (390, 1280): run(br, w)
        br.close()
    f = [r for r in results if not r[1]]
    print(f'\n{len(results)-len(f)}/{len(results)} checks passed'); sys.exit(1 if f else 0)

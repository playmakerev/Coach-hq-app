"""Shared fictional fixture for Coach HQ 5.0 tests: an isolated test workspace ("Test Hawks"), never the real Celtics."""
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
SERVER = ThreadingHTTPServer(('127.0.0.1', 0), partial(Q, directory=str(ROOT)))
URL = f'http://127.0.0.1:{SERVER.server_port}/'
threading.Thread(target=SERVER.serve_forever, daemon=True).start()

# In-page mock of the coaching database. State lives in sessionStorage so reloads see the same "server".
# failMode: 'network' (request never arrives), 'lost' (server commits, confirmation never arrives),
# 'conflict' (another device saved first).
CLIENT = r"""
(function(){
window.__v5Legacy=false;window.__bhOff=__BHOFF__;
const load=()=>{try{return JSON.parse(sessionStorage.getItem('mockcloud'))}catch{return null}};
const store=c=>sessionStorage.setItem('mockcloud',JSON.stringify(c));
window.cloud=()=>load();window.rpcCalls=0;window.commits=0;
window.supabase={createClient:()=>({
 auth:{getUser:async()=>({data:{user:{id:'test-owner'}}}),onAuthStateChange:()=>{},getSession:async()=>({data:{session:{}}})},
 from:()=>({select:()=>({eq:()=>({maybeSingle:async()=>{let c=load();if(window.readbackFail){window.readbackFail=false;return {error:{message:'network'}}}return {data:{revision:c.rev,payload:c.payload}}}})})}),
 rpc:async(name,args)=>{window.rpcCalls++;await new Promise(r=>setTimeout(r,window.netDelay||0));let c=load();
   if(window.failMode==='network'){if(!window.failSticky)window.failMode=null;throw new Error('Failed to fetch')}
   if(window.failMode==='conflict'){window.failMode=null;c.rev++;store(c);return {error:{message:'CLOUD_REVISION_CONFLICT'}}}
   if(args.p_expected_revision!==c.rev)return {error:{message:'CLOUD_REVISION_CONFLICT'}};
   c.payload=structuredClone(args.p_payload);c.rev++;store(c);window.commits++;
   if(window.failMode==='lost'){window.failMode=null;throw new Error('Failed to fetch')}
   return {data:[{new_revision:c.rev}]}}
})};})();
""".replace('__BHOFF__', 'true' if __import__('os').environ.get('BH_OFF') else 'false')
NAMES = ['Avery Stone', 'Blake Rivera', 'Casey Moore', 'Drew Patel', 'Emery Chen', 'Finley Brooks', 'Gray Ortiz', 'Harper Lane', 'Indy Walsh']
DRILLS = [('Signature Warm-Up — Star Passing', 'star', 6), ('Form Shooting', 'form3', 8), ('Full-Court Game-Speed Layups', 'layups', 6),
          ('Mikan Drill', None, 4), ('Two-Ball Handling', 'twoBall', 5), ('Free Throws', 'ftRounds', 5), ('Protect the Ball / Box-Out', 'pairedBox', 5),
          ('1-3-1 Zone Defense', None, 6), ('Horns Offense / Passing Zones', None, 5), ('5-on-5 Scrimmage', 'scrimmage', 8), ('Water Break', 'break', 2), ('Teach & Rehearse Pregame Team Clap', None, 1)]

def payload(today, plans=None, sessions=None, games=None):
    players = [{'id': 'h%d' % i, 'name': n} for i, n in enumerate(NAMES)]
    hq = {'schemaVersion': 1, 'teamSettings': {'configured': True, 'displayName': 'Test Hawks', 'practiceMinutes': 60},
          'players': [{'playerId': p['id'], 'jersey': i + 2} for i, p in enumerate(players)],
          'playerDevelopmentPlan': {'groups': [{'title': 'Guards', 'minutes': 20, 'playerIds': ['h0', 'h1', 'h2', 'h3']}, {'title': 'Bigs', 'minutes': 20, 'playerIds': ['h4', 'h5', 'h6', 'h7', 'h8']}], 'sessions': [], 'templates': {}}}
    if plans is None:
        plans = [plan('plan-1', today, 'Hawks practice 1')]
    return {'version': 6, 'teams': [{'id': 'celtics', 'name': 'Test Hawks', 'players': players, 'coachHQ': hq}],
            'plans': plans, 'sessions': sessions or [], 'games': games or [], 'active': None, 'activeGame': None, 'playbookNotes': {}}

def plan(pid, date, name, drills=None, legacy_ids=False):
    ds = drills or DRILLS
    return {'id': pid, 'teamId': 'celtics', 'date': date, 'name': name, 'status': 'Coach-approved plan',
            'drills': [({} if legacy_ids else {'id': '%s-b%d' % (pid, i)}) | {'name': n, 'minutes': m, 'goal': 'Cue: ' + n.split(' ')[0].lower() + ' with purpose', **({'type': t} if t else {})} for i, (n, t, m) in enumerate(ds)]}

def boot(br, width, data_fn, height=844):
    ctx = br.new_context(viewport={'width': width, 'height': height}, has_touch=width < 600, is_mobile=width < 600, device_scale_factor=2 if width < 600 else 1)
    ctx.route('**/supabase-js@**', lambda r: r.fulfill(content_type='text/javascript', body=CLIENT))
    ctx.route('**/rest/v1/**', lambda r: r.fulfill(json=[{'scoreboard': {'record': {}, 'games': [], 'stats': {}}}]))
    ctx.route('https://**', lambda r: r.abort() if 'supabase-js' not in r.request.url else r.continue_())
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
    pg.goto(URL + '#home')
    today = pg.evaluate("new Intl.DateTimeFormat('en-CA',{timeZone:'America/Los_Angeles'}).format(new Date())")
    pg.evaluate("p=>{sessionStorage.setItem('mockcloud',JSON.stringify({rev:1,payload:p}));localStorage.clear()}", data_fn(today))
    pg.reload(); pg.wait_for_timeout(900)
    return ctx, pg, errs, today

"""Coach HQ 4.0 practice-night acceptance run.
Run: python3 tests/practice_night.py   (synthetic fixtures only; Supabase is mocked in-page, nothing leaves the browser)."""
import os, sys, threading, time, json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
SERVER = ThreadingHTTPServer(('127.0.0.1', 0), partial(Q, directory=str(ROOT)))
URL = f'http://127.0.0.1:{SERVER.server_port}/'
threading.Thread(target=SERVER.serve_forever, daemon=True).start()

# Mock client persists the "cloud" in sessionStorage so reloads see the same server state.
CLIENT = r"""
(function(){
window.__v5Legacy=window.__v5Legacy??true;
const load=()=>{try{return JSON.parse(sessionStorage.getItem('mockcloud'))}catch{return null}};
const store=(c)=>sessionStorage.setItem('mockcloud',JSON.stringify(c));
window.cloud=()=>load();
window.supabase={createClient:()=>({
 auth:{getUser:async()=>({data:{user:{id:'fixture-owner'}}}),onAuthStateChange:()=>{},getSession:async()=>({data:{session:{}}})},
 from:()=>({select:()=>({eq:()=>({maybeSingle:async()=>{let c=load();if(window.failMode==='readback'&&window.readbackPending){window.readbackPending=false;return {data:{revision:c.rev-1,payload:c.prev}}}return {data:{revision:c.rev,payload:c.payload}}}})})}),
 rpc:async(name,args)=>{window.rpcCalls=(window.rpcCalls||0)+1;let c=load();
   if(window.failMode==='network'){window.failMode=null;throw new Error('Failed to fetch')}
   if(window.failMode==='conflict'){window.failMode=null;c.prev=c.payload;c.rev++;store(c);return {error:{message:'CLOUD_REVISION_CONFLICT'}}}
   if(args.p_expected_revision!==c.rev)return {error:{message:'CLOUD_REVISION_CONFLICT'}};
   c.prev=c.payload;c.payload=structuredClone(args.p_payload);c.rev++;store(c);
   if(window.failMode==='readback'){window.failMode=null;window.readbackPending=true}
   return {data:[{new_revision:c.rev}]}}
})};})();
"""

def seed(today):
    players=[{'id':'p'+str(i),'name':n} for i,n in enumerate(['Ava Lopez','Ben Ortiz','Cal Smith','Dee Young','Eli Park','Fin Ward','Gus Hale','Hal Ruiz','Ivy Cole'])]
    names=['Dynamic warm-up','Form shooting round','Partner passing','Mikan drill','Defensive slides teach','Layup lines','Ball handling stations','Free throw ladder','Shell drill install','Scrimmage','Team clap']
    def plan(pid,title,with_ids=True):
        return {'id':pid,'teamId':'celtics','date':today,'name':title,'drills':[({'id':pid+'-b'+str(i)} if with_ids else {})|{'name':n,'minutes':5 if i<10 else 1,'goal':'Synthetic goal '+str(i)} for i,n in enumerate(names)]}
    coachHQ={'schemaVersion':1,'season':{'label':'Test','targetRecord':'7-1'},'players':[{'playerId':p['id'],'jersey':i+1} for i,p in enumerate(players)],'teamSettings':{'configured':True}}
    payload={'version':6,'teams':[{'id':'celtics','name':'Demo team','players':players,'coachHQ':coachHQ}],
      'plans':[plan('plan-team','Team practice 60'),plan('plan-early','Early group practice',with_ids=False)],
      'sessions':[{'id':'legacy-1','teamId':'celtics','date':'2026-11-30','title':'Legacy practice','drills':[{'id':'x','name':'Form shooting round'}],'records':{'x':{'done':True,'scores':{'p0':{'made':4,'attempts':5}}}},'attendance':{}}],
      'games':[],'active':None,'activeGame':None,'playbookNotes':{}}
    return payload

results=[]
def check(name,cond,detail=''):
    results.append((name,bool(cond),detail)); print(('PASS ' if cond else 'FAIL ')+name+(' — '+str(detail) if detail and not cond else ''))

def main():
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for width in (390,1280):
            run(br,width)
        br.close()
    fails=[r for r in results if not r[1]]
    print(f'\n{len(results)-len(fails)}/{len(results)} checks passed'); sys.exit(1 if fails else 0)

def run(br,width):
    print(f'\n=== viewport {width}px ===')
    ctx=br.new_context(viewport={'width':width,'height':844})
    ctx.route('**/supabase-js@**',lambda r:r.fulfill(content_type='text/javascript',body=CLIENT))
    ctx.route('**/rest/v1/**',lambda r:r.fulfill(json=[{'scoreboard':{'record':{'wins':0,'losses':0},'games':[],'stats':{}}}]))
    ctx.route('https://**',lambda r:r.abort() if 'supabase-js' not in r.request.url else r.continue_())
    page=ctx.new_page(); errs=[]; page.on('pageerror',lambda e:errs.append(str(e)))
    page.on('dialog',lambda d:d.accept())
    page.goto(URL+'#home')
    today=page.evaluate("new Intl.DateTimeFormat('en-CA',{year:'numeric',month:'2-digit',day:'2-digit',timeZone:'America/Los_Angeles'}).format(new Date())")
    page.evaluate("p=>{sessionStorage.setItem('mockcloud',JSON.stringify({rev:1,payload:p,prev:p}));localStorage.clear()}",seed(today))
    page.reload(); page.wait_for_timeout(1200)
    A=lambda sel:page.locator(sel)
    def act(name,**kw):
        sel=f'[data-action="{name}"]'+''.join(f'[data-{k}="{v}"]' for k,v in kw.items()); A(sel).first.click(); page.wait_for_timeout(250)
    # 1. Home → Start practice
    btn=A('[data-action="p2-open-plan"]').first
    check('Home shows Start practice for an unfinished plan', btn.count() and 'Start practice' in btn.inner_text(), btn.inner_text() if btn.count() else 'missing')
    btn.click(); page.wait_for_timeout(400)
    check('Live Practice opens on block 1 of 11', 'BLOCK 1 OF 11' in A('.v4-hero').inner_text().upper())
    # attendance: open fold, mark all present, one excused
    page.evaluate("document.getElementById('v4-att').closest('details').open=true")
    act('p2-v31-all'); page.evaluate("document.querySelectorAll('details.v64-attdet').forEach(d=>d.open=true)"); page.select_option('select[data-pid="p8"]','Excused'); act('p2-v31-att'); page.wait_for_timeout(300)
    c=page.evaluate('cloud()')
    att=c['payload']['teams'][0]['coachHQ']['patch2']['livePractice']['plan-team']['attendance']
    check('Attendance saved: 8 present, 1 excused', sum(v=='Present' for v in att.values())==8 and att['p8']=='Excused', att)
    # block 1 warm-up: preset none → no score grid
    check('Warm-up block hides score fields by default', A('#v4-block .v4-scoring').get_attribute('hidden') is not None)
    act('p2-v31-block',value='Completed')
    check('Unscored block completes and advances to block 2', 'BLOCK 2 OF 11' in A('.v4-hero').inner_text().upper())
    # block 2 form shooting: preset shots, rows exclude excused
    check('Form shooting defaults to Makes / attempts', page.input_value('#v31-unit')=='shots')
    rows=A('#v4-block .ux-bulkrow[data-pid]').count(); check('Scoring rows = 8 eligible players (excused excluded)', rows==8, rows)
    t0=time.time()
    page.fill('#v31-conditions','12 ft, right hand'); page.fill('#v4-common','5')
    page.fill('#v4-m-p0','3'); page.fill('#v4-m-p1','0')
    check('Common attempt count fills attempts when a score is typed', page.input_value('#v4-a-p0')=='5' and page.input_value('#v4-a-p1')=='5')
    check('Blank third row stays blank', page.input_value('#v4-a-p2')=='' and page.input_value('#v4-m-p2')=='')
    page.fill('#v31-drill-note','Elbows in; good follow-through')
    # timer
    act('p2-timer'); keep=lambda: (page.input_value('#v4-m-p0'),page.input_value('#v4-m-p1'),page.input_value('#v4-a-p0'),page.input_value('#v31-conditions'),page.input_value('#v31-drill-note'),page.input_value('#v31-unit'))
    exp=('3','0','5','12 ft, right hand','Elbows in; good follow-through','shots')
    check('Entries survive Start timer', keep()==exp, keep())
    page.evaluate("document.querySelectorAll('#content details').forEach(d=>{if(d.querySelector('[data-action=p2-timer]'))d.open=true})"); act('p2-timer'); check('Entries survive Restart timer', keep()==exp, keep())
    act('p2-block',step='1'); act('p2-block',step='-1'); check('Entries survive View next → View previous', keep()==exp, keep())
    page.evaluate('render()'); check('Entries survive app re-render', keep()==exp, keep())
    page.reload(); page.wait_for_timeout(1200)
    if 'live-practice' not in page.url: A('[data-action="p2-open-plan"]').first.click(); page.wait_for_timeout(400)
    check('Home/resume returns to block 2 after reload', 'BLOCK 2 OF 11' in A('.v4-hero').inner_text().upper(), A('.v4-hero').inner_text())
    check('Entries survive full page reload', keep()==exp, keep())
    check('Device-only status is shown honestly', 'On this device only' in A('#v4-block').inner_text())
    # 4. failed save then retry
    page.evaluate("window.failMode='network'"); act('p2-v31-block',value='Completed'); page.wait_for_timeout(500)
    check('Network failure: entries still editable', keep()==exp, keep())
    check('Network failure: status says not saved', 'not saved' in A('#v4-block').inner_text().lower())
    page.evaluate("window.failMode='conflict'"); act('p2-v31-block',value='Completed'); page.wait_for_timeout(500)
    check('Revision conflict: entries kept', keep()==exp, keep())
    page.evaluate("refresh()"); page.wait_for_timeout(600)
    act('p2-v31-block',value='Completed'); page.wait_for_timeout(500)
    elapsed=time.time()-t0
    c=page.evaluate('cloud()'); lp=c['payload']['teams'][0]['coachHQ']['patch2']['livePractice']['plan-team']
    sc=lp['sessionRecords']['1'].get('scores',{})
    check('Retry saves exactly 3/5 and 0/5, blank row unrecorded', sc=={'p0':{'made':3,'attempts':5},'p1':{'made':0,'attempts':5}}, sc)
    check('Block 2 saved Completed; advanced to block 3', lp['blocks']['1']=='Completed' and 'BLOCK 3 OF 11' in A('.v4-hero').inner_text().upper())
    check('Label switches to Clean for passing drill', page.input_value('#v31-unit')=='reps' and A('.v4-madelabel').inner_text()=='Clean')
    # block 3 passing: Log later with partial pair
    page.fill('#v31-conditions','Chest pass 10 ft'); page.fill('#v4-m-p3','4')
    act('p2-v31-block',value='Log later'); page.wait_for_timeout(400)
    lp=page.evaluate('cloud()')['payload']['teams'][0]['coachHQ']['patch2']['livePractice']['plan-team']
    check('Log later keeps the partial pair', lp['blocks']['2']=='Log later' and lp['sessionRecords']['2']['partial']=={'p3':{'made':4,'attempts':None}}, lp['sessionRecords']['2'])
    # block 4 Mikan: skip; then others complete quickly; one measured drill completed without results via confirm
    act('p2-v31-block',value='Skipped')
    for k in range(4,11):
        act('p2-v31-block',value='Completed'); page.wait_for_timeout(200)
    lp=page.evaluate('cloud()')['payload']['teams'][0]['coachHQ']['patch2']['livePractice']['plan-team']
    check('Measured drill completed without results is flagged noResults', lp['sessionRecords']['5'].get('noResults') is True, lp['sessionRecords']['5'])
    rv=A('.v4-need').inner_text() if A('.v4-need').count() else ''
    check('Review lists the Log later drill and the player with a missing attempt', 'Partner passing' in rv and 'Dee Young' in rv, rv)
    A('.v4-need [data-action="p2-v31-goto"][data-block="2"]').first.click(); page.wait_for_timeout(250); check('Go to block jumps back to block 3', 'BLOCK 3 OF 11' in A('.v4-hero').inner_text().upper())
    check('Partial pair restored in block 3', page.input_value('#v4-m-p3')=='4' and page.input_value('#v4-a-p3')=='')
    act('p2-v31-block',value='Completed'); page.wait_for_timeout(300)
    check('Incomplete pair blocks completion with a field error', A('.v4-err').count()>0 and 'BLOCK 3 OF 11' in A('.v4-hero').inner_text().upper())
    page.fill('#v4-a-p3','6'); act('p2-v31-block',value='Completed'); page.wait_for_timeout(400)
    lp=page.evaluate('cloud()')['payload']['teams'][0]['coachHQ']['patch2']['livePractice']['plan-team']
    check('Recovered result saved 4/6', lp['blocks']['2']=='Completed' and lp['sessionRecords']['2']['scores']=={'p3':{'made':4,'attempts':6}})
    # finish, with a readback loss and retry
    page.fill('#v31-minutes','58'); page.fill('#v31-summary','Synthetic summary')
    page.evaluate("window.failMode='readback'"); act('p2-v31-finish'); page.wait_for_timeout(700)
    page.evaluate("refresh()"); page.wait_for_timeout(700)
    if 'practice-history' not in page.url:
        page.evaluate("p2.plan='plan-team';navigate('live-practice')"); page.wait_for_timeout(300)
        if A('[data-action="p2-v31-finish"]').count(): act('p2-v31-finish'); page.wait_for_timeout(700)
    c=page.evaluate('cloud()')['payload']; ss=[s for s in c['sessions'] if s.get('planId')=='plan-team']
    check('Lost readback + retry: exactly one report for the plan', len(ss)==1, len(ss))
    s=ss[0]; recs=s['records']
    allscores=[(k,p,v) for k,r in recs.items() for p,v in (r.get('scores') or {}).items()]
    check('Report contains each recorded result exactly once (3/5, 0/5, 4/6)', sorted((p,v['made'],v['attempts']) for _,p,v in allscores)==[('p0',3,5),('p1',0,5),('p3',4,6)], allscores)
    check('Report marks completed-without-measurement and skipped', recs['plan-team-b5'].get('noResults') and recs['plan-team-b3']['skipped'])
    n=page.evaluate("practiceEntries(context()).filter(e=>e.session===%r).length"%today)
    check('Analytics counts 3 results for today (missing excluded)', n==3, n)
    page.evaluate("navigate('practice-history')"); page.wait_for_timeout(300)
    check('History shows Completed without measurement', 'Completed without measurement' in page.content())
    check('Local drafts cleared after successful finish', page.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('coachhq-lp4:')).length")==0)
    # 5. second plan same date (legacy-style block ids)
    page.evaluate("navigate('home')"); page.wait_for_timeout(300)
    hb=A('[data-action="p2-open-plan"]').first
    check('Home now offers the next unfinished same-day plan', hb.get_attribute('data-id')=='plan-early', hb.get_attribute('data-id'))
    hb.click(); page.wait_for_timeout(300)
    check('Second same-date plan is not blocked', A('#v4-block').count()==1)
    for k in range(11): act('p2-v31-block',value='Completed'); page.wait_for_timeout(150)
    page.fill('#v31-minutes','30'); act('p2-v31-finish'); page.wait_for_timeout(600)
    c=page.evaluate('cloud()')['payload']
    check('Both same-date reports exist + legacy kept', {s['id'] for s in c['sessions']}=={'legacy-1','live-plan-team','live-plan-early'}, [s['id'] for s in c['sessions']])
    for pid in ('plan-team','plan-early'):
        page.evaluate(f"p2.plan='{pid}';navigate('live-practice')"); page.wait_for_timeout(200)
        check(f'Reopening {pid} points to its own saved report', 'report is saved' in A('#content').inner_text())
    # legacy same-date report without planId → explicit decision
    page.evaluate("p=>{let c=cloud();c.payload.plans.push({id:'plan-3',teamId:'celtics',date:p,name:'Extra session',drills:[{name:'Form shooting round',minutes:5}]});c.payload.sessions.push({id:'legacy-today',teamId:'celtics',date:p,title:'Imported practice',drills:[],records:{}});sessionStorage.setItem('mockcloud',JSON.stringify(c))}",today)
    page.evaluate("refresh()"); page.wait_for_timeout(500); page.evaluate("p2.plan='plan-3';p2.block=0;navigate('live-practice')"); page.wait_for_timeout(300)
    check('Unlinked same-date legacy report shows candidate + explicit choice', A('[data-action="p2-v31-distinct"]').count()==1 and 'Imported practice' in A('#content').inner_text())
    act('p2-v31-distinct'); page.wait_for_timeout(400)
    check('After choosing "different practice", recording opens', A('#v4-block').count()==1)
    # unknown stays unknown
    page.evaluate("document.getElementById('v4-att').closest('details').open=true")
    check('Unknown attendance stays Unknown (not Absent)', page.input_value('select[data-pid="p4"]')=='Unknown')
    # thumb reach: primary button visible on phone without scrolling past rows
    if width==390:
        page.evaluate("p2.block=0;render()"); page.locator('#v4-m-p0').scroll_into_view_if_needed() if A('#v4-m-p0').count() else None
        box=A('.v4-primary').bounding_box(); check('Primary block action visible in phone viewport', box and 0<=box['y']<=844, box)
    check('No page errors', not errs, errs[:3])
    timing=elapsed
    print(f'Timing: scoring flow (conditions, attempts-each, 2 scores, note, timer, nav, reload, 2 failed saves, retry) {timing:.1f}s automated')
    ctx.close()

main()

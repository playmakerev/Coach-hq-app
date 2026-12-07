"""Run with python tests/browser_smoke.py. Uses isolated Chromium profiles and synthetic records."""
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

SERVER = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
URL = f'http://127.0.0.1:{SERVER.server_port}/'
threading.Thread(target=SERVER.serve_forever, daemon=True).start()

CLIENT = """
window.supabase={createClient:()=>({
 auth:{getUser:async()=>({data:{user:window.testOwner?{id:'fixture-owner'}:null}}),onAuthStateChange:()=>{},
 signInWithOtp:async(args)=>{window.mailArgs=args;return {data:{}}}},
 from:()=>({select:()=>({eq:()=>({maybeSingle:async()=>({data:{revision:window.testRev,payload:window.fixture}})})})}),
 rpc:async(name,args)=>{if(args.p_expected_revision!==window.testRev)return {error:{message:'CLOUD_REVISION_CONFLICT'}};
 window.fixture=structuredClone(args.p_payload);window.testRev++;return {data:[{new_revision:window.testRev}]}}
})}
"""
SEED = """
window.testRev=1;
const players=Array.from({length:9},(_,i)=>({id:'p'+i,name:'Player '+i}));
const coachHQ={schemaVersion:1,season:{label:'Test season',targetRecord:'7–1'},rules:{mandatoryQuarters:4,
 minQuarters:2,minRestQuarters:1,onCourt:5,totalQuarters:5,neverTogether:[['p0','p1']]},rotation:{quarters:[]},
 playbook:[{id:'horns',name:'Horns',mastery:'Introduced'}],scouting:[{opponent:'Opponent',logs:[]}],
 players:players.map((p,i)=>({playerId:p.id,jersey:i+1})),tasks:[{title:'Check spacing'}]};
window.fixture={version:6,teams:[{id:'celtics',name:'Demo team',players,coachHQ}],plans:[],sessions:[],
 games:[],active:null,activeGame:null,playbookNotes:{}};
"""
def run(browser, width, private):
    context = browser.new_context(viewport={'width':width,'height':850})
    context.add_init_script(SEED + f"window.testOwner={str(private).lower()}")
    page = context.new_page()
    errors=[]
    page.on('pageerror',lambda exc: errors.append(str(exc)))
    page.route('**/supabase-js@**',lambda r:r.fulfill(content_type='text/javascript',body=CLIENT))
    page.route('**/rest/v1/coach_hq_public_scoreboard*',lambda r:r.fulfill(json=[{'scoreboard':{
      'record':{'wins':0,'losses':1},'games':[{'date':'2026-12-05','opponent':'Example','score':20,'opponentScore':26}], 'stats':{}}}]))
    page.goto(URL)
    def action(name):
        page.locator(f'[data-action="{name}"]').first.click()
    for view in ['scores','schedule','stats','more','overview']:
        page.locator(f'#tabs [data-id="{view}"]').click()
        assert page.url.endswith('/public/'+view)
    page.go_back()
    expect(page.get_by_role('heading',name='About Coach HQ')).to_be_visible()
    action('go-cloud')
    if not private:
        expect(page.get_by_role('heading',name='Coach sign-in')).to_be_visible()
        page.route('**/functions/v1/coach-login',lambda r:r.fulfill(status=401,json={'error':'Incorrect username or password.'}))
        page.get_by_label('Username').fill('example')
        page.get_by_label('Password').fill('invalid-test-input')
        page.get_by_role('button',name='Sign in',exact=True).click()
        expect(page.get_by_text('Incorrect username or password.')).to_be_visible()
        page.goto(URL+'#view/hq/rankings')
        expect(page.get_by_text('Private player rankings')).to_have_count(0)
    else:
        expect(page.get_by_role('heading',name='Demo team',exact=True)).to_be_visible()
        for key in ['roster','schedule','stats','rankings','awards','playbook','lineups','scouting','notebook','tasks','overview']:
            page.locator(f'.cc-nav [data-id="{key}"]').click()
            assert page.url.endswith('/hq/'+key)
        page.locator('.cc-nav [data-id="lineups"]').click()
        page.locator('[data-available]').last.uncheck()
        action('generate-rotation')
        action('hq-rotation-save')
        expect(page.get_by_text('Proposed mandatory rotation passes the configured checks')).to_be_visible()
        page.locator('.cc-nav [data-id="notebook"]').click()
        page.locator('#shared-note').fill('Synthetic test note')
        action('shared-note-add')
        expect(page.get_by_text('Synthetic test note',exact=True)).to_be_visible()
        page.wait_for_function("window.fixture.teams[0].coachHQ.sharedNotes?.length===1")
        for key in ['teams','practice','games','hq','more','home']:
            page.locator(f'#tabs [data-tab="{key}"]').click()
            assert page.locator('h1').count()>0
        page.locator('#tabs [data-tab="more"]').click()
        action('change-appearance')
        assert page.locator('html').get_attribute('data-theme')=='dark'
        action('go-cloud');action('public-home')
        expect(page.get_by_text('Private player rankings')).to_have_count(0)
        expect(page.locator('#tabs [data-id="scores"]')).to_be_visible()
    assert not errors,errors
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    context.close()
    print(f'PASS {width}px {"coach" if private else "visitor"}',flush=True)

if __name__=='__main__':
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=os.getenv('CHROME_BIN','/usr/bin/chromium'),args=['--no-sandbox'])
        for size in [390,1440]:
            for coach in [False,True]:
                run(browser,size,coach)
        browser.close()
    SERVER.shutdown()

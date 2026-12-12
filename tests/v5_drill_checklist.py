"""Builds docs/drill-tracking-checklist.md: every drill in the Coach HQ library plus every drill used in saved Celtics
plans (names only), mapped to its tracking layout, tracked fields and saved report — and verifies that each one opens
in Live Practice with the right controls and labels. Run: python3 tests/v5_drill_checklist.py"""
import sys, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from v5_fixture import boot, payload
from playwright.sync_api import sync_playwright

CELTICS_PLAN_DRILLS = ['Defensive Slides', 'Star Passing', 'Two-Ball Handling', 'Form Shooting Drill', 'Protect the Ball / Box-Out', 'Water Break', 'CP3 Triangle Cone Drill',
    'Full-Court Layups', 'Free Throws', '1-3-1 Zone Defense', 'Horns Offense / Passing Zones', 'Defensive Slides — Fundamentals', 'Defensive Slides — Reaction', 'Retreat & Attack',
    'Shadow Dribbling', 'CP3 Triangle Finishing School — Crossovers & Right Hand', 'Guard & Big-Man Academy', '1–3–1 High-Low — Alignment Introduction', '3-on-2, 2-on-1 Transition',
    'Form Shooting', 'Free Throws & Conditioning', '5-on-5 Scrimmage — 1–3–1 vs High-Low', 'Signature Warm-Up — Star Passing', 'Footwork Academy — Pivot & Jab Step', 'Mikan Drill',
    'Full-Court Game-Speed Layups', '1–3–1 High-Low — teach and execute', 'King of the Glass', '3-on-2 / 2-on-1 transition', 'Competitive next-man-up scrimmage', 'Teach & Rehearse Pregame Team Clap',
    'Defensive Slide Passing', 'King of the Court', 'Protect the Ball Box']
FIELDS = {'counters': 'per-player tap counters', 'mikan': 'left/right makes & misses, duration, setup', 'spots': 'makes out of N at Left block / Right block / Restricted area; official vs extra work',
          'ft': 'rounds, attempts per round, makes per player', 'pairs': 'pairings, rounds, Protected / Stole ball or Secured / Gave up rebound', 'zone': 'five spot assignments, rotate, team outcomes',
          'play': 'walkthrough or live reps: Executed / Broke down + where', 'scrimmage': 'focus, team outcomes (never game stats)', 'complete': 'complete + note', 'measure': 'makes/attempts or clean reps per player + conditions', 'bh': 'approved courtside tracker (#001/#014/#019): event journal per spot/variation or callout'}
REPORT = {'counters': 'events {player:{code:count}} + participants', 'mikan': 'events + seconds + setup', 'spots': 'rounds[].locations + attempts (extra flagged)', 'ft': 'rounds[].results + attempts',
          'pairs': 'events + pairMode + rounds', 'zone': 'zone.assign + teamEvents', 'play': 'mode + teamEvents + breakdowns', 'scrimmage': 'focus + teamEvents + scrimmage flag', 'complete': 'done + note', 'measure': 'scores + unit + conditions', 'bh': 'bh journal + byTab or calls + events + coverage'}

def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        ctx, pg, errs, today = boot(br, 1280, lambda t: payload(t))
        extra = []
        if len(sys.argv) > 1:  # optional private list of real library names: "name~category|name~category|..."
            extra = [x.split('~') for x in open(sys.argv[1]).read().strip().split('|') if x]
        rows = pg.evaluate("""([names,extra])=>{let c=context(),lib=[...drillEntries(c).map(d=>({name:d.name,cat:d.category||d.academy||'',src:'Library'})),...extra.filter(([n])=>!drillEntries(c).some(d=>d.name===n)).map(([n,cat])=>({name:n,cat,src:'Library'}))];
          let all=[...lib,...names.filter(n=>!lib.some(l=>l.name===n)).map(n=>({name:n,cat:'',src:'Celtics plan'}))];for(const n of names){let x=all.find(a=>a.name===n);if(x&&x.src==='Library')x.src='Library + Celtics plan'}
          let seen={},out=[];for(const d of all){let k=mbKey(d.name);let dup=seen[k];seen[k]=1;let ty=v5TypeOf({name:d.name}),L=(V5L[ty]||V5L.complete).layout;
            let p={id:'chk',teamId:'celtics',date:iso(),name:'chk',drills:[{id:'chk-b0',name:d.name,minutes:5}]};delete lpMem[lpKey(c,p)];try{localStorage.removeItem(lpKey(c,p))}catch{};let s={};let html='';try{v5Cur=null;html=v31BlockForm(c,p,s,0,p.drills[0])}catch(e){html='ERR '+e.message}
            let codes=(V5L[ty]||{}).codes?V5L[ty].codes.map(x=>x[1]).join(' | '):'';let ok={counters:html.includes('v5-ct'),mikan:html.includes('Left make'),spots:html.includes('Left block'),ft:html.includes('data-v5=\"ftset\"'),pairs:html.includes('Protected'),zone:html.includes('data-v5z'),play:html.includes('Walkthrough'),scrimmage:html.includes('v5-focus'),complete:html.includes('Complete drill'),measure:html.includes('v31-unit'),bh:html.includes('data-bh="open"')}[L];
            if(L==='counters'&&codes)ok=ok&&V5L[ty].codes.every(x=>html.includes(x[1]));
            out.push({name:d.name,cat:d.cat,src:d.src,type:ty,layout:L,labels:codes,cue:/[.!?]$|^[a-z]|^(never|always|do not|keep|eyes)\\b/.test(d.name)||/, .*, /.test(d.name),dup:!!dup,ok})}
          try{localStorage.clear()}catch{};return out}""", [CELTICS_PLAN_DRILLS, extra])
        br.close()
    bad = [r for r in rows if not r['ok']]
    lines = ['# Coach HQ drill tracking checklist', '', f'Generated by `python3 tests/v5_drill_checklist.py`. {len(rows)} entries; {len(rows) - len(bad)} open with the expected controls.', '',
             'Layout is chosen from the drill\'s saved type code, else its name. The coach can switch tracking on any block (Tracking: …). Drill and protocol IDs are never changed.', '',
             '| Drill | Source | Category | Tracking | Tracked fields | Saved in report | Verified | Notes |', '|---|---|---|---|---|---|---|---|']
    for r in sorted(rows, key=lambda r: (r['src'] == 'Library', r['layout'], r['name'])):
        note = '; '.join(x for x in ['Teaching cue, not a drill (kept for history)' if r['cue'] else '', 'Duplicate name' if r['dup'] else ''] if x)
        fields = (r['labels'] or FIELDS[r['layout']]) if r['layout'] == 'counters' else FIELDS[r['layout']]
        lines.append(f"| {r['name']} | {r['src']} | {r['cat']} | {r['layout']} ({r['type']}) | {fields} | {REPORT[r['layout']]} | {'✓' if r['ok'] else '✗'} | {note} |")
    open(sys.argv[2] if len(sys.argv) > 2 else 'docs/drill-tracking-checklist.md', 'w').write('\n'.join(lines) + '\n')
    from collections import Counter
    print('layouts:', dict(Counter(r['layout'] for r in rows)))
    print('celtics plan drills:', [(r['name'], r['layout']) for r in rows if 'Celtics' in r['src']])
    print(f"{len(rows) - len(bad)}/{len(rows)} drills open with the expected controls"); print('bad:', [r['name'] for r in bad][:10])
    print('cues:', sum(r['cue'] for r in rows), 'dups:', sum(r['dup'] for r in rows))
    return 0 if not bad else 1
sys.exit(main())

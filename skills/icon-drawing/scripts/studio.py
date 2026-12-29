"""Icon studio and review table, built from icon.py's analysis.

studio(): one self-contained HTML page where the designer judges icons.
  - every icon on its own card; a reworked icon shows the old version beside the new one
  - size toggle 1x / 2x / 4x (true pixels: 1x is the grid size), dark toggle, x-ray toggle with the legend
  - Good / Bad (Better / Worse for a rework) and a comment per icon
  - feedback goes back to the agent: inside a Claude artifact it is saved to the artifact's database
    (collection "studio"; the agent reads it with db_list); anywhere else it is kept in the browser and
    "Export feedback" copies and downloads it as JSON (the agent reads it with `icon.py feedback <file>`)
  - each vote stores a hash of the icon it judged, so a vote on an icon that was redrawn since is marked stale

review_table(): the rule-by-rule table (markdown for chat, HTML for a page).
"""
import hashlib
import html
import json
import re

# check finding -> (column, rule ID on the card)
AREAS = [
    ("Safe line", "ALL-2", ("safeline", "density", "overlap", "lap")),
    ("Build", "ALL-1", ("kink", "tiny", "snap", "grid", "align", "transform", "stroke", "cap", "no-strokes", "fill", "counter")),
    ("Size", "SIZE-1/3", ("size", "margin", "set")),
    ("Detail", "LEVEL-2/3", ("inner", "details", "detail", "levels")),
    ("Curves", "CURVE-1/2", ("sharp", "rounding", "radius")),
    ("Cuts", "CUT-1/4", ("uncut", "partial-cut", "nub", "cut-shape", "cut", "clip", "gap")),
    ("Badge", "BADGE-1/3", ("badge-size", "ring")),
    ("Arrows", "ARROW-1", ("arrow", "arrow-min")),
    ("Dots", "GLYPH-4", ("dots", "dot-size", "dot", "dot-hit")),
    ("Balance", "BAL", ("center",)),
]
RULE = {c: rid for _, rid, cs in AREAS for c in cs}
RULE.update({"counter": "ALL-3", "safeline": "ALL-2", "density": "ALL-2", "overlap": "ALL-2", "lap": "ALL-2"})
LEVELS = ("error", "warn", "note")


def _strip(raw):
    raw = re.sub(r"<desc>.*?</desc>", "", raw, flags=re.S)
    for _ in range(2):
        raw = re.sub(r'(<svg[^>]*?)\s(?:width|height)="[^"]*"', r"\1", raw)
    return raw


def _cells(F):
    out = []
    for col, rid, codes in AREAS:
        hits = [(l, c, t) for l, c, t in F if c in codes and l in LEVELS]
        worst = next((l for l in LEVELS if any(h[0] == l for h in hits)), None)
        out.append((col, rid, worst, hits))
    return out


def review_table(As, Fs, fmt="md"):
    """One row per icon, one column per rule area: ✓ when clean, else the worst level and the rule ID."""
    head = ["Icon", "W×H", "Verdict"] + [c for c, _, _ in AREAS]
    rows = []
    for A, F in zip(As, Fs):
        cells = _cells(F)
        verdict = "fix" if any(w == "error" for _, _, w, _ in cells) else ("check" if any(w == "warn" for _, _, w, _ in cells) else "ok")
        size = f'{A.get("w", 0):.1f}×{A.get("h", 0):.1f}' if A.get("ok") else "–"
        rows.append((A, F, verdict, size, cells))
    if fmt == "md":
        sym = {None: "✓", "note": "· note", "warn": "! warn", "error": "✗ error"}
        lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for A, F, verdict, size, cells in rows:
            lines.append("| " + " | ".join([A["name"], size, verdict] + [sym[w] + (f" {rid}" if w else "") for _, rid, w, _ in cells]) + " |")
        n_fix = sum(r[2] == "fix" for r in rows)
        n_chk = sum(r[2] == "check" for r in rows)
        lines.append("")
        lines.append(f"{len(rows)} icons: {len(rows) - n_fix - n_chk} ok, {n_chk} to check, {n_fix} to fix. "
                     "Rule IDs refer to references/card.md; the details are in `icon.py check`.")
        return "\n".join(lines)
    # html
    col = {None: "#30a46c", "note": "#8b8d98", "warn": "#f5a623", "error": "#e5484d"}
    th = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    trs = []
    for A, F, verdict, size, cells in rows:
        tds = "".join(
            f'<td title="{html.escape(chr(10).join(t for _, _, t in hits))}"><i style="background:{col[w]}"></i>{"" if not w else html.escape(rid)}</td>'
            for _, rid, w, hits in cells)
        trs.append(f'<tr><td class="ic">{_strip(A["raw"])}<b>{html.escape(A["name"])}</b></td><td>{size}</td><td class="v {verdict}">{verdict}</td>{tds}</tr>')
    return (f'<table class="rev"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>')


REVIEW_CSS = """.rev{border-collapse:collapse;font-size:12px;width:100%}.rev th{text-align:left;font-weight:500;color:#60646c;padding:6px 8px;border-bottom:1px solid #e6e8eb;white-space:nowrap}
.rev td{padding:6px 8px;border-bottom:1px solid #eef0f3;white-space:nowrap}.rev td i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.rev .ic{display:flex;align-items:center;gap:10px}.rev .ic svg{width:24px;height:24px;flex:none}.rev .v.ok{color:#30a46c}.rev .v.check{color:#b07d00}.rev .v.fix{color:#e5484d;font-weight:600}"""


def review_page(As, Fs, P, out, title="Icon review"):
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>body{{margin:0;padding:20px;font:13px/1.45 -apple-system,BlinkMacSystemFont,Inter,system-ui,sans-serif;color:#1c2024;background:#fafbfc}}'
            f'h1{{font-size:15px;font-weight:600;margin:0 0 4px}}p{{color:#60646c;margin:0 0 14px}}.wrap{{overflow:auto;background:#fff;border:1px solid #e6e8eb;border-radius:12px}}{REVIEW_CSS}</style></head><body>'
            f'<h1>{html.escape(title)}</h1><p>{html.escape(P.get("name", ""))} · {P["grid"]:g}px grid · stroke {P["stroke"]:g}. '
            'Each column is one rule area; hover a cell for the finding. Rule IDs are on the rule card.</p>'
            f'<div class="wrap">{review_table(As, Fs, "html")}</div></body></html>')
    open(out, "w").write(page)


STUDIO_CSS = """*{box-sizing:border-box}body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,Inter,system-ui,sans-serif;color:#1c2024;background:#fafbfc}
header{position:sticky;top:0;z-index:2;display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:12px 20px;background:rgba(250,251,252,.94);backdrop-filter:blur(8px);border-bottom:1px solid #e6e8eb}
h1{font-size:15px;font-weight:600;margin:0;margin-right:auto}h1 span{font-weight:400;color:#60646c;margin-left:8px}
.seg{display:inline-flex;border:1px solid #d9dce1;border-radius:8px;overflow:hidden;background:#fff}
.seg button,.tog,.btn{font:inherit;border:0;background:#fff;padding:5px 11px;cursor:pointer;color:#1c2024}
.seg button+button{border-left:1px solid #d9dce1}.seg button[aria-pressed=true]{background:#1c2024;color:#fff}
.tog{border:1px solid #d9dce1;border-radius:8px;display:inline-flex;align-items:center;gap:7px}.tog i{width:26px;height:15px;border-radius:8px;background:#c9cdd3;position:relative;transition:background .15s}
.tog i::after{content:"";position:absolute;left:2px;top:2px;width:11px;height:11px;border-radius:50%;background:#fff;transition:left .15s}
.tog[aria-pressed=true] i{background:#2f6bff}.tog[aria-pressed=true] i::after{left:13px}
.btn{border:1px solid #d9dce1;border-radius:8px}.btn.primary{background:#1c2024;color:#fff;border-color:#1c2024}
#st{color:#60646c;font-size:12px;width:100%}
.legend{display:none;flex-wrap:wrap;gap:4px 14px;padding:10px 20px 0;color:#60646c;font-size:12px}.legend span{display:inline-flex;align-items:center;gap:5px}body.x .legend{display:flex}
.sw{width:14px;height:3px;border-radius:2px;display:inline-block}.d{width:8px;height:8px;border-radius:50%;display:inline-block}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--card,240px),1fr));gap:12px;padding:16px 20px 60px}
body.k4 main,body.x main{--card:340px}
.card{background:#fff;border:1px solid #e6e8eb;border-radius:12px;padding:12px;display:flex;flex-direction:column;gap:10px}
.card.good{border-color:#30a46c;box-shadow:0 0 0 1px #30a46c}.card.bad{border-color:#e5484d;box-shadow:0 0 0 1px #e5484d}
.top{display:flex;align-items:center;gap:8px;min-height:22px}.nm{font-weight:600;margin-right:auto;overflow-wrap:anywhere}
.rid{font-size:11px;border-radius:6px;padding:0 6px;background:#f1f3f5;color:#60646c}.rid.error{background:#ffe5e5;color:#c4272e}.rid.warn{background:#fff3d6;color:#8a5a00}
.pair{display:flex;align-items:center;justify-content:center;gap:10px;min-height:80px}.pair .ar{color:#8b8d98}
.side{display:flex;flex-direction:column;align-items:center;gap:4px}.side small{color:#8b8d98;font-size:11px}
.box{display:grid;place-items:center;border-radius:8px;padding:10px;color:#1c2024;background:#fff;outline:1px solid #eef0f3}
.box svg{display:block;width:calc(var(--g)*var(--k)*1px);height:auto}
body.dark .box{background:#1c2024;color:#eceef0;outline-color:#2c3036}
.xr{display:none;width:100%}.xr svg{display:block;width:100%;height:auto}body.x .clean{display:none}body.x .xr{display:block}body.x .box{padding:4px;background:#fff;color:#1c2024}
body.x .pair{align-items:stretch}body.x .side{flex:1}
.btns{display:flex;gap:6px}.btns button{flex:1;font:inherit;border:1px solid #d9dce1;background:#fff;border-radius:8px;padding:6px;cursor:pointer}
.btns .g.on{background:#30a46c;border-color:#30a46c;color:#fff}.btns .b.on{background:#e5484d;border-color:#e5484d;color:#fff}
textarea{font:inherit;width:100%;min-height:52px;border:1px solid #d9dce1;border-radius:8px;padding:6px 8px;resize:vertical}
.stale{font-size:11px;color:#8a5a00;background:#fff3d6;border-radius:6px;padding:2px 6px;display:none}.card.isstale .stale{display:block}
.find{font-size:12px;color:#60646c;margin:0;padding:0;list-style:none}.find li{display:flex;gap:6px}.find i{flex:none;width:7px;height:7px;border-radius:50%;margin-top:6px}
.hide{display:none!important}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}"""

STUDIO_JS = r"""
const D=/*DATA*/{}, B=document.body, main=document.querySelector('main'), st=document.getElementById('st');
const LS='icon-studio-'+D.session; let FB={}; try{FB=JSON.parse(localStorage.getItem(LS)||'{}')}catch(e){}
let db=null;
const pref=(k,v)=>{try{v===undefined?0:localStorage.setItem('icon-studio-pref-'+k,v);return localStorage.getItem('icon-studio-pref-'+k)}catch(e){return null}};
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function box(svg,cls){const b=el('div','box '+(cls||''));b.innerHTML=svg;return b}  // our own generated SVG
function side(it,which,label){
  const s=el('div','side');const raw=which==='old'?it.old:it.svg, xr=which==='old'?it.old_xray:it.xray;
  const b=box('<span class="clean">'+raw+'</span><span class="xr">'+(xr||raw)+'</span>');b.style.setProperty('--g',it.grid);s.appendChild(b);
  if(label)s.appendChild(el('small',null,label));return s}
const cards={};
for(const it of D.icons){
  const c=el('div','card');c.dataset.name=it.name;cards[it.name]=c;
  const top=el('div','top');top.appendChild(el('span','nm',it.name));
  for(const f of it.rules)top.appendChild(Object.assign(el('span','rid '+f.level,f.rule),{title:f.text}));
  c.appendChild(top);
  const p=el('div','pair');
  if(it.old){p.appendChild(side(it,'old','before'));p.appendChild(el('span','ar','→'));p.appendChild(side(it,'new','after'))}
  else p.appendChild(side(it,'new',''));
  c.appendChild(p);
  if(it.findings.length){const ul=el('ul','find');for(const f of it.findings){const li=el('li');li.appendChild(Object.assign(el('i'),{style:'background:'+({error:'#e5484d',warn:'#f5a623',note:'#8b8d98'}[f.level])}));li.appendChild(el('span',null,f.rule+' · '+f.text));ul.appendChild(li)}ul.classList.add('fl');c.appendChild(ul)}
  c.appendChild(el('div','stale','Redrawn since your vote: look again'));
  const bt=el('div','btns');const g=el('button','g',it.old?'Better':'Good'),b=el('button','b',it.old?'Worse':'Bad');bt.append(g,b);c.appendChild(bt);
  const t=document.createElement('textarea');t.placeholder='Comment for the agent (optional)';c.appendChild(t);
  g.onclick=()=>vote(it,FB[it.name]?.verdict==='good'&&!stale(it)?null:'good');b.onclick=()=>vote(it,FB[it.name]?.verdict==='bad'&&!stale(it)?null:'bad');
  let tm;t.oninput=()=>{clearTimeout(tm);tm=setTimeout(()=>vote(it,stale(it)?null:(FB[it.name]?.verdict||null)),600)};
  c._g=g;c._b=b;c._t=t;main.appendChild(c);
}
function stale(it){const v=FB[it.name];return !!(v&&v.hash&&v.hash!==it.hash&&v.verdict)}
function paint(){
  let ng=0,nb=0;
  for(const it of D.icons){const c=cards[it.name],v=FB[it.name]||{},s=stale(it),vd=s?null:v.verdict;
    c.classList.toggle('good',vd==='good');c.classList.toggle('bad',vd==='bad');c.classList.toggle('isstale',s);
    c._g.classList.toggle('on',vd==='good');c._b.classList.toggle('on',vd==='bad');
    if(document.activeElement!==c._t&&typeof v.note==='string')c._t.value=v.note;
    if(vd==='good')ng++;if(vd==='bad')nb++;}
  document.getElementById('tally').textContent=D.icons.length+' icons · '+ng+' good · '+nb+' bad · '+(D.icons.length-ng-nb)+' open';
  filt(pref('f')||'all',true)}
async function vote(it,verdict){
  const note=cards[it.name]._t.value;
  FB[it.name]={verdict:verdict||null,note:note||'',hash:it.hash,at:Date.now()};
  try{localStorage.setItem(LS,JSON.stringify(FB))}catch(e){}
  paint();
  if(!db){st.textContent='Saved in this browser. Use Export feedback to send it to the agent.';return}
  try{await db.doc('studio/'+D.session+'__'+it.name).set({name:it.name,session:D.session,verdict:verdict||null,note:note||'',hash:it.hash,at:Date.now()});st.textContent='Saved for the agent'}
  catch(e){st.textContent='Not saved for the agent ('+(e&&e.message||'error')+'). It is kept here: use Export feedback.'}}
function seg(id,key,vals,apply){const s=document.getElementById(id);s.querySelectorAll('button').forEach(b=>b.onclick=()=>{apply(b.dataset.v);pref(key,b.dataset.v);s.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b))});
  const v=pref(key)||vals;const b=s.querySelector('[data-v="'+v+'"]')||s.querySelector('button');b.click()}
function tog(id,key,cls){const b=document.getElementById(id);const set=on=>{B.classList.toggle(cls,on);b.setAttribute('aria-pressed',on);pref(key,on?1:0)};b.onclick=()=>set(!B.classList.contains(cls));set(pref(key)==='1')}
seg('size','k','2',v=>{main.style.setProperty('--k',v);B.classList.toggle('k4',v==='4')});
function filt(v,quiet){for(const it of D.icons){const c=cards[it.name],vd=stale(it)?null:FB[it.name]?.verdict;
  c.classList.toggle('hide',v==='open'?!!vd:v==='bad'?vd!=='bad':v==='flagged'?!it.findings.some(f=>f.level!=='note'):false)}}
seg('filter','f','all',v=>filt(v));
tog('xt','x','x');tog('dt','d','dark');
document.getElementById('ex').onclick=()=>{
  const out={session:D.session,title:D.title,style:D.style,exported:new Date().toISOString(),
    feedback:D.icons.map(it=>({name:it.name,verdict:stale(it)?null:(FB[it.name]?.verdict||null),note:FB[it.name]?.note||'',stale:stale(it),hash:it.hash,rework:!!it.old}))};
  const txt=JSON.stringify(out,null,1);
  try{navigator.clipboard.writeText(txt).catch(()=>{})}catch(e){}
  const name='feedback-'+D.session+'.json';
  (async()=>{let dl=null;try{if(window.claude&&window.claude.use)dl=await claude.use('downloads')}catch(e){}
    if(dl){try{await dl.save({filename:name,data:txt});st.textContent='Feedback copied and saved. Paste it or attach the file in the chat.'}catch(e){st.textContent='Feedback copied to the clipboard. Paste it in the chat.'}return}
    const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:'application/json'}));a.download=name;a.click();
    st.textContent='Feedback copied and downloaded. Paste it or attach the file in the chat.'})()};
paint();
(async()=>{try{
  if(!(window.claude&&window.claude.use)){st.textContent='Votes are kept in this browser. Export feedback sends them to the agent.';return}
  db=await claude.use('db');if(!db){st.textContent='Sign in to save votes for the agent; until then they stay in this browser.';return}
  db.collection('studio').onSnapshot(snap=>{for(const d of snap.docs){const v=d.data();if(v.session!==D.session)continue;FB[v.name]={verdict:v.verdict||null,note:v.note||'',hash:v.hash,at:v.at}}
    try{localStorage.setItem(LS,JSON.stringify(FB))}catch(e){}st.textContent='Votes are saved for the agent';paint()},()=>{st.textContent='Could not load saved votes; new ones are kept here.'})
}catch(e){st.textContent='Votes are kept in this browser. Export feedback sends them to the agent.'}})();
"""


def studio(As, Fs, P, out, card_fn, legend, befores=None, title="Icon studio", session=None):
    """befores: {name: (A_old, F_old)} for reworked icons. card_fn(A, F, K) fills A["_svg"] (the x-ray)."""
    befores = befores or {}
    icons = []
    for A, F in zip(As, Fs):
        card_fn(A, F, K=P.get("keylines"))
        fl = [{"level": l, "code": c, "rule": RULE.get(c, c), "text": t} for l, c, t in F if l in LEVELS]
        rules = []
        for f in fl:
            if f["level"] in ("error", "warn") and not any(r["rule"] == f["rule"] for r in rules):
                rules.append({"rule": f["rule"], "level": f["level"], "text": f["text"]})
        it = {"name": A["name"], "grid": A["grid"], "svg": _strip(A["raw"]), "xray": A.get("_svg", ""),
              "hash": hashlib.sha1(A["raw"].encode()).hexdigest()[:12], "findings": fl, "rules": rules}
        if A["name"] in befores:
            Ao, Fo = befores[A["name"]]
            card_fn(Ao, Fo, K=P.get("keylines"))
            it["old"], it["old_xray"] = _strip(Ao["raw"]), Ao.get("_svg", "")
        icons.append(it)
    session = session or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    data = {"session": session, "title": title, "style": f'{P.get("name", "")} · {P["grid"]:g}px · stroke {P["stroke"]:g}', "icons": icons}
    n_re = sum(1 for i in icons if "old" in i)
    meta = ("Icon studio: the designer judges a set of icons. Each card shows the icon (and the old version when it is a rework), "
            "with Good/Bad or Better/Worse and a comment. Votes are saved for Claude in the artifact database, collection 'studio', "
            f"document id '{session}__<icon name>', fields verdict (good|bad|null), note, hash (of the judged icon), at.")
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<meta name="claude:search" content="{html.escape(meta)}"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{STUDIO_CSS}</style></head><body><header><h1>{html.escape(title)}<span id="tally"></span></h1>'
            '<span class="seg" id="size" aria-label="Size"><button data-v="1">1×</button><button data-v="2">2×</button><button data-v="4">4×</button></span>'
            '<span class="seg" id="filter" aria-label="Show"><button data-v="all">All</button><button data-v="open">Open</button><button data-v="bad">Bad</button><button data-v="flagged">Flagged</button></span>'
            '<button class="tog" id="dt" aria-pressed="false"><i></i>Dark</button><button class="tog" id="xt" aria-pressed="false"><i></i>X-ray</button>'
            '<button class="btn primary" id="ex">Export feedback</button>'
            f'<div id="st"></div></header>{legend}'
            f'<main style="--k:2"></main><script>{STUDIO_JS.replace("/*DATA*/{}", json.dumps(data).replace("<", "\\u003c"))}</script></body></html>')
    import os
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w").write(page)
    return session, len(icons), n_re


def feedback_summary(path):
    """Read an exported studio feedback file and print what the designer said, worst first."""
    d = json.load(open(path))
    fb = d.get("feedback", [])
    order = {"bad": 0, None: 1, "good": 2}
    lines = [f'Studio feedback: {d.get("title", "")} ({d.get("session", "")}), exported {d.get("exported", "")}', ""]
    for x in sorted(fb, key=lambda x: (order.get(x.get("verdict"), 1), x["name"])):
        v = x.get("verdict") or ("stale" if x.get("stale") else "open")
        word = {"good": "better" if x.get("rework") else "good", "bad": "worse" if x.get("rework") else "bad"}.get(v, v)
        lines.append(f'- {x["name"]}: {word}' + (f' — "{x["note"]}"' if x.get("note") else ""))
    n = {k: sum(1 for x in fb if x.get("verdict") == k) for k in ("good", "bad")}
    lines += ["", f'{len(fb)} icons: {n["good"]} good, {n["bad"]} bad, {len(fb) - n["good"] - n["bad"]} open.']
    return "\n".join(lines)

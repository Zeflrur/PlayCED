#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Card Table, stage 2: a local page that shows the task cards as stacks.

  python3 tools/card_table.py serve [--no-browser]

Everything is read from git and the files in tasks/; the page cannot edit a card. The only things it does are build a
card's bundle folder (the same as `card_table.py bundle`) and open that folder. It listens on 127.0.0.1 only.
"""
import http.server
import json
import os
import re
import subprocess
import sys
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import card_table as ct  # noqa: E402

ROLES = {"claude": "strong reasoning: design, the engine, hard bugs", "gemini": "long documents and wide reviews",
         "local": "small isolated jobs, run slowly and patiently", "maintainer": "you"}
CARD_ID = re.compile(r"^T-\d{4}$")


def goal_of(text):
    match = re.search(r"^Goal:\s*(.+)$", text, re.M)
    return match.group(1).strip() if match else ""


def state(root=ROOT):
    def pub(card, status):
        f = card["fields"]
        return {"id": card["id"], "title": card["title"], "owner": f.get("Owner", "?"), "status": status,
                "goal": goal_of(card["text"]), "files": [p.strip() for p in f.get("Files", "").split(",") if p.strip()],
                "tests": f.get("Tests", ""), "done": f.get("Done when", ""), "docs": f.get("Docs", ""),
                "role": ROLES.get(f.get("Owner", ""), "")}
    cards = [pub(c, "open") for c in ct.cards(root)] + [pub(c, "done") for c in ct.cards(root, "done")]
    log = ct.git(root, "log", "--oneline", "-5").strip().splitlines()
    return {"version": ct.version(root), "cards": cards, "meter": ct.meter(root),
            "issues": [{"id": n, "title": t} for n, t in ct.known_issues(root)], "commits": log}


def local_ok(headers):
    host = headers.get("Host") or ""
    if host.rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
        return False                      # a page on another site, or a rebound name
    origin = headers.get("Origin")
    return origin is None or origin == "http://" + host


def make_handler(root, bundle_root):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, body, kind="application/json; charset=utf-8", code=200):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def guarded(self):
            if not local_ok(self.headers):
                self.send({"error": "same-machine requests only"}, code=403)
                return False
            return True

        def do_GET(self):
            if not self.guarded():
                return
            if self.path == "/":
                return self.send(PAGE.encode("utf-8"), "text/html; charset=utf-8")
            if self.path == "/api/state":
                return self.send(state(root))
            match = re.fullmatch(r"/api/bundle/(T-\d{4})", self.path)
            if match:
                try:
                    result = ct.bundle(match.group(1), root, bundle_root)
                except SystemExit as exc:
                    return self.send({"error": str(exc)}, code=404)
                with open(os.path.join(result["folder"], "PROMPT.md"), encoding="utf-8") as f:
                    result["prompt"] = f.read()
                result["shown"] = "bundles/" + os.path.basename(result["folder"])    # not the full path on this machine
                return self.send(result)
            self.send({"error": "not found"}, code=404)

        def do_POST(self):
            if not self.guarded():
                return
            match = re.fullmatch(r"/api/open/(T-\d{4})", self.path)
            if not match:
                return self.send({"error": "not found"}, code=404)
            folder = next((os.path.join(bundle_root, d) for d in sorted(os.listdir(bundle_root))
                           if d.startswith(match.group(1) + "-")), None) if os.path.isdir(bundle_root) else None
            if not folder:
                return self.send({"error": "prepare the bundle first"}, code=404)
            if not os.environ.get("FDIP_NO_BROWSER"):
                ct.open_folder(folder)
            self.send({"ok": True})
    return Handler


def serve(argv, root=ROOT):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), make_handler(root, os.path.join(root, "bundles")))
    url = "http://127.0.0.1:%d" % server.server_address[1]
    print("Card Table at " + url, flush=True)
    if "--no-browser" not in argv and not os.environ.get("FDIP_NO_BROWSER"):
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Card Table</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#f6f4f0;--fg:#1d1b19;--mut:#6a645d;--card:#fff;--line:#d9d2c8;--acc:#2a6f4f;--bad:#b3261e;--warn:#b26a00}
@media (prefers-color-scheme:dark){:root{--bg:#16171a;--fg:#ece9e4;--mut:#9d978f;--card:#222428;--line:#3a3d44;--acc:#59c08c;--bad:#ff8a80;--warn:#ffc266}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.4 system-ui,sans-serif;display:grid;grid-template-columns:260px 1fr;min-height:100vh}
@media (max-width:760px){body{grid-template-columns:1fr}}
aside{padding:14px;border-right:1px solid var(--line)}main{padding:14px;display:grid;gap:14px;grid-template-columns:1fr minmax(0,330px);align-items:start}
@media (max-width:1000px){main{grid-template-columns:1fr}}
h1{font-size:1.1rem;margin:0 0 8px}h2{font-size:.9rem;margin:14px 0 6px;color:var(--mut);text-transform:uppercase;letter-spacing:.05em}
.bar{height:10px;background:var(--line);border-radius:6px;overflow:hidden}.bar i{display:block;height:100%;background:var(--acc)}.bar.bad i{background:var(--bad)}
small,.m{color:var(--mut)}ul{padding-left:18px;margin:4px 0}
.stacks{display:flex;gap:16px;flex-wrap:wrap}.stack{min-width:210px;flex:1}
.stack h3{margin:0 0 8px;font-size:.95rem}
.deck{display:flex;flex-direction:column}
.card{all:unset;display:block;box-sizing:border-box;cursor:pointer;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;margin-top:-34px;box-shadow:0 1px 3px rgba(0,0,0,.18);min-height:78px}
.card:first-child{margin-top:0}.card:focus-visible,.card.sel{outline:3px solid var(--acc)}
.card b{display:block}.card .m{font-size:.8rem}
.played{margin-top:10px;font-size:.85rem;color:var(--mut)}
#detail{position:sticky;top:12px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
#detail pre{white-space:pre-wrap;max-height:220px;overflow:auto;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:8px;font-size:12px}
button.act{font:inherit;padding:6px 10px;border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:6px;cursor:pointer;margin-right:6px}
a{color:var(--acc)}
.tag{display:inline-block;border:1px solid var(--line);border-radius:10px;padding:0 8px;font-size:.75rem;margin-left:4px}
</style></head><body>
<aside><h1>Card Table</h1><div class="m" id="ver"></div>
<h2>Project</h2><div class="bar"><i id="pAll"></i></div><small id="tAll"></small>
<h2>Stacks</h2><div id="pStacks"></div>
<h2>Audit meter</h2><div class="bar" id="mBar"><i id="mFill"></i></div><small id="mText"></small>
<h2>Open known issues</h2><div id="kis"></div>
<h2>Recent commits</h2><ul id="log" class="m"></ul></aside>
<main><section><div class="stacks" id="stacks"></div></section>
<section id="detail"><span class="m">Choose a card to turn it over.</span></section></main>
<script>
const $=id=>document.getElementById(id), esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let S=null, sel=null;
async function load(){S=await (await fetch("/api/state")).json(); draw()}
function draw(){
 const open=S.cards.filter(c=>c.status==="open"), done=S.cards.filter(c=>c.status==="done"), tot=S.cards.length||1;
 $("ver").textContent="Version "+S.version; $("pAll").style.width=(100*done.length/tot)+"%"; $("tAll").textContent=done.length+" of "+S.cards.length+" cards played";
 const owners=[...new Set(S.cards.map(c=>c.owner))];
 $("pStacks").innerHTML=owners.map(o=>{const a=S.cards.filter(c=>c.owner===o),d=a.filter(c=>c.status==="done").length;
  return "<div>"+esc(o)+" <small>"+d+" of "+a.length+"</small><div class='bar'><i style='width:"+(100*d/a.length)+"%'></i></div></div>"}).join("");
 const m=S.meter; $("mFill").style.width=Math.min(100,100*m.points/m.threshold)+"%"; $("mBar").className="bar"+(m.points>=m.threshold?" bad":"");
 $("mText").textContent=m.points+" of "+m.threshold+" risk points over "+m.commits+" commits, "+m.since+(m.points>=m.threshold?". Audit recommended.":".");
 $("kis").innerHTML=S.issues.length?"<ul>"+S.issues.map(k=>"<li>"+esc(k.id)+" "+esc(k.title)+"</li>").join("")+"</ul>":"<small>none</small>";
 $("log").innerHTML=S.commits.map(l=>"<li>"+esc(l)+"</li>").join("");
 $("stacks").innerHTML=owners.map(o=>{const op=open.filter(c=>c.owner===o), dn=done.filter(c=>c.owner===o);
  return "<div class='stack'><h3>"+esc(o)+" <small>"+op.length+" open</small></h3><div class='deck'>"+
   (op.map(c=>"<button class='card"+(sel===c.id?" sel":"")+"' data-id='"+c.id+"'><b>"+esc(c.title)+"</b><span class='m'>"+c.id+" - "+c.files.length+" files</span></button>").join("")||"<small>No open cards</small>")+
   "</div><div class='played'>Played: "+(dn.map(c=>"<a href='#' data-id='"+c.id+"'>"+c.id+"</a>").join(", ")||"none")+"</div></div>"}).join("");
 document.querySelectorAll("[data-id]").forEach(e=>e.onclick=ev=>{ev.preventDefault();sel=e.dataset.id;draw();flip()});
}
function flip(){
 const c=S.cards.find(x=>x.id===sel); if(!c)return;
 $("detail").innerHTML="<h1>"+esc(c.title)+"</h1><span class='tag'>"+c.id+"</span><span class='tag'>"+c.status+"</span><span class='tag'>"+esc(c.owner)+"</span>"+
  "<p>"+esc(c.goal)+"</p><p class='m'>Suits: "+esc(c.role)+"</p><b>Files it may change</b><ul>"+c.files.map(f=>"<li>"+esc(f)+"</li>").join("")+"</ul>"+
  "<b>Tests</b> <span class='m'>"+esc(c.tests)+"</span><br><b>Done when</b> <span class='m'>"+esc(c.done)+"</span>"+(c.docs?"<br><b>Docs</b> <span class='m'>"+esc(c.docs)+"</span>":"")+
  (c.status==="open"?"<p><button class='act' id='prep'>Prepare bundle</button></p><div id='out'></div>":"<p class='m'>This card is in the played pile.</p>");
 if(c.status==="open")$("prep").onclick=async()=>{const r=await fetch("/api/bundle/"+c.id), b=await r.json(); if(!r.ok){$("out").textContent=b.error;return}
  $("out").innerHTML="<p class='m'>About "+b.tokens+" tokens in. Folder: "+esc(b.shown)+(b.missing.length?"<br><b>Not found:</b> "+esc(b.missing.join(", ")):"")+"</p>"+
   "<button class='act' id='cp'>Copy prompt</button><button class='act' id='op'>Open folder</button><pre id='pr'>"+esc(b.prompt)+"</pre>";
  $("cp").onclick=async()=>{try{await navigator.clipboard.writeText(b.prompt);$("cp").textContent="Copied"}catch(e){const r=document.createRange();r.selectNodeContents($("pr"));getSelection().removeAllRanges();getSelection().addRange(r);$("cp").textContent="Selected: copy it now"}};
  $("op").onclick=async()=>{const x=await fetch("/api/open/"+c.id,{method:"POST"});$("op").textContent=x.ok?"Opened":"Could not open"}};
}
load();
</script></body></html>
"""

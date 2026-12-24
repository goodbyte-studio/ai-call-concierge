"""Ephemeral, consent-first internet call room. No audio recording or AI speech."""
import argparse
import hmac
import json
import os
import secrets
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent / "static"
TTL = 20 * 60
MAX_ROOMS = 32
MAX_EVENTS = 512
MAX_BODY = 32_768
LOCK = threading.RLock()
ROOMS = {}
ADMIN = os.environ.get("CONCIERGE_ADMIN_TOKEN", "")
LLM_URL = os.environ.get("CONCIERGE_LLM_URL", "")
LLM_KEY = os.environ.get("CONCIERGE_LLM_KEY", "")
LLM_MODEL = os.environ.get("CONCIERGE_LLM_MODEL", "")

class Problem(Exception):
    def __init__(self, status, msg):
        self.status, self.msg = status, msg

def same(a,b):
    return isinstance(a,str) and isinstance(b,str) and bool(a) and bool(b) and hmac.compare_digest(a,b)

def clean():
    for key, room in list(ROOMS.items()):
        if time.monotonic() - room["created"] > TTL:
            del ROOMS[key]

def make_room(admin, enable):
    if not same(admin, ADMIN): raise Problem(403, "Owner access required")
    with LOCK:
        clean()
        if len(ROOMS) >= MAX_ROOMS: raise Problem(429, "Room limit reached")
        rid = secrets.token_urlsafe(12)
        owner, caller = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        ROOMS[rid] = dict(owner=owner, caller=caller, created=time.monotonic(),
                          enabled=enable is True and bool(LLM_URL and LLM_MODEL),
                          phase="waiting", revision=0, events=[], busy=False, joined=False)
        return dict(room=rid, owner=owner, caller=caller, ai_enabled=ROOMS[rid]["enabled"])

def auth(rid, token):
    clean()
    room = ROOMS.get(rid)
    if room:
        for role in ("owner","caller"):
            if same(token,room[role]): return room,role
    raise Problem(404,"Room unavailable")

def event(room, kind, role, data, dest="both"):
    if len(room["events"]) >= MAX_EVENTS:
        room["phase"]="ended"; room["revision"]+=1
        raise Problem(409,"Room event limit reached. Open a new room.")
    room["events"].append(dict(id=len(room["events"])+1, kind=kind, role=role, data=data, dest=dest))

def snapshot(r,role,after=0):
    return dict(role=role, phase=r["phase"], revision=r["revision"],
                ai_enabled=r["enabled"], events=[e for e in r["events"] if e["id"]>after and e["dest"] in ("both",role)],
                cursor=len(r["events"]))

def transition(r,role,phase):
    if r["phase"] != phase:
        r["phase"]=phase; r["revision"]+=1
        event(r,"state",role,phase)

def operation(rid,token,p):
    action=p.get("action")
    with LOCK:
        r,role=auth(rid,token)
        if r["phase"]=="ended": raise Problem(409,"Call ended")
        if action=="join" and role=="caller" and not r["joined"] and r["phase"] in ("waiting","human"):
            r["joined"]=True
            if r["phase"]=="waiting": transition(r,role,"disclosure" if r["enabled"] else "human")
        elif action=="consent" and role=="caller" and r["phase"]=="disclosure":
            if type(p.get("granted")) is not bool: raise Problem(400,"Explicit choice required")
            transition(r,role,"concierge" if p["granted"] else "human")
        elif action=="takeover":
            transition(r,role,"human")
        elif action=="end":
            transition(r,role,"ended")
        elif action=="signal" and r["phase"]=="human":
            # Signal only peer-to-peer; never invoke the language model on SDP or ICE.
            kind=p.get("kind"); data=p.get("data")
            if kind not in ("offer","answer","ice","ready") or not isinstance(data,dict):
                raise Problem(400,"Invalid signal")
            event(r,kind,role,data,"caller" if role=="owner" else "owner")
        elif action=="message" and role=="caller" and r["phase"]=="concierge":
            msg=p.get("text","")
            if not isinstance(msg,str) or not 1<=len(msg.strip())<=500: raise Problem(400,"Message must be 1–500 characters")
            if r["busy"]: raise Problem(409,"Wait for the current reply")
            r["busy"]=True; rev=r["revision"]
            event(r,"chat","caller",msg.strip())
            history=[{"role":"assistant" if e["role"]=="ai" else "user","content":e["data"]}
                     for e in r["events"] if e["kind"]=="chat"][-12:]
        else: raise Problem(409,"Action not available in this state")
        if action!="message": return snapshot(r,role,len(r["events"]))
    # Network request outside room lock; takeover can happen immediately.
    try:
        reply = get_reply(history)
    except Exception:
        reply = None
    with LOCK:
        if ROOMS.get(rid) is not r: raise Problem(404,"Room expired")
        r["busy"]=False
        if r["phase"]=="concierge" and r["revision"]==rev:
            if reply:
                event(r,"chat","ai",reply)
            else:
                event(r,"notice","system","Assistant unavailable. Switching to human conversation.")
                transition(r,"system","human")
        return snapshot(r,role,0)

def get_reply(history):
    # Operator chooses and authorizes a compatible text API. Never collect provider passwords.
    if not LLM_URL or not LLM_MODEL: return None
    parts=urlsplit(LLM_URL)
    if parts.scheme!="https" and not(parts.scheme=="http" and parts.hostname in ("127.0.0.1","localhost","::1")):
        raise ValueError("Trusted HTTPS or local gateway required")
    payload=dict(model=LLM_MODEL,max_tokens=100,messages=[
        {"role":"system","content":"You are a disclosed AI assistant in a waiting room. Reply warmly and briefly, say the owner will join when available, never pretend to be the owner, never ask for secrets or personal data, never make promises, transactions, or calls. If urgent, suggest contacting the relevant emergency service directly."},*history])
    header={"Content-Type":"application/json"}
    if LLM_KEY: header["Authorization"]="Bearer "+LLM_KEY
    # Disable redirects to prevent forwarding authorization elsewhere.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    op=urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request(LLM_URL,data=json.dumps(payload).encode(),headers=header,method="POST")
    with op.open(req, timeout=8) as f:
        result=json.loads(f.read(65536))
    reply=result["choices"][0]["message"]["content"]
    return reply.strip()[:800] if isinstance(reply,str) else None

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_): pass  # no URLs, bearer tokens, IPs or conversation logs
    def send(self,status,data,content_type="application/json"):
        body=json.dumps(data).encode() if content_type=="application/json" else data
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Permissions-Policy","microphone=(self), camera=()")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)
    def token(self):
        return self.headers.get("Authorization","").removeprefix("Bearer ")
    def do_GET(self):
        path=urlsplit(self.path).path
        assets={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8")}
        if path in assets:
            fn,typ=assets[path];self.send(200,(ROOT/fn).read_bytes(),typ);return
        self.send(404,{"error":"Not found"})
    def do_POST(self):
        try:
            if self.headers.get("Content-Type","").split(";")[0]!="application/json": raise Problem(415,"JSON required")
            length=int(self.headers.get("Content-Length","0"))
            if not 1<=length<=MAX_BODY: raise Problem(413,"Invalid body size")
            p=json.loads(self.rfile.read(length))
            if not isinstance(p,dict): raise Problem(400,"Object required")
            path=urlsplit(self.path).path
            if path=="/api/room": out=make_room(self.token(),p.get("enable_ai"))
            elif path=="/api/poll":
                after=p.get("after",0)
                if type(after) is not int or after<0: raise Problem(400,"Invalid cursor")
                with LOCK:
                    r,role=auth(p.get("room"),self.token());out=snapshot(r,role,after)
            elif path=="/api/action": out=operation(p.get("room"),self.token(),p)
            else: raise Problem(404,"Not found")
            self.send(200,out)
        except Problem as e:self.send(e.status,{"error":e.msg})
        except (ValueError,TypeError,KeyError): self.send(400,{"error":"Invalid request"})
        except Exception: self.send(500,{"error":"Request failed"})

def main():
    if len(ADMIN)<24: raise SystemExit("Set CONCIERGE_ADMIN_TOKEN to a random secret of at least 24 characters.")
    parser=argparse.ArgumentParser();parser.add_argument("--port",type=int,default=8767)
    args=parser.parse_args()
    print(f"Local bridge: http://127.0.0.1:{args.port} (use trusted HTTPS reverse proxy for remote devices)")
    def expire_rooms():
        while True:
            time.sleep(15)
            with LOCK: clean()
    threading.Thread(target=expire_rooms,daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1",args.port),Handler).serve_forever()

if __name__=="__main__":main()

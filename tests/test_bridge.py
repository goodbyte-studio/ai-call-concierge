import importlib.util
import json
import pathlib
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

spec=importlib.util.spec_from_file_location("bridge",pathlib.Path(__file__).resolve().parents[1]/"server"/"bridge.py")
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)
class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http=ThreadingHTTPServer(("127.0.0.1",0),bridge.Handler)
        cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start()
        cls.url="http://127.0.0.1:"+str(cls.http.server_port)
    @classmethod
    def tearDownClass(cls):cls.http.shutdown();cls.http.server_close()
    def setUp(self):
        bridge.ROOMS.clear();bridge.ADMIN="this-is-a-test-admin-secret-123456"
        bridge.LLM_URL="https://example.invalid/v1/chat/completions";bridge.LLM_MODEL="test-model"
        self.original=bridge.get_reply
        bridge.get_reply=lambda history:"I am a test fixture, not actual generated speech."
    def tearDown(self):bridge.get_reply=self.original
    def api(self,path,p,token=""):
        req=urllib.request.Request(self.url+path,data=json.dumps(p).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
        try:
            with urllib.request.urlopen(req,timeout=10) as f:return f.status,json.load(f)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def make(self,enable=True):
        s,r=self.api("/api/room",{"enable_ai":enable},bridge.ADMIN);self.assertEqual(s,200);return r
    def act(self,r,role,act,**kw):
        return self.api("/api/action",dict(room=r["room"],action=act,**kw),r[role])
    def poll(self,r,role):
        return self.api("/api/poll",dict(room=r["room"],after=0),r[role])[1]
    def test_auth_and_roles(self):
        self.assertEqual(self.api("/api/room",{}, "wrong")[0],403)
        r=self.make()
        self.assertNotEqual(r["owner"],r["caller"])
        self.assertEqual(self.api("/api/poll",{"room":r["room"]},"wrong")[0],404)
        self.assertEqual(self.act(r,"owner","join")[0],409)
        self.assertEqual(self.act(r,"caller","join")[0],200)
        self.assertEqual(self.act(r,"owner","consent",granted=True)[0],409)
    def test_consent_and_takeover(self):
        r=self.make();self.act(r,"caller","join")
        self.assertEqual(self.poll(r,"owner")["phase"],"disclosure")
        self.assertEqual(self.act(r,"caller","message",text="hello")[0],409)
        self.assertEqual(self.act(r,"caller","consent",granted="yes")[0],400)
        self.assertEqual(self.act(r,"caller","consent",granted=True)[0],200)
        self.assertEqual(self.act(r,"caller","message",text="hello")[0],200)
        self.assertEqual([e["role"] for e in self.poll(r,"owner")["events"] if e["kind"]=="chat"],["caller","ai"])
        self.assertEqual(self.act(r,"owner","takeover")[0],200)
        self.assertEqual(self.act(r,"caller","message",text="again")[0],409)
    def test_decline_never_calls_provider(self):
        bridge.get_reply=lambda _:self.fail("Provider invoked without consent")
        r=self.make();self.act(r,"caller","join");self.act(r,"caller","consent",granted=False)
        self.assertEqual(self.poll(r,"owner")["phase"],"human")
        self.assertEqual(self.act(r,"caller","message",text="hello")[0],409)
    def test_voice_signals_are_private_to_peer_and_blocked_before_handoff(self):
        r=self.make();self.act(r,"caller","join")
        self.assertEqual(self.act(r,"owner","signal",kind="offer",data={"sdp":"fixture"})[0],409)
        self.act(r,"owner","takeover")
        self.assertEqual(self.act(r,"owner","signal",kind="offer",data={"sdp":"fixture"})[0],200)
        self.assertFalse(any(e["kind"]=="offer" for e in self.poll(r,"owner")["events"]))
        self.assertTrue(any(e["kind"]=="offer" for e in self.poll(r,"caller")["events"]))
        self.act(r,"caller","end")
        self.assertEqual(self.act(r,"owner","signal",kind="ready",data={})[0],409)
    def test_late_ai_cancelled(self):
        start=threading.Event();finish=threading.Event()
        def slow(h):start.set();finish.wait(3);return "stale"
        bridge.get_reply=slow
        r=self.make();self.act(r,"caller","join");self.act(r,"caller","consent",granted=True)
        t=threading.Thread(target=lambda:self.act(r,"caller","message",text="waiting"));t.start()
        self.assertTrue(start.wait(2));self.act(r,"owner","takeover");finish.set();t.join(3)
        self.assertFalse(any(e["role"]=="ai" for e in self.poll(r,"owner")["events"]))
    def test_owner_takes_over_before_caller_joins(self):
        r=self.make();self.assertEqual(self.act(r,"owner","takeover")[0],200)
        self.assertEqual(self.act(r,"caller","join")[0],200)
        self.assertEqual(self.act(r,"caller","join")[0],409)
        self.assertEqual(self.poll(r,"owner")["phase"],"human")
    def test_gateway_failure_fails_to_human(self):
        def bad(h):raise TimeoutError()
        bridge.get_reply=bad;r=self.make();self.act(r,"caller","join");self.act(r,"caller","consent",granted=True)
        self.act(r,"caller","message",text="hi")
        self.assertEqual(self.poll(r,"owner")["phase"],"human")
    def test_off_by_default_or_missing_gateway(self):
        r=self.make(False);self.act(r,"caller","join");self.assertEqual(self.poll(r,"owner")["phase"],"human")
        bridge.LLM_URL="";r=self.make();self.assertFalse(r["ai_enabled"])
    def test_expiration(self):
        r=self.make();bridge.ROOMS[r["room"]]["created"]=time.monotonic()-bridge.TTL-1
        self.assertEqual(self.api("/api/poll",dict(room=r["room"]),r["owner"])[0],404)
    def test_oversized_message(self):
        r=self.make();self.act(r,"caller","join");self.act(r,"caller","consent",granted=True)
        self.assertEqual(self.act(r,"caller","message",text="x"*501)[0],400)
    def test_real_http_gateway_adapter(self):
        observed={}
        class FakeGateway(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                observed["auth"]=self.headers.get("Authorization")
                observed["body"]=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                answer=json.dumps({"choices":[{"message":{"content":"Fixture reply"}}]}).encode()
                self.send_response(200);self.send_header("Content-Type","application/json");self.end_headers();self.wfile.write(answer)
        endpoint=ThreadingHTTPServer(("127.0.0.1",0),FakeGateway)
        thread=threading.Thread(target=endpoint.serve_forever,daemon=True);thread.start()
        try:
            bridge.LLM_URL="http://127.0.0.1:"+str(endpoint.server_port)+"/v1/chat/completions"
            bridge.LLM_KEY="test-token";bridge.get_reply=self.original
            r=self.make();self.act(r,"caller","join")
            self.assertFalse(observed)
            self.act(r,"caller","consent",granted=True)
            self.act(r,"caller","message",text="Can Om talk?")
            self.assertEqual(observed["auth"],"Bearer test-token")
            self.assertEqual(observed["body"]["model"],"test-model")
            self.assertEqual(observed["body"]["messages"][-1]["content"],"Can Om talk?")
            self.assertTrue(any(e["data"]=="Fixture reply" for e in self.poll(r,"owner")["events"]))
        finally:
            endpoint.shutdown();endpoint.server_close();bridge.LLM_KEY=""
    def test_security_headers(self):
        with urllib.request.urlopen(self.url) as f:
            self.assertEqual(f.headers["Cache-Control"],"no-store")
            self.assertIn("frame-ancestors 'none'",f.headers["Content-Security-Policy"])
            self.assertIn(b"New private room",f.read())
if __name__=="__main__":unittest.main()

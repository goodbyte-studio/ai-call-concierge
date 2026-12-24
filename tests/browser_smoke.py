"""Two client browser test. Uses an existing user-authorized silent WAV fixture only."""
import os,pathlib,subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright, expect
root=pathlib.Path(__file__).resolve().parents[1]
fixture=pathlib.Path(os.environ["CONCIERGE_SILENT_WAV"]).resolve()
assert fixture.is_file()
env=dict(os.environ,CONCIERGE_ADMIN_TOKEN="local-test-admin-token-123456789",CONCIERGE_LLM_URL="",CONCIERGE_LLM_MODEL="")
server=subprocess.Popen([sys.executable,str(root/"server"/"bridge.py"),"--port","18767"],env=env,stdout=subprocess.DEVNULL)
try:
    for _ in range(30):
        try:urllib.request.urlopen("http://127.0.0.1:18767",timeout=1);break
        except OSError:time.sleep(.2)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv("CHROMIUM","/usr/bin/chromium"),headless=True,args=["--no-sandbox","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream","--use-file-for-fake-audio-capture="+str(fixture)])
        a=b.new_context(permissions=["microphone"]);c=b.new_context(permissions=["microphone"])
        owner=a.new_page();caller=c.new_page()
        for name,page in (("owner",owner),("caller",caller)):
            page.on("pageerror",lambda err,label=name:print(label,"page error:",err))
        owner.goto("http://127.0.0.1:18767");owner.locator("#admin").fill(env["CONCIERGE_ADMIN_TOKEN"]);owner.locator("#create").click()
        owner.locator("#link").wait_for();caller.goto(owner.locator("#link").input_value())
        for page in (owner,caller):
            page.locator("#connect").wait_for(timeout=10000)
            page.locator("#connect").click()
        deadline=time.monotonic()+12
        while time.monotonic()<deadline:
            negotiated=[page.evaluate("() => Boolean(pc?.localDescription && pc?.remoteDescription && pc.signalingState==='stable')") for page in (owner,caller)]
            if all(negotiated): break
            time.sleep(.2)
        assert all(negotiated), "SDP offer/answer was not negotiated"
        for page in (owner,caller):
            assert page.locator("#remote").evaluate("(el) => el.srcObject?.getAudioTracks().length") == 1
        if os.environ.get("CONCIERGE_REQUIRE_PEER_CONNECTION")=="1":
            for page in (owner,caller):
                expect(page.locator("#voiceStatus")).to_have_text("Peer connection: connected",timeout=15000)
        else:
            print("Verified offer/answer and remote audio track; ICE media connectivity not asserted.")
        owner.locator("#mute").click()
        assert owner.locator("#mute").inner_text()=="Unmute microphone"
        owner.locator("#end").click()
        expect(caller.locator("#status")).to_have_text("Room ended",timeout=10000)
        assert caller.locator("#remote").evaluate("(el) => el.srcObject === null")
        print("PASS: two isolated clients joined; negotiated WebRTC session and remote audio track on both; mute; remote end releases media. No speech generated.")
        b.close()
finally:
    server.terminate();server.wait(timeout=5)

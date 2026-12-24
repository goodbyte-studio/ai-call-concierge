"use strict";
const $=id=>document.getElementById(id);
let room="",token="",role="",phase="",cursor=0,pc=null,stream=null,signalQueue=[],polling=false,stopped=false,muted=false,remoteReady=false,offerSent=false;
let consecutiveFailures=0, connectTimer=null;
const show=(id,on)=>$(id).hidden=!on;
const error=m=>$("error").textContent=m||"";
async function api(path,data,secret=token){
 const res=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+secret},body:JSON.stringify(data),cache:"no-store"});
 const out=await res.json();if(!res.ok)throw Error(out.error||"Request failed");return out;
}
const action=(action,more={})=>api("/api/action",{room,action,...more});
function render(s){
 phase=s.phase;role=s.role||role;
 show("setup",false);show("room",true);
 $("role").textContent=role==="owner"?"OWNER / PRIVATE ROOM":"CALLER / PRIVATE ROOM";
 const titles={waiting:"Waiting for your caller",disclosure:"Waiting for consent",concierge:"AI text assistant is waiting",human:"Ready for a human conversation",ended:"Room ended"};
 $("status").textContent=titles[phase];
 $("hint").textContent=phase==="human"?"Both people must connect their microphone to speak. The assistant is no longer involved.":phase==="concierge"?"The caller can exchange text messages while the owner is busy. No AI voice is connected.":"The microphone is off.";
 show("disclosure",phase==="disclosure"&&role==="caller");show("chat",phase==="concierge");
 show("compose",role==="caller");show("send",role==="caller");
 show("takeover",["waiting","disclosure","concierge"].includes(phase));show("voice",phase==="human");show("end",phase!=="ended");
 if(phase==="ended"){stopped=true;closeVoice();token="";show("invite",false);}
}
function addMessage(e){const p=document.createElement("p");p.textContent=(e.role==="ai"?"AI assistant":e.role==="caller"?"Caller":"Notice")+": "+e.data;$("messages").append(p);}
async function poll(){
 if(stopped||polling||!token)return;polling=true;
 try{
 const s=await api("/api/poll",{room,after:cursor});
 render(s);cursor=s.cursor;
 for(const e of s.events){if(e.kind==="chat"||e.kind==="notice")addMessage(e);
 else if(["offer","answer","ice","ready"].includes(e.kind)){signalQueue.push(e);}}
 await consumeSignals();consecutiveFailures=0;error("");
 }catch(e){error(e.message);consecutiveFailures++;if(e.message==="Room unavailable"){stopped=true;closeVoice();}else if(consecutiveFailures>=4&&pc){closeVoice();$("connect").disabled=true;$("voiceStatus").textContent="Connection to room lost. Microphone stopped; create or rejoin a new room.";}}
 finally{polling=false;}
}
async function act(name,data={}){try{await action(name,data);await poll();}catch(e){error(e.message);}}
function start(){show("setup",false);show("room",true);poll();setInterval(poll,750);}
$("create").onclick=async()=>{
 $("create").disabled=true;
 try{const r=await api("/api/room",{enable_ai:$("enable").checked},$("admin").value);$("admin").value="";
 room=r.room;token=r.owner;role="owner";$("link").value=location.origin+"/#"+new URLSearchParams({room,token:r.caller});
 show("invite",true);start();}catch(e){error(e.message);}finally{$("create").disabled=false;}
};
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("link").value);$("copy").textContent="Copied";}catch{ $("link").select();error("Select and copy the link manually."); }};
$("yes").onclick=()=>act("consent",{granted:true});
$("no").onclick=()=>act("consent",{granted:false});
$("takeover").onclick=()=>act("takeover");$("end").onclick=()=>act("end");
$("send").onclick=async()=>{
 const text=$("message").value.trim();if(!text)return;$("send").disabled=true;
 try{await action("message",{text});$("message").value="";await poll();}catch(e){error(e.message);}finally{$("send").disabled=false;}
};
async function signal(kind,data){await action("signal",{kind,data});}
function closeVoice(){if(connectTimer){clearTimeout(connectTimer);connectTimer=null;}if(pc){pc.close();pc=null;}if(stream){stream.getTracks().forEach(t=>t.stop());stream=null;}$("remote").srcObject=null;signalQueue=[];}
async function consumeSignals(){
 if(!pc||phase!=="human")return;
 // SDP before ICE; ICE can arrive before remote SDP, so retain candidates until ready.
 let todo=signalQueue;signalQueue=[];
 for(const e of todo){
  if(e.kind==="ready"){remoteReady=true;continue;}
  if(e.kind==="offer"&&role==="caller"){await pc.setRemoteDescription(e.data);await pc.setLocalDescription(await pc.createAnswer());await signal("answer",pc.localDescription.toJSON());}
  else if(e.kind==="answer"&&role==="owner"){await pc.setRemoteDescription(e.data);}
  else if(e.kind==="ice"){signalQueue.push(e);}
 }
 if(remoteReady&&role==="owner"&&!offerSent){offerSent=true;await pc.setLocalDescription(await pc.createOffer());await signal("offer",pc.localDescription.toJSON());}
 if(pc.remoteDescription){const ice=signalQueue;signalQueue=[];for(const e of ice){if(e.kind==="ice")await pc.addIceCandidate(e.data);else signalQueue.push(e);}}
}
$("connect").onclick=async()=>{
 if(pc||phase!=="human")return;
 $("connect").disabled=true;
 try{
 if(!navigator.mediaDevices||!window.RTCPeerConnection)throw Error("Use a secure HTTPS or localhost browser with WebRTC.");
 stream=await navigator.mediaDevices.getUserMedia({audio:true,video:false});
 if(phase!=="human"){closeVoice();return;}
 pc=new RTCPeerConnection({iceServers:[]}); // private LAN/localhost baseline; TURN deployment is optional future work
 stream.getTracks().forEach(t=>pc.addTrack(t,stream));
 pc.ontrack=e=>{$("remote").srcObject=e.streams[0];$("remote").play().catch(()=>{});};
 pc.onicecandidate=e=>{if(e.candidate&&phase==="human")signal("ice",e.candidate.toJSON()).catch(x=>error(x.message));};
 pc.onconnectionstatechange=()=>{if(!pc)return;const state=pc.connectionState;$("voiceStatus").textContent="Peer connection: "+state;if(state==="connected"&&connectTimer){clearTimeout(connectTimer);connectTimer=null;}if(state==="failed"){closeVoice();$("voiceStatus").textContent="Peer connection failed. Microphone stopped.";error("The peers may need a relay server. Start a new room to retry.");}};
 $("mute").disabled=false;$("voiceStatus").textContent="Microphone enabled. Waiting for the other person.";
 await signal("ready",{});await consumeSignals();await poll();
 connectTimer=setTimeout(()=>{if(pc&&pc.connectionState!=="connected"){closeVoice();$("voiceStatus").textContent="Connection timed out. Microphone stopped.";error("Direct peer connection is unavailable. A compatible network or relay is required.");}},20000);
 }catch(e){closeVoice();$("connect").disabled=false;error(e.message);}
};
$("mute").onclick=()=>{if(!stream)return;muted=!muted;stream.getAudioTracks().forEach(t=>t.enabled=!muted);$("mute").textContent=muted?"Unmute microphone":"Mute microphone";};
window.addEventListener("pagehide",closeVoice);
const invitation=new URLSearchParams(location.hash.slice(1));
if(invitation.has("room")&&invitation.has("token")){room=invitation.get("room");token=invitation.get("token");role="caller";history.replaceState(null,"",location.pathname);action("join").then(start).catch(e=>{error(e.message);});}

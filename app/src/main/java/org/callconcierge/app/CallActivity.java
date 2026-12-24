package org.callconcierge.app;
import android.app.Activity;
import android.os.Bundle;
import android.telecom.Call;
import android.telecom.CallAudioState;
import android.telecom.VideoProfile;
import android.widget.*;
public final class CallActivity extends Activity {
    @Override public void onCreate(Bundle b){super.onCreate(b);render();}
    @Override public void onResume(){super.onResume();PhoneService.listener=()->runOnUiThread(this::render);render();}
    @Override public void onPause(){PhoneService.listener=null;super.onPause();}
    private void render(){
        Call c=PhoneService.current();LinearLayout l=Ui.screen(this);
        Ui.text(this,l,"REGULAR PHONE CALL / MANUAL",13,true);
        if(c==null){Ui.text(this,l,"No active calls",30,true);Ui.button(this,l,"Close",this::finish);return;}
        Ui.text(this,l,c.getDetails().getHandle()==null?"Unknown caller":c.getDetails().getHandle().getSchemeSpecificPart(),30,true);
        Ui.text(this,l,"AI call audio is unavailable for ordinary SIM calls.",16,false);
        if(PhoneService.calls.size()>1)Ui.text(this,l,"Multiple calls present. Controls apply to selected call.",15,true);
        if(c.getState()==Call.STATE_RINGING){
            Ui.button(this,l,"Answer",()->c.answer(VideoProfile.STATE_AUDIO_ONLY));
            Ui.button(this,l,"Decline",()->c.reject(false,null));
        }else {
            Ui.button(this,l,"Mute microphone",()->{if(PhoneService.service!=null)PhoneService.service.setMuted(true);});
            Ui.button(this,l,"Unmute microphone",()->{if(PhoneService.service!=null)PhoneService.service.setMuted(false);});
            Ui.button(this,l,"Speaker",()->{if(PhoneService.service!=null)PhoneService.service.setAudioRoute(CallAudioState.ROUTE_SPEAKER);});
            Ui.button(this,l,"Earpiece",()->{if(PhoneService.service!=null)PhoneService.service.setAudioRoute(CallAudioState.ROUTE_EARPIECE);});
            EditText digits=Ui.input(this,l,"DTMF digit (0–9, *, #)",""); digits.setSingleLine(true);
            Ui.button(this,l,"Send tone",()->{String d=digits.getText().toString();if(d.matches("[0-9*#]")){c.playDtmfTone(d.charAt(0));new android.os.Handler(getMainLooper()).postDelayed(c::stopDtmfTone,200);digits.setText("");}});
            if(c.getState()==Call.STATE_HOLDING)Ui.button(this,l,"Resume",c::unhold);
            else if(c.getDetails().can(Call.Details.CAPABILITY_HOLD))Ui.button(this,l,"Hold",c::hold);
            Ui.button(this,l,"End call",c::disconnect);
        }
    }
}

package org.callconcierge.app;
import android.Manifest;
import android.app.*;
import android.app.role.RoleManager;
import android.content.*;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.telecom.TelecomManager;
import android.text.InputType;
import android.widget.*;
import org.callconcierge.core.Session;

public final class MainActivity extends Activity {
    private static final int ROLE=101, PERMISSIONS=102;
    @Override public void onCreate(Bundle b){super.onCreate(b);render();}
    @Override public void onResume(){super.onResume();render();}
    private void render(){
        LinearLayout l=Ui.screen(this);
        Ui.text(this,l,"CALL CONCIERGE  /  DEVELOPER PREVIEW",13,true);
        Ui.text(this,l,"A moment, please.",34,true);
        Ui.text(this,l,"A friendly assistant for when you're busy. You always decide when to take over.",17,false);
        Ui.text(this,l,"Internet call room",24,true);
        Ui.text(this,l,"Connect your own HTTPS bridge. A WebRTC human-call prototype; live voice connectivity still needs testing. AI voice is not enabled.",15,false);
        EditText url=Ui.input(this,l,"https://your-bridge.example",getPreferences(0).getString("bridge",""));
        url.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        Ui.button(this,l,"Open call room",()->{
            String u=url.getText().toString().trim();
            Uri parsed=Uri.parse(u);
            if(!"https".equalsIgnoreCase(parsed.getScheme())||parsed.getHost()==null||parsed.getUserInfo()!=null){
                Toast.makeText(this,"Enter your trusted HTTPS bridge address.",Toast.LENGTH_LONG).show();return;
            }
            getPreferences(0).edit().putString("bridge",u).apply();
            startActivity(new Intent(this,InternetActivity.class).putExtra("url",u));
        });
        Ui.button(this,l,"Try a local rehearsal",this::rehearse);
        Ui.text(this,l,"Regular SIM calls",24,true);
        RoleManager roles=getSystemService(RoleManager.class);
        boolean held=roles!=null&&roles.isRoleAvailable(RoleManager.ROLE_DIALER)&&roles.isRoleHeld(RoleManager.ROLE_DIALER);
        Ui.text(this,l,held?"Default dialer selected. Manual call controls only.":"Optional experimental dialer. Android blocks ordinary apps from hearing or injecting SIM-call audio.",15,false);
        Ui.button(this,l,held?"Manage default phone app":"Enable manual dialer",()->{
            if(held){startActivity(new Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS));return;}
            if(roles!=null&&roles.isRoleAvailable(RoleManager.ROLE_DIALER))startActivityForResult(roles.createRequestRoleIntent(RoleManager.ROLE_DIALER),ROLE);
        });
        if(held && android.os.Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            Ui.button(this,l,"Enable incoming call notifications",()->requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},PERMISSIONS));
        String n=getIntent().getData()!=null&&"tel".equals(getIntent().getData().getScheme())?getIntent().getData().getSchemeSpecificPart():"";
        EditText number=Ui.input(this,l,"Enter number",n);number.setInputType(InputType.TYPE_CLASS_PHONE);
        Ui.button(this,l,"Call manually",()->{
            String dest=number.getText().toString().trim();
            if(!held||dest.isEmpty()){Toast.makeText(this,"Choose the default phone app and enter a number.",Toast.LENGTH_SHORT).show();return;}
            try {
                if(checkSelfPermission(Manifest.permission.CALL_PHONE)!=PackageManager.PERMISSION_GRANTED){requestPermissions(new String[]{Manifest.permission.CALL_PHONE},PERMISSIONS);return;}
                getSystemService(TelecomManager.class).placeCall(Uri.fromParts("tel",dest,null),new Bundle());
            } catch(SecurityException e){Toast.makeText(this,"Phone permission required.",Toast.LENGTH_SHORT).show();}
        });
        Ui.text(this,l,"Privacy: no background recording, no automatic SIM answering, no account password collection. Only connect an internet bridge you trust.",14,false);
    }
    private void rehearse(){
        Session s=new Session(Session.Path.INTERNET);
        LinearLayout l=Ui.screen(this);
        Ui.text(this,l,"SIMULATION",13,true);Ui.text(this,l,"Friend is calling",32,true);
        TextView state=Ui.text(this,l,"Ringing • no call or audio is active.",18,false);
        LinearLayout controls=new LinearLayout(this);controls.setOrientation(1);l.addView(controls);
        Runnable refresh=()->{state.setText(s.phase().toString().replace('_',' ')+" • rehearsal, not a real call");};
        Ui.button(this,controls,"Offer AI assistance",()->{s.offer(true,true,false);refresh.run();});
        Ui.button(this,controls,"Caller consents",()->{s.consent(true);refresh.run();});
        Ui.button(this,controls,"Caller declines / talk to Om",()->{s.consent(false);refresh.run();});
        Ui.button(this,controls,"Take over now",()->{s.takeover();refresh.run();});
        Ui.button(this,controls,"End rehearsal",()->{s.end();render();});
    }
}

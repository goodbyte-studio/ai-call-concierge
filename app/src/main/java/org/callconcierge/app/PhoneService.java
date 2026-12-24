package org.callconcierge.app;
import android.app.*;
import android.content.*;
import android.telecom.*;
import java.util.*;
public final class PhoneService extends InCallService {
    static PhoneService service;
    static final List<Call> calls=new ArrayList<>();
    static Runnable listener;
    private final Map<Call,Call.Callback> callbacks=new HashMap<>();
    @Override public void onCreate(){super.onCreate();service=this;
        NotificationChannel c=new NotificationChannel("phone","Incoming and ongoing calls",NotificationManager.IMPORTANCE_HIGH);
        getSystemService(NotificationManager.class).createNotificationChannel(c);
    }
    static Call current(){for(Call c:calls)if(c.getState()==Call.STATE_RINGING)return c;return calls.isEmpty()?null:calls.get(0);}
    @Override public void onCallAdded(Call c){super.onCallAdded(c);calls.add(c);
        Call.Callback cb=new Call.Callback(){@Override public void onStateChanged(Call call,int state){refresh();}};
        callbacks.put(c,cb);c.registerCallback(cb);refresh();
    }
    @Override public void onCallRemoved(Call c){Call.Callback cb=callbacks.remove(c);if(cb!=null)c.unregisterCallback(cb);calls.remove(c);refresh();super.onCallRemoved(c);}
    private void refresh(){
        if(listener!=null)listener.run();
        Call c=current();NotificationManager nm=getSystemService(NotificationManager.class);
        if(c==null){nm.cancel(7);return;}
        Intent i=new Intent(this,CallActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi=PendingIntent.getActivity(this,0,i,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b=new Notification.Builder(this,"phone").setSmallIcon(android.R.drawable.sym_action_call)
            .setContentTitle(c.getState()==Call.STATE_RINGING?"Incoming call":"Phone call").setContentText("Tap for manual call controls")
            .setContentIntent(pi).setCategory(Notification.CATEGORY_CALL).setVisibility(Notification.VISIBILITY_PRIVATE).setOngoing(true);
        if(c.getState()==Call.STATE_RINGING)b.setFullScreenIntent(pi,true);
        try{nm.notify(7,b.build());}catch(SecurityException ignored){}
    }
    @Override public void onDestroy(){
        for(Map.Entry<Call,Call.Callback> e:callbacks.entrySet())e.getKey().unregisterCallback(e.getValue());
        callbacks.clear();calls.clear();service=null;super.onDestroy();
    }
}

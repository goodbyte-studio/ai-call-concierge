package org.callconcierge.app;
import android.Manifest;
import android.app.*;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.widget.Toast;
import java.util.Arrays;
public final class InternetActivity extends Activity {
    private WebView web;
    private Uri trusted;
    private PermissionRequest pending;
    private boolean same(Uri u){
        return u!=null && "https".equalsIgnoreCase(u.getScheme()) && trusted.getHost().equalsIgnoreCase(u.getHost()) &&
            port(trusted)==port(u) && u.getUserInfo()==null;
    }
    private int port(Uri u){return u.getPort()<0?443:u.getPort();}
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        trusted=Uri.parse(getIntent().getStringExtra("url")==null?"":getIntent().getStringExtra("url"));
        if(trusted.getHost()==null || !same(trusted)){finish();return;}
        web=new WebView(this);setContentView(web);
        WebSettings settings=web.getSettings();settings.setJavaScriptEnabled(true);settings.setDomStorageEnabled(false);
        settings.setAllowFileAccess(false);settings.setAllowContentAccess(false);settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return !same(r.getUrl());}
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onPermissionRequest(PermissionRequest r){runOnUiThread(()->{
                if(!same(r.getOrigin()) || !Arrays.equals(r.getResources(),new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE})){r.deny();return;}
                new AlertDialog.Builder(InternetActivity.this).setTitle("Use microphone for this room?")
                    .setMessage("Only allow if you trust this bridge. Your microphone is used for human voice conversation.")
                    .setNegativeButton("Deny",(d,w)->r.deny()).setPositiveButton("Allow",(d,w)->{
                        if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)r.grant(r.getResources());
                        else {if(pending!=null)pending.deny();pending=r;requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},1);}
                    }).setOnCancelListener(d->r.deny()).show();
            });}
            @Override public void onPermissionRequestCanceled(PermissionRequest r){if(pending==r)pending=null;}
        });
        web.loadUrl(trusted.toString());
    }
    @Override public void onRequestPermissionsResult(int code,String[] p,int[] g){super.onRequestPermissionsResult(code,p,g);if(code==1&&pending!=null){if(g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED)pending.grant(pending.getResources());else pending.deny();pending=null;}}
    @Override protected void onStop(){super.onStop();if(!isChangingConfigurations())finish();}
    @Override protected void onDestroy(){if(pending!=null)pending.deny();if(web!=null){web.stopLoading();web.destroy();}super.onDestroy();}
}

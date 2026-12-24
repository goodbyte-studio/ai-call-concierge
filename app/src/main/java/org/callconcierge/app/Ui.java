package org.callconcierge.app;
import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;
final class Ui {
    static final int BG=Color.rgb(244,247,242), INK=Color.rgb(23,43,35), MUTED=Color.rgb(76,97,86), GREEN=Color.rgb(23,102,78);
    static int dp(Activity a,int v){return Math.round(v*a.getResources().getDisplayMetrics().density);}
    static LinearLayout screen(Activity a) {
        ScrollView s=new ScrollView(a); s.setFillViewport(true); s.setBackgroundColor(BG);
        LinearLayout l=new LinearLayout(a); l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(dp(a,24),dp(a,28),dp(a,24),dp(a,24));
        s.addView(l); a.setContentView(s); return l;
    }
    static TextView text(Activity a,LinearLayout l,String t,int sp,boolean bold) {
        TextView v=new TextView(a); v.setText(t);v.setTextSize(sp);v.setTextColor(sp>=22?INK:MUTED);
        if(bold)v.setTypeface(Typeface.DEFAULT,Typeface.BOLD);
        v.setPadding(0,dp(a,8),0,dp(a,10)); l.addView(v); return v;
    }
    static Button button(Activity a,LinearLayout l,String t,Runnable r) {
        Button b=new Button(a);b.setText(t);b.setAllCaps(false);b.setTextColor(Color.WHITE);b.setTextSize(16);
        GradientDrawable d=new GradientDrawable();d.setColor(GREEN);d.setCornerRadius(dp(a,12)); b.setBackground(d);
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,dp(a,52));p.setMargins(0,dp(a,5),0,dp(a,8)); l.addView(b,p);
        b.setOnClickListener(v->r.run());return b;
    }
    static EditText input(Activity a,LinearLayout l,String hint,String value) {
        EditText e=new EditText(a);e.setSingleLine(true);e.setHint(hint);e.setText(value);e.setTextSize(16);e.setTextColor(INK);l.addView(e);return e;
    }
}

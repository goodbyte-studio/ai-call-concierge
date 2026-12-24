package org.callconcierge.core;
public final class SessionTest {
    static int n;
    static void check(boolean b) { n++; if (!b) throw new AssertionError("check "+n); }
    public static void main(String[] args) {
        Session s = new Session(Session.Path.CELLULAR);
        check(!s.offer(true,true,false)); check(s.takeover()); check(!s.assistantAllowed(s.revision()));
        s = new Session(Session.Path.INTERNET);
        check(!s.offer(false,true,false)); check(!s.offer(true,false,false)); check(!s.offer(true,true,true));
        check(s.offer(true,true,false)); check(!s.assistantAllowed(s.revision())); check(s.consent(true));
        long rev=s.revision(); check(s.assistantAllowed(rev)); check(s.takeover()); check(!s.assistantAllowed(rev));
        check(!s.consent(true)); check(s.end()); check(!s.takeover());
        s = new Session(Session.Path.INTERNET); check(s.offer(true,true,false)); check(s.consent(false));
        check(s.phase()==Session.Phase.HUMAN); check(!s.assistantAllowed(s.revision()));
        System.out.println(n+" state-machine assertions passed.");
    }
}

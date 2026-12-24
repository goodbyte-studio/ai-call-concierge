package org.callconcierge.core;

/** Pure model used for the local rehearsal. Unknown and cellular calls fail closed. */
public final class Session {
    public enum Phase { RINGING, DISCLOSURE, CONCIERGE, HUMAN, ENDED }
    public enum Path { CELLULAR, INTERNET }
    private final Path path;
    private Phase phase = Phase.RINGING;
    private boolean consent;
    private long revision;
    public Session(Path path) { this.path = path; }
    public synchronized Phase phase() { return phase; }
    public synchronized long revision() { return revision; }
    public synchronized boolean offer(boolean enabled, boolean trusted, boolean emergency) {
        if (phase != Phase.RINGING || path != Path.INTERNET || !enabled || !trusted || emergency) return false;
        phase = Phase.DISCLOSURE; revision++; return true;
    }
    public synchronized boolean consent(boolean granted) {
        if (phase != Phase.DISCLOSURE) return false;
        consent = granted;
        phase = granted ? Phase.CONCIERGE : Phase.HUMAN; revision++; return true;
    }
    public synchronized boolean takeover() {
        if (phase == Phase.ENDED || phase == Phase.HUMAN) return false;
        phase = Phase.HUMAN; revision++; return true;
    }
    public synchronized boolean end() {
        if (phase == Phase.ENDED) return false;
        phase = Phase.ENDED; revision++; return true;
    }
    public synchronized boolean assistantAllowed(long capturedRevision) {
        return consent && phase == Phase.CONCIERGE && revision == capturedRevision;
    }
}

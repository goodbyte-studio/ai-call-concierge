# Current state — 0.1.0 developer preview

- Native Android UI, dialer controls and a local handoff rehearsal.
- Internet room with per-role bearer credentials, explicit consent, optional text LLM, bounded room expiry, peer signaling, human handoff with late-response suppression.
- Python bridge integration tests exercise real local HTTP; Java state tests exercise the rehearsal. Browser smoke test uses an authorized silent WAV to validate actual peer connection separately from speech.
- Verified: 12 HTTP bridge tests (including real HTTP fake provider, consent and late reply discard), 19 Java state assertions, JS syntax, two-browser SDP/remote track/mute/end smoke. ICE stayed unconnected in the cloud headless environment, so audio transport is **not** verified. Android signed debug APK compiled and verified using official SDK/JDK tools; Gradle plugin resolution failed in this environment. No Android emulator/device available.
- No real cellular call or Android phone validation yet. No AI speech, PSTN forwarding, external deployment or provider OAuth. Text adapter requires a user's configured endpoint; mock responses in tests are not live AI.

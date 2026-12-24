# Architecture and roadmap

## Two call paths
**Cellular:** Android Telecom / InCallService controls calls through the user-granted default phone role. It does not expose media streams to third-party apps. The first prototype is manual, not an automatic answering assistant. The system dialer remains the fallback for emergency calls.

**Internet:** owner and caller join a private room using separate random bearer tokens. A server-managed finite state machine transitions from waiting to disclosure, concierge text chat (if enabled and consented), human mode, then ended. Human mode cannot re-enter AI state. A revision check discards late model replies even if a request was in flight during takeover. WebRTC signaling is permitted only in human mode; microphone access remains per-device opt-in. No TURN or carrier bridge.

- Android UI: Java Android Activities, plain native controls, secure-origin WebView for room.
- Core: Java session state and local simulation.
- Bridge: dependency-free Python HTTP, per-room tokens with expiry, no persistent transcript or audio storage. Text-only operator-configured AI adapter, no provider login masquerading as API access.
- Browser client: JS poll/signaling and direct WebRTC. No audio is routed through the AI.

## Next stages (not implemented)
1. Validate app install, default dialer behavior and emergency function on real Android including the user's Nothing phone. Keep the default phone app opt-in.
2. Validate real, authorized remote voice calls on controlled test endpoints; integrate a conventional signaling service and authenticated TURN for cross-network reliability if chosen.
3. Select a lawful, supported provider/voice service, confirm its terms and access, and add an explicit real-time media adapter with voice disclosure, caller consent, no recording, AI turn cancellation and atomic human handoff. No provider password collection. No voice generation until configured and authorized.
4. Optional PSTN integration: carrier-supported conditional forwarding or an assigned SIP/hosted number with authenticated media; verify region/carrier availability and costs, require user approval before activation, and test return transfer without dropping calls.
5. Production hardened auth, per-user rate limits and authorization, abuse controls, emergency behavior, reliable background call UI, multiple call selection, accessibility, API-specific secure token storage and Play Store policy review.

## Official Android references
- [Sharing audio input](https://developer.android.com/media/platform/sharing-audio-input)
- [MediaRecorder AudioSource](https://developer.android.com/reference/android/media/MediaRecorder.AudioSource)
- [InCallService](https://developer.android.com/reference/android/telecom/InCallService)
- [Telecom overview](https://developer.android.com/develop/connectivity/telecom)

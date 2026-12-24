# Call Concierge

An open-source Android prototype for the moment when you cannot answer a call immediately. The intended experience is an AI greeting followed by a brief conversation, then an instant human takeover.

## What works in the development preview

- Android **manual** phone controls, behind an optional experimental default dialer role: answer, decline, mute, route audio, hold, DTMF and hang up. Real SIM behavior requires device testing. It is off by default.
- A local rehearsal demonstrates disclosure, consent, assistant state and immediate takeover without placing a call.
- A private internet call room, with role-specific expiring invite tokens (not public rooms), optional AI **text** chat after explicit caller consent, and a human-to-human WebRTC media path after both people choose to enable microphones. Local signaling/track negotiation passed; actual ICE/audio connectivity remains unverified.
- The room switches permanently to human mode on takeover, decline or gateway failure. Late model responses are discarded.
- No AI-generated audio, recording, cellular audio interception, automatic call forwarding, provider account login, PSTN gateway or public hosting is included.

**Important:** ordinary Android apps cannot capture both sides of a SIM call or inject synthesized speech into the carrier call. Becoming a default dialer does not grant privileged audio permission. This project avoids speakerphone loopback, rooting and accessibility hacks. Do not replace your daily dialer without testing call notifications, emergency calling and multi-call behavior on an actual device.

## Run the internet room

Python 3.10+; no Python packages for the bridge.

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Keep the generated token private; set it in your environment:
export CONCIERGE_ADMIN_TOKEN='your-generated-secret'
python server/bridge.py
```

PowerShell: `$env:CONCIERGE_ADMIN_TOKEN = 'your-generated-secret'`, then `py -3 server/bridge.py`.

Open http://127.0.0.1:8767 in two local browser profiles. Create a room using the owner token; privately share the caller link. Both participants press **Connect human voice** when ready. Do not send the owner token.

For Android or a different computer, deploy behind a trusted HTTPS reverse proxy reachable by both devices. The bridge binds to loopback by design. Do not expose it to the internet until authentication, TLS, rate limits, network traversal, abuse safeguards and deployment security have been reviewed. WebRTC currently uses direct peer connectivity without TURN, so cross-network calls may fail.

### Optional text model

On your bridge server set:
- `CONCIERGE_LLM_URL`: complete, trusted HTTPS chat-completions endpoint, or a local loopback HTTP endpoint (for example a localhost aggregation gateway).
- `CONCIERGE_LLM_MODEL`: exact model ID.
- `CONCIERGE_LLM_KEY`: optional API key, environment only.

Choose “Enable AI text chat” when creating a room. The caller must consent before any message is sent. A normal ChatGPT or Claude subscription/Google login does **not** automatically give a third-party app API access. Do not paste passwords or API keys into the Android app or this repository.

## Build Android

Requires JDK 17+ (tested setup uses 21), Android SDK platform 35/build-tools 35.0.0 and Gradle 8.11.1. Install the SDK through Android Studio and open this folder, or run:

```bash
gradle :core:selfTest :app:assembleDebug
```

Debug APK: `app/build/outputs/apk/debug/app-debug.apk`. If the Google Gradle plugin cannot be resolved, the verified dependency-free alternative is `bash scripts/build-debug.sh` with JAVA_HOME and ANDROID_HOME set (Linux/macOS). It produces `app/build/sdk-debug/call-concierge-debug.apk`. In Android, open the internet room using your trusted HTTPS bridge URL. This is not a Play Store release. The WebView is foreground-only; ordinary SIM audio and AI speech are not implemented.

## Tests

```bash
python -m unittest discover -s tests -v
node --check server/static/app.js
bash scripts/test-core.sh
bash scripts/build-debug.sh
```

Optional browser integration (requires Playwright + Chromium; use an existing authorized silent WAV, never real caller audio):
```bash
CONCIERGE_SILENT_WAV=/path/to/authorized-silent.wav python tests/browser_smoke.py
# On a network where ICE should work, require full peer connectivity too:
CONCIERGE_REQUIRE_PEER_CONNECTION=1 CONCIERGE_SILENT_WAV=/path/to/authorized-silent.wav python tests/browser_smoke.py
```

See [architecture](docs/ARCHITECTURE.md), [privacy](docs/PRIVACY.md), and [project state](docs/PROJECT_STATE.md). MIT license.

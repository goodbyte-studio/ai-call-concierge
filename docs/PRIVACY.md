# Privacy and safety

The prototype does not record audio or use a device microphone until a person explicitly connects human voice in a room. The bridge does not receive WebRTC voice streams. Browser signaling does contain potentially sensitive network information; only the invited peer receives it, subject to normal WebRTC behavior. Room tokens and history live in memory and expire after 20 minutes; no external analytics or persistent recording. A hosted operator could still have its own infrastructure logs.

AI text is disabled by default; a caller must explicitly accept disclosure before their messages are sent to the configured provider. That provider's terms and retention policy apply. Do not enter secrets or personal details. Do not use the room for emergencies. On takeover, assistant response publication stops immediately; an already sent provider request cannot be unsent.

Private caller invite is a bearer capability; share only with intended caller. The owner token is separate, is not in the link, and is not persisted in the app. HTTPS is required on Android. The server is a local prototype, not hardened for public deployment. No automatic SIM answering or carrier configuration. No impersonation, outbound calls, or transactions by the AI assistant.

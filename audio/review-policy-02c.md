# MIMI 02C - Internal audio review protocol
Status: candidate only; zero clip approvals granted by this document.

## Scope
606 curriculum targets, two voices, 1212 candidate clips.
315 targets (630 clips) have manualReview=true in production-targets.json.
All 1212 clips require independent Mandarin review, not just the priority subset.

## AP-006 technical checks
Match target ID, text, expected Pinyin where present, route, voice ID/SID and source manifest SHA256.
Verify model package SHA256, candidate SHA256, MP3 mono 24 kHz, positive duration, full decode, nonempty waveform and complete unique coverage.
Retain encrypted bundles and model provenance in restricted storage; no plaintext candidate in the public repository.
Unknown-token warnings, clipped syllables, missing syllables and anomalous durations require targeted follow-up. Technical pass alone is not a language pass.

## AP-007 language and rights checks
Listen to each candidate against its exact target. Confirm Mandarin syllables, lexical tones, contextual tone sandhi, neutral tone, polyphonic characters, sentence rhythm and intelligibility.
Prioritize manualReview targets; for example 得 as de, 还 as huán, 长 as cháng and particles in isolation. For sentence targets establish the contextual reading before marking a pass.
Record actual language reviewer, date, clip SHA256, evidence and disposition (pass, regenerate, reject). Do not fabricate reviewer identity or evidence.
Rights evidence: upstream model card https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh/blob/main/README.md declares Apache-2.0 and describes permissively supplied Chinese training data. This is supporting evidence, not a clip-specific distribution decision. Match actual downloaded model LICENSE, README and voice provenance; document output distribution decision and any required notices. Confirm curriculum text rights separately.
Record authorized rights reviewer, date and evidence. If evidence is incomplete, keep rightsCleared=false.

## AP-008 release
Use tools/verify_hsk_audio_release.py with actual evidence and matching candidate files; it emits a plan, not publication. Only reviewed and rights-cleared clips may be published. Preserve exact path, text, Pinyin and SHA256 in audio/release.js. No public preview of unapproved candidates. Test same-origin MP3 playback, stop, speed, navigation, Android and existing learning progress. Keep the release registry empty until approvals exist.
No automatic approval, no mandatory paid service, no manual learner import. Preserve the original RC2.3A and all Gate B requirements.

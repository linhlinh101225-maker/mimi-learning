# FR-08B.9 rights clearance and independent review — HOLD

## Verified facts
- Original model card labels MeloTTS-Chinese MIT; upstream software is MIT.
- Sherpa documents conversion from that model, and the published ONNX revision contains the exact locked SHA-256.
- The original checkpoint revision, third-party voice/training rights, component obligations, curriculum rights and an authorized determination of output redistribution remain unestablished. MIT metadata is useful positive evidence, not a legal certification of every third-party right.
- Fresh byte verification: 988 main MP3s, 270 supplemental versions, 225 selected supplemental targets. All archived bytes passed SHA-256 and strict decoding. None acquired an independent pronunciation approval.
- 1,000 uncovered targets. Prioritize 525 Office targets, then 279 HSK1, 196 HSK2. Existing 233 preview target bindings unchanged.

## Independent review and release
Reviewers must be actual distinct qualified Mandarin reviewers, independent of production and of one another, with findings tied to the exact target and SHA-256. Check lexical content, initials, finals, tones, contextual reading, prosody and technical defects. Review disagreements remain HOLD. Detector validation requires an untouched held-out positive and negative set, sensitivity >=95%, false alarm <=10%, with actual confusion counts and independent evidence. Do not use AI-generated or duplicated approvals. Keep held audio and keys off public CI. Keep Gate B locked.

## Unsent external clarification request (draft, no personal information)
Subject: Clarification of MeloTTS-Chinese model provenance and generated audio redistribution

We are evaluating the original MeloTTS-Chinese model and the sherpa-onnx derivative pinned at a0d5c6a264c0ef92d70d8661d8cc502d79627cd6 for an educational application. Could you clarify:
1. Which exact upstream checkpoint revision was used to generate this ONNX file?
2. Does the published MIT model license cover the intended use of generated speech in downloadable or streamed educational MP3 files, including public redistribution and eventual commercial use?
3. Are there any applicable voice-performer, training-dataset, or third-party component restrictions, attribution or notice obligations?
4. Is there a model card or other authoritative rights documentation that addresses these points?

This request has not been sent. No external reviewer has been recruited or given access. No new mandatory cost. Actual approval and evidence must be obtained before release.

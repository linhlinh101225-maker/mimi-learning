# RC3-M04 — MeloTTS quality standardization

Owner selected D in M03.8.2. Exact ONNX revision, 19 file hashes, runtime 1.12.26, sid 0, speed 1.0 and output format are locked to M03.8.1. No alternate voice fallback.

M04-001: lock implemented, runtime verification pending.
M04-002–004: original curriculum text and punctuation preserved; diagnostic flags on pronunciation, sandhi/context, signal quality and pitch are not expert evidence. No unverified rewrite or pitch manipulation. Prosody and independent confirmation remain HOLD.
M04-005: MyShell documentation https://docs.myshell.ai/technology/melotts and model card https://huggingface.co/myshell-ai/MeloTTS-Chinese indicate MIT. ONNX conversion https://huggingface.co/csukuangfj/vits-melo-tts-zh_en identifies one female Chinese/English speaker; pinned LICENSE is hash verified at runtime. Full checkpoint lineage, training/voice rights, dependencies and distribution obligations still need review. No commercial approval.
M04-006: deterministic manifest covers 988 target IDs across 9 route/kind groups in 19 batches (54 each except final 16). Batch 0 selects 54 new targets, six per group, excluding the 12 previously compared IDs. CPU generation uses exact text. MP3 are temporary for technical QA; only manifest, diagnostics and blank review packets retained. No permanent private storage established. Remaining batches are planned, not authorized for release or automatically launched.
M04-007: existing diagnostic screen, strict FFmpeg decode, provenance and hash checks. The independent detector gate remains recall >=95% and conservative false alarms <=10%, not validated. No automated diagnostic flag can grant a pass.
M04-008: two independent qualified reviewers required, reference surface readings and exact audio hashes; no reviewers secured. Blank packets are not completed reviews, and discarded audio cannot subsequently be independently assessed without a new retained exact-byte candidate. No burden on owner to grade individual clips.

All candidates HOLD, zero releases; Gate B LOCKED. No changes to main, curriculum or learning progress; no paid service activated. A secure persistent audio storage path and independent quality evidence are prerequisites to scaling beyond the pilot for eventual release.

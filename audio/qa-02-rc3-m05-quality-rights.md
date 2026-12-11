# RC3-M05-C/D: quality and rights evidence decision
Audit date: 2026-12-11. Status: HOLD; no permission or pronunciation approval granted.

## Existing inventory and constraints
988 unique target IDs in audio/qa-02g1-all-targets.json; 988 hashes in audio/qa-02-rc3-m044-ledger.json.
424 word/phrase targets have curriculum Pinyin, 424 examples and 140 exercise answers do not have Pinyin in that manifest.
QC-001 dictionary candidates are suggestions only: retain original wording and require actual contextual lexical and surface-tone review. No curriculum modification. No resynthesis.

## QC-002 and QC-003: independent evidence
- OMPAL (Hsieh et al., Interspeech 2025, DOI 10.21437/Interspeech.2025-983): https://www.isca-archive.org/interspeech_2025/hsieh25b_interspeech.html . Expert-annotated L2 Mandarin; previously used in M02/M03. Not fresh independent evidence on voice D. Do not reuse as an untouched held-out set.
- PolyBench (Lu et al., Interspeech 2026, DOI 10.21437/Interspeech.2026-998): https://www.isca-archive.org/interspeech_2026/lu26_interspeech.html . Polyphone-specific TTS evaluation. Availability of appropriate licensed audio and independent labels for our exact candidates not established.
- Seed-TTS Eval: https://github.com/BytedanceSpeech/seed-tts-eval . ASR content and speaker similarity benchmarks; insufficient for tone, initial, final and prosody certification.
No qualified reviewer has signed off on the 988 exact audio hashes. Existing 95% detection / <=10% false alarms thresholds remain unchanged and unvalidated. No detector flag is a confirmed error or confirmed false alarm without independent evidence. QC-004 changes only independently confirmed faulty targets; preserve old versions and hashes.

## QC-005: model provenance and rights evidence
Locked derivative csukuangfj/vits-melo-tts-zh_en, revision a0d5c6a264c0ef92d70d8661d8cc502d79627cd6.
Upstream immutable conversion commit: https://huggingface.co/csukuangfj/vits-melo-tts-zh_en/commit/a0d5c6a264c0ef92d70d8661d8cc502d79627cd6 .
LFS SHA256 bf30582eb1b012250a35b1a4a80e7dfbcf8485e7bb9de0d95efbbeef0e4ad86d agrees exactly with voice lock.
Derivative card: https://huggingface.co/csukuangfj/vits-melo-tts-zh_en (converted from MeloTTS, one female Chinese/English speaker).
Original model: https://huggingface.co/myshell-ai/MeloTTS-Chinese ; original library https://docs.myshell.ai/technology/melotts ; project https://github.com/myshell-ai/MeloTTS . MIT licensing declared; commercial use of library allowed by upstream documentation.
Derivative LICENSE text: https://huggingface.co/csukuangfj/vits-melo-tts-zh_en/blob/5434a4bb4ce2cac232ef5714460f51068a7b886d/LICENSE . Earlier revision visible; exact pinned LICENSE byte hash previously verified by M04 runtime, not freshly downloaded through public browsing for this audit.
Missing: exact original checkpoint-to-ONNX lineage and applicable voice/training corpus rights, dependent component obligations, curriculum text ownership, authorized rights determination for output redistribution. MIT software license alone is not proof of speaker consent or all third-party rights. Preserve license notices; do not grant commercial rights automatically.

## QC-006 through QC-008
QA-only branch; existing empty release registry and M05 locked registry unchanged. Mobile Chromium/WebKit emulation tests can assess UI, progress and diagnostic MP3; not actual device testing or voice-D playback certification.
Release requires actual independent reviews tied to candidate hashes, validated detection threshold, documented rights clearance, and authorized release decision under unchanged Gate B. Neither an audit script nor an emulated test grants approval.
No external reviewer has been contacted or given access. No paid service, no public audio upload.

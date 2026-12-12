# FR-08B.1 — storage recovery and quality clearance
Date: 2026-12-12. Existing main release and Gate B unchanged.

## Durable private storage — verified
Source run 48845521724 produced 225/225 candidates with 180 passing the technical + exact dual-ASR screen. Actual authenticated decryption of all five RSA-OAEP/AES-GCM candidate vaults succeeded using the existing private recovery key. Each of 225 MP3 SHA-256 values matched its manifest and each file passed FFmpeg strict decoding. No plaintext audio or private key published. Five encrypted ZIPs were uploaded to the existing private Drive folder; provider SHA-256 readback matched each source artifact and sharing remained disabled.

| Batch | MP3 | Screen pass | ZIP SHA-256 |
| --- | ---: | ---: | --- |
| 0 | 50 | 34 | 208ec52b8e193bdb5608f111bc8141e9636f57c5d6cf2f56e5adb72f1b0ddc74 |
| 1 | 50 | 42 | 1993c63a9d4bc2ee83a7ae7c3b3cb9bf8e983f69fde737d488eea076bae8ffb1 |
| 2 | 50 | 46 | 2b2d86ea684749f91a9c7ab92ee0d8bd8369a9e9e7983fa11350f1c1d5f96aa9 |
| 3 | 50 | 38 | e445ee5caf52810b671c7c6ba0469720cbc1d4125271c2a69e3a89c6989704c4 |
| 4 | 25 | 20 | 5d502c56bb15ebec70befcfd4ad89b7ea2d8d3601a8bcf01cac9aeee4cf35d74 |

## Recovery — isolated candidates
44 failures are ASR-only, one is signal + ASR. Zero strict decoding failures. Recognition disagreement does not establish a pronunciation defect. Retain all original files, and do not resynthesize the 180 passing targets. Three batches of 15 exact-text alternative candidates with unchanged voice lock and screening thresholds, at most three attempts per target, encrypted outputs only. Run 48992724837 queued at inspection; no recovery pass or durable storage claimed yet. No automatic replacement of prior candidate hashes.

## Rights and independent quality
Public model card https://huggingface.co/myshell-ai/MeloTTS-Chinese declares MIT and the library permits commercial/noncommercial use. https://huggingface.co/csukuangfj/vits-melo-tts-zh_en identifies a conversion of MeloTTS with one Chinese/English female speaker. https://github.com/myshell-ai/MeloTTS confirms MIT library license. These are positive licensing evidence, not proof of all speaker/data/derivative output redistribution rights under existing M05 policy. Exact checkpoint lineage and full rights evidence remain HOLD. No independent phonetic reviews performed, no approval or commercial clearance. Existing 988 main candidates and 225 supplemental candidates remain private; 232/988 main preview targets remain public. Preserve curriculum, original audio, learning progress, 105-item audit hold and Gate B. No paid API or paid runner requested.

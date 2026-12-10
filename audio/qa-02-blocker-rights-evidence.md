# UPDATE 02 AUDIO BLOCKER FIX — rights evidence and review handoff
Status: evidence collected; no rights or language approvals granted.
Date: 2026-12-10.

## VoxCPM2
- Production code: tools/diagnostic_vox_bounded.py; voxcpm 2.0.3, model openbmb/VoxCPM2 pinned revision 7936080b41163874f38610f46f438e2c0757f9fd. The workflow checks the upstream model card's Apache-2.0 declaration. Generic synthetic Mandarin female voice; no reference audio or intentional identity cloning.
- Upstream clarification: https://github.com/OpenBMB/VoxCPM/issues/409#issuecomment-6128148537 (GitHub API issue comments checked 2026-12-10; account a710128, contributor, self-described maintainer). Their stated position distinguishes code/weights licensing from output rights, permits saving and distribution including commercial use subject to applicable law and third-party rights, and prohibits unlawful or deceptive uses. It is not formal legal advice or a clip-specific clearance.
- Pending: authorized rights reviewer must verify the actual model package/license and provenance, curriculum text rights, applicable jurisdiction and disclosure, and sign the distribution decision. No rightsCleared=true until that happens.

## Native source
- Wikimedia Commons file-level licensing, not blanket permission. Example CC0 source: https://commons.wikimedia.org/wiki/File:LL-Q9192_(cmn)-CanonNi-通知.wav .
- Keep author, source page, exact license URL, source and output hashes, conversion notes; apply CC BY/CC BY-SA terms where relevant. No release if metadata is missing, contradictory, or restricted.
- Previous native run 48549018173 found 28 exact target texts and 45 possible files, staged zero. It did not log individual rejections; exact root cause not established. The fix checks both recognized SHA1 representations, exact license path, known false/empty restrictions and records each rejection. New run must establish actual outcome.

## Review handoff
- audio/qa-02-vox-review-queue.json contains public workflow-derived screening evidence for 21 distinct targets, 3 held. No candidate audio or private approvals in this repository.
- Existing verify_hsk_audio_release.py is specific to the older 606-target/two-voice (1212 clips) manifest. Do not use it to claim coverage of the current 988-target preview. The separate verifier for the current bounded queue checks actual approvals and exact files and produces a private plan only; it does not change the old commercial release contract.
- A real independent Mandarin reviewer and authorized rights reviewer are still required. The project has not established their availability. Candidate packs are encrypted; preserve in restricted storage before expiry. Do not expose private keys or decrypted files.
- Do not start mass synthesis merely to accumulate candidates while review is blocked. Existing preview registry and Gate B remain unchanged.

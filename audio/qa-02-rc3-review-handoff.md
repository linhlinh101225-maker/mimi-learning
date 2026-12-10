# RC3 Batch 02 — independent review handoff (NOT APPROVED)
Baseline: 231/988 preview targets; 0 commercial approvals.
## Native source track
Tatoeba official exports: https://downloads.tatoeba.org/exports/per_language/cmn/ ; https://tatoeba.org/en/downloads ; https://tatoeba.org/en/terms_of_use .
Match complete sentences including punctuation; require audio creator's self-reported Mandarin level 5 (https://tatoeba.org/en/stats/users_languages), exact text, individual audio license and sentence author, source IDs and hashes, same dual ASR and technical screen. Self-report is not independent review. Source byte hashes are calculated on acquisition, not upstream attestations.
## Synthetic track — blocked
21 previously screened candidates in audio/qa-02-vox-review-queue.json. Use blank review template audio/qa-02-rc3-vox-review-template.json outside repository. All decisions are null. Do not publish candidate audio or reviewer personal details. Actual pack custodian must confirm access to encrypted artifacts and private key; no key in public repository. If expired, regenerate only bounded candidates and bind new hashes, not reuse old approvals.
1. Producer nominates a qualified Mandarin reviewer independent of generation, and authorized rights reviewer. No reviewer has been appointed or paid.
2. Custodian privately provides actual MP3 and exact target/Pinyin/context, preferably blind listening first. Reviewer checks initial/final, lexical tone, neutral tone, sandhi, intelligibility, natural phrasing and question intonation; any uncertainty is hold. Record per-file hash and concrete evidence.
3. Rights reviewer verifies actual model package/license, output terms, source provenance, curriculum text rights and applicable disclosure; see audio/qa-02-blocker-rights-evidence.md. No reference voice cloning. Record actual decision and evidence.
4. Run tools/verify_02_bounded_review.py with private candidates and completed approvals outside repository. It checks evidence presence and file hashes, not reviewer identity; producer must verify reviewer authority. It generates private plan only. Gate B stays closed.
5. Only after genuine review and separate producer release authorization consider mass synthetic production. Do not claim ASR or self-reported language level is independent pronunciation certification.
## Batch 01 license holds
13 candidate mappings were rejected on license labels CC BY 2.0 FR / CC BY-SA 3.0 US. CC BY 2.0 FR permits reuse with attribution (https://creativecommons.org/licenses/by/2.0/fr/); CC BY-SA 3.0 US requires share-alike (https://creativecommons.org/licenses/by-sa/3.0/us/). These are not automatically approved; source transcript, provenance and exact file-level terms still need verification. Batch 02 does not rerun them.

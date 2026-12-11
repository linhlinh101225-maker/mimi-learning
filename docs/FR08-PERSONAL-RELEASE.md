# FR-08 — V0.12 PERSONAL RELEASE
Decision: 2026-12-11. User approves FR-07 only within evidenced technical scope.

## Scope freeze
Personal learning only: existing adapted HSK1 (60 lessons/182 cards), HSK2 (40/121), Office (40/121); 424 cards, 140 unit exercises, existing review, practice, tutor and manual AI handoff. Preserve all existing functionality, original source, learner progress, MP3 and Gate B. No mandatory cost or new feature. Not full original curriculum parity or commercial release.

## Evidence
FR-07 release commit 9ace3a0faa1fe1d62773cb66b706fb8ef8ecc25d; full regression workflow https://github.com/linhlinh101225-maker/mimi-learning/actions/runs/48806080707 concluded success on QA commit 5cfbaf6f3d37d1f64ca62588907e70182576a85a. Release commit push runs not returned at time of inspection. No independent real-device or linguistic acceptance inferred.

## Holds
Retain FR-07 AUD-001–016 register in its entirety. Exact original 105-row audit unavailable; no 105/105 claim. Original HSK corpus, exercise/exam banks, cross-origin progress migration, Office/SRS parity, independent linguistic/voice/handwriting checks, mobile UAT and all commercial Gate B remain held. Audio preview only: 231 registered targets/220 unique checked files per U08; archive not released; zero commercial entries.

## Final gate
Verify official Pages deployment for release SHA, production page and assets, smoke tests and progress preservation; record actual evidence, not inferred success. FR-08 remains OPEN pending production verification. No application or audio files modified by this documentation commit.

## FR-08.1 production deployment evidence
Pages deployment #114 (FR-07 release) run 48807951992 and #115 (FR-08 documentation) run 48809976763 both completed successfully. Run #115 build, report-build-status and deploy jobs all succeeded. Direct production URL access from the available web tool failed; this is not evidence of website outage. Live browser smoke test and real-device progress verification remain pending. No 105/105 claim; Gate B remains held.

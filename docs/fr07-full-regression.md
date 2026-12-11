# FR-07 FULL REGRESSION — evidence and remaining holds
Baseline: FR-06 merged c27ded2d40b775556fabfad12ba639ad271de5b8; Pages deployment 48805475503 success. FR-06 QA 48800673315 passed; FR-07 is NOT yet accepted.
## Audit scope limitation
The exact prior 105-row conversation audit could not be retrieved after searching the Library and prior conversation. Do not fabricate 105/105 or substitute a newly numbered list as the original. Reopened RC2.1 source M8_DATA (line 212), H2_DATA (528), OC_DATA (863), and audit reports V0.11 RC4 FQC, V0.12A TC, V0.12B WC, V0.12C AL, V0.12D IN. Existing FR-01–06 docs describe the adapted web scope. Below is the 16 known discrepancy reconciliation, not a certification of all 105.
## Direct source inventory comparison
Original H1 60 lessons, 300 entries; web H1 60 topics, 182 cards; exact distinct Hanzi intersection 138/300. Original H2 40 lessons, 200 entries/198 distinct Hanzi; web H2 40 topics, 121 cards; exact distinct Hanzi intersection 30/198. These are exact string matches, not semantic equivalence. H1 exact title overlap 2, H2 0, Office 2; zero same-position titles in the main route. Office main route 121 cards and 40 topics is not original curriculum. Supplemental Office catalog: all 40 original IDs, titles, goals, 160 core and 164 dialogue records exactly matched RC2.1 by JSON field comparison. Current web 424 cards, 140 unit exercises. No full original HSK migration.
## Known AUD discrepancy register
| ID | Original discrepancy | Current scope / evidence | Status |
|---|---|---|---|
| AUD-001 | Original HSK words | 138/300 H1 and 30/198 distinct H2 exact overlaps | Partial |
| AUD-002 | Curriculum structure | Main titles/positions differ; FR01 original Office catalog available | Partial |
| AUD-003 | Original lesson/chapter bank | 140 web units vs original 2300 HSK lesson/chapter questions and 350 Office questions | Original held |
| AUD-004 | Original exams | FR03 7 adapted sets/330 vocabulary questions, timed and untimed; original 300 HSK exam questions, listening and typed writing held | Partial |
| AUD-005 | Original HTML progress migration | Existing web stores preserved, no cross-origin/file migration | Held |
| AUD-006 | Original Tutor index | FR04 928 web records, not equivalent to 924 original; 124 original H2 grammar notes held | Partial |
| AUD-007 | Message Coach | 12 original reference groups, 36 variants; source-linked, confirmation and clipboard fixture | Restored within web scope |
| AUD-008 | Correction | FR05 160 source phrases, four-state tests including invalid, diff and source meaning/use; original contrast rules and independent validation held | Partial |
| AUD-009 | Handwriting | FR03 100 original licensed records/529 strokes, geometric fixture; real learner writing untested | Restored technical scope |
| AUD-010 | Unified Office mode | Existing silent/standard for main route; Office03 independent setting, no full parity | Partial |
| AUD-011 | SRS parity | Web intervals 1/3/7/14/30 vs original 1/2/4/7/14/30; preserve existing | Partial |
| AUD-012 | Onboarding | FR06 12 adapted questions, original thresholds, optional, direct route selection retained; original corpus held | Partial |
| AUD-013 | Unified tutor hub | FR06 six existing tools linked, no generated AI; Home primary hub with old shortcuts preserved | Restored technical scope |
| AUD-014 | Manual AI Handoff | FR06 5 task templates, pattern warning/mask, preview/confirm; no automatic transmission; clipboard fixture only | Restored technical scope |
| AUD-015 | Notebook and statistics | FR02 pinned words, self-report and daily history; original notes/complete statistics not migrated | Partial |
| AUD-016 | Audio | 231 registered preview targets/220 unique checked files per U08; archive not released, 0 commercial entries | Held beyond preview |
## Regression fixes
FR07-001: Prior transient text/answers/drawing could remain in RAM after leaving FR06 handoff, FR04 message, FR05 comparison, FR06 setup or FR03 writing screens. Clear on screen exit; preserve saved results, preferences and clipboard. Match original IN-009 intent without writing any new storage. 
FR07-002: Home duplicated landing shortcuts and hub with equal prominence. Primary hub button, existing direct shortcuts labeled separately. No removed functionality or new features.
## Gate and verification
FR07 workflow reruns all previous FR and UPDATE regression scripts, plus representative screen render at 320px, transient draft exit via UI, inventory and seven-store byte comparison. No claim of real-device validation or independent linguistic review. Prior QA fixture results not new FR07 results. Original 105-row audit retrieval, full original corpus, original exercises/exams, cross-origin migration, full Office mode and SRS parity, independent voice/language/handwriting review, real mobile UAT and all Gate B holds remain open. No audio assets changed. No mandatory charge.

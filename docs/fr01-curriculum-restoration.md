# FR-01 Curriculum Restoration — scope and hold

Baseline: WEB UPDATE 08 f1698bd0355abfab8952ed046e21d7b0c0c7dff2.
Reference: mimi-mvp-v0.12-RC2.1-tutor.html, SHA256 7398597667d48416fdfb1a50291b3fd08462ee7b66c05a20bddf9e85b0505002.

Internal static source inventory: 60 HSK1 lessons / 300 word records / 120 dialogue lines; 40 HSK2 lessons / 200 word records / 80 dialogue lines; 40 Office lessons / 160 core phrases / 164 dialogue lines. These original arrays were extracted locally without rewriting any source fields; runtime overrides are not yet independently reconciled. No source dataset is added to this public repository.

Scope of this branch: reuse only existing published Office preview data (ID, title, goal, core, dialogue) verified identical to RC2.1 for 40/40 lessons. Add a separate original-order catalog and stable-ID navigation. Do not change DATA, EXTRA, UNITS, legacy route indices, all three localStorage keys, original lesson progress, audio registries or Gate B. Catalog views do not mark original lessons complete or claim equivalence to the web preview lessons.

HOLD: original full HSK and Office lesson datasets, exercises, examinations, audio and other assets not currently published. The WEB-01 clearance audit is not blanket distribution permission. No raw source HTML, private archive, or newly extracted restricted text is published even to a QA branch. FR-01 is partial until restored curriculum is available under verified permitted access and original runtime content reconciled. Keep subsequent FR phases ordered. No mandatory paid service.

Acceptance: verify 40 original Office links on both mobile browser engines; keep three stores byte-identical; run UPDATE 08 and prior regression suites. Real-device review still pending.

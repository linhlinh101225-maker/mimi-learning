# FR-08A — audio coverage and release fix
User authorization: inventory, reuse, supplement, verify audio; no fake audio or mandatory cost; preserve source, progress, MP3 and Gate B.

## Verified technical inventory
Run https://github.com/linhlinh101225-maker/mimi-learning/actions/runs/48831540232 succeeded. Main: 988 targets, 231 registered and technically eligible, 757 missing; 220 distinct files verified by checksum. Supplement: 160 core, 164 dialogue, 5 alternate-boss occurrences (329 total); 2 exact existing playable references, 327 unmatched. These are occurrences, not unique recordings. Original full curriculum parity and the unavailable 105-row audit remain held.

## QA
FR07 and UPDATE08 regression passed on Chromium Pixel 5 and WebKit iPhone 12 emulation; 26 representative screens, seven stores preserved, no horizontal overflow, page errors or external requests; no real device claim. Label correction committed on QA branch, not production at this time.

## New source and candidate
Native h1-007-word from Shtooka / Wikimedia Commons: source https://commons.wikimedia.org/wiki/File:Zh-h%C7%8Eo.ogg, Wei Gao and Vion Nicolas, CC BY 2.0 FR. MP3 SHA256 998a8ff7a36d0aa341858a919a7cbf90b38f0152a889df04c4ed0047a6bdd3bb, technical pass and 2/2 exact ASR. Not independent acoustic tone review. Candidate-only run released zero. Dedicated QA release branch re-fetches exact source, requires identical hash and regression/playback evidence before committing the native preview. No commercial entry.

## Remaining synthesis candidates
Prior bounded VoxCPM2 run 48543860793 produced 48 variants, 39 passed technical and dual ASR screens, zero released. New bounded candidate-only run https://github.com/linhlinh101225-maker/mimi-learning/actions/runs/48831795891 covers 24 unregistered targets, including h1-007-example. Clearly synthetic, no reference/cloned voice, no automatic publication; rights and independent review holds preserved. Public standard CPU runner, no paid API. 

## Status
FR-08A OPEN. No 100% coverage or 105/105 claim. Full audio, production deployment verification, real device UAT and Gate B remain unresolved. The original branch and existing MP3 were not modified by these candidate steps.

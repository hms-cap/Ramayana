# Changelog

## 0.53.0 — 2026-12-19
- **Pariśiṣṭa → Individually Browsable Contemporary Ancient Maps & Side-by-Side Visual Comparison (`/appendix/atlas/`)** (`data/atlas/sugriva.json`, `site/templates/atlas.html`, `site/static/atlas.css`, `site/static/atlas.js`, `site/templates/appendix.html`, `tests/test_atlas.py`, `tests/e2e/atlas.py`):
  - Added a 7-map top switcher making all **6 contemporary historical maps** individually browsable with custom SVG cartographic base layers, **78 clickable interactive sites**, pinch-to-zoom/pan, searchable Browse directory, and tailored historical dossiers linking back to Sugrīva’s counterparts and Mahābhārata verses:
    1. **Babylonian *Imago Mundi*** (~600 BCE · Sippar clay tablet, Bitter River *Marratu*, 8 outer *nagû*).
    2. **Aśoka’s Edicts & *Arthaśāstra*** (~300–250 BCE · Mauryan imperial footprint, southern border, *Uttarāpatha*/*Dakṣiṇāpatha*, Maski/Koppal/Girnār/Kandahar/Kaliṅga edicts).
    3. **Eratosthenes & Megasthenes** (~300–200 BCE · Hellenistic *Diaphragma* graticule, rhomboid *Indikē*, *Taprobane*, *Enotokoitai*, *Hyperboreans*).
    4. ***Mahābhārata* Jambūkhaṇḍa & Digvijaya** (`MBH 2.23–28, 2.48, 6.7–10` · four-petal *Jambūdvīpa* lotus centered on Mount Meru, highlighting the West → Center shift of Meru and West Sea → NE Assam shift of Prāgjyotiṣa).
    5. ***Periplus of the Erythraean Sea* & Pliny** (~50–77 CE · Red Sea to Chryse monsoon & *kolandia* trade chart).
    6. **Ptolemy’s *Geographia* & *Tabula Peutingeriana*** (~150–350 CE · conic latitude/longitude graticule + Roman scroll road to *Mouziris · Templum Augusti*, *Iabadiou*, and *Ottorokorra*).
  - Added **⇄ Compare Side-by-Side** dual-canvas mode placing **Sugrīva’s World** beside any chosen historical map with independent pinch/scroll zoom on both canvases, synchronized cross-map pin highlighting, and a live side-by-side comparison card.

## 0.52.0 — 2026-12-19
- **Pariśiṣṭa → Sugrīva’s World Map (`/appendix/atlas/`)** (`data/atlas/sugriva.json`, `site/templates/atlas.html`, `site/static/atlas.css`, `site/static/atlas.js`, `site/templates/appendix.html`, `site/templates/about.html`, `site/templates/base.html`, `site/build.py`, `tests/test_atlas.py`, `tests/e2e/atlas.py`, `tests/e2e/characters.py`):
  - Added an interactive 52-landmark cosmological atlas of Sugrīva’s four-quarter dispatch in Kiṣkindhā Kāṇḍa (`4.40–43` & `4.46`) as a first-class Pariśiṣṭa section with hub quick-jump chips (quarters, key landmarks, Ancient Maps) and full offline PWA shell caching.
  - Supports multi-pointer touch pinch-to-zoom, trackpad `Ctrl+wheel`, Safari gestures, focal-point wheel zoom, double-click zoom, drag-to-pan, and live sync with Itihāsa’s global Kannada/Devanāgarī/IAST script switcher, Classical pañcama (`savarna`), and light/dark/system Navaratna themes.
  - Includes a toggleable **Classical Maps** overlay (Monsoon Spice & Northern Silk Road corridors, 23 ancient exonyms, and witness halos), per-landmark **Contemporary Maps & Sources** dossiers (~600 BCE – 400 CE) with in-app Rāmāyaṇa (`4.40–43, 4.46`) and Mahābhārata (Pune CE) verse links, searchable exonyms/authors in **Browse**, and an **Ancient Maps (6)** comparison & spotlight tab (Babylonian *Imago Mundi*, Aśoka’s Edicts & *Arthaśāstra*, Megasthenes & Eratosthenes, *Mahābhārata* Jambūkhaṇḍa & Digvijaya, *Periplus* & Pliny, Ptolemy & *Tabula Peutingeriana*).

## 0.51.1 — 2026-12-08
- **Phase A correction asterisk (`*`) & About page note** (`site/build.py`, `site/templates/sarga.html`, `site/static/lean.js`, `site/static/style.css`, `site/templates/about.html`, `tests/test_mbh_errata.py`):
  - Added a small superscript `*` next to the verse number pill on all 2,310 verses corrected in Phase A (2,309 Mahābhārata Traditional verses/sub-verses in `data/mbh/errata_vu.json` + Bhagavadgītā `2.11`).
  - Updated Mahābhārata verse details (`lean.js`) to also explain restored line breaks on single-line-split verses and link directly to `About → #mbh-corrections`.
  - Added a **Corrections to the Mahābhārata Traditional Text (`*`)** section to the About page explaining the asterisk, the counts of word/markup fixes and restored line breaks, and how to inspect each change.

## 0.51.0 — 2026-12-08
- **Mahābhārata Traditional (Kumbakonam) OCR & line-break proofreading — Phase A (2,365 verified fixes, +2,045 metres restored)** (`etl/detect_mbh_errata.py`, `etl/apply_mbh_errata.py`, `data/mbh/errata_vu.json`, `data/gita/errata_vu.json`, `data/normalized/mbh/vu.jsonl`, `data/normalized/gita/vu.jsonl`, `site/build.py`, `site/templates/sarga.html`, `site/static/lean.js`, `tests/test_mbh_errata.py`):
  - Built multi-signal errata detector (`etl/detect_mbh_errata.py`) combining Anvaya, Pune Critical Edition crosswalk, `etl/meter.py` scansion, and SARIT mechanical signatures, plus idempotent applier (`etl/apply_mbh_errata.py`) supporting main verses, sub-verses, and ` / ` line splits.
  - **All 17 MBH Stotras (817 verses) proofread verse-by-verse:** 221 fixes (191 OCR + 30 stray punctuation/brackets), including 39 in Viṣṇusahasranāma (`13.254`, e.g., `13.254.15` `amutāṃśūdbhavo → amṛtāṃśūdbhavo`, `devakinandanaḥ → devakīnandanaḥ`, `trisāma → trisāmā`, `13.254.14` `devavyāso → vedavyāso`), 50 in Taṇḍi Śivasahasranāma (`13.48`), 36 in Bhīṣmastavarāja (`12.46`), and 30 in Dakṣa Śivasahasranāma (`12.290`).
  - **MBH Gītās & Daily Quotes + Bhagavadgītā:** 106 verified OCR fixes across MBH Gītās (53 false positives filtered out), 2 fixes in Daily Quotes (`3.314.119`, `12.174.35`), and `BG 2.11` (`pāṇḍitāḥ → paṇḍitāḥ`).
  - **Corpus-wide mechanical SARIT cleanup:** Stripped all 95 stray footnote-`ka` markers (`ḥka`/`ṃka`) and split 1,940 glued single-line ślokas into metered half-verses (1,901 Anuṣṭubh + 39 longer metres; net +2,045 metres restored).
  - Surfaced transparent `Corrected` notes (`<s>from</s> → to`) in Mahābhārata verse details (`lean.js`), matching Gītā.

## 0.50.1 — 2026-12-06
- **Mahābhārata Traditional (Kumbakonam) clumped-verse repair & inline sub-numbered variant ślokas** (`etl/fix_vu_clumped.py`, `etl/validate_mbh_at.py`, `data/normalized/mbh/vu.jsonl`, `data/mbh/anvaya/vu/`, `site/build.py`, `site/templates/sarga.html`, `site/static/style.css`, `site/static/app.js`, `site/static/search.js`, `site/static/search-worker.js`, `tests/test_subverses.py`, `tests/e2e/subverses.py`):
  - Repaired all 51 SARIT-flattened verses in `data/normalized/mbh/vu.jsonl` (stripping leftover `- aa`/`- ab`/`- aḷ`/`- - a`/`- - b`/`- - c`/`- - ab` markers and inline footnotes/colophons).
  - Split 37 multi-śloka clumped records (`1.64.132` → +86 ślokas, `8.90.15` → +24, `13.173.108` → +25, `9.56.2` → +5 manuscript-`jha` variant ślokas, plus 33 two-to-three śloka clumps) into **174 sub-numbered ślokas** (`1.64.132.1`–`1.64.132.86`, etc.) without shifting any existing print verse numbers (`1.64.133+` unchanged).
  - Rendered sub-numbered ślokas directly in the main verse sequence (**expanded by default**) with a continuous left visual variant line, an **Expand / Contract** toggle bar (plus bottom contract button for passages ≥ 8 ślokas), full per-śloka Anvaya & Kannada/English Tātparya (`--check-align` verified with 0 errors), bookmark/chant/speaker/metre support, and direct search + ref-jump (`1.64.132.2` → `#v132.2`).
  - Cleaned 14 single-verse line-join and colophon records (`8.12.44`, `13.98.31`, `2.61.31`, etc.) into proper 2- or 3-line verses with restored metre detection.

## 0.50.0 — 2026-12-06
- **Android Trusted Web Activity (TWA) for test audience** (`android/`, `site/.well-known/assetlinks.json`, `site/templates/privacy.html`, `site/manifest.webmanifest`, `site/build.py`, `vercel.json`, `.github/workflows/android-twa.yml`, `tests/test_twa.py`):
  - Added a standalone Gradle Android TWA project (`io.github.hmscap.itihasa`, `compileSdk` 36, `targetSdk` 35, `minSdk` 24, `androidbrowserhelper:2.8.0`) wrapping the live Vercel PWA (`https://ramayana-blond.vercel.app/`) with zero duplicate UI code and automatic `versionName`/`versionCode` sync from `site/static/version.js`.
  - Added adaptive & legacy launcher icons and branded splash drawables generated from `site/static/icons/icon-512.png`, deep-link App Links (`autoVerify="true"`), and 4 native Android home-screen long-press shortcuts (Bhagavadgītā, Stotras, Search, Saved).
  - Added Digital Asset Links (`site/.well-known/assetlinks.json` → `dist/.well-known/assetlinks.json` with explicit `application/json` Vercel header), a `/privacy/` page (`site/templates/privacy.html`) required for Google Play Internal/Closed testing, and `android/scripts/setup-signing.sh` for one-command keystore + SHA-256 fingerprint setup.
  - Added `.github/workflows/android-twa.yml` to build downloadable `.apk` (direct test-audience install) and `.aab` (Google Play Internal Testing) artifacts, while keeping the existing web app and PWA 100% intact.

## 0.49.1 — 2026-12-06
- **Precision Sanskrit search & word-boundary highlighting** (`etl/translit.py`, `etl/search_index.py`, `site/static/translit.js`, `site/static/search-worker.js`, `site/static/search.js`, `site/templates/search.html`, `site/static/style.css`):
  - Eliminated false cross-word gluing for single-word queries (`sita` no longer matches `dadāsi tasmād` or `rākṣasī tarjanam`; spaceless phrase matching is reserved for multi-word queries and long sandhi strings ≥ 8 letters).
  - Added consonant-aware `search_key` / `searchKey` keeping dental `s` distinct from palatal/retroflex `ś`/`ṣ` and protecting `kṣ` as its own unit (`sita` no longer matches `śītam`, `rakṣitā`, or `bhāṣitam`, while keeping plain-ASCII aspiration forgiving so `seetha` → `sītā` and `maricha` → `mārīca` still work).
  - Replaced blind mid-word substring matching in default mode with word-level + promoted DCS lemma & sandhi-split Anvaya matching (`sīte`, `rāmo`, `rāmeṇa`, `śrīrāma` rank right at the top instead of behind `parama`/`āśrama`/`hasitam`).
  - Added an opt-in **Broad match** toggle (`?b=1`) plus automatic zero-hit Broad/Meaning suggestion banners (e.g., typing `siva` without `h` offers one-click Broad match for `śiva`).
  - Fixed Kannada/Devanāgarī highlighting at SLP1 word boundaries so visually joined consonant-final pairs like `ವೃತ್ತಮ್ಸೀತಾಯಾಃ` highlight only `ಸೀತಾಯಾಃ` without highlighting `ವೃತ್ತಮ್`.

## 0.49.0 — 2026-12-06
- **Search Tiers 2 & 3 upgrades** (`etl/search_index.py`, `site/build.py`, `site/static/search-util.js`, `site/static/search-worker.js`, `site/static/search.js`, `site/templates/search.html`, `site/static/style.css`):
  - **English & Kannada Meaning search** (`Meaning (EN / ಕ)` mode): Prefix-sharded delta-encoded inverted indices across all 121k+ translated verses (Traditional and Critical editions) with IAST-aware English stemming (`krishna`/`kṛṣṇa`, `bhishma`/`bhīṣma`, `teachings`/`teach`), Kannada vibhakti/vocative stemming (`ಧರ್ಮವನ್ನು`, `ಅರ್ಜುನನೇ`, `ರಥದಲ್ಲಿ`), on-demand inline Tātparya snippets with `<mark>` match highlighting, and a smart cross-mode suggestion banner when a Sanskrit query returns 0 hits.
  - **Sandhi-split Anvaya & DCS grammatical root search**: Sanskrit mode automatically queries sharded Anvaya + DCS lemma indices (`sa` shards) to surface verses where a word was fused by sandhi or inflected from a verbal root (`gam` → `jagāma`/`gacchati`), displaying an `Anvaya / root` badge and highlighted inline Anvaya line.
  - **Cross-work "All works" search**: Search Rāmāyaṇa, Mahābhārata, and Bhagavadgītā together with round-robin result interleaving, work badges, per-work match counts, and cross-epic Character cards.
  - **Speaker & Metre facet filters**: Compact per-verse metre & propagated speaker tables in `search-*-meta.json` with Sanskrit sandhi-aware speaker normalization (`Draupadī`, `Brahmā`, `Umā`, `Sauti`, `Śrībhagavān`, etc.) and one-click filter reset.
  - **Off-main-thread Web Worker & UX polish**: Index loading, normalization, scanning, and shard intersection run in `search-worker.js` so 96k-verse Mahābhārata queries never block the UI, plus recent searches and quick-try example chips.
  - Added `tests/test_search.py` (Python↔JS parity for FNV-1a hashing, stemming, sharding, delta coding, and speaker normalization) and Playwright E2E suite `tests/e2e/search2.py`.

## 0.48.0 — 2026-12-06
- **Mahābhārata Anvaya alignment repairs**: Realigned 164 shifted or boundary-split verses across 31 adhyāyas (`1.2`, `1.106`, `1.109`, `1.254`, `6.6`, `6.64`, `6.95`, `6.119`, plus 23 isolated boundary pairs across Parvas 1, 2, 6, 7, 8, 12, 13) strictly to their `vu.jsonl` lines, and added `--check-align` per-line phonetic recall verification to `etl/validate_mbh_at.py` (0 errors across all 96,415 verses).
- **Search Tier 1 upgrades** (`etl/translit.py`, `site/static/translit.js`, `site/static/search.js`, `site/templates/search.html`, `site/static/style.css`):
  - Multi-word AND search (matches verses containing all query words even when non-adjacent, while still matching sandhi-joined phrases).
  - Direct verse/chapter reference jump (e.g., `2.47` on Gītā, `1.1.1` on Rāmāyaṇa/Mahābhārata).
  - Phonetic normalizer fixes with Python↔JS parity (`test_search_query_parity`): anusvāra `m`/`n` symmetry (`ahamkara`, `samkhya`, `samsara`/`sansara`), medial visarga (`duhkha`, `nihspriha`, `tapahsvadhyaya`), `chh` (`chhandas`), mixed IAST+ASCII (`bhīshma`), and secondary Indian-English variants (`krushna`/`rushi` for `ṛ`, `gnana`/`gyana` for `jñ`, `aum` for `oṃ`).
  - 5-tier relevance ranking (exact diacritic/script → primary word-start → variant word-start → primary substring → variant substring), word-level `<mark>` match highlighting, "Show more" pagination, active-script-only rendering, cached stotra keys, and Character cards from `names.json`.

## 0.47.1 — 2026-12-05
- **Anvaya Grammar & Prose Polish**: Restored 12 Mahābhārata half-verses flagged by length-ratio audit, removed the stray SARIT bracket in MBH `12.7.34`, fixed grammar/punctuation slips (`Ram 3.64.35`, `BG 1.27` + 8 enjambed Gītā commas, `MBH 2.47.9`, `MBH 12.23.49`), added paired double-quote → curly quote (`“…”`) support to `render_prose()` / `Translit.renderProse()` with Python↔JS parity tests, and normalized classical *mo'nusvāraḥ* (`-m` vs `-ṃ`) and residual common external sandhis (`caiva`, `tathaiva`, `yadyapi`, `tathāpi`, `nāsti`, etc.) across 9,890 entries.

## 0.47.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 14C (+4,815 VU verses across 112 adhyāyas; 96,415 total — 100% COMPLETE)**: Completed **Śānti Parva** (Parva 12, all 375 adhyāyas, 15,145 verses), finishing **all 18 Mahābhārata parvas** (96,415 Traditional/Kumbakonam verses across 2,310 adhyāyas, with 71,944 / 73,821 Pune Critical Edition verses resolved automatically via crosswalk — 100% of crosswalked CE verses).

## 0.46.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 14B (+5,105 VU verses across 126 adhyāyas; 91,600 total)**: Added **Śānti Parva** (Parva 12) Adhyāyas 138–263 (5,105 verses — 95.0% of the Mahābhārata complete across 2,198 adhyāyas), with automatic Pune Critical Edition crosswalk resolution.

## 0.45.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 14A (+5,225 VU verses across 137 adhyāyas; 86,495 total)**: Added **Śānti Parva** (Parva 12) Adhyāyas 1–137 (5,225 verses — 89.7% of the Mahābhārata complete across 2,072 adhyāyas), with automatic Pune Critical Edition crosswalk resolution.

## 0.44.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 13B (+6,098 VU verses across 159 adhyāyas; 81,270 total)**: Completed **Vana Parva** (Parva 3, all 313 present adhyāyas, 12,129 verses; 17 of 18 parvas now complete — 84.3% of the Mahābhārata), with automatic Pune Critical Edition crosswalk resolution.

## 0.43.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 13A (+6,031 VU verses across 154 adhyāyas; 75,172 total)**: Added **Vana Parva** (Parva 3) Adhyāyas 1–156 (154 adhyāyas, 6,031 verses — 78.0% of the Mahābhārata complete), with automatic Pune Critical Edition crosswalk resolution.

## 0.42.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 12B (+5,697 VU verses across 139 adhyāyas; 69,141 total)**: Completed **Anuśāsana Parva** (Parva 13, all 274 adhyāyas, 11,173 verses; 16 of 18 parvas now complete — 71.7% of the Mahābhārata), with automatic Pune Critical Edition crosswalk resolution.

## 0.41.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 12A (+5,476 VU verses across 135 adhyāyas; 63,444 total)**: Added **Anuśāsana Parva** (Parva 13) Adhyāyas 1–135 (5,476 verses — 65.8% of the Mahābhārata complete), with automatic Pune Critical Edition crosswalk resolution.

## 0.40.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 11B (+5,445 VU verses across 132 adhyāyas; 57,968 total)**: Completed **Ādi Parva** (Parva 1, all 260 adhyāyas, 10,997 verses; 15 of 18 parvas now complete — 60.1% of the Mahābhārata), with automatic Pune Critical Edition crosswalk resolution.

## 0.39.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 11A (+5,552 VU verses across 128 adhyāyas; 52,523 total)**: Added **Ādi Parva** (Parva 1) Adhyāyas 1–128 (5,552 verses; past halfway across the entire Mahābhārata), with automatic Pune Critical Edition crosswalk resolution.

## 0.38.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 10B (+5,255 VU verses across 88 adhyāyas; 46,971 total)**: Completed **Droṇa Parva** (Parva 7, all 200 adhyāyas, 9,882 verses; 14 of 18 parvas now complete), with automatic Pune Critical Edition crosswalk resolution.

## 0.37.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 10A (+4,627 VU verses across 112 adhyāyas; 41,716 total)**: Added **Droṇa Parva** (Parva 7) Adhyāyas 1–113 (112 adhyāyas, 4,627 verses; 1,000 Mahābhārata adhyāyas now complete), with automatic Pune Critical Edition crosswalk resolution.

## 0.36.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 9 (+6,739 VU verses across 196 adhyāyas; 37,089 total)**: Added complete **Udyoga Parva** (Parva 5, 196 adhyāyas, 6,739 verses; 13 of 18 parvas now complete), with automatic Pune Critical Edition crosswalk resolution.

## 0.35.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 8 (+5,203 VU verses across 104 adhyāyas; 30,350 total)**: Completed **Bhīṣma Parva** (Parva 6, all 122 adhyāyas, 5,903 verses; 12 of 18 parvas now complete), with automatic Pune Critical Edition crosswalk resolution.

## 0.34.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 7 (+4,982 VU verses across 101 adhyāyas; 25,147 total)**: Added complete **Karṇa Parva** (Parva 8, 101 adhyāyas, 4,982 verses), with automatic Pune Critical Edition crosswalk resolution.

## 0.33.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 6 (+4,544 VU verses across 118 adhyāyas; 20,165 total)**: Added complete **Āśvamedhika Parva** (Parva 14, 118 adhyāyas, 4,544 verses), with automatic Pune Critical Edition crosswalk resolution.

## 0.32.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 5 (+4,360 VU verses across 103 adhyāyas; 15,621 total)**: Added complete **Sabhā Parva** (Parva 2, 103 adhyāyas, 4,360 verses), with automatic Pune Critical Edition crosswalk resolution.

## 0.31.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 4 (+3,594 VU verses across 66 adhyāyas; 11,261 total)**: Added complete **Śalya Parva** (Parva 9, 66 adhyāyas, 3,594 verses), with automatic Pune Critical Edition crosswalk resolution.

## 0.30.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 3 (+3,494 VU verses across 78 adhyāyas; 7,667 total)**: Added complete **Virāṭa Parva** (Parva 4, 78 adhyāyas, 3,494 verses), with automatic Pune Critical Edition crosswalk resolution.

## 0.29.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 2 (+2,724 VU verses across 86 adhyāyas; 4,173 total)**: Added complete **Sauptika Parva** (Parva 10, 18 adhyāyas, 815v), **Strī Parva** (Parva 11, 27 adhyāyas, 811v), and **Āśramavāsika Parva** (Parva 15, 41 adhyāyas, 1,098v), with automatic Pune Critical Edition crosswalk resolution.

## 0.28.0 — 2026-12-05
- **Mahābhārata Anvaya & Tātparya — Stage 1**: Built staged Mahābhārata Anvaya support on lean pages (`site/build.py`, `site/templates/sarga.html`, `site/static/lean.js`, `etl/validate_mbh_at.py`) with `Anvaya`, `Tātparya`, and `Pada-artha` study pills on adhyāyas with Anvaya and automatic Pune Critical Edition crosswalk resolution.
- **Stage 1 coverage (1,449 VU verses across 36 adhyāyas; 1,267/1,273 CE verses via crosswalk)**: Complete **Mausala Parva** (Parva 16, 301v), **Mahāprasthānika Parva** (Parva 17, 111v), **Svargārohaṇa Parva** (Parva 18, 337v), and **Bhīṣma Parva 6.25–42** (Bhagavadgītā section, 700v).

## 0.27.0 — 2026-12-05
- **Bhagavadgītā Anvaya & Tātparya**: Added Sanskrit prose word order (`anvaya_iast`, rendered in Kannada, Devanāgarī, or IAST via `renderProse()`), Kannada Tātparya (`tatparya_kn`), and optional English Meaning (`tatparya_en`) for all **701 verses** across all 18 adhyāyas plus the **9 Dhyāna ślokas** (`data/gita/anvaya/vu/s000.json`–`s018.json`), with 100% crosswalk resolution for all 700 Pune Critical Edition verses + 9 Dhyāna ślokas.
- **Reader UI**: Enabled script-aware `Anvaya` and `Tātparya` pill toggles on Bhagavadgītā pages (`site/templates/sarga.html`, `site/static/app.js`, `site/build.py`) and updated the About page (`#anvaya`).

## 0.26.4 — 2026-12-05
- **Anvaya readability & prose transliteration**: Added `render_prose()` / `Translit.renderProse()` to keep word spaces after consonant-final words in Anvaya prose, turn paired single quotes into curly quotes without affecting word-internal avagrahas, and render standalone `.` as `।` in Brahmic scripts (preserving `...`). Updated the Anvaya UI to support multi-script display (`knda-deva` / `all`), script-aware fonts and `--verse` sizing, clause line-breaks, *adhyāhāra* & punctuation styling, and left accent bars.

## 0.26.3 — 2026-11-29
- **Anvaya & Tātparya polish**: Moved the AI-drafted disclaimer from individual verses to the About page (`#anvaya`), and made English Tātparya opt-in via Settings (`English Tātparya`, off by default).

## 0.26.2 — 2026-11-29
- **Service Worker (`site/sw.js`)**: Use network-first (with `vr-data` offline fallback) for HTML page navigations so updated sarga pages (Anvaya/Tātparya/Pada-artha pill toggles and newly restored sargas) appear immediately without stale cache.

## 0.26.1 — 2026-11-29
- **Anvaya / Tātparya / Pada-artha pill toggles**: Added script-aware capsule buttons (`● ಅನ್ವಯ`, `◆ ತಾತ್ಪರ್ಯ`, `≡ ಪದಾರ್ಥ` / Devanāgarī / IAST) in the sarga header on Rāmāyaṇa pages, persisted across sargas via `vr-prefs`, matching the Kāvya reader.

## 0.26.0 — 2026-11-28
- **Vālmīki Rāmāyaṇa Anvaya & Tātparya**: Added Sanskrit prose order (`anvaya_iast`, rendered in Kannada, Devanāgarī, or IAST) and Kannada & English meanings (`tatparya_kn`, `tatparya_en`) for all **23,630 verses** across all **648 sargas** of the Traditional Vulgate (`data/ram/anvaya/vu/`), plus all **471 CE-only** verses (`data/ram/anvaya/ce/`) and crosswalk resolution for the Baroda Critical Edition.
- **Restored Yuddha Kāṇḍa ending (Sargas 129–131)**: Restored the missing final 3 sargas (244 ślokas, including Bharata's reunion and Śrī Rāma's Paṭṭābhiṣeka & Phalaśruti) from Sanskrit Wikisource (`etl/restore_yuddha_end.py`) and updated the edition crosswalk.
- **Transliteration & Sandhi Errata**: Applied **19,393** verified corrections (`data/ram/errata_vu.json`, `etl/apply_ram_errata.py`) to `data/normalized/vu.jsonl` across 10,748 verses, reducing unidentified metres from 7,697 to 976 and clearing 78 of 88 `source_noise` flags.
- **Reader UI**: Tapping any Rāmāyaṇa verse or study icon now opens Anvaya, Kannada Tātparya, and English Meaning above the DCS word-by-word analysis (`site/build.py`, `site/templates/sarga.html`, `site/static/app.js`, `site/static/style.css`).

## 0.25.0 — 2026-11-18
- Upākhyānas: 54 more Mahābhārata tales (119 in all; 93 from the Mahābhārata): Pauṣya, Pauloma, Ruru, Kaca and Devayānī, Aṇī-Māṇḍavya, Jarāsandha's and Śiśupāla's births, Mārkaṇḍeya's tales (the frog princess, Vāmadeva's horses, Skanda's birth), the Yakṣa's questions, Dambhodbhava, the man in the well, Balarāma's pilgrimage tales, the pigeon and the fowler, Śuka, Upamanyu, Nṛga, Naciketas, Saṃvarta and Marutta, and more.
- Filter the tales by who tells them (Lomaśa, Mārkaṇḍeya, Bhīṣma on the bed of arrows, Balarāma's pilgrimage…).
- Gaps in our copies of the texts are now shown where they are: "Adhyāyas 109–110 are missing in our copy of the Traditional Text; Next goes on to 111", and the same for missing verses (Kumbakonam: Vana 109–110, Droṇa 15, 137–138 and a few verses elsewhere; Pune: Ādi 1.151.25–51, Sabhā 2.41.34–41). A test pins the list.
- Kumbakonam Vana 3.161: the verse numbered 180 in the source is verse 80 (etl/fix_vu_numbering.py).

## 0.24.0 — 2026-11-18
- Pariśiṣṭa → Upākhyānas: 65 tales told inside the two epics (26 in the Rāmāyaṇa, 39 in the Mahābhārata), each with who tells it to whom and why, a short note in Kannada and English, its range in both editions, and Read / Chant / Daily. Long tales open on their adhyāya list (Nala 28 adhyāyas) and read part by part.
- Tales told in both epics link to each other (Ṛṣyaśṛṅga, the descent of the Gaṅgā, Yayāti, Agastya, Vasiṣṭha and Viśvāmitra, Vṛtra; the Rāmopākhyāna links to the Rāmāyaṇa); a tale links to the gītās and hymns inside it (Vyādhagītā, Garuḍa's hymn).
- Which tales: the Mahābhārata's own list in the Parvasaṅgraha (Ādi 2), the Pune edition's section names, and the usual lists for the Rāmāyaṇa. Researched and range-checked by agents against the text; boundaries adjusted after an independent check.

## 0.23.1 — 2026-11-17
- The edition switch under a sarga title ("⇄ Pune Text 6.23") is always shown; it was hidden whenever the other text was switched off in Settings, which is the default.
- The bottom tab bar shows a label under every icon (Home, Search, Saved, Dictionary), not only under the current one.

## 0.23.0 — 2026-11-17
- Navigation: ‹ in the header is now a true Back. The tab keeps a trail of the pages it has shown (site/static/nav.js); ‹ goes one step back on it and names where it goes ("‹ Home", "‹ ಸುಂದರಕಾಂಡ"). Before, ‹ opened the parent page as a new page, so Back from a sarga walked through the kāṇḍa list and the Read page you never visited.
- › Forward appears after going back. Long-press (or right-click) ‹ for the last few places.
- Sideways moves replace the page instead of stacking history: Previous/Next, the jump sheet, the edition switch, the crumbs, the works switch. With nothing behind (a shared link, a fresh launch), ‹ goes to the parent page and replaces this one.
- Read page and kāṇḍa / parva pages redesigned in the new look: unit cells like Home, sarga rows as cards with a number pill, and a "Continue here" card pinned on the kāṇḍa you are reading.

## 0.22.0 — 2026-11-17
- New look, "Navaratna": one colour system for the whole app (site/static/theme.css). Ground, card, ink, muted, rule, and one hue per work in four roles (tint, text-on-tint, fill, base): Rāmāyaṇa lapis, Mahābhārata ruby, Gītā emerald, Pariśiṣṭa topaz; light and dark.
- The four works are a segmented switch at the top of every page.
- Home: the greeting and pañcāṅga card become one date strip ("TUE 17 NOV · ಕಾರ್ತಿಕ ಶುಕ್ಲ ಅಷ್ಟಮೀ · ಧನಿಷ್ಠಾ") that opens the full pañcāṅga; the śloka card is a light gold leaf; "Continue reading" shows the latest work as a card in its colour and every other work (and the last stotra or gītā) as a chip; units are a quiet two-column list.
- Settings, simplified to one sheet: script (with Kannada letters only when Kannada is shown), size A− / A+, text to show (Traditional / Pune or Baroda / Both, so both can never be off), theme icons, metre marks, pañcāṅga place (city list or your location), offline, Kannada spelling, and the version with "Check for updates".
- Pariśiṣṭa: stotra and gītā chips take the colour of the epic they come from.

## 0.21.0 — 2026-11-17
- Home: a pañcāṅga readout under the greeting, computed on the device (new `site/static/panchanga.js`, adapted from the VedaAlokana app): one line "Kārtika Śukla Aṣṭamī", and on tap saṃvatsara, ṛtu, ayana, vāra, tithi, nakṣatra and yoga with their ending times, karaṇa, sunrise and sunset. Names follow the script setting (Kannada, Devanāgarī, IAST). Place: Bengaluru by default for Indian time zones, or "use my location". Open/closed is remembered.
- Home: Today's śloka can be folded to its title and first line, and the choice is remembered.

## 0.20.1 — 2026-11-17
- Release of 0.20.0 (its last commit did not change version.js, so Vercel skipped the build).

## 0.20.0 — 2026-11-16
- Mahābhārata speaker lines ("dhṛtarāṣṭra uvāca", "sañjaya uvāca") now stand above the verse they introduce, as in the Gītā section, instead of running on as a verse line. In the Traditional text about 6,000 of them had been attached to the end of the previous verse. Both sources mark these lines; `etl/split_speakers.py` reads the marks (Kumbakonam `rend="speak"` and its `…x` id, Pune lines without a pāda letter) and moves them to a `spk` field.
- With the speaker lines out, about 12,700 more verses get their metre.
- Pune text: 37,063 lines from 431 Appendix I passages (lines some manuscripts add, outside the critical text) had been run into the verse they follow. They now sit in a closed fold, "Pune Appendix I, No. …", under that verse.
- Cross-walk recomputed: links that matched only a speaker line are gone; about 7,500 Traditional verses found only in a Pune appendix passage get a new badge, "In an Appendix I passage of the Pune Text", linking to the verse it follows.

## 0.19.0 — 2026-11-16
- Gītās that run over several adhyāyas (Anugītā, Brāhmaṇagītā and others) open on an adhyāya list first: one row per adhyāya with its opening words and verse count, edition tabs, Read from the start and Chant. Back from the reader lands on that list; Back from the list lands on the gītā in Gītās.

## 0.18.3 — 2026-11-16
- Pariśiṣṭa home: Stotras and Gītās come first, Chandas last; the Stotras and Gītās rows carry chips for the first eight items (opening that item in its list) and "+N more"; Characters has a chip for each epic. The switch chips on the sub-pages follow the same order.

## 0.18.2 — 2026-11-16
- Pariśiṣṭa pages (Chandas, Characters, Stotras, Gītās) have a row of chips to switch between them.

## 0.18.1 — 2026-11-16
- Pariśiṣṭa: the four entries are now chips with an icon, a colour, a short line and a count (metres, hymns, gītās).

## 0.18.0 — 2026-11-16
- Pariśiṣṭa → Gītās: 25 teachings inside the Mahābhārata called gītās (besides the Bhagavadgītā): the Anugītā (35 adhyāyas) with the Brāhmaṇagītā inside it, Vyādhagītā, Sanatsujātīya, Parāśara, Haṃsa, Piṅgalā, Maṅki, Bodhya, Vṛtra, Yājñavalkya and others, with notes in Kannada and English. A link from the Gītā home page.
- Gītās that run over several adhyāyas are read part by part: the bar shows "Part 3 of 35", the end of each part has Next part, and chant carries on into the next part. Back leaves in one step and lands on the gītā in the list. Read, Chant and Daily as for stotras; search finds gītās.
- `data/gitas.json` (loc may span adhyāyas: `s2`), checked by `etl/stotras.py check data/gitas.json` in the tests. The Uttara Gītā and the Aṣṭāvakra Gītā are not in either edition; gītās outside the Mahābhārata are not included.

## 0.17.1 — 2026-11-16
- Kāṇḍa and parva lists: long first lines wrap instead of making the page scroll sideways on phones.
- Release note: Vercel builds only when the last commit changes `site/static/version.js`; 0.17.0 reached main with a later commit on top, so it is released as 0.17.1.

## 0.17.0 — 2026-11-16
- Back (‹) in the header now always goes up one level: sarga → kāṇḍa/parva list → Read → Home. It no longer goes to the edition page ("Traditional Text (Vulgate …)"), the Critical text or the previous sarga.
- Previous / Next, swipes, the edition switch and the jump sheet replace the page instead of adding to history, so the phone's Back leaves reading in one step.
- Sarga header: the breadcrumb is the work and the kāṇḍa; a small edition switch (shown only when the other text is switched on) opens the same sarga in the other text, with ⓘ linking to About → Editions.
- Tap the sarga title (▾) to jump to any kāṇḍa / sarga from a grid (last read underlined).
- Badges such as "Different reading in the Baroda Text" open a peek sheet with that verse and the differing words marked, instead of leaving your text.
- Pages opened from a verse (characters, metres, stotras, search, Saved, About) show a "‹ Back to …" pill that returns to that verse.

## 0.16.3 — 2026-11-16
- A stotra that begins deep in a chapter now opens at its first verse; before, the page could scroll to the end of the stotra.

## 0.16.2 — 2026-11-16
- Opening a stotra shows only its own verses, not the ones before and after in the chapter. A line above says how many, with "Show the whole chapter" to see the rest.

## 0.16.1 — 2026-11-16
- Stotras list: openings cut to one line (Nārada's hymn no longer fills a page), deity chips (Viṣṇu, Śiva, Devī, Sūrya, others), a search box, and Read / ▶ Chant / ☆ Daily on each card. The address keeps the stotra you opened, so Back lands on it.
- Reader: a stotra bar under the header (name, verse position and progress, ▶ Chant); ‹ and the header Back go to the list at that stotra, not to the parva or kāṇḍa page. An end card after the last verse offers Chant, the next stotra, Back to list and Daily.
- Chant just the stotra: chant opens on the stotra's verses only, with a repeat counter (×1, ×3, ×11, ×108); closing a chant started from the list returns to the list.
- My daily stotras: pin stotras to the top of the Stotras page and tick them off each day (a completed chant ticks it). Kept on this device and included in the bookmarks export.
- The editors' running numbers ([1] … [171]) inside the Pune text of Nārada's hymn (12.325.4) are no longer shown.

## 0.16.0 — 2026-11-16
- Pariśiṣṭa → Stotras: 24 well-known hymns inside the epics (7 Rāmāyaṇa, 17 Mahābhārata), e.g. Ādityahṛdayam, Viṣṇusahasranāma, Bhīṣmastavarāja, the two Śivasahasranāmas, the Durgā stotras, Arjuna's hymn in Gītā 11. Each shows its name in your script, who praises whom, the opening line, a one-line Kannada and English note, and links per edition with the verse count (or "Only in the Traditional text").
- A link opens the reader with the hymn's verses marked (`#vA-B`). Site search lists matching stotras above the verse results.
- `data/stotras.json` (with sources for each hymn) and `etl/stotras.py` (find / show / heads / check). Ranges are checked in tests. The list was researched and the ranges checked by Claude agents; the notes are not yet reviewed by a Kannada reader.

## 0.15.1 — 2026-11-16
- Bookmarks can be exported to a file and imported back (Bookmarks sheet → Export / Import). Import adds to what is already there; nothing is overwritten. Works for moving bookmarks between devices.

## 0.15.0 — 2026-11-16
- Bookmarks: a ☆ in every verse row bookmarks that verse (the sarga/adhyāya "Save" button is now "Bookmark"). Each text keeps its own bookmarks, on this device.
- A strip of the text's latest bookmarks sits under the title of every reading page, with the one you are on highlighted, and at the top of each text's Home and Read pages (the Read page also has "Continue reading"). "See all" opens a list sheet with a tab per text, grouped by kāṇḍa / parva, in your script, with remove.
- New `static/bookmarks.js` and `data/units.json` (unit names in three scripts). Bookmarks share the old Saved list, so earlier saves appear as bookmarks and the Saved page still shows everything.

## 0.14.1 — 2026-11-15
- One śloka a day for the whole app: the Rāmāyaṇa, Mahābhārata and Gītā home pages now show the same card, drawn from all 148 well-known verses together (`data/daily/` at the site root). The card names its text ("Mahābhārata · Udyogaparva 35.52") and Read, Save and Share use that text, whichever page you are on.

## 0.14.0 — 2026-11-15
- Today's śloka now comes from a set of well-known, often-quoted verses (37 Rāmāyaṇa, 53 Mahābhārata, 58 Gītā; `data/daily/quotes_*.json`) instead of 365 random ones, with a Kannada and an English meaning on the card face and on the shared picture. Some are from the Traditional text, some from the critical text, whichever has the verse (Read opens that one). The verses were chosen and the meanings written by Claude; not yet reviewed.

## 0.13.1 — 2026-11-14
- Today's śloka card simplified: it shows only the verse, with where it is from in words (kāṇḍa/parva and number, in the chosen script) and the metre. Round buttons are now ⋯, Share and Read; the ⋯ menu holds Another śloka, Back to today's, Save, Word by word, and Metre, place and other text. The five dots are gone (tap or swipe still turn the card).

## 0.13.0 — 2026-11-14
- Bottom bar: the Read item is gone (Home, Search, Saved, Dictionary); Read stays in the top menu and the Home chips.
- Settings sheet reorganised into groups (Text, Appearance, Show, Offline) with a live preview verse at the top; "Classical pañcama" moved under Advanced.
- Settings → Downloads: save one chip (kāṇḍa or parva) at a time for offline reading, with progress, Cancel, Remove, "all of this work" and the storage used (`static/downloads.js`, same cache and `data/offline.json` as the About page; packs now carry work, text, chip and names).

## 0.12.0 — 2026-11-14
- Pariśiṣṭa → Characters: 42 Rāmāyaṇa and 81 Mahābhārata characters (`data/characters/`), each with role, epithets, description (Kannada and English), relations and key moments linked to verses. Every cited verse is checked to name the person (`etl/check_characters.py`); `etl/find_verses.py` helps choose citations.
- Character pages with a relationship circle (family, teacher, ally, opposed, killed by), key moments, and mentions per kāṇḍa/parva counted from the critical texts' word analysis (`etl/characters.py`). Family trees: Ikṣvāku, Mithilā, vānaras, rākṣasas; Kuru, Pāñcāla, Yādava (open at the founder, with a "Whole tree" view).
- Word-by-word panel: a word that names a character links to their page.
- Descriptions and all Kannada text written by Claude, not yet reviewed.

## 0.11.1 — 2026-11-14
- Reader layout "B1": each verse opens with a header row (reference pill k.s.v in the script's digits, which is the verse-details button; the metre; the word-by-word icon on the right) and the text uses the full width; the side number column is gone, later half-lines are indented 1.2em, wrapped lines align with their own line, and verses end with a plain ॥ (the pill carries the number). Rāmāyaṇa, Mahābhārata and Gītā, both editions.
- Work chips in a 2×2 grid on phones (four in a row from 40rem), full names.
- Verse-of-the-day card: left-aligned couplet with wrapping lines; a long compound shrinks the verse to fit (`fitVerse` in home.js) instead of widening the page. `tests/e2e/layout.py` checks that no main page scrolls sideways at 360 and 390px.

## 0.11.0 — 2026-11-14
- Fonts and verse layout follow the Kāvya app. Self-hosted (subset WOFF, `etl/make_fonts.sh`): Noto Serif Kannada (Noto Sans Kannada as an option, "Kannada letters" in Options, `data-knfont`), Noto Serif Devanagari, Cormorant Garamond (IAST, italic), Plus Jakarta Sans (UI); Tiro and Alegreya removed. Verses in weight 500, line-height 1.62, every half-line after the first indented 14px, dandas and verse numbers in the accent colour (`.d`), in the reader, Mahābhārata, Gītā, chant view, home cards and appendix examples.
- The pañcama switch is now "Classical pañcama" and changes Kannada only (class nasal everywhere before a stop); Devanāgarī keeps the source spelling, and its alternative copy is no longer written into the pages.

## 0.10.3 — 2026-11-11
- Hosting moves to Vercel (https://ramayana-blond.vercel.app/). `vercel.json` gains `ignoreCommand`: Vercel builds only when `site/static/version.js` changes. The Pages workflow is replaced by `.github/workflows/tests.yml` (tests and a full build, no deploy). Shared verse cards print the new address (`SITE` in `build.py`).

## 0.10.2 — 2026-11-10
- Chant view, Page layout (and its PDF/print export): each śloka is a block of its own (`.cv`, `.pv`, hanging indent) instead of verses flowing together in one paragraph, so a verse ending (॥ n ॥) no longer shares a line with the next verse's beginning.

## 0.10.1 — 2026-11-10
- Gītā text review. 228 typing slips in the Kumbakonam (SARIT) Gītā corrected in 186 verses (`data/gita/errata_vu.json`, applied to `data/normalized/mbh/vu.jsonl` by `etl/apply_errata.py`, so the Mahābhārata reader shows the same text): the systematic stray "ka" (`tattvadarśibhiḥka`), n/r (`aśrute`), vakra for vaktra (7×, ch. 11), sañjate for sajjate, dropped and swapped letters, missing half-verse breaks (5.28, 9.25, 9.31), 18.44 garbled. All 700 verses proofread by Sonnet agents, every correction checked by Opus against Pune and the vulgate; six proposals rejected as genuine readings or superseded. Verse details show what was corrected ("Corrected" row).
- Kumbakonam 13.26 was two printed verses keyed as one record: split again (`SPLIT` in `etl/extract_gita.py`), so Traditional ch. 13 runs 1–35 as printed and the Gītā cross-walk is complete (700/700 Pune; 700/701 Traditional, 13.1 has no Pune twin). Traditional verses that scan: 653 → 697.
- Speaker lines inside a verse (1.21, 1.28) are shown before the half-verse they introduce (`speaker_at`, `span.spk`, outside chant view's lines).
- Markup no longer reaches the page, in both epics: GRETIL's `;` between pādas (4,580 Pune Mahābhārata records) becomes a pāda break (`etl/fix_pada_markers.py`, `ingest_mbh.split_padas`); Kumbakonam words split across pādas with `- ` are joined and nukta letters ऩ ऱ read as न र (`ingest_mbh.join_split_words`; Kumbakonam re-ingested from SARIT at the pinned commit, 1,092 records changed, the rest byte-identical). With real pāda breaks 729 more Pune verses get a metre (Upajāti mixed, Puṣpitāgrā, Rucirā, Aparavaktra, Praharṣiṇī, Vasantatilakā); 12 irregular ones lose a label they only had by an arbitrary split. Chandas: Vasantatilakā added (16 metres).
- Kannada script: a nasal before a stop of its own class is shown as anusvāra (ಸಂಗ, ಪಂಚ, ಅಂತ), whatever the source spelling, inside a word only (`anusvara_before_stops` in `translit.py` and `translit.js`); the Homorganic nasals option still shows ಙ್ಗ etc.; Devanāgarī and IAST unchanged.
- Tests: `tests/test_gita.py` (counts, only Sanskrit letters, errata applied and idempotent, speaker placement, markup in both epics), `tests/test_translit.py` (anusvāra rule).

## 0.10.0 — 2026-11-10
- Bhagavadgītā as a third work (`gita/`, chip beside the two epics). `etl/extract_gita.py` takes it out of the Mahābhārata data (Kumbakonam Bhīṣma 25–42, Pune 23–40) into `data/normalized/gita/{vu,ce}.jsonl` (700 records each, uids `BG-VU-02-047`, with `speaker` and `mbh_uid`); `data/crosswalk/gita/` is the Mahābhārata cross-walk translated through `mbh_uid` and repaired (698 of 700 match). `WORKS["gita"]` in `site/build.py` has one unit (`single=True`): pages are `gita/<ed>/1/<adhyāya>/`, refs are adhyāya.verse, `load_recs()` maps `{ch, v}` onto k/s/v. Non-lean pages (all three scripts in the HTML).
- Speaker lines (arjuna uvāca …) are shown above the verse they introduce (Kumbakonam prints them at the end of the previous verse). Kumbakonam's chapter 13 has the extra verse 13.1 and prints 13.25–26 as one record (numbered to 35).
- Gītā Dhyāna: the nine verses as adhyāya 0 (`data/gita/dhyana.json`, readings cross-checked across several published texts, variants recorded). Adhyāya names from `data/gita/chapters.json`; home and Read show 18 adhyāya cards (`etl/gita_art.py`); 365 verse-of-the-day cards from the Traditional text (`build_daily_gita`, no words card yet).
- Links both ways: Mahābhārata Bhīṣma adhyāyas that hold the Gītā link to it; each Gītā verse's details link to its place in the Mahābhārata.
- Data fix: GRETIL's additions to Pune 6.23.1 (the Gītā nyāsa and dhyāna preface) and 6.40.78 (a 246-line appended dialogue) were not Mahābhārata text; `etl/fix_mbh_gita_preface.py` removes them (saved to `data/gita/`) and the four affected Mahābhārata cross-walk entries are now matches.
- JS: per-work keys generalised (`offGita`, `vr.last.gita`, save ids, share card title from `data-work-kn` / `data-site`). Chandas still counts the two epics only (`EPICS`).
- Tests: `tests/test_gita.py`, `tests/e2e/gita.py`.

## 0.9.0 — 2026-11-06
- Pariśiṣṭa (appendix): a third chip beside the two works, opening `appendix/`. First section: Chandas, an index of the 15 metres found in the two epics (`etl/chandas.py` counts the stored metre labels of all four texts; `build_appendix` in `site/build.py` writes `appendix/chandas/` and one page per metre). Each metre page has its pāda pattern, counts per kāṇḍa or parva in both editions, eight verses to read (script-aware, with scansion, linked into the reader) and, for rare metres, every verse reference.
- "Parvan" is now "Parva" everywhere it is shown (the Sanskrit word is parva; parvan is the stem).

## 0.8.2 — 2026-11-06
- Work chips, kāṇḍa/parvan cards and sheet title, headings, breadcrumbs, side rail and strips now follow the script choice (Kannada, Devanāgarī or IAST) instead of always showing Kannada: `sx()` in `build.py` writes all three, `.sx-*` rules in `style.css` show one.

## 0.8.1 — 2026-11-05
- Back from the dictionary: a card link saves `vr.ret` (page, verse, word) in sessionStorage and adds `?from=` to the dictionary URL; `dict.js` reopens the word panel and card when the page is reached by Back or from the dictionary. The dictionary's pill reads "← 1.1.1" and returns there.
- The dictionary follows Itihāsa's theme (`vr-prefs.theme`, also live through the `storage` event); its own Theme control is replaced by a note. `build_dict` patches `index.html`, `app.js` and the version (`1.1.4-itihasa.2`, so installed copies fetch the patched shell).

## 0.8.0 — 2026-11-05
- Dictionary inside the app: `vendor/kosha/` (copied from hms-cap/VedaAlokana at the commit in `SOURCE.txt` by `etl/sync_kosha.sh`) is built to `dist/dict/` unchanged apart from a back link to Itihāsa (`build_dict` in `site/build.py`). Bottom bar link `a.ext` → `dict/kosha/` (replaces the 0.7.1 external link). The app keeps its own service worker and offline download.
- Word look-up: tapping a word in the word-by-word panel opens a dictionary card under it (`site/static/dict.js`, loaded on sarga pages; reuses the app's `kosha.js` and `search-key.js` by dynamic import on first tap). Matching by sound key; about 83% of word occurrences have an entry.
- `.wbw-list li` rules are now `.wbw-list > li`. Tests: `tests/test_dict.py`, `tests/e2e/dict.py`.

## 0.7.1 — 2026-11-05
- Bottom bar: fifth link "Kosha" (`a.ext`, new tab) to https://hms-cap.github.io/VedaAlokana/web/kosha/ (Śabdārtha Kaustubha). Tab bar grid is 5 columns.

## 0.7.0 — 2026-11-03
- Mahābhārata word by word. `etl/ingest_dcs.py --work mbh` reads the DCS `mahabharatam.txt` into `data/normalized/mbh/words.jsonl.gz` (72,711 of 73,821 Pune verses; the Bhagavadgītā 6.23–40, 7.173 and about 300 scattered verses have none). `site/build.py` writes a `words.json` per Pune adhyāya (115 MB in all); Traditional verses that match a Pune verse use that verse's words. `lean.js` adds the word icon, the details link to the other text and the "Word by word" button; `app.js` takes the words URL relative to the work root (`data-wroot`).
- Kumbakonam-to-Pune cross-walk (`etl/crosswalk.py --work mbh`, `data/crosswalk/mbh/`): 62,574 of 96,415 Traditional verses match a Pune verse exactly. Badges, "also in the Pune text" links and the "only verses in the other text" filter are on for the Mahābhārata.
- Lexicon covers both epics (`etl/build_lexicon.py`): about 600 hand-written English glosses (names and epithets such as arjuna, karṇa, droṇa, whose first Apte sense misleads), 94% of word occurrences. New `etl/gloss_kn.json` / `data/lexicon/gloss_kn.json`: about 500 Kannada meanings, written by Claude and awaiting review; the panel shows them first in the Kannada script, English underneath. `words.json` has a `kn` map.
- Verse-of-the-day cards for the Mahābhārata now come only from Traditional verses that match a Pune verse exactly, and have a words card. `grammar.py`: label for `lun_imp`.
- Tests: `tests/test_mbh.py` (words, labels, glosses, cross-walk), `tests/e2e/mbh_words.py`.

## 0.6.2 — 2026-11-03
- Card art variants (`etl/card_art.py`): two extra motifs per kāṇḍa and parvan (Kalamkari A, Pattachitra B) and two extra chip icons per work. `app.js` picks one of three per card and chip from a per-session seed (`sessionStorage vr.art`); CSS shows the chosen `.kart[data-v]` / `.wico[data-v]`.

## 0.6.1 — 2026-11-03
- App renamed ಇತಿಹಾಸ (Itihāsa). The work chip and "Choose a work" sheet are replaced by two chips (`.wchip`, bow and arrow / Sudarśana chakra) at the top of Home and Read. Icon background blends indigo and maroon.

## 0.6.0 — 2026-11-03
- Mahābhārata as a second work under `/mbh/` (home, read, search, 18 parvans, two texts: Traditional / Kumbakonam from SARIT, CC BY-SA 3.0; Pune critical text from GRETIL, BORI copyright, non-commercial notice). `etl/ingest_mbh.py` writes `data/normalized/mbh/{ce,vu}.jsonl`; `data/editions_mbh.json`; parvan art in `etl/mbh_art.py`.
- `site/build.py` builds per work (`WORKS`). Mahābhārata pages are "lean": IAST only, with `site/static/lean.js` building Kannada, Devanāgarī, verse numbers and details in the browser (keeps the site small). No sarga.json, words or cross-walk for it.
- Work chip and "Choose a work" sheet on Home and Read; per-work place (`vr.last`, `vr.last.mbh`), texts switched on (`off`, `offMbh`) and daily cards; `vr.work` remembers the last-used work and a fresh launch returns to it. About and Saved follow it.

## 0.5.3 — 2026-11-03
- Sarga-level swipe: one finger on a sarga page (ignored on the word-by-word panel, scrollable areas, selections); two fingers in the chant view in either layout. `tests/e2e/swipe.py`.

## 0.5.2 — 2026-11-03
- Verse of the day: palm-leaf manuscript card; actions are icon buttons (`#votd-another`, `-today`, `-save`, `-words`, `-share`, `-open`). The word-by-word icon jumps to the words card and is dimmed when a verse has none.

## 0.5.1 — 2026-11-03
- Home: Continue and Begin merged into one card (`#continue`) with play / resume icons.

## 0.5.0 — 2026-11-03
- App look: greeting Home with Continue card, verse of the day and a kāṇḍa carousel; new Read tab (`/read/`); floating pill tab bar (Home, Read, Search, Saved) below 900 px.
- Kāṇḍa cards are Tanjore-style temple-niche paintings (`site/templates/_art.html`, motifs only); tapping one opens a bottom sheet with Start / Resume and sarga numbers (`site/static/read.js`).
- Script is chosen with one letter (ಅ / अ / A) in the header; reading settings (script, size, theme, texts, metre, nasals) open in a bottom sheet from the sliders button, replacing the Options menu.
- About shows version, release date and Check for updates in a card. New app icon (`site/static/icons/icon.svg`, rendered by `etl/make_icons.py`).

## 0.4.5 — 2026-11-02
- Word-by-word icon (`.wbw-ic`) under each verse number; `aria-disabled` and dimmed when the verse has no analysis.

## 0.4.4 — 2026-11-02
- Clicking a verse's text opens the word-by-word panel under it (also keyboard: Enter / Space). Traditional verses with a single Baroda counterpart that is a variant, partial or regrouped match show that verse's analysis with a warning note. Verses with no counterpart have no analysis.

## 0.4.3 — 2026-11-02
- Traditional Text (`vu`) is the default edition; Baroda Text (`ce`) is off until enabled in Options (`prefs.off` defaults to `["ce"]`). Editions listed vu first.
- Home: removed the Editions strips and the My list button. Tab bar: Home, Search, My.
- Word by word on matched Traditional verses reads the Baroda sarga's `words.json`. Daily cards are limited to Baroda verses with a one-to-one Traditional match, so Open works with either text.

## 0.4.2 — 2026-11-02
- Light theme is the default; Options → Theme: Light / Dark / Same as device (`data-theme` on `<html>`: `light`, `dark`, `system`).

## 0.4.1 — 2026-11-02
- Editions renamed in the interface: Baroda Text (Critical Edition) and Traditional Text (Vulgate). Options → "Texts to show" switches either off (pref `off`, applied as `data-off` on `<html>`).

## 0.4.0 — 2026-11-02
- Chant view (`site/static/chant.js`): book page and one-verse-at-a-time layouts, size / script / layout controls, swipes and keys, wake lock, overlay history entry; ✕ returns to where chanting started, system Back lands on the last work. Built from the verses in the page, so it needs no extra data.
- Print and PDF (`site/static/pdf.js`): library-free PDF made from page images; phones share the file.
- Home redesign: 365 automatic verse-of-the-day cards (`etl/daily.py`, prime-stride daily pick), Continue reading, kāṇḍa tiles with sarga chips, My list, share picture.
- PWA: `version.js`, versioned shell cache and unversioned data cache (`site/sw.js`), reload prompt, Check for updates, offline download packs (About).
- Chrome: bottom tab bar (< 900 px), side rail (≥ 900 px), Back button.

## 0.3.0 — 2026-10-31
Word-by-word analysis (DCS) with dictionary senses.

## 0.2.0 — 2026-10-30
Vulgate edition and cross-walk.

## 0.1.0 — 2026-10-29
Critical Edition reader.

### Release procedure
1. Make the change; run `python -m unittest discover -s tests`.
2. Bump `site/static/version.js`, add the entry to `data/changes.json` (plain language) and here.
3. Any new file in `site/static/` is added to the service worker's shell list automatically by `site/build.py`.
4. Push to `main`; Pages deploys; open clients show the reload prompt.

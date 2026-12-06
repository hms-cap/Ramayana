# Anvaya & Tātparya — Architecture, Sanskrit Grammar, Conventions & Caveats

This document explains how **Anvaya** (Sanskrit prose word order) and **Tātparya** (Kannada and English verse meanings) are authored, stored, validated, built, and rendered across **ಇತಿಹಾಸ (Itihāsa)** — covering the **Vālmīki Rāmāyaṇa**, **Bhagavadgītā**, and **Mahābhārata**.

---

## 1. Corpus Coverage

| Work | Traditional Edition (`vu`) Authored | Critical Edition (`ce`) Authored | Critical Edition via Crosswalk | Total CE Coverage |
|---|---:|---:|---:|---:|
| **Vālmīki Rāmāyaṇa** | 23,630 verses (648 sargas) | 471 CE-unique verses (106 sargas) | 18,286 verses | 18,757 / 18,761 (99.98%) |
| **Bhagavadgītā** | 710 verses (9 Dhyāna + 701 Gītā, 19 ch.) | 0 (shares VU) | 700 Gītā + 9 Dhyāna | 709 / 709 (100.0%) |
| **Mahābhārata** | 96,415 verses (2,310 adhyāyas, 18 parvas) | 0 (shares VU) | 71,944 verses | 71,944 / 73,821 (97.5%) |
| **Total** | **120,755 VU verses** | **471 CE verses** | **90,939 crosswalked CE verses** | **91,410 / 93,291 CE** |

In total, **121,226 verse entries** are stored across **3,083 JSON files** under `data/{ram,gita,mbh}/anvaya/`.

---

## 2. Software Architecture & Pipeline

### 2.1 Source Layout & JSON Schema

Raw authored files live in version control under:

```text
data/ram/anvaya/vu/k{1..7}/s{001..NNN}.json      # Rāmāyaṇa Traditional (Vulgate)
data/ram/anvaya/ce/k{1..7}/s{001..NNN}.json      # Rāmāyaṇa Baroda CE-unique verses
data/gita/anvaya/vu/s{000..018}.json             # Gītā (s000 = 9 Dhyāna ślokas; s001–s018 = Ch 1–18)
data/mbh/anvaya/vu/k{1..18}/s{001..NNN}.json     # Mahābhārata Traditional (Kumbakonam), all 18 parvas
```

Each file is a UTF-8 JSON object (`indent=1`, `ensure_ascii=False`) keyed by the **string verse number** `v` matching the corresponding records in `data/normalized/{vu,ce}.jsonl`, `data/normalized/gita/vu.jsonl`, or `data/normalized/mbh/vu.jsonl` (preserving source numbering irregularities such as merged/skipped verse numbers, e.g. `13.229` skipping `25` or `12.12` skipping `13`):

```json
{
 "47": {
  "anvaya_iast": "te karmaṇi eva adhikāraḥ (asti), phaleṣu kadācana mā (astu); karmaphalahetuḥ mā bhūḥ; akarmaṇi te saṅgaḥ mā astu.",
  "tatparya_kn": "ನಿನಗೆ ಕರ್ಮವನ್ನು ಮಾಡುವುದರಲ್ಲಿ ಮಾತ್ರ ಅಧಿಕಾರವಿದೆ, ಅದರ ಫಲಗಳಲ್ಲಿ ಎಂದಿಗೂ ಇಲ್ಲ. ನೀನು ಕರ್ಮಫಲಕ್ಕೆ ಕಾರಣನಾಗಬೇಡ; ಹಾಗೆಯೇ ಕರ್ಮವನ್ನು ಮಾಡದೇ ಇರುವುದರಲ್ಲೂ ನಿನಗೆ ಆಸಕ್ತಿ ಬೇಡ.",
  "tatparya_en": "Your right is to action alone, never to its fruits. Let not the fruit of action be your motive, nor let your attachment be to inaction."
 }
}
```

### 2.2 Build-Time Loading, SLP1 Pivot & Crosswalk Sharing (`site/build.py`)

At site build time (`python site/build.py`), `load_anvaya()` and `_load_anvaya_file()`:

1. Read every `s*.json` file under `data/{ram,gita,mbh}/anvaya/`.
2. Convert `anvaya_iast` once from IAST to **SLP1** via `etl/translit.py` (`iast_to_slp1()`) and store compact chapter payloads as `{"verses": {vn: {"a": slp1, "kn": ..., "en": ...}}}`.
3. Write one `anvaya.json` alongside each chapter's `index.html` in `dist/` (e.g. `dist/mbh/vu/12/1/anvaya.json`). Storing SLP1 rather than three pre-rendered scripts cuts payload size significantly and guarantees that switching script or Kannada *pañcama* preferences re-renders Anvaya live in the browser.
4. Wire every verse's `<div class="vtext">` with `data-anvaya`, `data-avn`, and `data-anote` via `_anvaya_for_verse()`:
   - **Direct local entry**: if the verse has an entry in its own edition's chapter file, `data-anvaya="anvaya.json"`, `data-anote=""`.
   - **Gītā CE Adhyāya 0 (Dhyāna)**: points to `vu/1/0/anvaya.json` with no caution note.
   - **Critical Edition crosswalk resolution**: if a `ce` verse has no dedicated `ce/` entry and its crosswalk status in `data/crosswalk/*/verses.json` is `match`, `variant`, `partial`, or `regrouped`, `_anvaya_for_verse()` points `data-anvaya` to the counterpart VU chapter's `anvaya.json` and verse number. For any non-1:1 match (`variant`, `partial`, `regrouped`, or multi-target `match`), `data-anote` carries the crosswalk status so the reader displays an explicit caution banner (`ANOTES` in `site/static/app.js`).

### 2.3 Lean Pages & Lazy Browser Loading (`site/templates/sarga.html`, `lean.js`, `app.js`)

- **Static HTML stays light**: Anvaya and Tātparya are never inlined into the ~5,500 chapter HTML pages. On Mahābhārata "lean" pages, `site/static/lean.js` generates Kannada and Devanāgarī verse DOM from IAST on load and attaches the verse header icon (`data-a="1"`).
- **Study toggles**: Every chapter page with Anvaya renders pill toggles in `.study-toggles`:
  - `ಅನ್ವಯ / अन्वयः / Anvaya` (`data-study="anvaya"`)
  - `ತಾತ್ಪರ್ಯ / तात्पर्यम् / Tātparya` (`data-study="tatparya"`)
  - `ಪದಾರ್ಥ / पदार्थः / Pada-artha` (`data-study="pada"`, on Rāmāyaṇa and Mahābhārata; omitted on Bhagavadgītā where DCS word analysis is unavailable)
- **On-demand fetch & caching**: Clicking a verse (or toggling a chapter-wide study pill via `syncStudyAll()`) fetches the chapter's `anvaya.json` once and caches it in `wordsCache` (`site/static/app.js`). English meaning (`tatparya_en`) is included in `anvaya.json` but rendered only when `prefs.enTatparya` is enabled in Settings (`localStorage["vr-prefs"]`).

### 2.4 Prose Transliteration Engine (`render_prose` / `Translit.renderProse`)

Metrical śloka rendering (`render()` in `etl/translit.py` and `Translit.render()` in `site/static/translit.js`) intentionally calls `join_for_display()` to glue consonant-final words onto the following word per traditional print convention (e.g. `vālmīkir munipuṃgavam` → `ವಾಲ್ಮೀಕಿರ್ಮುನಿಪುಂಗವಮ್`). Applying that metrical pipeline to prose Anvaya caused five severe readability bugs (diagnosed across all 24,101 Rāmāyaṇa entries and fixed in `v0.26.4`). Prose rendering now uses a dedicated **`render_prose()`** (Python) / **`Translit.renderProse()`** (JS) pipeline, kept byte-for-byte identical by `tests/test_translit.py` (`JsParity.test_prose_parity`):

1. **Preserve word breaks after consonant-final words**: `join_for_display()` is **not** called.
   - Metrical `render()`: `buddhimān nītimān vāgmī` → `ಬುದ್ಧಿಮಾನ್ನೀತಿಮಾನ್ವಾಗ್ಮೀ` (unreadable in prose)
   - Prose `render_prose()`: `buddhimān nītimān vāgmī` → `ಬುದ್ಧಿಮಾನ್ ನೀತಿಮಾನ್ ವಾಗ್ಮೀ`
2. **Paired single quotes vs. word-internal avagraha**:
   - Regex `/(^|[\s(:;,—])'([^']+)'(?=$|[\s.,;:!?)—])/g` converts paired straight single quotes around direct speech into curly quotation marks `‘…’` **before** Brahmic transliteration, so `'sādhu sādhu' iti` renders as `‘ಸಾಧು ಸಾಧು’ ಇತಿ` rather than `ಽಸಾಧು ಸಾಧುಽ ಇತಿ`.
   - Genuine word-internal avagrahas (`tapo'gnihotra`, `tapo-'paharaṇe`) do not match the boundary lookaround and remain SLP1 `'` → Kannada `ಽ` / Devanāgarī `ऽ`.
3. **Sentence-final period vs. ellipsis**:
   - Regex `/\.{2,}|\./g` turns standalone ASCII `.` into Brahmic daṇḍa `।` in Kannada and Devanāgarī while leaving `...` ellipses intact (never producing `।।।`).
4. **Kannada anusvāra / *pañcama* option**:
   - In Kannada, homorganic nasals before same-class stops render as anusvāra (`anusvara_before_stops`: `ಸಂಗ`, `ಪಂಚ`, `ಅಂತ`) by default, or as explicit class nasals (`para_savarna`: `ಸಙ್ಗ`, `ಪಞ್ಚ`, `ಅನ್ತ`) when the reader enables "Classical pañcama" (`savarna=True`). Devanāgarī and IAST ignore this switch.
5. **Multi-script & structured clause display (`app.js`, `style.css`)**:
   - `activeAnvayaScripts()` honors every script mode: single script (`knda`, `deva`, `iast`), bilingual (`knda-deva` → both Kannada and Devanāgarī Anvaya paragraphs separated by a subtle dashed divider), and `all` (all three scripts).
   - `formatAnvaya()` splits clauses on `/;\s+(?![^()]*\))/` (semicolon+space outside parentheses) into stacked `.anv-cl` blocks, and in a single HTML-escaped pass wraps `(...)` supplied words in `<span class="anv-sup">`, `।` in `<span class="anv-d">`, and `, : ; —` in `<span class="anv-punc">`.
   - Each study block is color-coded with left accent bars: `.at-row-anv` (terracotta `#9e331e`, dark `#f87171`), `.at-row-tat` (amber `#b45309`, dark `#fbbf24`), and `.at-row-en` (`var(--rule)`), scaling cleanly with the reader's `S`/`M`/`L` font-size CSS variable (`--verse`).

### 2.5 Authoring Workflow (Staged Multi-Agent Orchestration)

Because the three corpora span **121,226 verses**, generation was structured as a deterministic, auditable pipeline rather than ad-hoc bulk prompting:

1. **Chunking**: Each kāṇḍa/parva was sliced from the normalized `vu.jsonl` source into contiguous ~380–420 verse chunks (exact adhyāya boundaries; no adhyāya split across workers).
2. **Parallel generation**: Waves of up to 7 concurrent worker agents generated per-chapter `sNNN.json` files directly from the normalized verse records (`lines` + `spk` metadata), resolving obvious SARIT/Wikisource OCR glitches against `ce.jsonl` where needed.
3. **Mandatory validation gate**: Every worker ran the corresponding validator (`etl/validate_ram_at.py`, `etl/validate_gita_at.py`, or `etl/validate_mbh_at.py`) on its exact chapter range until it exited 0 with zero errors.
4. **Staged publishing**: Completed parvas (or ~5,000-verse half-parva milestones for the largest parvas: Ādi, Vana, Droṇa, Śānti, Anuśāsana) were audited for missing/extra adhyāyas, tested with `unittest`, version-bumped in `site/static/version.js`, logged in `CHANGELOG.md` and `data/changes.json`, and pushed to `main` across stages `v0.27.0`–`v0.47.0`.

#### Subagent Prompt Template

Each worker subagent (invoked with the `flash` model tier in waves of up to 7 concurrent workers) received the following prompt, with `<K>`, `<Name>`, `<A>`, `<B>`, and `<N>` filled from the normalized source chunker:

```text
Generate Anvaya and Tātparya JSON files for Mahābhārata Parva <K> (<Name> Parva), Adhyāyas <A>–<B> (<N> verses) in /home/antigravity/hms-cap/Ramayana.
Source: /home/antigravity/hms-cap/Ramayana/data/normalized/mbh/vu.jsonl (k == <K>, s in <A>..<B>; keyed by string v).
Output: /home/antigravity/hms-cap/Ramayana/data/mbh/anvaya/vu/k<K>/s{s:03d}.json (indent=1, ensure_ascii=False).
Schema: {"anvaya_iast": "lowercase IAST prose order ending with '.', '; ' between clauses, '(...)' sparingly, no Devanāgarī/Kannada", "tatparya_kn": "natural Kannada prose, no Devanāgarī", "tatparya_en": "clear English"}. Reflect `spk` context.
Validate: `python3 etl/validate_mbh_at.py --k <K> --s <A> --s-end <B>` until OK. Report verse count.
```

Where a chunk spanned known missing adhyāyas in the Kumbakonam SARIT source (e.g. Vana `109–110`, Droṇa `15`, `137–138`), an inline note `(note Adhyāyas 109–110 are absent in vu.jsonl)` was included so the worker matched the exact set of present chapters. The same structure (pointing at `data/normalized/gita/vu.jsonl` + `data/gita/dhyana.json` and `etl/validate_gita_at.py`, or `data/normalized/{vu,ce}.jsonl` and `etl/validate_ram_at.py`) applies to Bhagavadgītā and Rāmāyaṇa chunks.

### 2.6 Automated Validation & Tests

- **Per-work validators**:
  - `python3 etl/validate_ram_at.py --all` (also checks `data/ram/errata_staging/`)
  - `python3 etl/validate_gita_at.py --all`
  - `python3 etl/validate_mbh_at.py --all`
- **What each validator enforces**:
  - Valid UTF-8 JSON; exact verse-key coverage against normalized JSONL (no missing VU verses, no extra keys).
  - Non-empty string values for all three required fields (`anvaya_iast`, `tatparya_kn`, `tatparya_en`).
  - Zero Devanāgarī (`U+0900–U+097F`) or Kannada (`U+0C80–U+0CFF`) characters in `anvaya_iast`.
  - Clean round-trip through `iast_to_slp1()` and `render_prose(..., "knda" | "deva")`.
  - Presence of Kannada characters (`U+0C80–U+0CFF`) and absence of Devanāgarī in `tatparya_kn`.
- **Unit test suite** (`python3 -m unittest discover -s tests`, 101 tests):
  - `tests/test_anvaya.py`: validates every present Rāmāyaṇa, Bhagavadgītā, and Mahābhārata Anvaya file plus Rāmāyaṇa errata idempotency and metre restoration.
  - `tests/test_translit.py`: tests `render_prose` edge cases (consonant-final spacing, paired quotes vs. word-internal avagraha, `.` vs. `...`) and verifies Python ↔ Node.js parity for `Translit.renderProse`.
  - `tests/test_app.py`: verifies `node --check` on all static JS files and version/changelog consistency.

---

## 3. Sanskrit Grammar & Anvaya Conventions

### 3.1 Pedagogical Goal: *Anvaya* (अन्वयः / ಅನ್ವಯ)

In Sanskrit metrical poetry (*padya*), word order is shaped by *chandas* (metre), alliteration, and emphasis. **Anvaya** rearranges the verse's inflected words (*pada*) into natural Sanskrit prose order (*gadya*) following the classical principles of **ākāṅkṣā** (syntactic expectancy), **yogyatā** (semantic compatibility), and **sannidhi** (proximity), akin to the traditional *daṇḍānvaya* style used in Sanskrit primers and commentaries.

### 3.2 Canonical Clause Ordering (*Kāraka* / SOV Order)

Within each clause, constituents are ordered according to standard Sanskrit prose syntax:

1. **Discourse connectives & vocatives (*sambodhana*)**: `atha`, `tataḥ`, `tatra`, `evaṃ`, followed by vocatives (`he pārtha,`, `sīte,`, `bharatarṣabha,`, `rājendra,`).
2. **Subject (*kartṛ*) with its modifiers**:
   - In active (*kartari*) clauses: nominative (*prathamā*) preceded by its adjectival qualifiers (*viśeṣaṇa*), relative pronouns, and genitive (*ṣaṣṭhī*) modifiers (`tapasvī vālmīkiḥ`).
   - In passive (*karmaṇi*) and impersonal (*bhāve*) clauses: agent in the instrumental (*tṛtīyā*) early in the clause, grammatical subject (*karma*) in the nominative closer to the verb.
3. **Adverbial & oblique *kāraka* adjuncts**: locative (*adhikaraṇa*, including *sati saptamī* locative absolutes), ablative (*apādāna*), instrumental (*karaṇa* / *sahārthe tṛtīyā*), dative (*sampradāna* / purpose), and non-finite participial clauses (*ktvā* / *lyap* absolutive chains such as `namaskṛtya`, `dṛṣṭvā`, `śrutvā`, `gatvā`, placed in chronological sequence before the main action).
4. **Direct object (*karma*) with its qualifiers**: accusative (*dvitīyā*) preceded by its adjectives and genitives (`tapassvādhyāyanirataṃ vāgvidāṃ varaṃ munipuṃgavaṃ nāradam`).
5. **Particles & negation (*nipāta*)**: emphatic, conjunctive, and prohibitive particles (`eva`, `ca`, `vā`, `api`, `tu`, `hi`, `na`, `mā`) stay immediately attached to the constituent or verb they modify (`karmaṇi eva`, `na asti`, `mā bhūḥ`, `naraṃ ca eva`).
6. **Predicate / finite verb (*kriyāpada*)**: finite verb (`paripapraccha`, `udīrayet`, `bhūḥ`, `astu`), predicative participle (`gataḥ`, `sthitaḥ`, `kartavyam`), or nominal predicate (`adhikāraḥ (asti)`) at the end of the clause.
7. **Correlative constructions (*yat–tat*, *yadā–tadā*, *yathā–tathā*, *yadi–tarhi*)**: relative (*yat-*) clause first, followed by a comma or semicolon and the correlative (*tat-*) clause.

### 3.3 Sandhi Resolution (*Sandhi-viccheda*) vs. Compound Retention (*Samāsa*)

- **External sandhi is resolved** between independent words so each inflected *pada* is immediately recognizable:
  - *Svara-sandhi* (vowel coalescence, *yaṇ*, *guṇa*, *vṛddhi*, *pūrvarūpa*): `caiva` → `ca eva`, `karmaṇyevādhikāraste` → `te karmaṇi eva adhikāraḥ`, `saṅgo'stvakarmaṇi` → `akarmaṇi ... saṅgaḥ ... astu`.
  - *Visarga-sandhi*: `-o`, `-r`, `-ś`, `-ṣ`, `-s` restored to canonical `-ḥ` (`vālmīkirmunipuṃgavam` → `vālmīkiḥ munipuṃgavam`, `karmaphalaheturbhūḥ` → `karmaphalahetuḥ bhūḥ`, `vipulāṃso` → `vipulāṃsaḥ`).
  - *Vyañjana-sandhi*: final nasals and consonant assimilations undone (`tat śrutvā`, `jayam udīrayet`; pre-consonantal `-ṃ` and pre-vocalic `-m` kept clean).
- **Compounds (*samāsa*) are kept intact**: `anvaya_iast` retains the verse's compounds (`tapassvādhyāyaniratam`, `karmaphalahetuḥ`, `dharmavatsalāḥ`, `pāṇḍunandanāḥ`) rather than expanding them into *vigraha-vākya* glosses. Unpacking the compound's meaning is the job of `tatparya_kn` and `tatparya_en` (and the *Pada-artha* panel where available).
- **Fixing split compounds from noisy sources**: Where the Wikisource Rāmāyaṇa or SARIT Mahābhārata source prints an accidental space inside a single compound (`kaṃbu grīvo`, `śatru nibarhaṇaḥ`, `prīta manasaḥ`), `anvaya_iast` rejoins it (`kambugrīvaḥ`, `śatrunibarhaṇaḥ`, `prītamanasaḥ`).

### 3.4 Supplied Words (*Adhyāhāra*, अध्याहारः)

Sanskrit verse frequently omits the copula (`asti`, `santi`, `bhavati`, `astu`), repeats an action across parallel clauses without restating the verb, or carries a subject/verb across multiple verses (*yugmaka* / *kulaka*).

- Supplied words are enclosed in ASCII parentheses `(...)` and used sparingly (present in **20.2%** of Rāmāyaṇa VU verses, **29.9%** of Bhagavadgītā verses, and **24.3%** of Mahābhārata VU verses).
- In the reader, `(...)` renders in muted color (`.anv-sup`) so learners can distinguish exact śloka words from grammatical scaffolding.
- Example (Rāmāyaṇa VU 1.4.21):
  `prasannaḥ kaścit mahāyaśāḥ tābhyāṃ valkalaṃ dadau; anyaḥ kṛṣṇājinam adat; tathā aparaḥ yajñasūtram (adat).`
- Example (Bhagavadgītā Dhyāna 4):
  `sarvopaniṣadaḥ gāvaḥ (santi); gopālanandanaḥ dogdhā (asti); pārthaḥ vatsaḥ (asti); sudhīḥ bhoktā (asti); mahat gītāmṛtaṃ dugdham (asti).`

### 3.5 Punctuation, Multi-Clause Stacking & Direct Speech

| Mark in `anvaya_iast` | Grammatical Role | Rendered Display |
|---|---|---|
| `; ` (semicolon + space) | Separates independent/parallel clauses within one verse | Splits into stacked `.anv-cl` lines (`app.js`), muted `;` |
| `, ` (comma + space) | Vocatives, absolutive pauses, lists, relative/correlative boundary | Inline muted `,` (`.anv-punc`) |
| `.` (trailing period) | Ends the prose sentence | `।` (daṇḍa, `.anv-d`) in Kannada/Devanāgarī; `.` in IAST |
| `...` (ellipsis) | Enjambed clause continuing from/to an adjacent verse | Preserved literally as `...` in all scripts |
| `'...'` (paired straight quotes) | Direct speech or embedded citation (often followed by `iti`) | `‘…’` curly quotes in all scripts (never avagraha) |
| `'` (word-internal apostrophe) | *Pūrvarūpa* avagraha inside a compound/word | `ಽ` (Kannada), `ऽ` (Devanāgarī), `'` (IAST) |
| `(...)` | *Adhyāhāra* (supplied grammatical word) | Muted `.anv-sup` span |

### 3.6 Lowercase IAST Requirement (SLP1 Safety)

`anvaya_iast` is strictly **lowercase IAST** (e.g. `vālmīkiḥ`, `nāradam`, `yudhiṣṭhiraḥ`, never `Vālmīkiḥ`). This is both traditional for Indic scripts (which have no letter case) and **technically required** by the SLP1 pivot: in SLP1, uppercase ASCII letters (`A`, `I`, `U`, `K`, `G`, `N`, `C`, `J`, `Y`, `T`, `D`, `P`, `B`, `S`, `M`, `H`) denote distinct Sanskrit phonemes (long vowels, aspirates, retroflexes, sibilants, anusvāra, visarga). Capitalizing proper nouns in IAST would collide with SLP1 encoding.

### 3.7 Speaker Lines (`spk` / `speaker`)

In the Mahābhārata and Bhagavadgītā, speaker introductions (`vaiśaṃpāyana uvāca`, `yudhiṣṭhira uvāca`, `bhīṣma uvāca`, `śrībhagavān uvāca`, `śrīvedavyāsāya namaḥ`, etc.) are stored as structured `spk` metadata (`[{"at": line_idx, "t": "..."}]`) rather than metrical lines.

- **In `anvaya_iast`**: Speaker headers are **not** included — the Anvaya covers only the verse's metrical `lines`.
- **In `tatparya_kn` and `tatparya_en`**: Speaker transitions **are** reflected cleanly in prose (e.g. `ವೈಶಂಪಾಯನನು ಹೇಳಿದನು: ...` / `Vaiśampāyana said: ...`), including mid-verse speaker transitions where `at > 0` (such as Bhagavadgītā 1.21, 1.28 and Mahābhārata dialogue pivots like 12.1.1).

### 3.8 Worked Examples from the Corpus

**1. Classic SOV with qualifiers & external sandhi resolved (Rāmāyaṇa VU 1.1.1)**
- **Verse**: `tapassvādhyāya nirataṃ tapasvī vāgvidāṃ varam / nāradaṃ paripapraccha vālmīkirmunipuṃgavam`
- **`anvaya_iast`**: `tapasvī vālmīkiḥ tapassvādhyāyanirataṃ vāgvidāṃ varaṃ munipuṃgavaṃ nāradaṃ paripapraccha.`
- **Kannada render (`render_prose`)**: `ತಪಸ್ವೀ ವಾಲ್ಮೀಕಿಃ ತಪಸ್ಸ್ವಾಧ್ಯಾಯನಿರತಂ ವಾಗ್ವಿದಾಂ ವರಂ ಮುನಿಪುಂಗವಂ ನಾರದಂ ಪರಿಪಪ್ರಚ್ಛ।`
- **`tatparya_kn`**: ತಪಸ್ವಿಗಳಾದ ವಾಲ್ಮೀಕಿ ಮಹರ್ಷಿಗಳು ತಪಸ್ಸು ಮತ್ತು ವೇದಾಧ್ಯಯನದಲ್ಲಿ ನಿರತರಾದ, ವಾಗ್ಮಿಗಳಲ್ಲಿ ಶ್ರೇಷ್ಠರಾದ ಹಾಗೂ ಮುನಿಶ್ರೇಷ್ಠರಾದ ನಾರದ ಮಹರ್ಷಿಗಳನ್ನು ಹೀಗೆ ಕೇಳಿದರು.
- **`tatparya_en`**: The ascetic Vālmīki inquired of Nārada, the foremost among sages and best of the eloquent, who was ever absorbed in austerity and Vedic study.

**2. Multi-clause stacking, *adhyāhāra*, and prohibitive `mā` (Bhagavadgītā VU 2.47)**
- **Verse**: `karmaṇyevādhikāraste mā phaleṣu kadācana / mā karmaphalaheturbhūrmā te saṅgo'stvakarmaṇi`
- **`anvaya_iast`**: `te karmaṇi eva adhikāraḥ (asti), phaleṣu kadācana mā (astu); karmaphalahetuḥ mā bhūḥ; akarmaṇi te saṅgaḥ mā astu.`
- **Browser display**: renders as three stacked `.anv-cl` lines with `(asti)` / `(astu)` subtly muted and final `।` highlighted.

**3. Direct speech with `iti` quotes & ellipsis (Rāmāyaṇa VU 1.4.16)**
- **Verse**: `sādhu sādhv iti tā ūcuḥ param vismayam āgatāḥ / te prīta manasaḥ sarve munayo dharma vatsalāḥ`
- **`anvaya_iast`**: `...paraṃ vismayam āgatāḥ 'sādhu sādhu' iti tau ūcuḥ. prītamanasaḥ dharmavatsalāḥ te sarve munayaḥ...`
- **Kannada render**: `...ಪರಂ ವಿಸ್ಮಯಮ್ ಆಗತಾಃ ‘ಸಾಧು ಸಾಧು’ ಇತಿ ತೌ ಊಚುಃ। ಪ್ರೀತಮನಸಃ ಧರ್ಮವತ್ಸಲಾಃ ತೇ ಸರ್ವೇ ಮುನಯಃ...` (note both `...` preserved and `'sādhu sādhu'` rendered as curly quotes, not avagrahas).

**4. Mid-verse speaker shift (`spk` at `at: 0` and `at: 2`) (Mahābhārata VU 12.1.1)**
- **Metadata**: `spk: [{"at": 0, "t": "śrīvedavyāsāya namaḥ"}, {"at": 2, "t": "vaiśaṃpāyana uvāca"}]`
- **`anvaya_iast`** orders the invocation lines and Vaiśampāyana's opening narrative line without injecting the speaker tags into the Sanskrit prose.
- **`tatparya_kn` / `tatparya_en`** opens with `ಶ್ರೀವೇದವ್ಯಾಸರಿಗೆ ನಮಸ್ಕಾರ.` / `Obeisance to Śrī Vedavyāsa.` and marks the shift with `ವೈಶಂಪಾಯನನು ಹೇಳಿದನು:` / `Vaiśampāyana said:`.

### 3.9 Kannada & English Tātparya Guidelines

- **Kannada (`tatparya_kn`)**: Plain, natural modern Kannada prose — neither overly archaic *haḷegannaḍa* nor stilted word-for-word calques. Epic names follow standard Kannada spelling (`ರಾಮ`, `ಸೀತೆ`, `ಲಕ್ಷ್ಮಣ`, `ಯುಧಿಷ್ಠಿರ`, `ಭೀಷ್ಮ`, `ದ್ರೌಪದಿ`, `ಕೃಷ್ಣ`, `ಅರ್ಜುನ`). Devanāgarī and Latin scripts are disallowed.
- **English (`tatparya_en`)**: Clear, idiomatic English aligned with the exact syntactic parse in `anvaya_iast` and `tatparya_kn`. Opt-in via Settings (`enTatparya`) so Kannada remains the primary reading surface.

---

## 4. Known Caveats & Limitations

Please keep the following caveats in mind when reading, citing, or reviewing this data:

1. **AI-Drafted & Unreviewed by Human Scholars**
   All 121,226 Anvaya, Kannada Tātparya, and English Meaning entries — as well as the 19,393 Rāmāyaṇa Vulgate errata in `data/ram/errata_vu.json` and 228 Gītā Kumbakonam errata in `data/gita/errata_vu.json` — were drafted with AI assistance and **have not yet been reviewed by a Sanskrit scholar or Kannada copy-editor**. Subtle grammatical misparses (e.g. an ambiguous genitive/dative, a misread *bahuvrīhi* vs. *tatpuruṣa* compound, or a wrong speaker continuity across long dialogue chains) can occur. This disclaimer is shown prominently on the site's About page (`site/templates/about.html#anvaya`).

2. **Literal Syntactic Reading vs. Traditional Commentaries (*Bhāṣya* / *Ṭīkā*)**
   In philosophically dense or doctrinally debated passages — especially the **Bhagavadgītā**, **Mokṣadharma** (Śānti Parva), **Anugītā** (Āśvamedhika Parva), **Viṣṇusahasranāma** (Anuśāsana Parva), and **Sanatsujātīya** (Udyoga Parva) — the Anvaya and Tātparya follow a direct, plain syntactic reading rather than adopting any single *sampradāya* commentary (*Advaita*, *Viśiṣṭādvaita*, *Dvaita*, Nīlakaṇṭha's *Bhāratabhāvadīpa*, or Govindarāja/Tilaka on the Rāmāyaṇa). Traditional commentators frequently unpack deeper metaphysical or allegorical senses that a plain *tātparya* does not attempt to capture.

3. **Upstream Source Noise & OCR Artifacts in the Mahābhārata Kumbakonam (`vu`) Text**
   Unlike the Rāmāyaṇa (`data/ram/errata_vu.json`) and Bhagavadgītā (`data/gita/errata_vu.json`), the remaining ~95,700 verses of the SARIT Kumbakonam Mahābhārata have **not** yet had a formal errata pass applied to `data/normalized/mbh/vu.jsonl`. Known SARIT print/OCR patterns — stray trailing `ka`, `n`/`r` swaps, `vakra` for `vaktra`, manuscript lacunae (`*`), `(sic)`, stray verse numbers, and occasional misattributed `spk` tags — remain in the displayed source text. When encountering obvious OCR corruption, authoring workers cross-checked the Pune Critical Edition (`ce.jsonl`) to produce a coherent Anvaya and Tātparya; consequently, `anvaya_iast` occasionally reflects the intended Sanskrit word rather than the corrupted SARIT glyph shown in the verse above it.

4. **Known Structural Gaps in the Source Texts**
   Five adhyāyas are empty/absent in the SARIT Kumbakonam Mahābhārata source (`3.109–110` in Vana Parva; `7.15` and `7.137–138` in Droṇa Parva; pinned by `tests/test_gaps.py`) and therefore have no VU Anvaya files. Similarly, 240 verses from the Kumbakonam print's duplicate "B" runs in Karṇa and Śalya parvas are omitted from `vu.jsonl`.

5. **Critical Edition (`ce`) Coverage Gaps & Crosswalk Drift**
   - **Mahābhārata Pune CE**: 71,944 / 73,821 verses (97.5%) — 100% of all crosswalked CE verses — resolve automatically to the Kumbakonam Anvaya. The remaining **1,877 Pune CE-only verses** (crosswalk `status: "absent"`, including verses whose Kumbakonam counterparts lie in the missing adhyāyas above) do not yet have dedicated `data/mbh/anvaya/ce/` files.
   - **Rāmāyaṇa Baroda CE**: 471 CE-unique verses have dedicated `data/ram/anvaya/ce/` files and 18,286 resolve via crosswalk (4 CE verses remain unlinked).
   - Where a CE verse links to a VU verse with crosswalk status `variant`, `partial`, or `regrouped`, the reader displays a caution note (`ANOTES`) because individual words or half-verses may differ between the two editions.

6. **Independent Relationship to Word-by-Word (*Pada-artha*)**
   The *Pada-artha* panel comes from the Digital Corpus of Sanskrit (DCS, aligned to Baroda/Pune CE) paired with Apte's 1890 dictionary and project gloss overrides, whereas Anvaya & Tātparya are authored primarily on the Traditional (`vu`) text. Minor differences in compound segmentation, sandhi splits, or contextual sense vs. dictionary headword sense between the two layers are expected. Furthermore, DCS omits the Bhagavadgītā (Bhīṣma `6.23–40`) and Droṇa `7.173`, so those chapters offer `Anvaya` + `Tātparya` without `Pada-artha`.

7. **Cross-Batch Micro-Variations at Scale**
   Because the Mahābhārata corpus was generated across ~240 parallel batches, minor stylistic differences exist between batches — for example, Kannada speaker framing (`ಹೇಳಿದನು:` vs. `ಹೀಗೆ ಹೇಳಿದನು:`), honorific register (singular vs. respectful plural for sages and deities), density of parenthetical `(...)` *adhyāhāra*, and ~1% of verses ending with `?`, `!`, or `...` rather than `.`. All such entries pass transliteration and rendering cleanly, though a future normalization pass could tighten punctuation uniformity.

8. **Enjambed Multi-Verse Sentences (*Yugmaka* / *Kulaka*)**
   Long epic descriptions frequently span 2–6 consecutive verses sharing a single finite verb. Because the data model stores one self-contained entry per verse (so individual verses can be tapped, bookmarked, or linked via crosswalk), enjambed verses either supply the governing verb in `(...)` or indicate continuation with `...`.

---

## 5. Reviewing, Editing & Validating

To edit any verse's Anvaya or Tātparya, modify its entry directly in the corresponding `sNNN.json` file (keeping `anvaya_iast` in lowercase IAST), then validate and test locally:

```sh
# Validate a single chapter or an entire work
python3 etl/validate_ram_at.py --k 1 --s 1
python3 etl/validate_gita_at.py --all
python3 etl/validate_mbh_at.py --k 12 --s 1 --s-end 10
python3 etl/validate_mbh_at.py --all

# Run the Anvaya, transliteration parity, and app tests
python3 -m unittest tests/test_anvaya.py tests/test_translit.py tests/test_app.py

# Rebuild static site and preview locally
python3 site/build.py
python3 -m http.server 8765 --directory dist
```

If you spot an incorrect sandhi split, mistranslation, speaker attribution slip, or unnatural Kannada phrasing, please open an issue or pull request citing the work, edition (`vu`/`ce`), and `k.s.v` reference.

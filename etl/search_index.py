"""Build compact verse search indices, facet metadata, and sharded inverted indices.

Produces per (work, edition) inside `<wdir>/data/`:
- `search-<ed>.json`: compact rows `[k, s, v, slp1]` with optional trailing `, m` (metre id)
  and `, sp` (speaker id) omitted when zero.
- `search-<ed>-meta.json`: `{"meters": [...], "speakers": [...], "shards": {"en": N, "kn": N, "sa": N}}`.
- `search-ce-anv.json` (CE only, when crosswalked): `{ "<idx>": [k, s, v] }` pointing to the VU
  `anvaya.json` chapter/verse for displaying meaning snippets on Critical Edition results.
- `idx/<ed>/{en,kn,sa}-<0..N-1>.json`: delta-encoded sorted posting lists sharded by FNV-1a
  prefix hash so single-term and prefix queries fetch only one ~40-150 KB shard.

Normalization and hashing are mirrored verbatim in `site/static/search-util.js`
and verified by `tests/test_search.py`.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

from translit import iast_to_slp1, loose_for_index, search_key

# Number of hash shards per work (keeps each fetched shard ~40-150 KB)
SHARD_COUNTS = {"gita": 1, "ram": 16, "mbh": 48}

# High-frequency English function words omitted from the meaning inverted index.
# Mirrored in site/static/search-util.js.
EN_STOP = frozenset({
    "the", "and", "of", "to", "in", "a", "is", "that", "for", "with", "his", "her", "their",
    "was", "were", "from", "by", "on", "at", "as", "it", "be", "this", "who", "which", "not",
    "but", "are", "had", "have", "he", "she", "they", "you", "your", "my", "our", "we", "me",
    "him", "them", "into", "all", "out", "up", "so", "or", "an", "no", "if", "has", "its",
    "when", "then", "than", "there", "been", "also", "upon", "one", "two", "those", "these",
    "being", "will", "would", "shall", "should", "may", "might", "can", "could", "did",
    "does", "do", "having", "what", "where", "how", "why", "whom", "whose", "while",
    "through", "after", "before", "over", "under", "about", "between", "such", "only",
    "even", "very", "thus", "here", "now", "other", "another", "both", "each", "every",
    "own", "same", "some", "any", "more", "most", "much", "many", "like", "just", "well",
    "too", "again", "still", "yet", "ever", "never", "always", "away", "back", "down", "off",
    "without", "within", "among", "against", "toward", "towards", "unto", "thy", "thee",
    "thou", "art", "hath", "doth", "o",
})

# English suffix-stripping rules (ordered longest-first). Mirrored in search-util.js.
EN_SUFFIXES = (
    ("ies", "y"), ("ied", "y"), ("ness", ""), ("ment", ""),
    ("tion", "t"), ("sion", "s"), ("ing", ""), ("ed", ""),
    ("ly", ""), ("es", ""), ("s", ""),
)

# Common Kannada vibhakti / vocative / plural suffixes (ordered longest-first). Mirrored in search-util.js.
KN_SUFFIXES = (
    "ಗಳಿಂದಲೂ", "ಗಳಿಂದ", "ಗಳನ್ನು", "ಗಳಿಗೆ", "ಗಳಲ್ಲಿ", "ಗಳಿಗೂ", "ಗಳೂ", "ಗಳು", "ಗಳ",
    "ದಿಂದಲೂ", "ದಿಂದ", "ವನ್ನು", "ಯನ್ನು", "ನನ್ನು", "ಅನ್ನು", "ನ್ನು",
    "ದಲ್ಲಿಯೂ", "ದಲ್ಲಿಯೇ", "ಯಲ್ಲಿಯೇ", "ನಲ್ಲಿಯೇ", "ದಲ್ಲೇ", "ನಲ್ಲೇ", "ದಲ್ಲಿ", "ಯಲ್ಲಿ", "ನಲ್ಲಿ", "ಅಲ್ಲಿ",
    "ನಿಗೆ", "ಯಿಗೆ", "ಇಗೆ", "ಕ್ಕೆ", "ಗೆ",
    "ಯಿಂದ", "ನಿಂದ", "ಇಂದ", "ಯೂ", "ನೂ", "ವೂ",
    "ನೇ", "ವೇ", "ಯೇ", "ರು", "ನು", "ವು", "ದ", "ನ", "ಯ",
)

_EN_WORD_RE = re.compile(r"[a-z]{3,}")
_KN_WORD_RE = re.compile(r"[\u0C80-\u0CFF]{2,}")
_IAST_WORD_RE = re.compile(r"[a-zA-ZāīūṛṝḷḹēōṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸĒŌṂḤṄÑṬḌṆŚṢ]{3,}")


def fnv1a(s: str) -> int:
    """32-bit FNV-1a hash over BMP code points (matches JS charCodeAt + Math.imul)."""
    h = 2166136261
    for ch in s:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


def strip_diacritics(s: str) -> str:
    # Map IAST ṛ/ṝ -> ri and ś/ṣ -> sh before stripping diacritics so English queries
    # like "Krishna", "Bhishma", "Vishnu", "Shiva", "rishi" match IAST spellings in Tātparya.
    s = unicodedata.normalize("NFC", s).lower()
    s = s.replace("ṛ", "ri").replace("ṝ", "ri").replace("ś", "sh").replace("ṣ", "sh")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def en_stem(w: str) -> str:
    for _ in range(2):
        if len(w) <= 3:
            return w
        changed = False
        for suf, rep in EN_SUFFIXES:
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                if suf == "s" and w.endswith("ss"):
                    continue
                w = w[:-len(suf)] + rep
                changed = True
                break
        if not changed:
            break
    return w


def en_tokens(text: str) -> list[str]:
    """Normalized, stemmed English tokens (deduplicated, order-preserving)."""
    clean = strip_diacritics(text)
    out, seen = [], set()
    for w in _EN_WORD_RE.findall(clean):
        if w in EN_STOP:
            continue
        st = en_stem(w)
        if st not in EN_STOP and len(st) >= 3 and st not in seen:
            seen.add(st)
            out.append(st)
    return out


def kn_stem(w: str) -> str:
    for suf in KN_SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            out = w[:-len(suf)]
            if out.endswith("\u0ccd"):
                out = out[:-1]
            if len(out) >= 2:
                return out[:8]
    return w[:8]


def kn_tokens(text: str) -> list[str]:
    """Normalized Kannada stems capped at 8 code points (deduplicated)."""
    out, seen = [], set()
    for w in _KN_WORD_RE.findall(unicodedata.normalize("NFC", text)):
        st = kn_stem(w)
        if len(st) >= 2 and st not in seen:
            seen.add(st)
            out.append(st)
    return out


_SLP1_WORD_RE = re.compile(r"[A-Za-z'~]{3,}")


def sa_tokens(anvaya_slp1: str, slp1_lemmas: Iterable[str] = ()) -> list[str]:
    """Consonant-aware tokens from sandhi-split SLP1 Anvaya words + DCS grammatical lemmas."""
    out, seen = [], set()
    if anvaya_slp1:
        for w in _SLP1_WORD_RE.findall(anvaya_slp1):
            sk = search_key(w)
            if len(sk) >= 3 and sk not in seen:
                seen.add(sk)
                out.append(sk)
    for lem in slp1_lemmas:
        sk = search_key(lem)
        if len(sk) >= 2 and sk not in seen:
            seen.add(sk)
            out.append(sk)
    return out


def bucket_for(term: str, kind: str, n_buckets: int) -> int:
    """Prefix-preserving hash bucket so prefix matches stay inside a single shard."""
    if n_buckets <= 1:
        return 0
    if kind in ("en", "kn", "sa"):
        key = term[:3] if len(term) >= 3 else term
    else:
        key = term
    return fnv1a(key) % n_buckets


def encode_deltas(nums: list[int]) -> list[int]:
    if not nums:
        return []
    out = [nums[0]]
    for i in range(1, len(nums)):
        out.append(nums[i] - nums[i - 1])
    return out


# Canonical speaker-name normalizer for Gītā and Mahābhārata uvāca lines
_SPEAKER_ALIASES = {
    "śrībhagavān": "Śrībhagavān",
    "śrībhagavan": "Śrībhagavān",
    "bhagavān": "Śrībhagavān",
    "śrīkṛṣṇa": "Śrīkṛṣṇa",
    "vāsudeva": "Vāsudeva",
    "kṛṣṇa": "Kṛṣṇa",
    "vaiśaṃpāyana": "Vaiśaṃpāyana",
    "vaiśampāyana": "Vaiśaṃpāyana",
    "sañjaya": "Sañjaya",
    "saṃjaya": "Sañjaya",
    "sañcaya": "Sañjaya",
    "bhīṣma": "Bhīṣma",
    "yudhiṣṭhira": "Yudhiṣṭhira",
    "dhṛtarāṣṭra": "Dhṛtarāṣṭra",
    "arjuna": "Arjuna",
    "nārada": "Nārada",
    "sautir": "Sauti",
    "sauti": "Sauti",
    "sūta": "Sūta",
    "mārkaṇḍeya": "Mārkaṇḍeya",
    "vyāsa": "Vyāsa",
    "janamejaya": "Janamejaya",
    "maheśvara": "Maheśvara",
    "umo": "Umā",
    "umā": "Umā",
    "brahmo": "Brahmā",
    "rājo": "Rājā",
    "rājā": "Rājā",
    "vidura": "Vidura",
    "draupadī": "Draupadī",
    "kuntī": "Kuntī",
    "bhīmasena": "Bhīmasena",
    "bhīma": "Bhīma",
    "karṇa": "Karṇa",
    "duryodhana": "Duryodhana",
    "droṇa": "Droṇa",
    "aśvatthāmā": "Aśvatthāmā",
    "kṛpa": "Kṛpa",
    "brahmā": "Brahmā",
    "indra": "Indra",
    "śakra": "Śakra",
    "yama": "Yama",
    "nala": "Nala",
    "damayantī": "Damayantī",
    "sāvitrī": "Sāvitrī",
    "brāhmaṇa": "Brāhmaṇa",
    "ṛṣaya": "Ṛṣayaḥ",
    "devā": "Devāḥ",
    "pāṇḍavā": "Pāṇḍavāḥ",
    "sanatsujāta": "Sanatsujāta",
    "bṛhaspati": "Bṛhaspati",
    "śuka": "Śuka",
    "parāśara": "Parāśara",
    "janaka": "Janaka",
    "lomaharsana": "Lomaharṣaṇa",
    "lomaśa": "Lomaśa",
    "dhaumya": "Dhaumya",
    "nakula": "Nakula",
    "sahadeva": "Sahadeva",
    "gāndhārī": "Gāndhārī",
    "balarāma": "Balarāma",
    "śalya": "Śalya",
    "kṛṣṇā": "Draupadī",
}

_UVACA_RE = re.compile(
    r"(?:uvāca|ūcuḥ|uvācatus|uvāca\s+ha|pratyuvāca|abravīt|abrūvan|proktavān|āha|āhuḥ)\b.*$"
)
_OVACA_RE = re.compile(r"ovāca\b.*$")
_YUVACA_RE = re.compile(r"yuvāca\b.*$")
_RUVACA_RE = re.compile(r"([iu])ruvāca\b.*$")
_NUVACA_RE = re.compile(r"nuvāca\b.*$")


def normalize_speaker(raw: str) -> str:
    """Turn a raw speaker header ('śrībhagavānuvāca', 'bhīṣma uvāca', 'umovāca') into a clean label."""
    if not raw:
        return ""
    s = unicodedata.normalize("NFC", raw).strip().lower()
    s = re.sub(r"[|।॥\d.\-:;,!?'\"()\[\]]+", " ", s).strip()
    if not s:
        return ""
    # Strip trailing verb ("uvāca", "ūcuḥ") and undo Sanskrit external sandhi
    if _OVACA_RE.search(s):
        s = _OVACA_RE.sub("ā", s).strip()
    elif _YUVACA_RE.search(s):
        s = _YUVACA_RE.sub("ī", s).strip()
    elif _RUVACA_RE.search(s):
        s = _RUVACA_RE.sub(r"\1", s).strip()
    elif _NUVACA_RE.search(s):
        s = _NUVACA_RE.sub("n", s).strip()
    else:
        s = _UVACA_RE.sub("", s).strip()
    if not s:
        return ""
    # Take the head token (or full normalized name if in aliases)
    s_norm = re.sub(r"\s+", " ", s)
    if s_norm in _SPEAKER_ALIASES:
        return _SPEAKER_ALIASES[s_norm]
    first = s_norm.split()[0]
    if first in _SPEAKER_ALIASES:
        return _SPEAKER_ALIASES[first]
    # Strip trailing visarga on single-word speakers for cleaner grouping
    base = re.sub(r"[ḥh]$", "", first)
    if base in _SPEAKER_ALIASES:
        return _SPEAKER_ALIASES[base]
    if len(base) < 2:
        return ""
    return base[0].upper() + base[1:]


class SearchIndexBuilder:
    """Accumulates verse entries during build_work() and writes search JSON + inverted shards."""

    def __init__(self, work_id: str, ed_id: str) -> None:
        self.work_id = work_id
        self.ed_id = ed_id
        self.n_shards = SHARD_COUNTS.get(work_id, 16)
        self.rows: list[tuple[int, int, int, str, str, str]] = []  # (k, s, v, slp1, meter, speaker)
        self.en_inv: dict[str, list[int]] = defaultdict(list)
        self.kn_inv: dict[str, list[int]] = defaultdict(list)
        self.sa_inv: dict[str, list[int]] = defaultdict(list)
        self.ce_anv: dict[str, list[int]] = {}  # idx_str -> [tk, ts, tv] when CE uses crosswalked VU anvaya
        self._cur_chapter: tuple[int, int] | None = None
        self._cur_speaker: str = ""

    def add_verse(
        self,
        k: int,
        s: int,
        v: int | str,
        slp1: str,
        meter_name: str = "",
        raw_speaker: str = "",
        anvaya_entry: dict | None = None,
        ce_vu_ref: tuple[int, int, int] | None = None,
        slp1_lemmas: Iterable[str] = (),
    ) -> None:
        if self._cur_chapter != (k, s):
            self._cur_chapter = (k, s)
            self._cur_speaker = ""
        if raw_speaker:
            sp = normalize_speaker(raw_speaker)
            if sp:
                self._cur_speaker = sp
        idx = len(self.rows)
        self.rows.append((k, s, v, slp1, meter_name or "", self._cur_speaker))

        if ce_vu_ref is not None:
            self.ce_anv[str(idx)] = [ce_vu_ref[0], ce_vu_ref[1], ce_vu_ref[2]]

        if anvaya_entry:
            en = anvaya_entry.get("en") or ""
            kn = anvaya_entry.get("kn") or ""
            anv = anvaya_entry.get("a") or ""
            if en:
                for t in en_tokens(en):
                    self.en_inv[t].append(idx)
            if kn:
                for t in kn_tokens(kn):
                    self.kn_inv[t].append(idx)
            for t in sa_tokens(anv, slp1_lemmas):
                self.sa_inv[t].append(idx)
        elif slp1_lemmas:
            for t in sa_tokens("", slp1_lemmas):
                self.sa_inv[t].append(idx)

    def write(self, data_dir: Path) -> None:
        data_dir.mkdir(parents=True, exist_ok=True)
        # Build metre table with "Anuṣṭubh" at index 0 (most frequent -> omitted from row!)
        m_counts = Counter(r[4] for r in self.rows)
        meters = ["Anuṣṭubh"]
        for m, _ in m_counts.most_common():
            if m != "Anuṣṭubh":
                meters.append(m)
        m_idx = {m: i for i, m in enumerate(meters)}

        # Build speaker table: index 0 = "" (none); keep major speakers (all for Gītā, >= 25 verses for MBH)
        sp_counts = Counter(r[5] for r in self.rows if r[5])
        min_sp = 1 if self.work_id == "gita" else 25
        speakers = [""] + [sp for sp, cnt in sp_counts.most_common(45) if cnt >= min_sp]
        sp_idx = {sp: i for i, sp in enumerate(speakers)}

        compact_rows = []
        for k, s, v, slp1, m, sp in self.rows:
            mi = m_idx.get(m, 0)
            si = sp_idx.get(sp, 0)
            if si:
                compact_rows.append([k, s, v, slp1, mi, si])
            elif mi:
                compact_rows.append([k, s, v, slp1, mi])
            else:
                compact_rows.append([k, s, v, slp1])

        (data_dir / f"search-{self.ed_id}.json").write_text(
            json.dumps(compact_rows, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

        shards_meta = {}
        idx_dir = data_dir / "idx" / self.ed_id
        idx_dir.mkdir(parents=True, exist_ok=True)
        for kind, inv in (("en", self.en_inv), ("kn", self.kn_inv), ("sa", self.sa_inv)):
            if not inv:
                shards_meta[kind] = 0
                continue
            nb = self.n_shards
            buckets: list[dict[str, list[int]]] = [{} for _ in range(nb)]
            for term, plist in inv.items():
                buckets[bucket_for(term, kind, nb)][term] = encode_deltas(plist)
            for bi, bdict in enumerate(buckets):
                (idx_dir / f"{kind}-{bi}.json").write_text(
                    json.dumps(bdict, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8",
                )
            shards_meta[kind] = nb

        meta = {
            "meters": meters,
            "speakers": speakers,
            "shards": shards_meta,
            "hasCeAnv": bool(self.ce_anv),
        }
        (data_dir / f"search-{self.ed_id}-meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        if self.ce_anv:
            (data_dir / f"search-{self.ed_id}-anv.json").write_text(
                json.dumps(self.ce_anv, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )

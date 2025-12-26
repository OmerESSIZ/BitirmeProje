"""
Arama indeks hazırlama yardımcıları.
- Lemmatizasyon + stopword filtreleme (Türkçe odaklı)
- Etiket/varlık/anahtar kelime alanlarını indeks için birleştirme
- Sorgu normalize etme (kullanıcı sorgusu -> lemma tabanlı)
"""

import re
import unicodedata
from typing import Iterable, List, Tuple

from .spacy_ner import load_spacy_model

# Minimal Türkçe stopword listesi + genel
_TR_STOPWORDS = {
    "ve", "veya", "ile", "de", "da", "ki", "mi", "mı", "mu", "mü",
    "bir", "bu", "şu", "o", "ama", "fakat", "ancak", "ise", "için", "gibi",
    "daha", "çok", "az", "en", "her", "hiç", "hep", "yani", "çünkü",
    "olarak", "üzere", "ile", "göre", "ile", "ile", "ya", "ya da",
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "at", "for",
}

# Basit ek/son ek temizleyici (spaCy yoksa)
_SUFFIXES = (
    "ları", "leri", "ler", "lar", "ımız", "imiz", "umuz", "ümüz",
    "ımızı", "imizi", "umuzu", "ümüzü",
    "ın", "in", "un", "ün", "nın", "nin", "nun", "nün",
    "ı", "i", "u", "ü",
    "da", "de", "ta", "te", "dan", "den", "tan", "ten",
    "ye", "ya", "e", "a",
)

try:
    import regex as _rx
    _TOKEN_RE = _rx.compile(r"\p{L}+[\p{L}\p{M}]*", _rx.UNICODE)
except Exception:
    # fallback: ASCII harfler + Türkçe karakterler
    _TOKEN_RE = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]+")


def _normalize(s: str) -> str:
    if not s:
        return ""
    # NFKD + diacritics kaldırma ile kıyaslamayı kolaylaştır
    nfkd = unicodedata.normalize("NFKD", s)
    base = ''.join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    return base.casefold().strip()


def _simple_lemmatize(token: str) -> str:
    t = token
    for suf in _SUFFIXES:
        if t.endswith(suf) and len(t) - len(suf) >= 3:
            t = t[: -len(suf)]
            break
    return t


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text or "") if text else []


def _spacy_lemmas(text: str) -> List[str]:
    nlp = load_spacy_model()
    if not nlp:
        return []
    doc = nlp(text or "")
    out: List[str] = []
    for tok in doc:
        if tok.is_space or tok.is_punct or tok.is_digit or tok.like_num:
            continue
        t = tok.lemma_.strip() if tok.lemma_ else tok.text.strip()
        if not t or len(t) < 2:
            continue
        if _normalize(t) in _TR_STOPWORDS:
            continue
        out.append(t.lower())
    return out


def _fallback_lemmas(text: str) -> List[str]:
    out: List[str] = []
    for tok in _tokenize(text or ""):
        t = tok.strip().lower()
        if len(t) < 2:
            continue
        if _normalize(t) in _TR_STOPWORDS:
            continue
        out.append(_simple_lemmatize(t))
    return out


def text_to_lemmas(text: str) -> List[str]:
    # Önce spaCy ile dene, başarısızsa basit yönteme düş
    try:
        lem = _spacy_lemmas(text)
        if lem:
            return lem
    except Exception:
        pass
    return _fallback_lemmas(text)


def collapse(tokens: Iterable[str]) -> str:
    return ' '.join(t for t in tokens if t)


def build_index_fields(text: str, labels: dict):
    """
    Metin ve etiketlerden indeks alanlarını oluşturur.
    Returns: (lemmas_str, entities_str, labels_str, keywords_str)
    """
    lemmas = text_to_lemmas(text or "")

    # Varlık/etiket alanları
    entities: List[str] = []
    # taraf, lokasyon, pozisyon
    for key in ("taraf", "lokasyon", "pozisyon"):
        for v in (labels.get(key) or []):
            v = str(v).strip()
            if v:
                entities.append(v)
    # İletişim/tarih/para vb.
    for key in ("email", "telefon", "iban", "tarih", "madde", "para"):
        for v in (labels.get(key) or []):
            v = str(v).strip()
            if v:
                entities.append(v)

    # Etiketler ham JSON (görüntüleme için)
    labels_str = ''
    try:
        import json
        labels_str = json.dumps(labels or {}, ensure_ascii=False)
    except Exception:
        labels_str = ""

    # Anahtar kelime ve araçlar
    keywords: List[str] = []
    for key in ("anahtar_kelime", "arac"):
        for v in (labels.get(key) or []):
            v = str(v).strip()
            if v:
                keywords.append(v)

    # Normalize alanlar
    ent_field = collapse(text_to_lemmas(' '.join(entities))) or ' '.join(entities)
    kw_field = collapse(text_to_lemmas(' '.join(keywords))) or ' '.join(keywords)

    return collapse(lemmas), ent_field, labels_str, kw_field


def prepare_query(q: str) -> str:
    """
    Kullanıcı sorgusunu normalize eder (lemma + stopword filtresi).
    MATCH ifadesinde tırnaklanarak kullanılacak kısa bir sorgu döndürür.
    """
    if not q:
        return ""
    tokens = text_to_lemmas(q)
    if not tokens:
        tokens = [t.lower() for t in _tokenize(q)]
    # 3-6 anlamlı token ile sınırla (çok uzun sorgulara fren)
    tokens = [t for t in tokens if t and len(t) >= 2][:6]
    return ' '.join(tokens)

"""
Post-processing modülü.
Farklı kaynaklardan gelen etiketleri birleştirir, tutarsızlıkları düzeltir.
"""

import re
import unicodedata


def uniq(seq):
    """
    Listede tekrarları kaldırır, sırayı korur.
    
    Args:
        seq: Liste
    
    Returns:
        list: Tekilsiz liste
    """
    seen = set()
    out = []
    for x in seq:
        # String olmayanları stringe çevir
        x_str = str(x).strip()
        if x_str and x_str not in seen:
            seen.add(x_str)
            out.append(x_str)
    return out


def merge_labels(rule_out, ner_out):
    """
    Rule-based ve NER sonuçlarını birleştirir.
    
    Args:
        rule_out: Rule-based etiketler
        ner_out: NER etiketleri
    
    Returns:
        dict: Birleştirilmiş etiketler
    """
    labels = {}
    
    # Rule-based etiketleri ekle
    labels["tarih"] = uniq(rule_out.get("tarih", []))
    labels["madde"] = uniq(rule_out.get("madde", []))
    labels["para"] = uniq(rule_out.get("para", []))
    labels["telefon"] = uniq(rule_out.get("telefon", []))
    labels["email"] = uniq(rule_out.get("email", []))
    labels["iban"] = uniq(rule_out.get("iban", []))
    labels["egitim"] = uniq(rule_out.get("egitim", []))
    labels["sertifika"] = uniq(rule_out.get("sertifika", []))
    labels["anahtar_kelime"] = uniq(rule_out.get("anahtar_kelime", []))
    labels["deneyim"] = uniq(rule_out.get("deneyim", []))
    labels["proje"] = uniq(rule_out.get("proje", []))
    labels["arac"] = uniq(rule_out.get("arac", []))
    
    # NER'den taraflar
    taraflar = []
    if "TARAFLAR" in ner_out.get("custom", {}):
        taraflar.extend(ner_out["custom"]["TARAFLAR"])
    for label in ["ORG", "PERSON"]:
        if label in ner_out.get("spacy", {}):
            taraflar.extend(ner_out["spacy"][label])
    labels["taraf"] = uniq(taraflar)
    
    # NER'den lokasyon
    lokasyonlar = []
    if "LOKASYON" in ner_out.get("custom", {}):
        lokasyonlar.extend(ner_out["custom"]["LOKASYON"])
    for label in ["LOC", "GPE"]:
        if label in ner_out.get("spacy", {}):
            lokasyonlar.extend(ner_out["spacy"][label])
    labels["lokasyon"] = filter_locations(lokasyonlar)
    
    # NER'den pozisyon
    pozisyonlar = []
    if "POZİSYON" in ner_out.get("custom", {}):
        pozisyonlar.extend(ner_out["custom"]["POZİSYON"])
    labels["pozisyon"] = uniq(pozisyonlar)
    
    return labels


def filter_empty_labels(labels):
    """
    Boş etiketleri kaldırır.
    
    Args:
        labels: Etiketler dict'i
    
    Returns:
        dict: Boş olmayan etiketler
    """
    return {k: v for k, v in labels.items() if v}


def _normalize_lookup(term: str) -> str:
    nfkd = unicodedata.normalize("NFKD", term)
    stripped = ''.join(ch for ch in nfkd if unicodedata.category(ch) != "Mn")
    return stripped.casefold().strip()


_LOCATION_STOPWORDS_RAW = {
    "oyun", "oyunlar", "uygulama", "uygulamalar", "içerik", "içerikler", "içerikleri",
    "akademik", "projeler", "projeleri", "proje", "staj", "kariyer", "yazılım",
    "frontend", "backend", "fullstack", "geliştirme", "geliştirmeler", "takım",
    "ekip", "web", "ai", "ml", "nlp", "blog", "serisi", "seri", "teknoloji",
    "teknolojiler", "platform", "oyun programlama", "içerik yönetimi", "web geliştirme",
    "mecellem", "newmind", "newmind ai", "goksu", "safi", "ışık", "thirtyfive", "holding",
    "adiyamanlilar", "vakfi", "projelerim"
}


_KNOWN_TR_CITIES_RAW = {
    "Adana", "Adıyaman", "Afyon", "Ağrı", "Amasya", "Ankara", "Antalya", "Artvin",
    "Aydın", "Balıkesir", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa",
    "Çanakkale", "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Edirne", "Elazığ",
    "Erzincan", "Erzurum", "Eskişehir", "Gaziantep", "Giresun", "Gümüşhane", "Hakkari",
    "Hatay", "Isparta", "Mersin", "İstanbul", "İzmir", "Kars", "Kastamonu", "Kayseri",
    "Kırklareli", "Kırşehir", "Kocaeli", "Konya", "Kütahya", "Malatya", "Manisa",
    "Kahramanmaraş", "Mardin", "Muğla", "Muş", "Nevşehir", "Niğde", "Ordu", "Rize",
    "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas", "Tekirdağ", "Tokat", "Trabzon",
    "Tunceli", "Şanlıurfa", "Uşak", "Van", "Yozgat", "Zonguldak", "Aksaray",
    "Bayburt", "Karaman", "Kırıkkale", "Batman", "Şırnak", "Bartın", "Ardahan",
    "Iğdır", "Yalova", "Karabük", "Kilis", "Osmaniye", "Düzce", "Beykoz",
    "Anadolu", "Marmara", "Karadeniz", "Ege", "Akdeniz"
}


_KNOWN_COUNTRIES_RAW = {
    "Türkiye", "Turkiye", "Azerbaycan", "Almanya", "Germany", "Fransa", "France",
    "İngiltere", "United Kingdom", "İsviçre", "İsveç", "Norveç", "Amerika", "ABD",
    "Amerika Birleşik Devletleri", "Kanada", "Hindistan", "Çin", "Japonya", "Güney Kore",
    "Rusya", "İtalya", "İspanya", "Portekiz", "Yunanistan", "Bulgaristan", "Romanya",
    "Polonya", "Suudi Arabistan", "BAE", "Birleşik Arap Emirlikleri", "Mısır", "İran",
    "Hollanda", "Belçika", "Avusturya", "Danimarka"
}


LOCATION_STOPWORDS = {_normalize_lookup(term) for term in _LOCATION_STOPWORDS_RAW}
KNOWN_TR_CITIES = {_normalize_lookup(term) for term in _KNOWN_TR_CITIES_RAW}
KNOWN_COUNTRIES = {_normalize_lookup(term) for term in _KNOWN_COUNTRIES_RAW}


def _normalize_location(term):
    term = re.sub(r'[\s\u00A0]+', ' ', term.strip())
    term = re.sub(r'[,:;\-]+$', '', term)
    return term.strip()


def _looks_like_location(term: str) -> bool:
    if not term:
        return False
    if any(char.isdigit() for char in term):
        return False

    normalized = term.replace("'", " ")
    words = [w for w in normalized.split() if w]
    if not words or len(words) > 4:
        return False

    lookup_value = _normalize_lookup(term)
    if lookup_value in KNOWN_TR_CITIES or lookup_value in KNOWN_COUNTRIES:
        return True

    # virgül gibi ayırıcılarla parçalanmışsa kontrol et
    for part in re.split(r'[,/]', term):
        part_lookup = _normalize_lookup(part)
        if part_lookup in KNOWN_TR_CITIES or part_lookup in KNOWN_COUNTRIES:
            return True

    capitalized_words = sum(1 for w in words if w and w[0].isupper())
    if capitalized_words == len(words):
        return True

    if term.isupper():
        return True

    return False


def filter_locations(values):
    filtered = []
    seen = set()
    for raw in values:
        term = _normalize_location(str(raw))
        if not term:
            continue
        lookup_value = _normalize_lookup(term)
        if lookup_value in LOCATION_STOPWORDS:
            continue
        if not _looks_like_location(term):
            continue
        if lookup_value not in seen:
            filtered.append(term)
            seen.add(lookup_value)
    return filtered


# ==== Yapılandırılmış JSON oluşturma ====

_DEGREE_WORDS = {
    "lisans", "yüksek lisans", "ön lisans", "associate", "bachelor", "master",
    "mezun", "mezuniyet"
}

_SCHOOL_HINTS = {
    "üniversite", "university", "fakültesi", "enstitüsü", "yüksekokulu", "college"
}

_DB_SYSTEMS = {
    "sql", "mysql", "postgres", "postgresql", "sqlite", "mssql", "oracle", "mongodb",
    "redis", "elasticsearch"
}

_PROGRAMMING_LANGS = {
    "c", "c++", "c#", "python", "java", "javascript", "typescript", "go", "rust",
    "php", "ruby", "swift", "kotlin"
}

_SOFT_SKILLS = {
    "problem çözme", "ekip çalışması", "iletişim", "zaman yönetimi", "analitik düşünme",
    "sorumluluk", "uyum", "liderlik", "araştırma"
}


def _dedup_preserve(seq):
    seen = set()
    out = []
    for x in seq:
        x = str(x).strip()
        if not x:
            continue
        k = x.casefold()
        if k in seen:
            continue
        seen.add(k)
        out.append(x)
    return out


def _first_or_empty(values):
    return values[0] if values else ""


def _classify_skills(keywords, tools):
    prog_langs = []
    dbs = []
    sw_tools = []

    def push_unique(bucket, item):
        if not item:
            return
        k = item.casefold()
        if all(v.casefold() != k for v in bucket):
            bucket.append(item)

    for token in _dedup_preserve((keywords or []) + (tools or [])):
        t = token.strip()
        tl = t.casefold()
        base = tl.replace(".", "")
        if base in _PROGRAMMING_LANGS:
            push_unique(prog_langs, t)
            continue
        if base in _DB_SYSTEMS:
            push_unique(dbs, t)
            continue
        push_unique(sw_tools, t)

    # Çakışmaları kaldır: dil ve db’de olanı araçlardan çıkar
    sw_tools = [x for x in sw_tools if x.casefold() not in {v.casefold() for v in prog_langs + dbs}]
    return prog_langs, dbs, sw_tools


def _extract_degree_and_school(education_lines):
    degree_or_field = []
    school_names = []

    for line in education_lines or []:
        lcf = line.casefold()
        # Okul
        if any(hint in lcf for hint in _SCHOOL_HINTS):
            school_names.append(line)
        # Derece/alan
        if any(dw in lcf for dw in _DEGREE_WORDS) or "mühendis" in lcf or "engineering" in lcf:
            degree_or_field.append(line)

    return _dedup_preserve(degree_or_field)[:5], _dedup_preserve(school_names)[:5]


def _extract_experience(labels):
    roles = _dedup_preserve(labels.get("pozisyon", []))[:5]
    orgs = _dedup_preserve(labels.get("taraf", []))[:5]
    projects = _dedup_preserve(labels.get("proje", []))[:5]
    return roles, orgs, projects


def _extract_soft_skills(text):
    if not text:
        return []
    out = []
    tcf = text.casefold()
    for s in _SOFT_SKILLS:
        if s in tcf:
            out.append(s.title())
    return _dedup_preserve(out)[:8]


def build_structured_output(text, labels):
    # Kişisel Bilgiler
    email = _first_or_empty(_dedup_preserve(labels.get("email", [])))
    phone = _first_or_empty(_dedup_preserve(labels.get("telefon", [])))
    location = _first_or_empty(_dedup_preserve(labels.get("lokasyon", [])))

    # Eğitim & Sertifikalar
    degree_list, school_list = _extract_degree_and_school(labels.get("egitim", []))
    cert_list = _dedup_preserve([
        c.split(":", 1)[0].strip() if ":" in c else c for c in labels.get("sertifika", [])
    ])[:8]

    # Teknik Beceriler
    prog_langs, dbs, sw_tools = _classify_skills(labels.get("anahtar_kelime", []), labels.get("arac", []))

    # Deneyim & Projeler
    roles, orgs, projects = _extract_experience(labels)

    # Yumuşak Beceriler
    soft_skills = _extract_soft_skills(text)

    # Son hal (boşları yine de sabit anahtarlarla döndür)
    return {
        "Kişisel_Bilgiler": _dedup_preserve([email, phone, location]),
        "Eğitim_ve_Sertifikalar": _dedup_preserve(degree_list + school_list + cert_list),
        "Teknik_Beceriler": _dedup_preserve(prog_langs + dbs + sw_tools),
        "Deneyim_ve_Projeler": _dedup_preserve(roles + orgs + projects),
        "Yumuşak_Beceriler": soft_skills,
    }


# ==== Sıkı işe-alım JSON üretimi ====

_ALG_CONCEPTS = {
    "algoritma", "veri yapıları", "data structures", "big o", "dinamik programlama",
    "graf", "graph", "ağ", "queue", "stack", "hash", "tree", "binary tree"
}

_METHODS = {"agile", "scrum", "kanban", "tdd", "ci/cd", "devops"}

_TR_MONTHS = {
    "ocak": "Oca", "şubat": "Şub", "subat": "Şub", "mart": "Mar", "nisan": "Nis",
    "mayıs": "May", "mayis": "May", "haziran": "Haz", "temmuz": "Tem",
    "ağustos": "Ağu", "agustos": "Ağu", "eylül": "Eyl", "eylul": "Eyl",
    "ekim": "Eki", "kasım": "Kas", "kasim": "Kas", "aralık": "Ara", "aralik": "Ara"
}


def _extract_month_year_tags(text):
    if not text:
        return []
    out = []
    # Ör: Ağu 2022, Ağustos 2024, Oca 2025
    month_names = '|'.join(sorted(_TR_MONTHS.keys(), key=len, reverse=True))
    pattern = re.compile(rf"\b({month_names}|Oca|Şub|Sub|Mar|Nis|May|Haz|Tem|Ağu|Agu|Eyl|Eki|Kas|Ara)\.?\s*(20\d{{2}}|19\d{{2}})\b", re.IGNORECASE)
    for m, y in pattern.findall(text):
        m_cf = m.casefold()
        if m_cf in _TR_MONTHS:
            month = _TR_MONTHS[m_cf]
        else:
            # kısaltmayı normalize et
            month = m.strip('.').title()
            if month == "Sub":
                month = "Şub"
            if month == "Agu":
                month = "Ağu"
        out.append(f"{month} {y}")
    return _dedup_preserve(out)[:12]


def build_strict_output(text, labels):
    # İletişim
    email = _first_or_empty(_dedup_preserve(labels.get("email", [])))
    phone = _first_or_empty(_dedup_preserve(labels.get("telefon", [])))
    location = _first_or_empty(_dedup_preserve(labels.get("lokasyon", [])))

    # Sertifikalar (sadece başlık)
    raw_certs = labels.get("sertifika", []) or []
    cert_titles = []
    for c in raw_certs:
        title = c.split(":", 1)[0].strip() if ":" in c else str(c).strip()
        if title:
            cert_titles.append(title)
    cert_titles = _dedup_preserve(cert_titles)[:12]

    # Teknik beceriler
    prog_langs, dbs, sw_tools = _classify_skills(labels.get("anahtar_kelime", []), labels.get("arac", []))

    # Algoritma kavramı
    algos = []
    text_cf = (text or "").casefold()
    for a in _ALG_CONCEPTS:
        if a in text_cf:
            algos.append(a.title())
    algos = _dedup_preserve(algos)

    # Deneyim ve alanlar
    roles = _dedup_preserve(labels.get("pozisyon", []))[:8]
    project_focus = []
    focus_hints = {"oyun geliştirme", "uygulama geliştirme", "frontend", "backend", "fullstack", "seo", "nlp", "ai"}
    for hint in focus_hints:
        if hint in text_cf:
            project_focus.append(hint.title())
    project_focus = _dedup_preserve(project_focus)[:8]

    methods = []
    for m in _METHODS:
        if m in text_cf:
            methods.append(m.upper() if m in {"ci/cd"} else m.title())
    methods = _dedup_preserve(methods)[:8]

    # Yumuşak beceriler
    soft_skills = _extract_soft_skills(text)

    # Zaman etiketleri
    time_tags = _extract_month_year_tags(text)

    # Kategoriler arası tekillik: Programlama/DB kavramları araçlardan düş
    lower_all = set()

    def unique_list(items):
        out = []
        for it in items:
            k = it.casefold()
            if k in lower_all or not it:
                continue
            lower_all.add(k)
            out.append(it)
        return out

    iletisim = unique_list([email, phone, location])
    egitim_sert = unique_list(cert_titles)
    teknik = unique_list(prog_langs + dbs + [t for t in sw_tools if t.casefold() not in {v.casefold() for v in prog_langs + dbs}] + algos)
    deneyim = unique_list(roles + project_focus + methods)
    yumusak = unique_list(soft_skills)
    zaman = _dedup_preserve(time_tags)

    return {
        "Iletisim": iletisim,
        "Egitim_ve_Sertifikalar": egitim_sert,
        "Teknik_Beceriler": teknik,
        "Deneyim_ve_Alanlar": deneyim,
        "Yumusak_Beceriler": yumusak,
        "Zaman_Etiketleri": zaman,
    }


def _find_first_span(text: str, phrase: str):
    if not text or not phrase:
        return None
    t = text
    p = phrase
    idx = t.casefold().find(p.casefold())
    if idx == -1:
        return None
    return idx, idx + len(p) - 1


def build_indexed_output(text, labels):
    """
    İstenen formatta konum bilgisi içeren JSON üretir.
    {
      "Etiket_Verileri": [ { "Etiket_Kategori": ..., "Etiket_Deger": ..., "Konum_Bilgisi": { start_index, end_index } }, ... ]
    }
    """
    strict = build_strict_output(text, labels)
    order = [
        "Iletisim",
        "Egitim_ve_Sertifikalar",
        "Teknik_Beceriler",
        "Deneyim_ve_Alanlar",
        "Yumusak_Beceriler",
        "Zaman_Etiketleri",
    ]

    items = []
    for category in order:
        values = strict.get(category, []) or []
        for val in values:
            span = _find_first_span(text or "", str(val))
            if span is None:
                continue
            start, end = span
            items.append({
                "Etiket_Kategori": category,
                "Etiket_Deger": val,
                "Konum_Bilgisi": {
                    "start_index": start,
                    "end_index": end,
                }
            })

    return {"Etiket_Verileri": items}


if __name__ == "__main__":
    # Test
    rule_out = {
        "tarih": ["2024-01-15", "2024-01-15"],  # Duplicate
        "madde": ["Madde 1 - Taraflar"],
        "para": ["50.000 TL"],
        "telefon": [],
        "email": [],
        "iban": []
    }
    
    ner_out = {
        "custom": {
            "TARAFLAR": ["ŞİRKET_A", "KİŞİ_B"],
            "LOKASYON": ["İSTANBUL"],
            "POZİSYON": ["YAZILIM_GELİŞTİRİCİ"]
        },
        "spacy": {
            "ORG": ["ŞİRKET_A"],
            "LOC": ["İSTANBUL"]
        }
    }
    
    merged = merge_labels(rule_out, ner_out)
    print("Birleştirilmiş Etiketler:")
    for key, values in merged.items():
        print(f"{key}: {values}")
    
    filtered = filter_empty_labels(merged)
    print("\nBoş olmayanlar:")
    for key, values in filtered.items():
        print(f"{key}: {values}")


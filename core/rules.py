"""
Kural tabanlı etiketleme modülü.
Regex ile tarih, madde, para, telefon vb. alanları tespit eder.
"""

import json
import re
import urllib.parse
import urllib.request
from functools import lru_cache
from typing import List


def uniq(seq):
    """Listede tekrarları kaldırır, sırayı korur."""
    seen = set()
    out = []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


# Regex desenleri
DATE_PATTERNS = [
    # YYYY-MM-DD
    re.compile(r'\b(20\d{2}|19\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])\b'),
    # DD.MM.YYYY
    re.compile(r'\b(0?[1-9]|[12]\d|3[01])\.(0?[1-9]|1[0-2])\.(20\d{2}|19\d{2})\b'),
    # DD/MM/YYYY
    re.compile(r'\b(0?[1-9]|[12]\d|3[01])/(0?[1-9]|1[0-2])/(20\d{2}|19\d{2})\b'),
    # DD Ay YYYY (10 Aralık 2023)
    re.compile(r'\b(0?[1-9]|[12]\d|3[01])\s+(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)\s+(20\d{2}|19\d{2})\b', re.IGNORECASE),
]

MADDE_PATTERN = re.compile(r'\bMadde\s+(\d+)[\s:.-]+(.*?)(?=\bMadde\s+\d+|$)', re.DOTALL | re.IGNORECASE)

MONEY_PATTERN = re.compile(r'\b(\d{1,3}(?:\.\d{3})*(?:,\d{2})?|\d+(?:,\d{2})?)\s*(TL|USD|EUR|€|\$|Lira|Dolar|Euro)\b', re.IGNORECASE)

PHONE_PATTERN = re.compile(r'\b(0\d{2,3})\s*[-\s]?\s*(\d{3})\s*[-\s]?\s*(\d{2,4})\b')

EMAIL_PATTERN = re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b')

TCNO_PATTERN = re.compile(r'\b\d{11}\b')  # Basit TC kontrolü (maskeleme için)

IBAN_PATTERN = re.compile(r'\bTR\d{2}\s?\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\s?\d{2}\b')


BULLET_CHARS = "-•·●▪▫◦*"


SECTION_CONFIG = {
    "education": {
        "keywords": [
            "eğitim", "education", "akademik", "mezuniyet", "lisans", "mezuniyet bilgileri",
            "okul", "school", "study", "öğrenim", "yüksek lisans", "bachelor", "master"
        ],
        "inline_keywords": [
            "üniversite", "university", "lisans", "yüksek lisans", "bachelor", "master",
            "ön lisans", "associate", "fakültesi", "enstitüsü", "mezun", "yüksekokulu", "college",
            "high school", "lise", "meslek yüksek"
        ],
        "mode": "paragraph",
        "max_sentences": 2,
        "max_chars": 220
    },
    "certifications": {
        "keywords": [
            "sertifika", "certification", "certificate", "licence", "license", "kurs", "course",
            "eğitimler", "bootcamp", "badge"
        ],
        "inline_keywords": [
            "sertifika", "certificate", "certification", "kurs", "bootcamp", "training",
            "udemy", "coursera", "patika", "atölye", "akademi", "microcredential"
        ],
        "mode": "paragraph",
        "max_sentences": 2,
        "max_chars": 220
    },
    "experience": {
        "keywords": [
            "deneyim", "experience", "iş deneyimi", "profesyonel deneyim", "kariyer",
            "çalışma geçmişi", "work history", "employment", "staj", "iş geçmişi"
        ],
        "inline_keywords": [
            "staj", "stajyer", "intern", "çalıştım", "çalışıyorum", "pozisyon", "görev",
            "developer", "engineer", "lead", "manager", "yazılım", "öğrenci", "gönüllü"
        ],
        "mode": "bullet",
        "max_sentences": 3,
        "max_chars": 280,
        "max_highlights": 3
    },
    "projects": {
        "keywords": [
            "projeler", "projects", "proje deneyimi", "proje çalışmaları", "proje portföyü"
        ],
        "inline_keywords": [
            "proje", "project", "uygulama", "application", "geliştirme", "geliştirdim",
            "oluşturdum", "tasarladım"
        ],
        "mode": "bullet",
        "max_sentences": 2,
        "max_chars": 260,
        "max_highlights": 3
    },
    "tools": {
        "keywords": [
            "araç", "tool", "tekno", "kullanabildiğim", "teknolojiler", "tech stack",
            "platform", "yazılım araçları", "bilgisayar", "computer", "technical", "teknik"
        ],
        "inline_keywords": [
            "kullanabildiğim", "araçlar", "tool", "tools", "teknolojiler", "stack",
            "framework", "ide", "platform", "bilgisayar", "computer", "technical"
        ],
        "mode": "list"
    },
    "skills": {
        "keywords": [
            "yetenek", "skills", "anahtar kelime", "anahtar beceri", "teknoloji", "teknolojiler",
            "uzmanlık", "competency", "competencies", "proficiency", "programlama dilleri",
            "diller", "stack", "yetkinlik", "beceriler", "abilities"
        ],
        "inline_keywords": [
            "yetenek", "skill", "beceri", "keyword", "anahtar kelime", "uzmanlık", "competency",
            "dil", "stack", "teknoloji", "yetkinlik"
        ],
        "mode": "list"
    }
}

# Old skill lists removed


# Old single skills removed

# Old split pattern removed

CONTACT_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+')
CONTACT_PHONE_RE = re.compile(r'\b(?:\+?90\s*)?(0?\d{3})[-\s]?(\d{3})[-\s]?(\d{2,4})\b')
CONTACT_ADDRESS_KEYWORDS = {
    "mahallesi", "sokak", "cadde", "no", "daire", "adres", "posta", "zipcode",
    "zip", "street", "avenue", "district", "county", "ilçe", "posta kodu", "blok"
}
CONTACT_MISC_KEYWORDS = {
    "kişisel bilgiler", "personal info", "email", "telephone", "telefon", "iletişim",
    "contact", "skype"
}

# Old noise filtering removed

SENTENCE_SPLITTER = re.compile(r'(?<=[.!?])\s+')

CERT_KEYWORDS = ("sertifika", "serfitika", "certificate", "certification")
CERT_TITLE_PATTERN = re.compile(
    r"([A-ZÇĞİÖŞÜ][^\n\r:;]{1,120}?)[\s\-]*(ser(?:ti|fi)fika(?:s[ıi])?|sertifika|certificate|certification)\b",
    re.IGNORECASE
)
GENERIC_CERT_BASE_WORDS = {
    "sertifika", "sertifikalar", "sertifikalar", "sertifikalar listesi",
    "certificate", "certification", "certificates"
}


def _clean_lines(text: str) -> List[str]:
    """Metindeki satırları sadeleştirir."""
    if not text:
        return []
    lines: List[str] = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            lines.append("")
            continue

        # Bir satırda birden fazla madde işareti varsa böl
        parts = re.split(r'(?:•|\u2022)', stripped)
        if len(parts) > 1:
            for part in parts:
                part = part.strip()
                if part:
                    cleaned_part = re.sub(r'\s+', ' ', part)
                    lines.append(f"• {cleaned_part}")
        else:
            cleaned_line = re.sub(r'\s+', ' ', stripped)
            lines.append(cleaned_line)
    return lines


def _strip_bullet(line: str) -> str:
    """Madde işaretlerini ve numaralandırmayı temizler."""
    line = re.sub(r'^[\-•·●▪▫◦*]+\s*', '', line)
    line = re.sub(r'^\d+[\.)]\s*', '', line)
    return line.strip()


def _looks_like_header(line: str) -> bool:
    if not line:
        return False
    if len(line) > 80:
        return False
    if line.endswith(':'):
        return True
    alpha_chars = [c for c in line if c.isalpha()]
    if not alpha_chars:
        return False
    upper_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
    return upper_ratio >= 0.6


def _is_section_header(line: str, keywords: List[str]) -> bool:
    stripped = _strip_bullet(line)
    if not keywords:
        return False
    lower = stripped.lower()
    return _looks_like_header(stripped) and any(keyword in lower for keyword in keywords)


def _line_starts_with_bullet(line: str) -> bool:
    stripped = line.lstrip()
    return bool(stripped) and stripped[0] in BULLET_CHARS


def _is_contact_text(text: str) -> bool:
    if not text:
        return False
    if CONTACT_EMAIL_RE.search(text):
        return True
    if CONTACT_PHONE_RE.search(text):
        return True
    lowered = text.casefold()
    if any(keyword in lowered for keyword in CONTACT_ADDRESS_KEYWORDS):
        return True
    if any(keyword in lowered for keyword in CONTACT_MISC_KEYWORDS):
        return True
    return False


def _sanitize_entry_text(text: str) -> str:
    if not text:
        return ""
    segments = [seg.strip() for seg in SENTENCE_SPLITTER.split(text) if seg.strip()]
    cleaned = [seg for seg in segments if not _is_contact_text(seg)]
    if not cleaned:
        return ""
    return ' '.join(cleaned)


def _clean_certificate_base(base: str) -> str:
    if not base:
        return ""
    base = re.sub(r'\s+', ' ', base).strip(" -:;,.")
    base_cf = base.casefold()
    if base_cf in GENERIC_CERT_BASE_WORDS:
        return ""
    # Başta yer alan genel etiketleri temizle
    base = re.sub(r'^(?:sertifikalar?|certificates?)\s*', '', base, flags=re.IGNORECASE)
    base = re.split(r'[,;\|]', base)[0]
    base = base.strip(" -:,.()")
    base = re.sub(r'\b(ocak|subat|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık|oca|şub|mar|nis|may|haz|tem|ağu|eyl|eki|kas|ara)\b.*', '', base, flags=re.IGNORECASE)
    base = base.strip(" -:,.()")
    if len(base) <= 2:
        return ""
    if not base[0].isupper():
        return ""
    return base


def _normalize_certificate_suffix(suffix: str) -> str:
    suffix_cf = suffix.casefold()
    if 'certification' in suffix_cf:
        return 'Certification'
    if 'certificate' in suffix_cf:
        return 'Certificate'
    return 'Sertifikası'


def _extract_certificate_titles(entries: List[str]) -> List[str]:
    titles: List[str] = []
    seen = set()

    for entry in entries:
        if not entry:
            continue
        normalized_entry = re.sub(r'sertiti', 'sertifi', entry, flags=re.IGNORECASE)
        normalized_entry = re.sub(r'serfiti', 'sertifi', normalized_entry, flags=re.IGNORECASE)
        normalized_entry = re.sub(r'serfitika', 'sertifika', normalized_entry, flags=re.IGNORECASE)
        normalized_entry = re.sub(r'serfika', 'sertifika', normalized_entry, flags=re.IGNORECASE)

        for base, suffix in CERT_TITLE_PATTERN.findall(normalized_entry):
            cleaned_base = _clean_certificate_base(base)
            if not cleaned_base:
                continue
            # Çok uzun ifadeleri kısalt
            words = cleaned_base.split()
            if len(words) > 10:
                cleaned_base = ' '.join(words[:10])
            normalized_suffix = _normalize_certificate_suffix(suffix)
            title = f"{cleaned_base} {normalized_suffix}".strip()
            title = re.sub(r'\s+', ' ', title)
            title_cf = title.casefold()
            if title_cf not in seen and len(cleaned_base) > 2:
                seen.add(title_cf)
                titles.append(title)
    return titles


def _http_get_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "IKDocZeka/1.0 (+https://github.com/)"
        },
    )
    with urllib.request.urlopen(req, timeout=4) as response:
        data = response.read()
        return json.loads(data.decode("utf-8"))


@lru_cache(maxsize=16)
def _wikipedia_summary(title: str, lang: str) -> str:
    try:
        search_url = (
            "https://{lang}.wikipedia.org/w/api.php?action=opensearch&limit=1&namespace=0&format=json&search={query}"
            .format(lang=lang, query=urllib.parse.quote(title))
        )
        search_data = _http_get_json(search_url)
        if len(search_data) < 2 or not search_data[1]:
            return ""
        page_title = search_data[1][0]
        summary_url = (
            "https://{lang}.wikipedia.org/api/rest_v1/page/summary/{page}"
            .format(lang=lang, page=urllib.parse.quote(page_title))
        )
        summary_data = _http_get_json(summary_url)
        extract = summary_data.get("extract") or ""
        return extract.strip()
    except Exception:
        return ""


def _fetch_certificate_summary(title: str) -> str:
    for lang in ("tr", "en"):
        extract = _wikipedia_summary(title, lang)
        if extract:
            sentences = [s.strip() for s in SENTENCE_SPLITTER.split(extract) if s.strip()]
            if sentences:
                summary = ' '.join(sentences[:2])
                return summary
    return ""


def _collect_section_entries(text: str, target_key: str) -> List[str]:
    config = SECTION_CONFIG.get(target_key, {})
    lines = _clean_lines(text)
    if not lines:
        return []

    keywords = config.get("keywords", [])
    inline_keywords = config.get("inline_keywords", [])
    mode = config.get("mode", "paragraph")

    other_keys = [k for k in SECTION_CONFIG.keys() if k != target_key]

    collected: List[str] = []
    current: List[str] = []
    collecting = False
    current_is_bullet = False

    def flush_current():
        nonlocal current_is_bullet
        if current:
            entry = _sanitize_entry_text(' '.join(current).strip())
            if entry:
                collected.append(entry)
            current.clear()
        current_is_bullet = False

    def is_other_section_header(line: str) -> bool:
        return any(
            _is_section_header(line, SECTION_CONFIG[other_key].get("keywords", []))
            for other_key in other_keys
        )

    i = 0
    while i < len(lines):
        raw_line = lines[i]
        stripped = _strip_bullet(raw_line)
        lower = stripped.lower()
        is_bullet_line = _line_starts_with_bullet(raw_line)

        if collecting:
            if not stripped:
                flush_current()
                collecting = False
                i += 1
                continue

            if is_other_section_header(raw_line) or (
                _looks_like_header(stripped) and not any(keyword in lower for keyword in keywords)
            ):
                flush_current()
                collecting = False
                continue  # aynı satır tekrar değerlendirilsin

            if _is_contact_text(stripped):
                i += 1
                continue

            if mode == "bullet":
                if is_bullet_line:
                    flush_current()
                    if not _is_contact_text(stripped):
                        current.append(stripped)
                        current_is_bullet = True
                    else:
                        current_is_bullet = False
                    i += 1
                    continue
                if current_is_bullet:
                    if not _is_contact_text(stripped):
                        current.append(stripped)
                    i += 1
                    continue

            current.append(stripped)
            i += 1
            continue

        # collecting değilken
        if ':' in stripped:
            header, remainder = stripped.split(':', 1)
            if _is_section_header(header, keywords):
                collecting = True
                remainder = _strip_bullet(remainder.strip())
                if remainder and not _is_contact_text(remainder):
                    current.append(remainder)
                i += 1
                continue

        if _is_section_header(stripped, keywords):
            collecting = True
            # Eğer başlık satırında içerik de varsa (örn: virgülle ayrılmış liste)
            # bu satırı da içeriğe dahil et.
            if ',' in stripped:
                current.append(stripped)
            i += 1
            continue

        # Inline yakalamalar
        if inline_keywords and any(keyword in lower for keyword in inline_keywords):
            sanitized = _sanitize_entry_text(stripped)
            if sanitized:
                collected.append(sanitized)

        i += 1

    flush_current()

    return uniq(collected)


def _summarize_paragraph(entries: List[str], config: dict) -> List[str]:
    if not entries:
        return []

    max_sentences = config.get("max_sentences", 2)
    max_chars = config.get("max_chars", 220)
    summarized: List[str] = []

    for entry in entries:
        entry = _sanitize_entry_text(entry)
        if not entry:
            continue
        sentences = SENTENCE_SPLITTER.split(entry)
        selected: List[str] = []
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                selected.append(sentence)
            if len(selected) >= max_sentences:
                break

        summary = ' '.join(selected) if selected else entry.strip()

        if len(summary) > max_chars:
            summary = summary[:max_chars].rsplit(' ', 1)[0] + '...'

        summarized.append(summary)

    return uniq(summarized)


def _summarize_highlights(entries: List[str], config: dict) -> List[str]:
    if not entries:
        return []

    max_sentences = config.get("max_sentences", 3)
    max_chars = config.get("max_chars", 280)
    max_highlights = config.get("max_highlights", 3)
    summarized: List[str] = []

    for entry in entries:
        entry = _sanitize_entry_text(entry)
        if not entry:
            continue
        parts = [
            part.strip()
            for part in re.split(r'(?<=[.!?])\s+|\s*[•\-]\s+', entry)
            if part.strip()
        ]

        if not parts:
            continue

        header = parts[0]
        highlights: List[str] = []
        for part in parts[1:]:
            if len(part) < 10:
                continue
            highlights.append(part)
            if len(highlights) >= max_highlights:
                break

        summary_segments = [header]
        if highlights:
            summary_segments.append('; '.join(highlights[: max_sentences - 1]))

        summary = ' | '.join([segment for segment in summary_segments if segment])

        if len(summary) > max_chars:
            summary = summary[:max_chars].rsplit(' ', 1)[0] + '...'

        summarized.append(summary)

    return uniq(summarized)


def extract_education(text):
    """CV metninden eğitim bilgilerini çıkarır."""
    entries = _collect_section_entries(text, "education")
    return _summarize_paragraph(entries, SECTION_CONFIG["education"])


def extract_certifications(text):
    """CV metninden sertifika/kurs bilgilerini çıkarır."""
    entries = _collect_section_entries(text, "certifications")
    titles = _extract_certificate_titles(entries)

    if not titles:
        return _summarize_paragraph(entries, SECTION_CONFIG["certifications"])

    results: List[str] = []
    for title in titles[:5]:
        summary = _fetch_certificate_summary(title)
        if summary:
            results.append(f"{title}: {summary}")
        else:
            results.append(title)

    return results


def extract_experience(text):
    """CV metninden iş deneyimlerini çıkarır."""
    entries = _collect_section_entries(text, "experience")
    return _summarize_highlights(entries, SECTION_CONFIG["experience"])


def extract_projects(text):
    """CV metninden proje bilgilerini çıkarır."""
    entries = _collect_section_entries(text, "projects")
    return _summarize_highlights(entries, SECTION_CONFIG["projects"])


def rule_labels(text):
    """Tüm kural tabanlı çıkarımları tek bir sözlükte toplar."""
    try:
        return {
            # CV Alanları
            "egitim": extract_education(text),
            "sertifika": extract_certifications(text),
            "deneyim": extract_experience(text),
            "proje": extract_projects(text),
            "anahtar_kelime": extract_keywords(text),
            "arac": extract_tools(text),
            
            # Hukuk / Sözleşme Alanları
            "tarih": extract_dates(text),
            "para": extract_money(text),
            "madde": extract_maddeler(text),
            "telefon": extract_phones(text),
            "email": extract_emails(text),
            "iban": extract_ibans(text)
        }
    except Exception as e:
        print(f"Error in rule_labels: {e}")
        # Return empty dict or partial results to avoid crash
        return {
            "egitim": [], "sertifika": [], "deneyim": [], 
            "proje": [], "anahtar_kelime": [], "arac": [],
            "tarih": [], "para": [], "madde": [], 
            "telefon": [], "email": [], "iban": []
        }


# --- STRICT SKILL EXTRACTION CONFIGURATION ---

SKILL_DB = {
    # Programlama Dilleri
    "python": "Python", "javascript": "JavaScript", "typescript": "TypeScript", "java": "Java", 
    "c#": "C#", "c++": "C++", "c": "C", "go": "Go", "rust": "Rust", "php": "PHP", 
    "swift": "Swift", "kotlin": "Kotlin", "ruby": "Ruby", "dart": "Dart", "r": "R", 
    "scala": "Scala", "perl": "Perl", "shell": "Shell", "bash": "Bash", "objective-c": "Objective-C", 
    "sql": "SQL", "nosql": "NoSQL", "html": "HTML", "css": "CSS", "sass": "Sass", "less": "Less",
    
    # Framework & Kütüphaneler
    "react": "React", "react native": "React Native", "angular": "Angular", "vue.js": "Vue.js", "vue": "Vue.js",
    "next.js": "Next.js", "nuxt.js": "Nuxt.js", "node.js": "Node.js", "express.js": "Express.js", 
    "django": "Django", "flask": "Flask", "fastapi": "FastAPI", "spring boot": "Spring Boot", 
    "asp.net core": "ASP.NET Core", ".net core": ".NET Core", ".net": ".NET", "asp.net": "ASP.NET",
    "laravel": "Laravel", "symfony": "Symfony", "jquery": "jQuery", "bootstrap": "Bootstrap", 
    "tailwind css": "Tailwind CSS", "tailwind": "Tailwind CSS", "material ui": "Material UI", "mui": "Material UI",
    "flutter": "Flutter", "xamarin": "Xamarin", "ionic": "Ionic",
    
    # Veri Bilimi & Yapay Zeka
    "pandas": "Pandas", "numpy": "NumPy", "matplotlib": "Matplotlib", "scipy": "SciPy", 
    "scikit-learn": "Scikit-learn", "sklearn": "Scikit-learn", "tensorflow": "TensorFlow", 
    "keras": "Keras", "pytorch": "PyTorch", "opencv": "OpenCV", "nltk": "NLTK", "spacy": "spaCy", 
    "hugging face": "Hugging Face", "llm": "LLM", "gpt": "GPT", "bert": "BERT", "nlp": "NLP", 
    "computer vision": "Computer Vision", "hadoop": "Hadoop", "spark": "Spark", "kafka": "Kafka",
    
    # Veritabanı & Cache
    "mysql": "MySQL", "postgresql": "PostgreSQL", "postgres": "PostgreSQL", "sqlite": "SQLite", 
    "microsoft sql server": "Microsoft SQL Server", "mssql": "MSSQL", "sql server": "SQL Server",
    "oracle": "Oracle", "mongodb": "MongoDB", "mongo": "MongoDB", "redis": "Redis", 
    "cassandra": "Cassandra", "elasticsearch": "Elasticsearch", "firebase": "Firebase", 
    "dynamodb": "DynamoDB", "mariadb": "MariaDB",
    
    # DevOps, Bulut & Araçlar
    "docker": "Docker", "kubernetes": "Kubernetes", "k8s": "Kubernetes", "jenkins": "Jenkins", 
    "git": "Git", "github": "GitHub", "gitlab": "GitLab", "bitbucket": "Bitbucket", 
    "jira": "Jira", "trello": "Trello", "asana": "Asana", 
    "aws": "AWS", "amazon web services": "AWS", "azure": "Azure", "google cloud": "Google Cloud", 
    "gcp": "GCP", "heroku": "Heroku", "digitalocean": "DigitalOcean", 
    "nginx": "Nginx", "apache": "Apache", "linux": "Linux", "ubuntu": "Ubuntu", 
    "windows server": "Windows Server", "ci/cd": "CI/CD", "terraform": "Terraform", 
    "ansible": "Ansible", "grafana": "Grafana", "prometheus": "Prometheus",
    
    # Tasarım & Ofis
    "figma": "Figma", "adobe xd": "Adobe XD", "photoshop": "Photoshop", "illustrator": "Illustrator", 
    "indesign": "InDesign", "sketch": "Sketch", "zeplin": "Zeplin", 
    "microsoft office": "Microsoft Office", "office": "Microsoft Office", "excel": "Excel", 
    "word": "Word", "powerpoint": "PowerPoint",

    # Diğer Araçlar & IDE'ler
    "visual studio code": "Visual Studio Code", "vscode": "Visual Studio Code",
    "visual studio": "Visual Studio", "webstorm": "WebStorm", "intellij": "IntelliJ IDEA",
    "pycharm": "PyCharm", "eclipse": "Eclipse", "netbeans": "NetBeans",
    "devc++": "Dev-C++", "dev-c++": "Dev-C++", "cisco": "Cisco",
    "logisim": "Logisim", "cogtool": "CogTool", "wix": "Wix", "unity": "Unity",
    "unreal engine": "Unreal Engine", "godot": "Godot"
}

# Regex Hazırlığı
# Uzun olanlar önce eşleşsin diye sıralıyoruz (örn: "React Native" > "React")
_sorted_skills = sorted(SKILL_DB.keys(), key=len, reverse=True)
_escaped_skills = [re.escape(s) for s in _sorted_skills]

# Lookbehind (?<!\w) ve Lookahead (?!\w) kullanarak tam kelime eşleşmesi sağlıyoruz.
SKILL_EXTRACT_PATTERN = re.compile(r'(?<!\w)(' + '|'.join(_escaped_skills) + r')(?!\w)', re.IGNORECASE)

def _process_skill_text(text: str) -> List[str]:
    """
    Metin içindeki teknik yetkinlikleri whitelist kullanarak çıkarır.
    """
    if not text:
        return []
    
    found_skills = set()
    # Tüm eşleşmeleri bul
    matches = SKILL_EXTRACT_PATTERN.finditer(text)
    
    for match in matches:
        matched_text = match.group(1).lower()
        if matched_text in SKILL_DB:
            found_skills.add(SKILL_DB[matched_text])
            
    return list(found_skills)

def extract_keywords(text):
    """CV metninden anahtar kelimeleri çıkarır (Strict Whitelist Mode)."""
    lines = _collect_section_entries(text, "skills")
    full_text = " ".join(lines)
    return _process_skill_text(full_text)

def extract_tools(text):
    """CV metninden araç/teknoloji listesi çıkarır (Strict Whitelist Mode)."""
    lines = _collect_section_entries(text, "tools")
    full_text = " ".join(lines)
    return _process_skill_text(full_text)

def extract_dates(text: str) -> List[str]:
    """Metindeki tarihleri çıkarır."""
    dates = []
    for pattern in DATE_PATTERNS:
        matches = pattern.findall(text)
        for match in matches:
            if isinstance(match, tuple):
                # (DD, MM, YYYY) formatını birleştir
                dates.append(".".join(match))
            else:
                dates.append(match)
    return uniq(dates)

def extract_money(text: str) -> List[str]:
    """Metindeki para tutarlarını çıkarır."""
    matches = MONEY_PATTERN.findall(text)
    # matches -> [('1.000', 'TL'), ('500', 'USD')]
    return uniq([f"{amount} {currency}" for amount, currency in matches])

def extract_maddeler(text: str) -> List[str]:
    """Metindeki madde başlıklarını ve içeriklerini çıkarır."""
    matches = MADDE_PATTERN.findall(text)
    # matches -> [('1', 'Konu...'), ('2', 'Taraflar...')]
    return uniq([f"Madde {num}: {content.strip()[:100]}..." for num, content in matches])

def extract_phones(text: str) -> List[str]:
    """Metindeki telefon numaralarını çıkarır."""
    matches = PHONE_PATTERN.findall(text)
    # matches -> [('0532', '123', '4567')]
    return uniq([f"{p1} {p2} {p3}" for p1, p2, p3 in matches])

def extract_emails(text: str) -> List[str]:
    """Metindeki e-posta adreslerini çıkarır."""
    return uniq(EMAIL_PATTERN.findall(text))

def extract_ibans(text: str) -> List[str]:
    """Metindeki IBAN numaralarını çıkarır."""
    return uniq(IBAN_PATTERN.findall(text))


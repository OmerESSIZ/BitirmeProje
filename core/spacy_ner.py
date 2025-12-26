"""
spaCy NER modülü.
Türkçe NER ve custom pattern matching ile taraf, pozisyon, şirket vb. tespit eder.
"""

import spacy
from spacy.matcher import PhraseMatcher
from spacy.util import filter_spans


# Maskeli terim listesi (anonimleştirilmiş)
TERMS = {
    "TARAFLAR": [
        "ŞİRKET_A", "ŞİRKET_B", "KİŞİ_A", "KİŞİ_B",
        "FİRMA_X", "ŞAHIS_Y", "KURUM_Z"
    ],
    "LOKASYON": [
        "İSTANBUL", "ANKARA", "İZMİR", "BURSA", "ANTALYA",
        "ADRES_X", "ADRES_Y"
    ],
    "POZİSYON": [
        "YAZILIM_GELİŞTİRİCİ", "PROJE_YÖNETİCİSİ", "İNSAN_KAYNAKLARI_UZMANI",
        "HUKUK_DANIŞMANI", "MÜHENDİS", "FİNANS_UZMANI"
    ],
    "FAALİYET": [
        "YAZILIM_GELİŞTİRME", "PROJE_YÖNETİMİ", "DANIŞMANLIK",
        "HİZMET_SAĞLAMA", "ÜRETİM"
    ]
}


def load_spacy_model(lang="tr"):
    """
    spaCy modelini yükler.
    
    Args:
        lang: Dil kodu
    
    Returns:
        spacy.Language: Yüklenen model
    """
    try:
        # Önce Türkçe modeli dene
        nlp = spacy.load(f"{lang}_core_news_sm")
    except OSError:
        try:
            # Çok dilli küçük model
            nlp = spacy.load("xx_ent_wiki_sm")
        except OSError:
            print("⚠️ spaCy model bulunamadı. Lütfen indirin:")
            print(f"python -m spacy download {lang}_core_news_sm")
            return None
    return nlp


def create_matcher(nlp):
    """
    Custom matcher oluşturur.
    
    Args:
        nlp: spaCy modeli
    
    Returns:
        PhraseMatcher: Matcher
    """
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    
    # Her kategori için pattern ekle
    for label, terms in TERMS.items():
        patterns = [nlp.make_doc(term) for term in terms]
        matcher.add(label, patterns)
    
    return matcher


def extract_entities_with_spacy(text, nlp, matcher):
    """
    spaCy ve custom matcher ile varlıkları çıkarır.
    
    Args:
        text: Metin
        nlp: spaCy modeli
        matcher: Custom matcher
    
    Returns:
        dict: Etiket -> değerler
    """
    if not nlp:
        return {}
    
    doc = nlp(text)
    
    # spaCy'nin kendi NER sonuçları
    spacy_ents = {}
    for ent in doc.ents:
        label = ent.label_
        if label not in spacy_ents:
            spacy_ents[label] = []
        spacy_ents[label].append(ent.text)
    
    # Custom matcher sonuçları
    custom_matches = matcher(doc)
    custom_ents = {}
    
    for match_id, start, end in custom_matches:
        label = nlp.vocab.strings[match_id]
        span = doc[start:end]
        if label not in custom_ents:
            custom_ents[label] = []
        custom_ents[label].append(span.text)
    
    return {
        "spacy": spacy_ents,
        "custom": custom_ents
    }


def ner_labels(text, nlp=None, matcher=None):
    """
    NER etiketlerini çıkarır (kolay kullanım için wrapper).
    
    Args:
        text: Metin
        nlp: spaCy modeli (opsiyonel)
        matcher: Custom matcher (opsiyonel)
    
    Returns:
        dict: Etiket -> değerler
    """
    if nlp is None:
        nlp = load_spacy_model()
    if matcher is None:
        matcher = create_matcher(nlp)
    
    return extract_entities_with_spacy(text, nlp, matcher)


def extract_taraflar(text, nlp=None, matcher=None):
    """
    Sözleşme taraflarını çıkarır.
    
    Args:
        text: Metin
        nlp: spaCy modeli
        matcher: Custom matcher
    
    Returns:
        list: Taraflar
    """
    entities = ner_labels(text, nlp, matcher)
    
    taraflar = []
    
    # Custom taraflar
    if "TARAFLAR" in entities.get("custom", {}):
        taraflar.extend(entities["custom"]["TARAFLAR"])
    
    # spaCy ORG ve PERSON
    for label in ["ORG", "PERSON"]:
        if label in entities.get("spacy", {}):
            taraflar.extend(entities["spacy"][label])
    
    return taraflar


def extract_lokasyon(text, nlp=None, matcher=None):
    """
    Lokasyon bilgilerini çıkarır.
    
    Args:
        text: Metin
        nlp: spaCy modeli
        matcher: Custom matcher
    
    Returns:
        list: Lokasyonlar
    """
    entities = ner_labels(text, nlp, matcher)
    
    lokasyonlar = []
    
    # Custom lokasyonlar
    if "LOKASYON" in entities.get("custom", {}):
        lokasyonlar.extend(entities["custom"]["LOKASYON"])
    
    # spaCy LOC, GPE
    for label in ["LOC", "GPE"]:
        if label in entities.get("spacy", {}):
            lokasyonlar.extend(entities["spacy"][label])
    
    return lokasyonlar


if __name__ == "__main__":
    # Test
    test_text = """
    SÖZLEŞME
    
    TARAFLAR:
    1. ŞİRKET_A (Anonim Şirket)
    2. KİŞİ_B (Gerçek Kişi)
    
    Bu sözleşme İSTANBUL ilinde yapılmıştır.
    
    ŞİRKET_A, yazılım geliştirme hizmeti sağlayacaktır.
    KİŞİ_B, bu hizmetleri karşılayacaktır.
    """
    
    nlp = load_spacy_model()
    if nlp:
        matcher = create_matcher(nlp)
        entities = ner_labels(test_text, nlp, matcher)
        
        print("NER Etiketleri:")
        print(f"Custom: {entities.get('custom', {})}")
        print(f"spaCy: {entities.get('spacy', {})}")
        
        print("\nTaraflar:", extract_taraflar(test_text, nlp, matcher))
        print("Lokasyon:", extract_lokasyon(test_text, nlp, matcher))


"""
Metin normalizasyon modülü.
Gereksiz boşlukları temizler, standart formatlama yapar.
"""

import re


def normalize(text):
    """
    Metni temizler ve normalize eder.
    
    Args:
        text: Ham metin
    
    Returns:
        str: Temizlenmiş metin
    """
    if not text:
        return ""
    
    # Çoklu boşlukları tek boşluğa indir
    text = re.sub(r'\s+', ' ', text)
    
    # "MADDE" → "Madde" standartlaştır
    text = re.sub(r'\bMADDE\b', 'Madde', text)
    text = re.sub(r'\bmadde\b', 'Madde', text)
    
    # Satır sonlarını normalize et
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    
    # Başta ve sonda boşlukları temizle
    text = text.strip()
    
    return text


def split_lines(text, min_words=3):
    """
    Metni satırlara böler (anlamlı cümleler).
    
    Args:
        text: Metin
        min_words: Minimum kelime sayısı
    
    Returns:
        list: Satırlar
    """
    if not text:
        return []
    
    # Nokta, soru işareti, ünlem ile böl
    sentences = re.split(r'[.!?]+', text)
    
    # Minimum kelime sayısından fazla olanları al
    lines = []
    for s in sentences:
        words = s.split()
        if len(words) >= min_words:
            lines.append(' '.join(words).strip())
    
    return lines


def split_by_madde(text):
    """
    Metni "Madde" başlıklarına göre böler.
    
    Args:
        text: Metin
    
    Returns:
        dict: Madde numarası -> içerik
    """
    maddeler = {}
    
    # Madde başlıklarını bul
    pattern = r'\bMadde\s+(\d+)[\s:.-]+(.*?)(?=\bMadde\s+\d+|$)'
    matches = re.finditer(pattern, text, re.DOTALL | re.IGNORECASE)
    
    for match in matches:
        madde_no = match.group(1)
        madde_icerik = match.group(2).strip()
        if madde_icerik:
            maddeler[f"Madde {madde_no}"] = madde_icerik
    
    return maddeler


if __name__ == "__main__":
    # Test
    test_text = """
    Bu bir test metnidir. İçinde MADDE 5 ve Madde 7 bulunuyor.
    
    MADDE 5: Bu madde içeriği test amacıyla yazılmıştır. 
    İlk paragrafta bilgiler var.
    
    Madde 7: Bu başka bir maddedir. Çoklu    boşluklar  burada var.
    """
    
    normalized = normalize(test_text)
    print("Normalize edilmiş:")
    print(normalized)
    print("\n" + "="*50 + "\n")
    
    maddeler = split_by_madde(normalized)
    print("Maddelere ayrılmış:")
    for key, value in maddeler.items():
        print(f"\n{key}:\n{value[:100]}...")


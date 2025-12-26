# İK/Hukuk Doküman Zekâsı

Bu proje, **sözleşme ve özgeçmiş (CV) dökümanlarından** otomatik olarak bilgi çıkarma ve arama yapmanızı sağlayan bir yapay zeka uygulamasıdır.

> **Eğitim Amaçlı**: Bilgi çıkarımı (Information Extraction) ve metin madenciliği konularını pratiğe döker.

## ✨ Özellikler

- 📄 **PDF/DOCX Desteği**: Sözleşme ve CV dosyalarını yükleme
- 🔍 **OCR Desteği**: Görsel tabanlı PDF'lerden metin çıkarma (Tesseract OCR)
- 🏷️ **Otomatik Etiketleme**: Tarih, madde, para, taraf, lokasyon vb. alanları otomatik bulma
- 🔍 **Akıllı Arama**: SQLite FTS5 ile full-text search
- 🧠 **Hybrid Yaklaşım**: Rule-based + spaCy NER kombinasyonu
- 📊 **Evaluasyon**: Precision/Recall metrikleri ile performans ölçümü
- 🎓 **Eğitici**: Modüler yapı, öğrenme odaklı tasarım

## 🎯 Ne Yapar?

Basitçe:
> **"Sözleşmeleri ya da CV'leri yükle, sistem kendisi tarafları, tarihleri, maddeleri ve tutarları bulsun; sonra bu alanlara göre filtreleyip ara."**

**Çıkarılan Alanlar:**
- ✅ Tarih (çeşitli formatlar)
- ✅ Madde başlıkları
- ✅ Para tutarları
- ✅ Telefon, e-posta, IBAN
- ✅ Taraflar (ner)
- ✅ Lokasyonlar (ner)
- ✅ Pozisyonlar (cv için)

## 📦 Kurulum

### 1️⃣ Python Kurulumu

macOS için:

```bash
# Homebrew yoksa önce kurun
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Python yükleyin
brew install python

# Versiyon kontrolü
python3 --version  # Python 3.11+ olmalı
```

Diğer platformlar: [python.org/downloads](https://www.python.org/downloads/)

### 2️⃣ Sanal Ortam ve Bağımlılıklar

```bash
# Sanal ortam oluştur
python3 -m venv venv

# Aktif et
source venv/bin/activate  # Windows: venv\Scripts\activate

# Bağımlılıkları yükle
pip install -r requirements.txt
```

### 3️⃣ spaCy Türkçe Model

```bash
# Türkçe model indir
python -m spacy download tr_core_news_sm

# Alternatif (çok dilli)
python -m spacy download xx_ent_wiki_sm
```

### 4️⃣ OCR Desteği (Görsel Tabanlı PDF'ler İçin - Opsiyonel)

Görsel tabanlı PDF'lerden metin çıkarmak için OCR (Optical Character Recognition) desteği eklenmiştir.

**macOS:**
```bash
# Tesseract OCR kurulumu
brew install tesseract

# Poppler kurulumu (PDF'den görüntü çıkarmak için)
brew install poppler

# Türkçe dil desteği için
brew install tesseract-lang
```

**Ubuntu/Debian:**
```bash
# Tesseract OCR kurulumu
sudo apt-get update
sudo apt-get install tesseract-ocr

# Poppler kurulumu
sudo apt-get install poppler-utils

# Türkçe dil desteği için
sudo apt-get install tesseract-ocr-tur
```

**Windows:**
1. Tesseract OCR: [GitHub - UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki) adresinden indirin ve kurun
2. Poppler: [Poppler for Windows](http://blog.alivate.com.au/poppler-windows/) adresinden indirin ve PATH'e ekleyin

**Not:** OCR kütüphaneleri yüklü değilse, sistem normal metin çıkarma yöntemlerini kullanmaya devam eder. OCR yalnızca görsel tabanlı PDF'ler için fallback olarak kullanılır.

## 🚀 Kullanım

```bash
# Sanal ortamı aktif et
source venv/bin/activate

# Uygulamayı başlat
streamlit run app.py
```

Tarayıcıda otomatik açılacak: `http://localhost:8501`

### 🛑 Uygulamayı Durdurma

Uygulama çalışırken terminalde `Ctrl+C` yaparak durdurabilirsiniz. Eğer port takılı kalırsa veya arka planda çalışıyorsa şu komutu kullanabilirsiniz:

```bash
# Port 8501'i kapat
./scripts/kill_port.sh
```

**İşlem Akışı:**
1. 📤 **Dosya Yükle**: PDF veya Word dosyası seç
2. 🤖 **Otomatik İşle**: Sistem metin çıkarır ve etiketler
3. 📊 **Sonuçları Gör**: Çıkarılan alanlar tabloda görünür
4. 🔍 **Ara**: Full-text search ile arama yap

## 📁 Proje Yapısı

```
legal-intel/
├── app.py                 # Ana Streamlit UI
│
├── core/                  # Çekirdek modüller
│   ├── extract_pdf.py     # PDF → text
│   ├── extract_docx.py    # DOCX → text
│   ├── normalize.py       # Metin temizleme
│   ├── rules.py           # Rule-based etiketleme
│   ├── spacy_ner.py       # spaCy NER + patterns
│   └── postprocess.py     # Birleştirme
│
├── search/                # Arama
│   └── sqlite_db.py       # SQLite FTS5
│
├── eval/                  # Değerlendirme
│   ├── metrics.py         # Precision/Recall
│   └── gold/              # Altın standart dökümanlar
│
├── data/
│   ├── raw/               # Ham dökümanlar
│   └── samples/           # Örnek dosyalar
│
├── requirements.txt       # Bağımlılıklar
└── README.md             # Bu dosya
```

## 📊 Değerlendirme

20 dosyalık altın standart set üzerinden:

```bash
python -c "
from eval.metrics import pr_at_labels, print_metrics
from pathlib import Path
import json

# Örnek
pred = {'tarih': ['2024-01-15'], 'madde': ['Madde 1']}
gold = {'tarih': ['2024-01-15'], 'madde': ['Madde 1', 'Madde 2']}
metrics = pr_at_labels(pred, gold)
print_metrics(metrics)
"
```

## 🎓 Öğrenilecek Konular

- ✅ **Metin Çıkarma**: pdfminer, python-docx
- ✅ **Pattern Matching**: Regex, spaCy Matcher
- ✅ **NER (Named Entity Recognition)**: spaCy models
- ✅ **Veritabanı**: SQLite FTS5 full-text search
- ✅ **Evaluasyon**: Precision/Recall/F1 metrikleri
- ✅ **Web UI**: Streamlit dashboard

## 📝 Örnek Kullanım Senaryoları

**İK Departmanı:**
> "CV havuzunda Python bilen, 2023 mezunu filtrele"

**Hukuk Bürosu:**
> "2024 tarihli, ŞİRKET_A ile yapılan sözleşmeleri bul"

**Sözleşme Yönetimi:**
> "50.000 TL üzerindeki sözleşmeler, İstanbul'da yapılanlar"

## 🛠️ Teknoloji Stack

- **Python 3.11+**
- **Streamlit** - Web UI
- **spaCy** - NLP/NER
- **SQLite FTS5** - Arama
- **pdfminer.six** - PDF parsing
- **python-docx** - Word parsing
- **Regex** - Pattern matching

## 📚 Kaynaklar

- [spaCy Documentation](https://spacy.io)
- [SQLite FTS5](https://www.sqlite.org/fts5.html)
- [Streamlit Docs](https://docs.streamlit.io)

## ⚠️ Önemli Notlar

- **Anonimleştirme**: Test dökümanlarında özel bilgileri maskeliyin
- **Ground Truth**: Değerlendirme için manuel etiketli set gerekli
- **Performans**: Rule-based + NER hibrit yaklaşım en iyi sonuçları verir

## 🤝 Katkıda Bulunma

Eğitim amaçlı bu projeye katkılarınızı bekleriz!

## 📄 Lisans

MIT License

---

**Not**: Bu proje **bitirme projesi** veya **eğitim amaçlı** olarak tasarlanmıştır. Üretim ortamında kullanmadan önce ek güvenlik ve performans iyileştirmeleri önerilir.


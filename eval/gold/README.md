# Altın Standart (Gold Standard) Dökümanlar

Bu klasör, manuel olarak etiketlenmiş örnek dökümanları içerir.

## Format

Her dosya için JSON formatında etiket dosyası oluşturun:

### `sozlesme_01.json`

```json
{
  "file": "sozlesme_01.pdf",
  "labels": {
    "tarih": ["2024-01-15"],
    "madde": ["Madde 1 - Taraflar", "Madde 2 - Süre"],
    "taraf": ["ŞİRKET_A", "KİŞİ_B"],
    "para": ["50.000 TL"],
    "lokasyon": ["İSTANBUL"]
  }
}
```

### `cv_01.json`

```json
{
  "file": "cv_01.docx",
  "labels": {
    "pozisyon": ["YAZILIM_GELİŞTİRİCİ"],
    "telefon": ["0212 555 1234"],
    "email": ["info@example.com"],
    "lokasyon": ["İSTANBUL"]
  }
}
```

## Örnek Dökümanlar

1. En az **10 dosya** ile başlayın
2. **20 dosya** hedef altın standart set için
3. Her dosya için maskeli JSON etiket oluşturun

## Kullanım

```bash
# Etiketleri yükle ve değerlendir
python -c "
from pathlib import Path
import json

gold_dir = Path('eval/gold')
for json_file in gold_dir.glob('*.json'):
    with open(json_file) as f:
        data = json.load(f)
        print(data['file'], ':', len(data['labels']), 'etiket tipi')
"
```

## Notlar

- Özel bilgileri (ad, TC, adres) **MUTLAKA maskelayın** (anonimleştirin)
- Dosya adları tutarlı olmalı
- Etiket değerleri eksiksiz olmalı (ground truth)


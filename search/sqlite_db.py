"""
SQLite FTS5 veritabanı modülü.
Belgeleri ve etiketleri arama veritabanına kaydeder, arar.

İyileştirmeler:
- Gelişmiş indeks: lemmas, entities, labels, keywords alanları
- Sorgu hazırlama: stopword/lemma tabanlı akıllı arama
- Ağırlıklı sıralama: bm25 ile alan bazlı ağırlıklandırma
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Optional

# Arama alanlarını hazırlayan yardımcılar
try:
    from core.search_prep import build_index_fields, prepare_query
except Exception:
    # Fallback: modül yoksa ham metinle devam edilir
    def build_index_fields(text: str, labels: dict):
        return (text or ""), "", json.dumps(labels or {}, ensure_ascii=False), ""

    def prepare_query(q: str) -> str:
        return (q or "").strip()


def _get_table_columns(con: sqlite3.Connection, table: str) -> List[str]:
    cur = con.cursor()
    try:
        cur.execute(f"PRAGMA table_info({table})")
        return [row[1] for row in cur.fetchall()]
    except sqlite3.Error:
        return []


def _reset_docs_table(con: sqlite3.Connection):
    cur = con.cursor()
    try:
        cur.execute("DROP TABLE IF EXISTS docs")
    except sqlite3.Error:
        pass
    # Gelişmiş FTS5 tablo - alan ağırlıkları için birden fazla sütun
    cur.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(
            file UNINDEXED,
            text,
            lemmas,
            entities,
            labels,
            keywords,
            domain UNINDEXED,
            tokenize = 'unicode61 remove_diacritics 2'
        )
        """
    )


def init_db(db_path="legal.db"):
    """
    Veritabanını başlatır.
    
    Args:
        db_path: Veritabanı dosya yolu
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Mevcut docs tablosunu kontrol et; eski şema ise sıfırla
    existing_cols = _get_table_columns(con, "docs")
    desired_cols = ["file", "text", "lemmas", "entities", "labels", "keywords", "domain"]
    if existing_cols:
        # docs tablosu var fakat şema farklıysa resetle
        if [c.lower() for c in existing_cols] != [c.lower() for c in desired_cols]:
            _reset_docs_table(con)
    else:
        _reset_docs_table(con)

    # Etiketler tablosu
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS labels(
            file TEXT PRIMARY KEY,
            json TEXT
        )
        """
    )

    con.commit()
    con.close()
    print(f"✓ Veritabanı hazır: {db_path}")


def add_doc(file, text, labels, domain="general", db_path="legal.db"):
    """
    Belgeyi veritabanına ekler.
    
    Args:
        file: Dosya adı
        text: Metin
        labels: Etiketler dict'i
        domain: Belge tipi (İK / CV Analizi, Hukuk / Sözleşme Analizi vb.)
        db_path: Veritabanı dosya yolu
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Arama için gelişmiş alanları hazırla
    lemmas, ent_str, labels_str, kw_str = build_index_fields(text or "", labels or {})

    # Önce eski kaydı sil (FTS5'te unique constraint olmadığı için)
    cur.execute("DELETE FROM docs WHERE file = ?", (file,))

    # Metni veritabanına ekle (gelişmiş sütunlar ile)
    cur.execute(
        "INSERT INTO docs(file, text, lemmas, entities, labels, keywords, domain) VALUES(?, ?, ?, ?, ?, ?, ?)",
        (file, text or "", lemmas or "", ent_str or "", labels_str or "", kw_str or "", domain or "general")
    )

    # Etiketleri JSON olarak kaydet (gösterim için)
    labels_json = json.dumps(labels or {}, ensure_ascii=False, indent=2)
    cur.execute(
        "INSERT OR REPLACE INTO labels(file, json) VALUES(?, ?)",
        (file, labels_json)
    )

    con.commit()
    con.close()
    print(f"✓ Eklendi: {file}")


def search(query: str, k: int = 10, mode: str = "smart", fields: Optional[List[str]] = None, domain: Optional[str] = None, file_filter: Optional[str] = None, db_path: str = "legal.db"):
    """
    Full-text search yapar.
    
    Args:
        query: Arama sorgusu (kullanıcı girdisi)
        k: Sonuç sayısı
        mode: 'smart' (varsayılan), 'text', 'entities' (yalnızca etiket/varlık)
        fields: Özelleştirilmiş alan listesi (ör: ["lemmas","entities"]). None ise moda göre belirlenir.
        domain: Filtrelenecek belge tipi (None ise hepsi)
        file_filter: Sadece belirli bir dosyada arama yapmak için dosya adı
        db_path: Veritabanı dosya yolu
    
    Returns:
        list: (dosya, snippet) tuple'ları
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    q = prepare_query(query or "")

    # Hedef alanları belirle
    if not fields:
        if mode == "text":
            fields = ["text"]
        elif mode == "entities":
            # labels (JSON dump) çıkarıldı, sadece strict entity alanları
            fields = ["entities", "keywords"]
        else:  # smart
            # labels burada da çıkarılabilir çünkü text/lemmas zaten içeriği kapsıyor
            fields = ["lemmas", "entities", "keywords", "text"]

    # MATCH ifadesini oluştur (alan:query OR ...)
    match_clauses = []
    for col in fields:
        match_clauses.append(f"{col}:\"{q}\"")
    match_expr = " OR ".join(match_clauses) if match_clauses else q

    # bm25 ağırlıkları: [file, text, lemmas, entities, labels, keywords, domain]
    # file ve domain UNINDEXED olduğu için etkisi yok
    weights = (0.0, 0.5, 1.0, 0.8, 0.7, 0.6, 0.0)

    # FTS5 snippet (vurgulu sonuç gösterimi) - text sütunundan üret
    # Domain filtresi varsa WHERE clause'a ekle
    # NOT: FTS5 tablolarında UNINDEXED sütunlar MATCH ile değil normal WHERE ile filtrelenir.
    # Ancak MATCH ve normal sütun filtresini aynı anda kullanmak bazen performans sorunu yaratabilir veya syntax hatası verebilir.
    # En güvenli yol: MATCH ... AND domain = '...'
    
    # Ancak FTS5'te UNINDEXED sütunlar MATCH sorgusunda kullanılamaz, normal WHERE ile kullanılır.
    # docs MATCH ? AND domain = ?
    
    sql_query = f"""
        SELECT 
            file,
            snippet(docs, 1, '[', ']', '...', 10) AS snip,
            bm25(docs, {weights[0]}, {weights[1]}, {weights[2]}, {weights[3]}, {weights[4]}, {weights[5]}, {weights[6]}) AS rank
        FROM docs
        WHERE docs MATCH ?
    """
    
    params = [match_expr]
    
    if domain:
        sql_query += " AND domain = ?"
        params.append(domain)
    
    if file_filter:
        sql_query += " AND file = ?"
        params.append(file_filter)
        
    sql_query += " ORDER BY rank ASC LIMIT ?"
    params.append(k * 2)

    try:
        cur.execute(sql_query, params)
        rows = cur.fetchall()
    except sqlite3.Error as e:
        print(f"Search error: {e}")
        rows = []
        
    con.close()

    # Python tarafında deduplication (aynı dosya birden fazla gelmesin)
    seen_files = set()
    results = []
    for row in rows:
        file_name = row[0]
        if file_name not in seen_files:
            seen_files.add(file_name)
            results.append((file_name, row[1]))
            if len(results) >= k:
                break

    return results


def get_labels(file, db_path="legal.db"):
    """
    Dosyanın etiketlerini getirir.
    
    Args:
        file: Dosya adı
        db_path: Veritabanı dosya yolu
    
    Returns:
        dict: Etiketler
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    cur.execute("SELECT json FROM labels WHERE file = ?", (file,))
    row = cur.fetchone()
    
    con.close()
    
    if row:
        return json.loads(row[0])
    return {}


def get_all_files(db_path="legal.db"):
    """
    Veritabanındaki tüm dosyaları listeler.
    
    Args:
        db_path: Veritabanı dosya yolu
    
    Returns:
        list: Dosya adları
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    cur.execute("SELECT DISTINCT file FROM docs ORDER BY file")
    files = [row[0] for row in cur.fetchall()]
    
    con.close()
    return files


def delete_doc(file, db_path="legal.db"):
    """
    Dosyayı veritabanından siler.
    
    Args:
        file: Dosya adı
        db_path: Veritabanı dosya yolu
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    cur.execute("DELETE FROM docs WHERE file = ?", (file,))
    cur.execute("DELETE FROM labels WHERE file = ?", (file,))
    
    con.commit()
    con.close()
    print(f"✓ Silindi: {file}")


def clear_db(db_path="legal.db"):
    """
    Veritabanını tamamen temizler.
    
    Args:
        db_path: Veritabanı dosya yolu
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    cur.execute("DELETE FROM docs")
    cur.execute("DELETE FROM labels")
    
    con.commit()
    con.close()
    print(f"✓ Veritabanı temizlendi")


def stats(db_path="legal.db"):
    """
    Veritabanı istatistiklerini döndürür.
    
    Args:
        db_path: Veritabanı dosya yolu
    
    Returns:
        dict: İstatistikler
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    cur.execute("SELECT COUNT(*) FROM docs")
    doc_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM labels")
    label_count = cur.fetchone()[0]
    
    con.close()
    
    return {
        "dosya_sayisi": doc_count,
        "etiketli_dosya": label_count
    }


def get_doc_text(file, db_path="legal.db"):
    """
    Dosyanın tam metnini döndürür.
    
    Args:
        file: Dosya adı
        db_path: Veritabanı dosya yolu
    
    Returns:
        str: Dosya metni
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    cur.execute("SELECT text FROM docs WHERE file = ?", (file,))
    row = cur.fetchone()
    
    con.close()
    
    if row:
        return row[0]
    return ""


def rename_doc(old_name, new_name, db_path="legal.db"):
    """
    Dosya adını değiştirir.
    
    Args:
        old_name: Eski dosya adı
        new_name: Yeni dosya adı
        db_path: Veritabanı dosya yolu
    Returns:
        bool: Başarılı ise True, hata varsa veya yeni isim doluysa False
    """
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    
    # Yeni isimde dosya var mı kontrol et
    cur.execute("SELECT 1 FROM docs WHERE file = ?", (new_name,))
    if cur.fetchone():
        con.close()
        return False
        
    try:
        cur.execute("UPDATE docs SET file = ? WHERE file = ?", (new_name, old_name))
        cur.execute("UPDATE labels SET file = ? WHERE file = ?", (new_name, old_name))
        con.commit()
        success = True
    except Exception as e:
        print(f"Rename error: {e}")
        success = False
        
    con.close()
    return success


if __name__ == "__main__":
    # Test
    from pathlib import Path
    
    # Veritabanını başlat
    init_db("test.db")
    
    # Test verileri ekle
    test_file = "test_01.pdf"
    test_text = """
    SÖZLEŞME
    Tarih: 2024-01-15
    Madde 1: Bu madde taraflar arasındaki ilişkiyi belirler.
    ŞİRKET_A ile KİŞİ_B arasında yapılmıştır.
    """
    
    test_labels = {
        "tarih": ["2024-01-15"],
        "madde": ["Madde 1 - ilişki"],
        "taraf": ["ŞİRKET_A", "KİŞİ_B"]
    }
    
    add_doc(test_file, test_text, test_labels, "test.db")
    
    # Ara
    results = search("Madde 1", db_path="test.db")
    print("\nArama sonuçları:")
    for file, snippet in results:
        print(f"{file}: {snippet}")
    
    # Etiketleri getir
    labels = get_labels(test_file, "test.db")
    print("\nEtiketler:", labels)
    
    # İstatistikler
    stats_data = stats("test.db")
    print("\nİstatistikler:", stats_data)
    
    # Test dosyasını temizle
    Path("test.db").unlink(missing_ok=True)


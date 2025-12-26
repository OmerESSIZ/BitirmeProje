"""
DOCX'ten metin çıkarma modülü.
python-docx kullanarak Word dosyalarından metin çıkarır.
"""

from docx import Document
from pathlib import Path


def docx_to_text(path):
    """
    DOCX dosyasından metni çıkarır.
    
    Args:
        path: DOCX dosya yolu
    
    Returns:
        str: Çıkarılan metin
    
    Raises:
        Exception: DOCX okunamazsa veya boşsa
    """
    try:
        doc = Document(path)
        # Paragraflardan metni al
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        # Tablolardan da metin al
        for table in doc.tables:
            for row in table.rows:
                row_text = " ".join([cell.text for cell in row.cells])
                text += "\n" + row_text
        
        if not text or len(text.strip()) < 5:
            raise ValueError("Word dosyası boş görünüyor veya metin içermiyor.")
        
        return text
    except FileNotFoundError:
        raise Exception(f"Word dosyası bulunamadı: {path}")
    except PermissionError:
        raise Exception(f"Word dosyasına erişim izni yok: {path}")
    except ValueError as ve:
        # Boş dosya hatasını yeniden fırlat
        raise
    except Exception as e:
        error_msg = str(e)
        if "Word dosyası boş" in error_msg:
            raise
        raise Exception(f"DOCX okuma hatası: {error_msg}")


if __name__ == "__main__":
    # Test
    test_docx = "data/samples/test.docx"
    if Path(test_docx).exists():
        text = docx_to_text(test_docx)
        print(f"Çıkarılan metin uzunluğu: {len(text)} karakter")
        print(text[:500])  # İlk 500 karakter
    else:
        print(f"Test dosyası bulunamadı: {test_docx}")


"""
PDF'den metin çıkarma modülü.
pdfminer.six kullanarak PDF dosyalarından metin çıkarır.
OCR desteği ile görsel tabanlı PDF'lerden de metin çıkarabilir.
"""

from pdfminer.high_level import extract_text
from pathlib import Path
import os


def _extract_text_with_ocr(path):
    """
    OCR kullanarak PDF'den metin çıkarır (görsel tabanlı PDF'ler için).
    
    Args:
        path: PDF dosya yolu
    
    Returns:
        str: OCR ile çıkarılan metin
    
    Raises:
        Exception: OCR başarısız olursa
    """
    try:
        from pdf2image import convert_from_path
        import pytesseract
        from pytesseract import Output
    except ImportError as ie:
        raise ImportError(
            "OCR için gerekli kütüphaneler bulunamadı. "
            "Lütfen şu komutları çalıştırın:\n"
            "  pip install pytesseract pdf2image Pillow\n"
            "  macOS: brew install tesseract\n"
            "  Ubuntu: sudo apt-get install tesseract-ocr\n"
            "  Windows: https://github.com/UB-Mannheim/tesseract/wiki"
        ) from ie
    
    try:
        # PDF'yi görüntülere çevir
        images = convert_from_path(path, dpi=300)
        
        if not images:
            raise ValueError("PDF'den görüntü çıkarılamadı")
        
        # Her görüntüden metin çıkar
        extracted_text = ""
        for i, image in enumerate(images):
            try:
                page_text_bytes = pytesseract.image_to_string(image, lang='tur+eng', output_type=Output.BYTES)
                page_text = page_text_bytes.decode('utf-8', errors='replace')
            except pytesseract.TesseractError:
                # Fallback to English
                page_text_bytes = pytesseract.image_to_string(image, lang='eng', output_type=Output.BYTES)
                page_text = page_text_bytes.decode('utf-8', errors='replace')
                
            if page_text:
                extracted_text += f"\n--- Sayfa {i+1} ---\n"
                extracted_text += page_text + "\n"
        
        if not extracted_text or len(extracted_text.strip()) < 5:
            raise ValueError("OCR ile metin çıkarılamadı veya çok kısa")
        
        return extracted_text
    except Exception as e:
        error_msg = str(e)
        if "tesseract" in error_msg.lower() or "tesseract is not installed" in error_msg.lower():
            raise Exception(
                "Tesseract OCR bulunamadı. Lütfen sisteminize Tesseract OCR yükleyin:\n"
                "  macOS: brew install tesseract\n"
                "  Ubuntu: sudo apt-get install tesseract-ocr\n"
                "  Windows: https://github.com/UB-Mannheim/tesseract/wiki"
            ) from e
        raise Exception(f"OCR işlemi başarısız: {error_msg}") from e


def pdf_to_text(path, use_ocr_fallback=True):
    """
    PDF dosyasından metni çıkarır.
    Önce normal metin çıkarma yöntemlerini dener, başarısız olursa OCR kullanır.
    
    Args:
        path: PDF dosya yolu
        use_ocr_fallback: OCR'ı fallback olarak kullan (varsayılan: True)
    
    Returns:
        str: Çıkarılan metin
    
    Raises:
        Exception: PDF okunamazsa veya boşsa
    """
    text = ""
    ocr_used = False
    
    try:
        # 1. Yöntem: pdfminer.six ile metin çıkarma
        text = extract_text(path)
        
        # 2. Yöntem: PyPDF2 ile deneme (eğer pdfminer başarısız olduysa)
        if not text or len(text.strip()) < 5:
            try:
                import PyPDF2
                with open(path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    extracted_text = ""
                    for page in pdf_reader.pages:
                        extracted_text += page.extract_text() + "\n"
                    if extracted_text and len(extracted_text.strip()) >= 5:
                        text = extracted_text
            except ImportError:
                pass  # PyPDF2 yoksa OCR'a geç
            except Exception:
                pass  # PyPDF2 başarısız olursa OCR'a geç
        
        # 3. Yöntem: OCR ile metin çıkarma (görsel tabanlı PDF'ler için)
        if (not text or len(text.strip()) < 5) and use_ocr_fallback:
            try:
                text = _extract_text_with_ocr(path)
                ocr_used = True
            except ImportError:
                # OCR kütüphaneleri yoksa, kullanıcıya bilgi ver ama hata fırlatma
                if not text:
                    raise Exception(
                        "PDF'den metin çıkarılamadı ve OCR kullanılamadı. "
                        "OCR için gerekli kütüphaneler yüklü değil.\n"
                        "Lütfen şu komutları çalıştırın:\n"
                        "  pip install pytesseract pdf2image Pillow\n"
                        "  macOS: brew install tesseract\n"
                        "  Ubuntu: sudo apt-get install tesseract-ocr"
                    )
            except Exception as ocr_error:
                # OCR başarısız oldu ama normal metin çıkarma da başarısız olduysa hata fırlat
                if not text:
                    raise Exception(
                        f"PDF'den metin çıkarılamadı. Normal metin çıkarma başarısız oldu. "
                        f"OCR denemesi de başarısız: {str(ocr_error)}"
                    ) from ocr_error
                # OCR başarısız ama normal metin çıkarma başarılıysa, normal metni kullan
        
        # Final kontrol
        if not text or len(text.strip()) < 5:
            raise ValueError(
                "PDF dosyası boş görünüyor veya metin içermiyor. "
                "Tüm metin çıkarma yöntemleri denendi (pdfminer, PyPDF2, OCR)."
            )
        
        return text
        
    except FileNotFoundError:
        raise Exception(f"PDF dosyası bulunamadı: {path}")
    except PermissionError:
        raise Exception(f"PDF dosyasına erişim izni yok: {path}")
    except ValueError as ve:
        # Boş dosya hatasını yeniden fırlat
        raise
    except Exception as e:
        error_msg = str(e)
        # Zaten açıklayıcı hata mesajları varsa onları kullan
        if "PDF dosyası bulunamadı" in error_msg or "erişim izni yok" in error_msg:
            raise
        if "OCR için gerekli kütüphaneler" in error_msg or "Tesseract OCR bulunamadı" in error_msg:
            raise
        # Diğer durumlarda genel hata mesajı
        raise Exception(f"PDF okuma hatası: {error_msg}") from e


if __name__ == "__main__":
    # Test
    test_pdf = "data/samples/test.pdf"
    if Path(test_pdf).exists():
        text = pdf_to_text(test_pdf)
        print(f"Çıkarılan metin uzunluğu: {len(text)} karakter")
        print(text[:500])  # İlk 500 karakter
    else:
        print(f"Test dosyası bulunamadı: {test_pdf}")


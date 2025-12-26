import pytesseract
from PIL import Image
from pytesseract import Output
import io

def test_ocr():
    try:
        # Create a dummy image
        img = Image.new('RGB', (100, 30), color = (73, 109, 137))
        
        # Convert to bytes
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)
        
        print("Testing with BytesIO stream...")
        image = Image.open(img_byte_arr)
        
        text_bytes = pytesseract.image_to_string(image, lang='tur+eng', output_type=Output.BYTES)
        text = text_bytes.decode('utf-8', errors='replace')
        print("Success:", text)
        
    except Exception as e:
        print("Failed:", e)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_ocr()

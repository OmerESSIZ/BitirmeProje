import pytesseract
from pytesseract import Output
from PIL import Image
import io

def extract_text_from_image(image_input, lang='tur+eng'):
    """
    Extracts text from an image file using Tesseract OCR.
    
    Args:
        image_input: A file path (str) or a file-like object (stream) or PIL Image.
        lang (str): Language code for Tesseract (default: 'tur+eng').
        
    Returns:
        str: The extracted text.
    """
    try:
        # Handle input types
        if isinstance(image_input, str):
            image = Image.open(image_input)
        elif isinstance(image_input, Image.Image):
            image = image_input
        else:
            # Assume it's a file-like object (stream)
            image = Image.open(image_input)
            
        # Convert to RGB to ensure compatibility
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Perform OCR
        try:
            # Get bytes to handle potential encoding errors safely
            text_bytes = pytesseract.image_to_string(image, lang=lang, output_type=Output.BYTES)
            text = text_bytes.decode('utf-8', errors='replace')
        except pytesseract.TesseractError as e:
            # Fallback to English if Turkish fails
            text_bytes = pytesseract.image_to_string(image, lang='eng', output_type=Output.BYTES)
            text = text_bytes.decode('utf-8', errors='replace')
        
        return text
    except Exception as e:
        return f"Error during OCR processing: {str(e)}"

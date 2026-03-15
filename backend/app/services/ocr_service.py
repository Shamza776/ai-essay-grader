import os
import pytesseract
from PIL import Image
import pdf2image
from pathlib import Path
import tempfile

def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from PDF or image or textfile using OCR
    """
    file_ext = Path(file_path).suffix.lower()
    
    try:
        # Handle text files directly
        if file_ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
                
        elif file_ext == '.pdf':
            # Try direct text extraction first
            text = extract_text_from_pdf_direct(file_path)
            if text and text.strip():
                return text
            # Fall back to OCR for scanned PDFs
            return extract_text_from_pdf_ocr(file_path)
            
        elif file_ext in ['.jpg', '.jpeg', '.png']:
            return extract_text_from_image(file_path)
            
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")
    
    except Exception as e:
        raise Exception(f"OCR failed or Text extraction failed: {str(e)}")

def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from a single image
    """
    try:
        # Open image with PIL
        image = Image.open(image_path)
        
        # Perform OCR
        text = pytesseract.image_to_string(image)
        
        return text.strip()
    
    except Exception as e:
        raise Exception(f"Image OCR failed: {str(e)}")

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from PDF by converting pages to images and running OCR
    """
    try:
        # Convert PDF to images
        images = pdf2image.convert_from_path(pdf_path)
        
        full_text = []
        
        # Process each page
        for i, image in enumerate(images):
            # Save temporarily (optional, can work directly with PIL)
            with tempfile.NamedTemporaryFile(suffix='.png', delete=True) as tmp_file:
                image.save(tmp_file.name)
                
                # Extract text from this page
                page_text = pytesseract.image_to_string(image)
                full_text.append(f"--- Page {i+1} ---\n{page_text}")
        
        return "\n\n".join(full_text)
    
    except Exception as e:
        raise Exception(f"PDF OCR failed: {str(e)}")
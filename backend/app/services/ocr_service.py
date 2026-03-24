import os
import pytesseract
from PIL import Image
import pdf2image
from pathlib import Path
import tempfile

def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from PDF or image file using OCR
    For PDFs, try direct text extraction first, fall back to OCR
    """
    file_ext = Path(file_path).suffix.lower()
    
    try:
        # Handle text files directly
        if file_ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
                
        elif file_ext == '.pdf':
            # Try direct text extraction first (for text-based PDFs)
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
        raise Exception(f"Text extraction failed: {str(e)}")

def extract_text_from_pdf_direct(pdf_path: str) -> str:
    """
    Extract text directly from PDF (for text-based PDFs)
    """
    try:
        import PyPDF2
        text = []
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text.append(f"--- Page {page_num+1} ---\n{page_text}")
        
        return "\n\n".join(text)
    except ImportError:
        print("PyPDF2 not installed, skipping direct PDF extraction")
        return ""
    except Exception as e:
        print(f"Direct PDF extraction failed: {e}")
        return ""

def extract_text_from_pdf_ocr(pdf_path: str) -> str:
    """
    Extract text from PDF by converting pages to images and running OCR
    (for scanned/image-based PDFs)
    """
    try:
        # Convert PDF to images
        images = pdf2image.convert_from_path(pdf_path)
        
        full_text = []
        
        # Process each page
        for i, image in enumerate(images):
            # Extract text from this page
            page_text = pytesseract.image_to_string(image)
            if page_text and page_text.strip():
                full_text.append(f"--- Page {i+1} ---\n{page_text}")
        
        return "\n\n".join(full_text) if full_text else "No text found in PDF"
    
    except Exception as e:
        raise Exception(f"PDF OCR failed: {str(e)}")

def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from a single image
    """
    try:
        # Open image with PIL
        image = Image.open(image_path)
        
        # Perform OCR
        text = pytesseract.image_to_string(image)
        
        return text.strip() if text else "No text found in image"
    
    except Exception as e:
        raise Exception(f"Image OCR failed: {str(e)}")
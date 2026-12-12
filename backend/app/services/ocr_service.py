"""Validated image and PDF text extraction (PyMuPDF + Tesseract OCR when available)."""
from __future__ import annotations

import io
import os
import shutil
from pathlib import Path
from typing import Any

import pymupdf
import pytesseract
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
ALLOWED_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "application/pdf",
}


class FileValidationError(ValueError):
    """Raised when an uploaded screenshot or PDF fails size/type/magic-byte checks."""


def _find_tesseract_binary() -> str | None:
    cmd = shutil.which("tesseract")
    if cmd:
        return cmd
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        if os.path.exists(candidate):
            return candidate
    return None


def _detect_file_kind(filename: str, content_type: str | None, data: bytes) -> str:
    if not data:
        raise FileValidationError("Uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise FileValidationError("File is too large. Maximum allowed size is 5 MB.")

    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError("Unsupported file type. Upload a PNG, JPG, WebP image, or a PDF.")

    if content_type and content_type.lower().split(";")[0].strip() not in ALLOWED_MIME_TYPES:
        raise FileValidationError("Unsupported content type. Upload a PNG, JPG, WebP image, or a PDF.")

    # Verify magic bytes so renamed executables/scripts are rejected
    if ext == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise FileValidationError("File content does not match a valid PDF header.")
        return "pdf"

    if ext == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise FileValidationError("File content does not match a valid PNG image.")
    if ext in (".jpg", ".jpeg") and not data.startswith(b"\xff\xd8\xff"):
        raise FileValidationError("File content does not match a valid JPEG image.")
    if ext == ".webp" and not (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        raise FileValidationError("File content does not match a valid WebP image.")
    return "image"


def extract_text_from_upload(filename: str, content_type: str | None, data: bytes) -> dict[str, Any]:
    """Validate an uploaded screenshot/PDF and extract text honestly."""
    kind = _detect_file_kind(filename, content_type, data)
    tesseract_cmd = _find_tesseract_binary()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    if kind == "pdf":
        try:
            doc = pymupdf.open(stream=data, filetype="pdf")
        except Exception as exc:
            raise FileValidationError("Could not read PDF file. It may be corrupted or encrypted.") from exc

        pages_text: list[str] = []
        page_count = len(doc)
        for page in doc[:10]:
            text = (page.get_text("text") or "").strip()
            if text:
                pages_text.append(text)

        extracted = "\n\n".join(pages_text).strip()
        if extracted:
            doc.close()
            return {
                "file_kind": "pdf",
                "page_count": page_count,
                "extracted_text": extracted[:12000],
                "extraction_method": "pymupdf",
                "ocr_available": bool(tesseract_cmd),
                "message": f"Extracted embedded text from {page_count} PDF page(s).",
            }

        # Scanned PDF fallback via Tesseract if available
        if tesseract_cmd:
            ocr_pages: list[str] = []
            for page in doc[:5]:
                pix = page.get_pixmap(dpi=150)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                txt = pytesseract.image_to_string(img).strip()
                if txt:
                    ocr_pages.append(txt)
            doc.close()
            ocr_text = "\n\n".join(ocr_pages).strip()
            return {
                "file_kind": "pdf",
                "page_count": page_count,
                "extracted_text": ocr_text[:12000],
                "extraction_method": "tesseract_pdf",
                "ocr_available": True,
                "message": (
                    "Extracted text from scanned PDF using Tesseract OCR."
                    if ocr_text
                    else "No readable text could be detected in this scanned PDF."
                ),
            }

        doc.close()
        return {
            "file_kind": "pdf",
            "page_count": page_count,
            "extracted_text": "",
            "extraction_method": "none",
            "ocr_available": False,
            "message": (
                "This PDF appears to be scanned/image-only and Tesseract OCR is not installed on the server. "
                "Please paste or type the offer text manually to analyze it."
            ),
        }

    # Image upload
    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
        with Image.open(io.BytesIO(data)) as img:
            rgb = img.convert("RGB")
            width, height = rgb.size
            if not tesseract_cmd:
                return {
                    "file_kind": "image",
                    "width": width,
                    "height": height,
                    "extracted_text": "",
                    "extraction_method": "none",
                    "ocr_available": False,
                    "message": (
                        "Image validated, but Tesseract OCR is not installed on the server. "
                        "Paste or type the text from the screenshot below to run ML analysis."
                    ),
                }
            # Preprocess screenshot for cleaner OCR: grayscale + autocontrast + upscale small images
            processed = ImageOps.autocontrast(ImageOps.grayscale(rgb))
            if width < 1000:
                scale = min(2.0, 1000.0 / max(1, width))
                processed = processed.resize((int(width * scale), int(height * scale)), Image.Resampling.BICUBIC)
            text = pytesseract.image_to_string(processed).strip()
            return {
                "file_kind": "image",
                "width": width,
                "height": height,
                "extracted_text": text[:12000],
                "extraction_method": "tesseract_image",
                "ocr_available": True,
                "message": (
                    "Extracted text from screenshot using Tesseract OCR."
                    if text
                    else "Image validated, but no readable text was detected."
                ),
            }
    except UnidentifiedImageError as exc:
        raise FileValidationError("Uploaded image could not be decoded.") from exc

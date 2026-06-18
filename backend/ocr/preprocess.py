"""Image and PDF preprocessing before PaddleOCR."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

try:
    import fitz
except ImportError:  # pragma: no cover
    fitz = None


def load_page_arrays(
    file_path: Path,
    mime_type: str,
    *,
    pdf_password: str | None = None,
) -> list[np.ndarray]:
    """Return one or more RGB numpy arrays ready for PaddleOCR."""
    if mime_type == "application/pdf":
        return _pdf_to_arrays(file_path, pdf_password=pdf_password)
    return [_image_to_array(file_path)]


def _image_to_array(file_path: Path) -> np.ndarray:
    with Image.open(file_path) as image:
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")
        image = _enhance_for_ocr(image)
        return np.array(image)


def _enhance_for_ocr(image: Image.Image) -> Image.Image:
    """Upscale and clarify document text without discarding color information."""
    width, height = image.size
    if width < 32 or height < 32:
        raise ValueError(
            f"Image is too small for OCR ({width}x{height}px). "
            "Upload the original document scan or photo."
        )

    shortest_side = min(width, height)
    if shortest_side < 1200:
        scale = min(3.0, 1200 / max(shortest_side, 1))
        image = image.resize(
            (round(width * scale), round(height * scale)),
            Image.Resampling.LANCZOS,
        )

    image = ImageOps.autocontrast(image, cutoff=1)
    image = ImageEnhance.Contrast(image).enhance(1.2)
    image = image.filter(ImageFilter.UnsharpMask(radius=1.2, percent=130, threshold=3))
    return image


def _pdf_to_arrays(file_path: Path, *, pdf_password: str | None = None) -> list[np.ndarray]:
    if fitz is None:
        raise RuntimeError(
            "PDF support requires pymupdf. Install with: pip install pymupdf"
        )

    arrays: list[np.ndarray] = []
    with fitz.open(file_path) as document:
        if document.needs_pass:
            if not pdf_password:
                raise ValueError(
                    "PDF is password protected. Enter the PDF password before running OCR. "
                    "For most e-PAN PDFs, the password is DOB in DDMMYYYY format."
                )
            if not document.authenticate(pdf_password):
                raise ValueError(
                    "Incorrect PDF password. For most e-PAN PDFs, use DOB in DDMMYYYY format."
                )

        if document.page_count == 0:
            raise ValueError(
                "PDF has no readable pages. If this is a protected PDF, enter the correct password."
            )

        for page in document:
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
            image = _enhance_for_ocr(image)
            arrays.append(np.array(image))

    return arrays

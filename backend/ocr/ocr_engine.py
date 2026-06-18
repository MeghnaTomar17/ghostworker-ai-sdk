"""PaddleOCR singleton — initialized once at FastAPI startup."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)

_ocr_instance = None
_initialized = False


@dataclass
class OcrResult:
    raw_text: str
    confidence: float


def _configure_runtime(*, use_gpu: bool) -> None:
    """Best-effort runtime flags for Windows CPU inference."""
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
    os.environ.setdefault("FLAGS_use_mkldnn", "0")
    os.environ.setdefault("FLAGS_cpu_math_library_num_threads", "1")
    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

    if not use_gpu:
        os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")


def init_ocr(*, use_gpu: bool = False, lang: str = "en") -> None:
    """Load PaddleOCR once at application startup."""
    global _ocr_instance, _initialized

    if _initialized:
        return

    _configure_runtime(use_gpu=use_gpu)

    try:
        from paddleocr import PaddleOCR
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "PaddleOCR could not be imported. Run: pip install -r requirements.txt. "
            f"Original import error: {exc}"
        ) from exc

    logger.info("Initializing PaddleOCR (lang=%s, use_gpu=%s)...", lang, use_gpu)

    try:
        _ocr_instance = _create_ocr(PaddleOCR, lang=lang, use_gpu=use_gpu)
    except (TypeError, ValueError) as exc:
        logger.warning("Falling back to minimal PaddleOCR init: %s", exc)
        _ocr_instance = PaddleOCR(lang=lang)

    _initialized = True
    logger.info("PaddleOCR ready.")


def _create_ocr(paddle_ocr_cls, *, lang: str, use_gpu: bool):
    """Support both PaddleOCR 2.x and 3.x constructor signatures."""
    attempts = [
        {
            "lang": lang,
            "use_angle_cls": True,
            "use_gpu": use_gpu,
            "show_log": False,
        },
        {
            "lang": lang,
            "use_textline_orientation": True,
            "use_doc_orientation_classify": False,
            "use_doc_unwarping": False,
        },
        {"lang": lang},
    ]

    last_error: Exception | None = None
    for kwargs in attempts:
        try:
            return paddle_ocr_cls(**kwargs)
        except (TypeError, ValueError) as exc:
            last_error = exc

    if last_error:
        raise last_error
    raise RuntimeError("Unable to initialize PaddleOCR.")


def is_initialized() -> bool:
    return _initialized


def get_ocr():
    if not _initialized or _ocr_instance is None:
        raise RuntimeError("PaddleOCR is not initialized. Call init_ocr() at startup.")
    return _ocr_instance


def shutdown_ocr() -> None:
    global _ocr_instance, _initialized
    _ocr_instance = None
    _initialized = False


def _extract_from_legacy_result(page_result) -> tuple[list[str], list[float]]:
    lines: list[str] = []
    confidences: list[float] = []

    if not page_result:
        return lines, confidences

    for block in page_result:
        if not block:
            continue
        for line in block:
            if not line or len(line) < 2:
                continue
            text, score = line[1]
            cleaned = str(text).strip()
            if cleaned:
                lines.append(cleaned)
                confidences.append(float(score))

    return lines, confidences


def _extract_from_modern_result(result) -> tuple[list[str], list[float]]:
    lines: list[str] = []
    confidences: list[float] = []

    for item in result or []:
        payload = item
        if hasattr(item, "json"):
            payload = item.json
        if not isinstance(payload, dict):
            continue

        rec_texts = payload.get("rec_texts") or payload.get("texts") or []
        rec_scores = payload.get("rec_scores") or payload.get("scores") or []

        if isinstance(rec_texts, list):
            for index, text in enumerate(rec_texts):
                cleaned = str(text).strip()
                if not cleaned:
                    continue
                lines.append(cleaned)
                if index < len(rec_scores):
                    confidences.append(float(rec_scores[index]))

        overall = payload.get("rec_text") or payload.get("text")
        if overall and not lines:
            lines.append(str(overall).strip())

    return lines, confidences


def run_ocr_on_pages(pages: list[np.ndarray]) -> OcrResult:
    """Run OCR on one or more page images and aggregate text + confidence."""
    ocr = get_ocr()

    lines: list[str] = []
    confidences: list[float] = []

    for page in pages:
        if hasattr(ocr, "predict"):
            page_result = ocr.predict(page)
            page_lines, page_confidences = _extract_from_modern_result(page_result)
        else:
            page_result = ocr.ocr(page, cls=True)
            page_lines, page_confidences = _extract_from_legacy_result(page_result)

        lines.extend(page_lines)
        confidences.extend(page_confidences)

    raw_text = "\n".join(lines)
    confidence = round(sum(confidences) / len(confidences) * 100, 2) if confidences else 0.0
    return OcrResult(raw_text=raw_text, confidence=confidence)

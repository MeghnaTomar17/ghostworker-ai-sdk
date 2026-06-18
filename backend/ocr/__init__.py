"""OCR package exports, loaded lazily so parser-only tasks stay lightweight."""

from __future__ import annotations


def init_ocr(*, use_gpu: bool = False, lang: str = "en") -> None:
    from ocr.ocr_engine import init_ocr as initialize

    initialize(use_gpu=use_gpu, lang=lang)


def get_ocr():
    from ocr.ocr_engine import get_ocr as get_instance

    return get_instance()


def is_initialized() -> bool:
    from ocr.ocr_engine import is_initialized as check_initialized

    return check_initialized()


def shutdown_ocr() -> None:
    from ocr.ocr_engine import shutdown_ocr as shutdown

    shutdown()


__all__ = ["get_ocr", "init_ocr", "is_initialized", "shutdown_ocr"]

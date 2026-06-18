"""Phase 5 validator unit tests - no database required."""

import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from validators import aadhaar_validator, pan_validator
from validators.confidence_engine import calculate_confidence
from validators.name_matcher import names_match, similarity


def main() -> None:
    assert aadhaar_validator.has_valid_format("6336 3369 3465")
    assert aadhaar_validator.has_valid_verhoeff_checksum("6336 3369 3465")
    assert not aadhaar_validator.has_valid_format("1234 5678 9012")
    assert not aadhaar_validator.has_valid_verhoeff_checksum("6336 3369 3464")

    assert pan_validator.has_valid_format("CACPY3910P")
    assert pan_validator.has_valid_format("CACP Y3910P")
    assert not pan_validator.has_valid_format("CACPY391OP")

    assert names_match("SASMIT YADAV", "Sasmit Yadav")
    assert similarity("SASMIT YADAV", "NAVEEN KUMAR YADAV") < 0.85

    confidence = calculate_confidence(
        [{"severity": "error"}, {"severity": "warning"}],
        average_ocr_confidence=88.0,
    )
    assert confidence == Decimal("78.25")

    print("Validator verification passed.")


if __name__ == "__main__":
    main()

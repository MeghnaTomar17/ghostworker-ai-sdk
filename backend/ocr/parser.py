"""Regex and heuristics to turn noisy OCR text into structured document fields."""

from __future__ import annotations

from pydoc import text
import re
import unicodedata
from collections import Counter
from datetime import date
from difflib import SequenceMatcher

from schemas.extract import ExtractedFieldsData

DATE_RE = re.compile(
    r"\b(\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}[./-]\d{1,2}[./-]\d{1,2}|"
    r"\d{1,2}\s+[A-Za-z]{3,9}\s+\d{2,4})\b",
    re.IGNORECASE,
)
NOISY_NUMERIC_DATE_RE = re.compile(
    r"\b([0-9OQDI|LZSBG]{1,4}[./-][0-9OQDI|LZSBG]{1,2}"
    r"[./-][0-9OQDI|LZSBG]{2,4})\b",
    re.IGNORECASE,
)
AADHAAR_CANDIDATE_RE = re.compile(
    r"(?<![A-Z0-9])(?<![A-Z0-9][\s.\-])"
    r"([0-9OQDI|LZSBG]{4}[\s.\-]*[0-9OQDI|LZSBG]{4}"
    r"[\s.\-]*[0-9OQDI|LZSBG]{4})"
    r"(?![\s.\-]*[0-9OQDI|LZSBG])",
    re.IGNORECASE,
)
PAN_CANDIDATE_RE = re.compile(
    r"(?<![A-Z0-9])([A-Z0-9|]{5}[\s.\-]*[A-Z0-9|]{4}[\s.\-]*[A-Z0-9|])(?![A-Z0-9])",
    re.IGNORECASE,
)
NAME_LABEL_RE = re.compile(
    r"^\s*(?:name|holder'?s?\s+name|applicant(?:'s)?\s+name|"
    r"certificate\s+holder|à¤¨à¤¾à¤®)\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)
ALT_NAME_LABEL_RE = re.compile(
    r"^\s*[^/\n]{1,24}/\s*name\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)
ADDRESS_LABEL_RE = re.compile(
    r"^\s*(?:address|residential\s+address|permanent\s+address|à¤ªà¤¤à¤¾)\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)
FATHER_NAME_LABEL_RE = re.compile(
    r"^\s*(?:[^/\n]{0,32}/\s*)?(?:father(?:'s)?\s+name|father\s+name|"
    r"father'?s?\s*/\s*guardian'?s?\s+name|s/o|son\s+of)\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)
MOTHER_NAME_LABEL_RE = re.compile(
    r"^\s*(?:mother(?:'s)?\s+name|mother\s+name)\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)
GENDER_LABEL_RE = re.compile(
    r"^\s*(?:[^/\n]{0,24}/\s*)?(?:gender|sex)\s*[:\-]?\s*(.*)$",
    re.IGNORECASE,
)
INCOME_LABEL_RE = re.compile(
    r"(?:annual\s+(?:family\s+)?income|total\s+income|monthly\s+income|"
    r"income|salary|à¤µà¤¾à¤°à¥à¤·à¤¿à¤•\s+à¤†à¤¯)\s*(?:is|of)?\s*[:\-]?\s*"
    r"(?:rs\.?|inr|â‚¹)?\s*([\dOoIl|,.\s]+)",
    re.IGNORECASE,
)
ROLL_NUMBER_RE = re.compile(
    r"\b(?:roll\s*(?:no\.?|number)?|seat\s*(?:no\.?|number)?)"
    r"\s*[:\-]?\s*([A-Z0-9][A-Z0-9/ -]{3,24})",
    re.IGNORECASE,
)
REGISTRATION_RE = re.compile(
    r"\b(?:regn\.?|registration)\s*(?:no|number)?\.?\s*[:\-]?\s*([A-Z0-9][A-Z0-9/ -]{5,32})",
    re.IGNORECASE,
)
BOARD_RE = re.compile(
    r"\b((?:central|state|secondary|school|board|cbse|icse|ssc|matriculation)"
    r"[\w\s,&.-]{0,80}\b(?:board|education|examination|cbse|icse|ssc))",
    re.IGNORECASE,
)
SCHOOL_RE = re.compile(
    r"^\s*(?:school(?:\s+name)?|institution|name\s+of\s+school)\s*[:\-]?\s*(.+)$",
    re.IGNORECASE,
)
PERCENTAGE_RE = re.compile(
    r"\b(?:percentage|percent|marks\s*%)\s*[:\-]?\s*(\d{1,3}(?:\.\d{1,2})?)\s*%?",
    re.IGNORECASE,
)
GRADE_RE = re.compile(r"\b(?:grade|division|class)\s*[:\-]?\s*([A-Z][A-Z0-9+-]*)\b", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(?:year|session|passed|passing)\s*[:\-]?\s*((?:19|20)\d{2})\b", re.IGNORECASE)
RESULT_RE = re.compile(r"\bresult\s*[:\-]?\s*(pass|fail|passed|failed)\b", re.IGNORECASE)
SUBJECT_ROW_RE = re.compile(
    r"^\s*(\d{3})\s+([A-Z][A-Z &.-]+?)\s+(\d{2,3})\s+(\d{2,3})\s+(\d{2,3})"
    r"(?:\s+[A-Z ]+)?\s+([A-Z][0-9]?)\s*$",
    re.IGNORECASE,
)
ENROLLMENT_RE = re.compile(
    r"\b(?:enrol(?:l)?ment\s*(?:no|number)?\.?)\s*[:\-]?\s*([0-9/ -]{10,})",
    re.IGNORECASE,
)
MOBILE_RE = re.compile(r"(?<!\d)([6-9]\d{9})(?!\d)")
SIGNATURE_STATUS_RE = re.compile(
    r"\bsignature\s+(not\s+verified|verified)\b",
    re.IGNORECASE,
)
SIGNED_BY_RE = re.compile(
    r"\bdigitally\s+signed\s+by\s+(.+?)(?:\s+date\s*:|$)",
    re.IGNORECASE,
)
SIGNATURE_DATE_RE = re.compile(
    r"\bdate\s*:\s*([0-9]{4}[./-][0-9]{1,2}[./-][0-9]{1,2}(?:\s+[0-9:]{4,8})?)",
    re.IGNORECASE,
)

_DIGIT_TRANSLATION = str.maketrans(
    {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "|": "1",
     "Z": "2", "S": "5", "B": "8", "G": "6"}
)
_PAN_LETTER_TRANSLATION = str.maketrans(
    {"0": "O", "1": "I", "|": "I", "2": "Z", "5": "S", "8": "B", "6": "G"}
)
_NAME_BLOCKLIST = re.compile(
    r"\b(?:government|india|income\s*tax|department|authority|aadhaar|"
    r"identification|identity|authenticate|online|enrol(?:l)?ment|certificate|"
    r"information|electronically|generated|download|note|male|female|transgender|"
    r"inform|return|lost|found|services|unit|limited|floor|compound|"
    r"marg|road|street|lane|lower\s+parel|mumbai|pincode|"
    r"date\s+of\s+birth|year\s+of\s+birth|dob|address|father|mother|husband|"
    r"signature|number|vid|mobile|phone|download|issue|valid|proof|citizenship)\b",
    re.IGNORECASE,
)
_ADDRESS_STOP_RE = re.compile(
    r"(?:dob|date\s+of\s+birth|year\s+of\s+birth|birth|gender|male|female|"
    r"mobile|phone|aadhaar|vid|income|date\s+of\s+issue|signature|"
    r"permanent\s+account\s+number|pan)\b",
    re.IGNORECASE,
)


def parse_document(doc_type: str, raw_text: str) -> ExtractedFieldsData:
    normalized = _normalize_text(raw_text)
    canonical_type = doc_type.strip().lower().replace("-", "_").replace(" ", "_")
    parsers = {
        "aadhaar": _parse_aadhaar,
        "aadhar": _parse_aadhaar,
        "pan": _parse_pan,
        "pan_card": _parse_pan,
        "matric_certificate": _parse_matric_certificate,
        "matric": _parse_matric_certificate,
        "marksheet": _parse_matric_certificate,
        "10th_matric_certificate": _parse_matric_certificate,
        "income_certificate": _parse_matric_certificate,
    }
    parser = parsers.get(canonical_type, _parse_generic)
    return parser(normalized)


def _normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("â€“", "-").replace("â€”", "-")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _lines(text: str) -> list[str]:
    return [line.strip(" \t:;-") for line in text.split("\n") if line.strip()]


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value.upper().translate(_DIGIT_TRANSLATION))


def _find_aadhaar(text: str) -> str:
    candidates: list[str] = []
    for match in AADHAAR_CANDIDATE_RE.finditer(text.upper()):
        number = _digits(match.group(1))
        if len(number) == 12:
            candidates.append(number)

    if not candidates:
        return ""
    number = Counter(candidates).most_common(1)[0][0]
    return f"{number[:4]} {number[4:8]} {number[8:]}"


def _repair_pan(value: str) -> str:
    compact = re.sub(r"[^A-Z0-9|]", "", value.upper())
    if len(compact) != 10:
        return ""

    letters = compact[:5].translate(_PAN_LETTER_TRANSLATION)
    digits = compact[5:9].translate(_DIGIT_TRANSLATION)
    suffix = compact[9:].translate(_PAN_LETTER_TRANSLATION)
    repaired = letters + digits + suffix
    return repaired if re.fullmatch(r"[A-Z]{5}\d{4}[A-Z]", repaired) else ""


def _find_pan(text: str) -> str:
    for line in _lines(text):
        repaired = _repair_pan(line)
        if repaired:
            return repaired

    for match in PAN_CANDIDATE_RE.finditer(text.upper()):
        repaired = _repair_pan(match.group(1))
        if repaired:
            return repaired
    return ""


def _find_document_title(text: str, doc_type: str) -> str:
    lowered = text.casefold()
    if doc_type == "pan" and re.search(r"\be\s*[- ]?\s*pan\b", lowered):
        return "e-Permanent Account Number (e-PAN) Card"
    if doc_type == "pan" and "permanent account number" in lowered:
        return "Permanent Account Number Card"
    if doc_type == "aadhaar" and "aadhaar" in lowered:
        return "Aadhaar"
    if doc_type == "matric_certificate":
        if "marksheet" in lowered or "mark sheet" in lowered:
            return "10th Matric Marksheet"
        if "matric" in lowered or "secondary" in lowered:
            return "10th Matric Certificate"
    return ""


def _repair_date(value: str) -> str:
    value = value.strip()
    if re.search(r"[A-Za-z]{3}", value):
        return re.sub(r"\s+", " ", value)

    repaired = value.upper().translate(_DIGIT_TRANSLATION).replace(".", "/").replace("-", "/")
    parts = repaired.split("/")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return ""

    first, second, third = (int(part) for part in parts)
    if len(parts[0]) == 4:
        year, month, day = first, second, third
        output = f"{year:04d}/{month:02d}/{day:02d}"
    else:
        day, month, year = first, second, third
        year += 2000 if year < 30 else 1900 if year < 100 else 0
        output = f"{day:02d}/{month:02d}/{year:04d}"

    try:
        date(year, month, day)
    except ValueError:
        return ""
    return output


def _find_dob(text: str) -> str:
    merged_label = re.compile(
        r"birth.{0,4}d[0o][8b]?([0-9OQDI|LZSBG]{1,2}"
        r"[./-][0-9OQDI|LZSBG]{1,2}[./-][0-9OQDI|LZSBG]{2,4})",
        re.IGNORECASE,
    )
    labelled = re.compile(
        r"(?:date\s+of\s+birth|d[0o]b|birth(?:\s+date)?|à¤œà¤¨à¥à¤®\s+à¤¤à¤¿à¤¥à¤¿)"
        r"[^0-9]{0,8}([0-9OQDI|LZSBG./\-]{6,16})",
        re.IGNORECASE,
    )
    for source in (merged_label.findall(text), labelled.findall(text), DATE_RE.findall(text)):
        for candidate in source:
            match = DATE_RE.search(candidate) or NOISY_NUMERIC_DATE_RE.search(candidate)
            repaired = _repair_date(match.group(1) if match else candidate)
            if repaired:
                return repaired
    return ""


def _clean_name(value: str) -> str:
    value = re.split(
        r"\s+(?:dob|date\s+of\s+birth|yob|gender|male|female|address)\b",
        value,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    value = re.sub(r"[^A-Za-z' .-]", " ", value)
    return re.sub(r"\s+", " ", value).strip(" .-")


def _looks_like_name(value: str) -> bool:
    cleaned = _clean_name(value)
    if not (3 <= len(cleaned) <= 80) or _NAME_BLOCKLIST.search(cleaned):
        return False
    words = cleaned.split()
    return 2 <= len(words) <= 6 and all(len(word.strip(".-'")) >= 2 for word in words)


def _looks_like_relative_name(value: str) -> bool:
    cleaned = _clean_name(value)
    if not (2 <= len(cleaned) <= 80) or _NAME_BLOCKLIST.search(cleaned):
        return False
    words = cleaned.split()
    return 1 <= len(words) <= 6 and all(len(word.strip(".-'")) >= 2 for word in words)


def _find_name(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        label_match = ALT_NAME_LABEL_RE.match(line) or NAME_LABEL_RE.match(line)
        if not label_match:
            continue
        candidate = label_match.group(1)
        if not candidate and index + 1 < len(lines):
            candidate = lines[index + 1]
        if _looks_like_name(candidate):
            return _clean_name(candidate)

    # Identity cards commonly put the name immediately before DOB or Address.
    for index, line in enumerate(lines):
        if re.search(
            r"\b(?:dob|date\s+of\s+birth|yob|year\s+of\s+birth|address)\b",
            line,
            re.I,
        ):
            for candidate in reversed(lines[max(0, index - 3):index]):
                if _looks_like_name(candidate):
                    return _clean_name(candidate)

    for line in lines:
        if _looks_like_name(line):
            return _clean_name(line)
    return ""


def _name_similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, left.casefold(), right.casefold()).ratio()


def _name_token_quality(value: str) -> tuple[int, int, int]:
    lowered = value.casefold()
    triple_penalty = 1 if re.search(r"([a-z])\1\1", lowered) else 0
    vowel_count = len(re.findall(r"[aeiou]", lowered))
    return (-triple_penalty, vowel_count, -len(value))


def _relative_surnames(text: str) -> list[str]:
    surnames: list[str] = []
    for line in _lines(text):
        match = re.match(
            r"^(?:s|c|d|w)/o\s*:?\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        if not match:
            continue
        relative = _clean_name(match.group(1))
        if _looks_like_name(relative):
            surnames.append(relative.split()[-1])
    return surnames


def _find_aadhaar_name(text: str) -> str:
    lines = _lines(text)
    candidates: list[str] = []

    for index, line in enumerate(lines):
        match = ALT_NAME_LABEL_RE.match(line) or NAME_LABEL_RE.match(line)
        if not match:
            continue
        candidate = match.group(1)
        if not candidate and index + 1 < len(lines):
            candidate = lines[index + 1]
        if _looks_like_name(candidate):
            return _clean_name(candidate)

    for index, line in enumerate(lines):
        if re.search(
            r"\b(?:dob|date\s+of\s+birth|address|s/o|c/o|d/o|w/o)\b",
            line,
            re.IGNORECASE,
        ):
            for candidate in reversed(lines[max(0, index - 4):index]):
                cleaned = _clean_name(candidate)
                if _looks_like_name(cleaned):
                    candidates.append(cleaned)

    unique_candidates = list(dict.fromkeys(candidates))
    if not unique_candidates:
        return ""

    clusters: list[list[str]] = []
    for candidate in unique_candidates:
        matching = next(
            (
                cluster
                for cluster in clusters
                if _name_similarity(candidate, cluster[0]) >= 0.72
                and len(candidate.split()) == len(cluster[0].split())
            ),
            None,
        )
        if matching is None:
            clusters.append([candidate])
        else:
            matching.append(candidate)

    cluster = max(clusters, key=lambda values: (len(values), len(values[0].split())))
    if len(cluster) == 1:
        return cluster[0]

    relative_surnames = _relative_surnames(text)
    result: list[str] = []
    for index, variants in enumerate(zip(*(name.split() for name in cluster))):
        options = list(dict.fromkeys(variants))
        if index == len(cluster[0].split()) - 1:
            family_match = next(
                (
                    surname
                    for surname in relative_surnames
                    if any(_name_similarity(surname, option) >= 0.8 for option in options)
                ),
                None,
            )
            if family_match:
                result.append(family_match)
                continue
        result.append(max(options, key=_name_token_quality))

    return " ".join(result)


def _find_father_name(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        match = FATHER_NAME_LABEL_RE.match(line)
        if not match:
            continue
        candidate = match.group(1)
        if not candidate and index + 1 < len(lines):
            candidate = lines[index + 1]
        if _looks_like_relative_name(candidate):
            return _clean_name(candidate)
    return ""


def _find_mother_name(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        match = MOTHER_NAME_LABEL_RE.match(line)
        if not match:
            continue
        candidate = match.group(1)
        if not candidate and index + 1 < len(lines):
            candidate = lines[index + 1]
        if _looks_like_relative_name(candidate):
            return _clean_name(candidate)
    return ""


def _find_relationship_name(text: str) -> str:
    for line in _lines(text):
        match = re.match(
            r"^(?:s|c|d|w)/o\s*:?\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        if not match:
            continue
        relationship_name = _clean_name(match.group(1))
        if _looks_like_name(relationship_name):
            return relationship_name
    return ""


def _find_gender(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        match = GENDER_LABEL_RE.match(line)
        if not match:
            continue
        candidate = match.group(1)
        if not candidate and index + 1 < len(lines):
            candidate = lines[index + 1]
        value = re.sub(r"[^A-Za-z]", "", candidate).lower()
        if value.startswith("male"):
            return "Male"
        if value.startswith("female"):
            return "Female"
        if value.startswith(("transgender", "other")):
            return "Other"

    standalone = re.search(
        r"(?im)^\s*(male|female|transgender|other)\s*$",
        text,
    )
    return standalone.group(1).title() if standalone else ""


def _find_enrollment_number(text: str) -> str:
    match = ENROLLMENT_RE.search(text)
    if not match:
        return ""
    value = re.sub(r"\s+", "", match.group(1).strip(" .:-"))
    return value.strip("-")


def _find_mobile_number(text: str) -> str:
    for match in MOBILE_RE.finditer(text):
        number = match.group(1)
        if number not in _find_aadhaar(text).replace(" ", ""):
            return number
    return ""


def _find_address(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        match = ADDRESS_LABEL_RE.match(line)
        if not match:
            continue

        address_lines = []
        first_line = match.group(1).strip()
        if first_line:
            address_lines.append(first_line)

        for following in lines[index + 1:index + 9]:
            if _find_aadhaar(following):
                break
            if _ADDRESS_STOP_RE.search(following):
                continue
            address_lines.append(following)
            if re.search(r"\b\d{6}\b", following):
                break

        return _clean_address(address_lines)
    return ""


def _find_aadhaar_address(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        if not re.match(r"^(?:s|c|d|w)/o\s*:", line, re.IGNORECASE):
            continue

        address_lines = [line]
        for following in lines[index + 1:index + 7]:
            if re.fullmatch(r"[\d\s()+-]{10,}", following) or _find_aadhaar(following):
                break
            if re.search(
                r"\b(?:electronically|information|note|aadhaar|government|"
                r"biometric|identity|valid|services)\b",
                following,
                re.IGNORECASE,
            ):
                continue
            if following.casefold() not in {
                value.casefold() for value in address_lines
            }:
                address_lines.append(following)
            if re.search(r"\d{6}\b", following):
                break

        candidate = _clean_address(address_lines)
        if re.search(r"\d{6}\b", candidate):
            return candidate

    return _find_address(text)


def _find_pan_address(text: str) -> str:
    labelled = _find_address(text)
    if labelled:
        return labelled

    lines = _lines(text)
    start_index: int | None = None
    for index, line in enumerate(lines):
        if re.search(r"\b(?:inform|return)\s+to\b", line, re.IGNORECASE):
            start_index = index + 1
            break
        if re.search(r"\bincome\s+tax\s+pan\s+services\s+unit\b", line, re.IGNORECASE):
            start_index = index
            break

    if start_index is None:
        return ""

    address_lines: list[str] = []
    for line in lines[start_index:start_index + 10]:
        if re.search(
            r"\b(?:tel|telephone|e-?mail|email|website|valid\s+mode|signature|"
            r"electronically|permanent\s+account\s+number\s+card)\b",
            line,
            re.IGNORECASE,
        ):
            break
        if re.fullmatch(r"[A-Z]{5}\d{4}[A-Z]", re.sub(r"[^A-Z0-9]", "", line.upper())):
            continue
        cleaned = line.strip(" ,.;:-")
        if cleaned and cleaned.casefold() not in {value.casefold() for value in address_lines}:
            address_lines.append(cleaned)
        if re.search(r"\b\d{6}\b", line):
            break

    return _clean_address(address_lines)


def _clean_address(lines: list[str]) -> str:
    value = ", ".join(line.strip(" ,.;") for line in lines if line.strip(" ,.;"))
    value = re.sub(r"\s*,\s*", ", ", value)
    return re.sub(r"(?:,\s*){2,}", ", ", value).strip(" ,")


def _find_income(text: str) -> str:
    candidates: list[str] = []
    for match in INCOME_LABEL_RE.finditer(text):
        number = _digits(match.group(1).splitlines()[0])
        if number:
            candidates.append(number)

    currency_re = re.compile(
        r"(?:rs\.?|inr|â‚¹)\s*([\dOoIl|][\dOoIl|,.\s]{2,})",
        re.IGNORECASE,
    )
    for match in currency_re.finditer(text):
        number = _digits(match.group(1).splitlines()[0])
        if number:
            candidates.append(number)

    sensible = [value for value in candidates if 3 <= len(value) <= 10]
    return max(sensible, key=lambda value: int(value), default="")


def _find_roll_number(text: str) -> str:
    match = ROLL_NUMBER_RE.search(text)
    if match:
        return re.sub(r"\s+", " ", match.group(1).strip(" .:-")).upper()
    return _find_registration_number(text)


def _find_registration_number(text: str) -> str:
    match = REGISTRATION_RE.search(text)
    if not match:
        return ""
    return re.sub(r"\s+", " ", match.group(1).strip(" .:-")).upper()


def _find_matric_name(text: str) -> str:
    lines = _lines(text)
    for index, line in enumerate(lines):
        match = re.search(r"\bcertif(?:y|ies)\s+that\s+(.+)$", line, re.IGNORECASE)
        if match and _looks_like_name(match.group(1)):
            return _clean_name(match.group(1))
        if re.search(r"\bcertif(?:y|ies)\s+that\b", line, re.IGNORECASE):
            for following in lines[index + 1:index + 3]:
                if _looks_like_name(following):
                    return _clean_name(following)
    return _find_name(text)


def _find_school_name(text: str) -> str:
    for line in _lines(text):
        normalized = re.sub(r"\s+", " ", line).strip(" .:-")
        if re.search(r"\bexamination\b|\bmarks\s+statement\b|\bachievements\b", normalized, re.I):
            continue
        code_match = re.search(r"\b(?:school|vidyalaya)\b\s*[:\-]?\s*(\d{3,8}\s*[-:]\s*.+)$", normalized, re.I)
        if code_match:
            return re.sub(r"^\d{3,8}\s*[-:]\s*", "", code_match.group(1).strip(" .:-"))
        match = SCHOOL_RE.match(normalized)
        if match:
            value = match.group(1).strip(" .:-")
            if value and not re.search(r"\bexamination\b", value, re.I):
                return re.sub(r"\s+", " ", value)

    for line in _lines(text):
        cleaned = re.sub(r"\s+", " ", line.strip(" .:-"))
        if re.search(r"\bexamination\b|\bmarks\s+statement\b|\bachievements\b", cleaned, re.I):
            continue
        if re.search(r"\b(?:vidyalaya|niketan|academy|public\s+school|high\s+school|shiksha)\b", cleaned, re.I):
            if 5 <= len(cleaned) <= 120:
                return re.sub(r"^\d{3,8}\s*[-:]\s*", "", cleaned)
    return ""


def _find_board_name(text: str) -> str:
    for line in _lines(text):
        if re.search(r"\b(?:board|cbse|icse|ssc)\b", line, re.I):
            cleaned = re.sub(r"\s+", " ", line.strip(" .:-"))
            return cleaned.upper() if cleaned.lower() in {"cbse", "icse", "ssc"} else cleaned.title()
    if re.search(r"\bcbse\b", text, re.I):
        return "CBSE"
    if re.search(r"\bicse\b", text, re.I):
        return "ICSE"
    return ""


def _find_passing_year(text: str) -> str:
    exam_match = re.search(r"\b(?:examination|secondary\s+school\s+examination)\s*,?\s*((?:19|20)\d{2})\b", text, re.I)
    if exam_match:
        return exam_match.group(1)
    match = YEAR_RE.search(text)
    if match:
        return match.group(1)
    years = re.findall(r"\b((?:19|20)\d{2})\b", text)
    return years[-1] if years else ""


def _find_percentage(text: str) -> str:
    calculated = _calculate_marks(_find_subject_results(text))
    if calculated["percentage"]:
        return calculated["percentage"]
    match = PERCENTAGE_RE.search(text)
    if not match:
        return ""
    value = float(match.group(1))
    return f"{value:g}%" if 0 <= value <= 100 else ""


def _empty_marks() -> dict[str, str]:
    return {"marks_obtained": "", "total_marks": "", "percentage": "", "marks_summary": ""}


def _format_marks(obtained: int, maximum: int) -> dict[str, str]:
    if obtained <= 0 or maximum <= 0:
        return _empty_marks()
    percentage = round((obtained / maximum) * 100, 2)
    percentage_text = f"{percentage:g}%"
    return {
        "marks_obtained": str(obtained),
        "total_marks": str(maximum),
        "percentage": percentage_text,
        "marks_summary": f"{obtained}/{maximum} ({percentage_text})",
    }


def _calculate_marks(subjects: list[dict[str, str]]) -> dict[str, str]:
    totals: list[int] = []
    for subject in subjects:
        total = subject.get("total", "")
        if total.isdigit():
            totals.append(int(total))
    if not totals:
        return _empty_marks()
    return _format_marks(sum(totals), len(totals) * 100)


def _find_total_marks(text: str) -> dict[str, str]:
    compact = re.sub(r"\s+", " ", text)
    for match in re.finditer(r"(?<!\d)(\d{2,4})\s*/\s*(\d{2,4})(?!\d)", compact):
        obtained = int(match.group(1))
        maximum = int(match.group(2))
        if 0 < obtained <= maximum and maximum in {100, 500, 600, 700, 800, 900, 1000}:
            return _format_marks(obtained, maximum)
    return _empty_marks()


def _find_grade(text: str) -> str:
    match = GRADE_RE.search(text)
    return match.group(1).upper() if match else ""


def _find_result(text: str) -> str:
    match = RESULT_RE.search(text)
    if not match:
        return ""
    return "PASS" if match.group(1).lower().startswith("pass") else "FAIL"


def _find_subject_results(text: str) -> list[dict[str, str]]:
    subjects: list[dict[str, str]] = []
    for line in _lines(text):
        normalized = re.sub(r"\s+", " ", line)
        match = SUBJECT_ROW_RE.match(normalized)
        if match:
            code, subject, theory, practical, total, grade = match.groups()
            subjects.append({
                "code": code,
                "subject": subject.strip(),
                "theory": theory,
                "practical": practical,
                "total": total,
                "grade": grade.upper(),
            })
            continue

        loose = re.match(
            r"^\s*(\d{3})\s+(.+?)\s+([0-9OQDI|LZSBG]{2,3})\s+([0-9OQDI|LZSBG]{2,3})\s+([0-9OQDI|LZSBG]{2,3})(?:\s+.*)?\s+([A-Z][0-9]?)\s*$",
            normalized,
            re.I,
        )
        if not loose:
            continue
        code, subject, theory, practical, total, grade = loose.groups()
        theory_digits = _digits(theory)
        practical_digits = _digits(practical)
        total_digits = _digits(total)
        if total_digits:
            subjects.append({
                "code": code,
                "subject": subject.strip(),
                "theory": theory_digits,
                "practical": practical_digits,
                "total": total_digits,
                "grade": grade.upper(),
            })
    return subjects


def _find_verification_status(text: str) -> str:
    match = SIGNATURE_STATUS_RE.search(text)
    if not match:
        return ""
    return "Not Verified" if match.group(1).lower().startswith("not") else "Verified"


def _find_signed_by(text: str) -> str:
    match = SIGNED_BY_RE.search(re.sub(r"\s+", " ", text))
    return match.group(1).strip(" .:-") if match else ""


def _find_signature_date(text: str) -> str:
    match = SIGNATURE_DATE_RE.search(text)
    if not match:
        return ""
    return match.group(1).replace(".", "/").replace("-", "/")


def _parse_aadhaar(text: str) -> ExtractedFieldsData:
    return ExtractedFieldsData(
        document_type="aadhaar",
        document_title=_find_document_title(text, "aadhaar"),
        name=_find_aadhaar_name(text),
        mother_name=_find_mother_name(text),
        relationship_name=_find_relationship_name(text),
        dob=_find_dob(text),
        gender=_find_gender(text),
        address=_find_aadhaar_address(text),
        aadhaar_number=_find_aadhaar(text),
        enrollment_number=_find_enrollment_number(text),
        mobile_number=_find_mobile_number(text),
    )


def _parse_pan(text: str) -> ExtractedFieldsData:
    return ExtractedFieldsData(
        document_type="pan",
        document_title=_find_document_title(text, "pan"),
        name=_find_name(text),
        mother_name=_find_mother_name(text),
        father_name=_find_father_name(text),
        dob=_find_dob(text),
        gender=_find_gender(text),
        address="",
        pan_number=_find_pan(text),
        date_of_issue=_find_signature_date(text),
        verification_status=_find_verification_status(text),
        signed_by=_find_signed_by(text),
    )

def _parse_matric_certificate(text: str) -> ExtractedFieldsData:
    print("\n========== MATRIC OCR RAW TEXT ==========")
    print(text)
    print("=========================================\n")

    # Old subject regex parser is unreliable for your OCR output
    subject_results = []
    print("SUBJECT_RESULTS =", subject_results)

    # Use CBSE-specific marks extraction
    marks = _extract_cbse_totals(text)
    print("FINAL MARKS =", marks)

    return ExtractedFieldsData(
        document_type="matric_certificate",
        document_title=_find_document_title(text, "matric_certificate"),
        name=_find_matric_name(text),
        mother_name=_find_mother_name(text),
        father_name=_find_father_name(text),
        dob=_find_dob(text),
        roll_number=_find_roll_number(text),
        school_name=_find_school_name(text),
        board_name=_find_board_name(text),
        passing_year=_find_passing_year(text),

        percentage=marks["percentage"],
        marks_obtained=marks["marks_obtained"],
        total_marks=marks["total_marks"],
        marks_summary=marks["marks_summary"],

        grade=_find_grade(text),
        result=_find_result(text),
        registration_number=_find_registration_number(text),
        subject_results=subject_results,
        address="",
    )

def _parse_generic(text: str) -> ExtractedFieldsData:
    subject_results = _find_subject_results(text)
    marks = _calculate_marks(subject_results)
    return ExtractedFieldsData(
        document_type="unknown",
        document_title=_find_document_title(text, "unknown"),
        name=_find_name(text),
        mother_name=_find_mother_name(text),
        father_name=_find_father_name(text),
        relationship_name=_find_relationship_name(text),
        dob=_find_dob(text),
        gender=_find_gender(text),
        address=_find_address(text),
        aadhaar_number=_find_aadhaar(text),
        pan_number=_find_pan(text),
        enrollment_number=_find_enrollment_number(text),
        mobile_number=_find_mobile_number(text),
        income=_find_income(text),
        roll_number=_find_roll_number(text),
        school_name=_find_school_name(text),
        board_name=_find_board_name(text),
        passing_year=_find_passing_year(text),
        percentage=marks["percentage"] or _find_percentage(text),
        marks_obtained=marks["marks_obtained"],
        total_marks=marks["total_marks"],
        marks_summary=marks["marks_summary"],
        grade=_find_grade(text),
        result=_find_result(text),
        registration_number=_find_registration_number(text),
        subject_results=subject_results,
        date_of_issue=_find_signature_date(text),
        verification_status=_find_verification_status(text),
        signed_by=_find_signed_by(text),
    )


def _find_marks_summary(text):
    match = re.search(r'(\d{3,4})\s*/\s*(\d{3,4})', text)
    if match:
        obtained = int(match.group(1))
        total = int(match.group(2))
        percentage = round((obtained / total) * 100, 2)
        percentage_text = f"{percentage}%"

        return {
            "marks_obtained": str(obtained),
            "total_marks": str(total),
            "percentage": percentage_text,
            "marks_summary": f"{obtained}/{total} ({percentage_text})"
        }
    return None

def _extract_cbse_totals(text):
    lines = [x.strip() for x in text.split("\n") if x.strip()]
    totals = []

    for i in range(2, len(lines)):
        a = lines[i - 2]
        b = lines[i - 1]
        c = lines[i]

        if (
            re.fullmatch(r"\d{3}", a)
            and re.fullmatch(r"\d{3}", b)
            and re.fullmatch(r"\d{3}", c)
        ):
            theory = int(a)
            practical = int(b)
            total = int(c)

            # only accept valid CBSE triplets
            if theory + practical == total and total <= 100:
                totals.append(total)

    print("VALID TOTALS =", totals)

    if not totals:
        return _empty_marks()

    obtained = sum(totals)
    total_marks = len(totals) * 100
    percentage = round((obtained / total_marks) * 100, 2)
    percentage_text = f"{percentage}%"

    return {
        "marks_obtained": str(obtained),
        "total_marks": str(total_marks),
        "percentage": percentage_text,
        "marks_summary": f"{obtained}/{total_marks}",
    }
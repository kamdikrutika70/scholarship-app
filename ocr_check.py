from datetime import date, datetime
from pathlib import Path
import os
import re

import cv2
import numpy as np
import pytesseract
from rapidfuzz import fuzz

if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
LOCAL_TESSDATA_DIR = Path(__file__).parent
LOCAL_MAR_FILE = LOCAL_TESSDATA_DIR / "mar.traineddata"

TOKEN_MATCH_CUTOFF = 82
TRANSLIT_TOKEN_CUTOFF = 74
MAX_CERT_AGE_DAYS = 365
# TODO: Verify exact per-document upload size limit on the official MahaDBT / NSP portal.
MAX_UPLOAD_KB = 500

AADHAAR_PATTERN = re.compile(r"(?<!\d)(?:\d{12}|\d{4}[\s\-]\d{4}[\s\-]\d{4})(?!\d)")
IFSC_PATTERN = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

MARATHI_MONTHS = {
    "जानेवारी": 1,
    "फेब्रुवारी": 2,
    "मार्च": 3,
    "एप्रिल": 4,
    "मे": 5,
    "जून": 6,
    "जुलै": 7,
    "ऑगस्ट": 8,
    "सप्टेंबर": 9,
    "ऑक्टोबर": 10,
    "नोव्हेंबर": 11,
    "डिसेंबर": 12,
}

MARATHI_DATE_PATTERN = re.compile(
    r"(\d{1,2})\s+(" + "|".join(MARATHI_MONTHS.keys()) + r")\s+(\d{4})"
)

DATE_PATTERNS = [
    (r"\b(\d{1,2}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{4})\b", ("%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y")),
    (r"\b(\d{4}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{1,2})\b", ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d")),
    (r"\b(\d{1,2}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{2})\b", ("%d-%m-%y", "%d/%m/%y", "%d.%m.%y")),
    (r"\b(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})\b", ("%d %b %Y", "%d %B %Y")),
]

ISSUE_KEYWORDS = (
    "date of issue",
    "issued on",
    "issue date",
    "issued date",
    "issued",
    "dated",
    "dt.",
    "dt:",
    "दिनांक",
    "दिनाक",
    "तारीख",
)
DATE_EXCLUDE_KEYWORDS = (
    "valid till",
    "valid upto",
    "valid up to",
    "expiry",
    "expires",
    "birth",
    "dob",
    "last date",
    "due date",
    "पर्यंत वैध",
    "पर्यंतच वैध",
    "जन्म",
)
INCOME_KEYWORDS = (
    "income",
    "annual",
    "family",
    "earning",
    "rupees",
    "rs",
    "inr",
    "उत्पन्न",
    "वार्षिक",
    "रुपये",
    "मात्र",
)
IGNORE_LINE_KEYWORDS = (
    "certificate no",
    "cert no",
    "aadhaar",
    "aadhar",
    "mobile",
    "phone",
    "pin",
    "barcode",
    "क्रमांक",
)
HONORIFICS = {
    "shri",
    "smt",
    "mr",
    "mrs",
    "ms",
    "miss",
    "kumari",
    "kumar",
    "dr",
    "late",
    "श्री",
    "श्रीमती",
    "कुमारी",
    "कु",
}

_DEV_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ऱ": "r", "ल": "l", "ळ": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
_DEV_VOWELS = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ॲ": "a", "ऑ": "o",
}
_DEV_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ॅ": "a", "ॉ": "o", "्": "",
}
_DEV_NASAL = {"ं": "n", "ँ": "n", "ः": "h"}


def _system_has_marathi() -> bool:
    try:
        return "mar" in pytesseract.get_languages()
    except Exception:
        return False


def has_marathi_ocr() -> bool:
    """Return True if Marathi traineddata is installed in Tesseract or project folder."""
    return _system_has_marathi() or LOCAL_MAR_FILE.exists()


def devanagari_to_latin(text: str) -> str:
    """Rough phonetic transliteration from Devanagari to Latin for name matching."""
    out: list[str] = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch in _DEV_CONSONANTS:
            out.append(_DEV_CONSONANTS[ch])
            nxt = text[i + 1] if i + 1 < n else ""
            if nxt in _DEV_MATRAS:
                out.append(_DEV_MATRAS[nxt])
                i += 2
                continue
            if nxt and (nxt in _DEV_CONSONANTS or nxt in _DEV_VOWELS or nxt in _DEV_NASAL):
                out.append("a")
        elif ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
        elif ch in _DEV_NASAL:
            out.append(_DEV_NASAL[ch])
        elif ch == "़":
            pass
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _remove_table_grid(thresh: np.ndarray) -> np.ndarray:
    """Remove horizontal and vertical table borders so digits inside cells scan cleanly."""
    inv = 255 - thresh
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
    h_lines = cv2.morphologyEx(inv, cv2.MORPH_OPEN, h_kernel)
    v_lines = cv2.morphologyEx(inv, cv2.MORPH_OPEN, v_kernel)
    grid = cv2.dilate(cv2.add(h_lines, v_lines), np.ones((3, 3), np.uint8))
    return cv2.bitwise_or(thresh, grid)


def preprocess_image(image_bytes: bytes) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Decode uploaded image bytes in memory and prepare gray, thresholded, and grid-free views."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return None

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape
    if width < 1200:
        scale = min(1400.0 / max(width, 1), 2.5)
        gray = cv2.resize(
            gray,
            (int(width * scale), int(height * scale)),
            interpolation=cv2.INTER_CUBIC,
        )

    denoised = cv2.medianBlur(gray, 3)
    _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    no_grid = _remove_table_grid(thresh)
    return gray, thresh, no_grid


def extract_text_by_lang(image_bytes: bytes) -> tuple[list[str], list[str], str | None]:
    """Run English and (when available) Marathi Tesseract OCR separately."""
    views = preprocess_image(image_bytes)
    if views is None:
        return [], [], "UNREADABLE_IMAGE"

    gray, _, no_grid = views
    eng_texts: list[str] = []
    mar_texts: list[str] = []
    try:
        for view, psm in ((no_grid, "--psm 6"), (gray, "--psm 3")):
            eng_text = pytesseract.image_to_string(view, lang="eng", config=psm).strip()
            if eng_text:
                eng_texts.append(eng_text.translate(DEVANAGARI_DIGITS))

        if _system_has_marathi():
            for view in (no_grid, gray):
                mar_text = pytesseract.image_to_string(view, lang="mar", config="--psm 6").strip()
                if mar_text:
                    mar_texts.append(mar_text.translate(DEVANAGARI_DIGITS))
        elif LOCAL_MAR_FILE.exists():
            mar_cfg = f"--psm 6 --tessdata-dir {LOCAL_TESSDATA_DIR.as_posix()}"
            for view in (no_grid, gray):
                mar_text = pytesseract.image_to_string(view, lang="mar", config=mar_cfg).strip()
                if mar_text:
                    mar_texts.append(mar_text.translate(DEVANAGARI_DIGITS))
    except Exception:
        return [], [], "TESSERACT_ERROR"

    if not eng_texts and not mar_texts:
        return [], [], "UNREADABLE_IMAGE"
    return eng_texts, mar_texts, None


def extract_text_variants(image_bytes: bytes) -> tuple[list[str], str | None]:
    """Return combined English and Marathi extracted OCR text variants."""
    eng_texts, mar_texts, err = extract_text_by_lang(image_bytes)
    return eng_texts + mar_texts, err


def _normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9\u0900-\u097f\s]", " ", value.lower()).strip()


def _has_devanagari(value: str) -> bool:
    return bool(re.search(r"[\u0900-\u097f]", value))


def _extract_name_tokens(value: str) -> list[str]:
    cleaned = _normalize_text(value)
    tokens = [tok for tok in cleaned.split() if tok and tok not in HONORIFICS]
    meaningful = [tok for tok in tokens if len(tok) > 1]
    return meaningful if meaningful else tokens


def _single_token_matches(target_tok: str, seg_tok: str) -> bool:
    if not target_tok or not seg_tok:
        return False

    if not _has_devanagari(target_tok) and not _has_devanagari(seg_tok):
        if abs(len(target_tok) - len(seg_tok)) > 2:
            return False
        return fuzz.ratio(target_tok, seg_tok) >= TOKEN_MATCH_CUTOFF

    target_lat = _normalize_text(devanagari_to_latin(target_tok)) if _has_devanagari(target_tok) else target_tok
    seg_lat = _normalize_text(devanagari_to_latin(seg_tok)) if _has_devanagari(seg_tok) else seg_tok
    if abs(len(target_lat) - len(seg_lat)) > 2:
        return False
    return fuzz.ratio(target_lat, seg_lat) >= TRANSLIT_TOKEN_CUTOFF


def is_name_match(ocr_text: str, profile_name: str, parent_name: str = "") -> bool:
    """Require first and last name tokens to each fuzzy-match on the same OCR line window."""
    candidates = [name.strip() for name in (profile_name, parent_name) if name.strip()]
    if not candidates:
        return False

    lines = [line.strip() for line in ocr_text.splitlines() if line.strip()]
    segments = list(lines)
    for i in range(len(lines) - 1):
        segments.append(f"{lines[i]} {lines[i + 1]}")

    segment_tokens_list = [_extract_name_tokens(seg) for seg in segments]

    for candidate in candidates:
        name_tokens = _extract_name_tokens(candidate)
        if not name_tokens:
            continue
        required_tokens = [name_tokens[0]] if len(name_tokens) == 1 else [name_tokens[0], name_tokens[-1]]

        for seg_tokens in segment_tokens_list:
            if not seg_tokens:
                continue
            if all(
                any(_single_token_matches(req, seg_tok) for seg_tok in seg_tokens)
                for req in required_tokens
            ):
                return True
    return False


def _parse_date_candidate(raw_value: str, formats: tuple[str, ...]) -> date | None:
    compact = re.sub(r"\s*([-/.])\s*", r"\1", raw_value.strip())
    compact = re.sub(r"\s+", " ", compact)
    for fmt in formats:
        try:
            parsed = datetime.strptime(compact, fmt).date()
            if 1990 <= parsed.year <= date.today().year + 1 and parsed <= date.today():
                return parsed
        except ValueError:
            continue
    return None


def _line_has_issue_anchor(lower_line: str) -> bool:
    if any(excl in lower_line for excl in DATE_EXCLUDE_KEYWORDS):
        return False
    if any(keyword in lower_line for keyword in ISSUE_KEYWORDS):
        return True
    return bool(re.search(r"\bdate\s*[:\-]", lower_line))


def find_issue_date(ocr_text: str) -> date | None:
    """Extract certificate issue date only when anchored near issue keywords; never guess."""
    anchored_dates: list[date] = []
    lines = ocr_text.splitlines()

    for idx, line in enumerate(lines):
        lower_line = line.lower()
        if any(excl in lower_line for excl in DATE_EXCLUDE_KEYWORDS):
            continue

        prev_anchored = idx > 0 and _line_has_issue_anchor(lines[idx - 1].lower())
        if not (_line_has_issue_anchor(lower_line) or prev_anchored):
            continue

        for match in MARATHI_DATE_PATTERN.finditer(line):
            day, month_mr, year = int(match.group(1)), match.group(2), int(match.group(3))
            month = MARATHI_MONTHS.get(month_mr)
            if month:
                try:
                    parsed = date(year, month, day)
                    if 1990 <= parsed.year <= date.today().year + 1 and parsed <= date.today():
                        anchored_dates.append(parsed)
                except ValueError:
                    pass

        for pattern, formats in DATE_PATTERNS:
            for match in re.finditer(pattern, line):
                parsed = _parse_date_candidate(match.group(1), formats)
                if parsed is not None:
                    anchored_dates.append(parsed)

    return max(anchored_dates) if anchored_dates else None


def _strip_dates_and_years_from_line(line: str) -> str:
    cleaned = MARATHI_DATE_PATTERN.sub(" ", line)
    for pattern, _ in DATE_PATTERNS:
        cleaned = re.sub(pattern, " ", cleaned)
    cleaned = re.sub(r"\b(?:19|20)\d{2}\s*[-–]\s*(?:19|20)?\d{2}\b", " ", cleaned)
    return cleaned


def find_annual_income(ocr_text: str) -> int | None:
    """Extract annual income integer from OCR text, supporting Indian Rs./comma formats."""
    keyword_candidates: list[int] = []
    currency_candidates: list[int] = []
    indian_comma_candidates: list[int] = []

    lines = ocr_text.splitlines()
    in_income_table = False
    for idx, line in enumerate(lines):
        lower_line = line.lower()
        if any(ignore in lower_line for ignore in IGNORE_LINE_KEYWORDS):
            continue

        has_year_range = bool(re.search(r"\b(?:19|20)\d{2}\s*[-–]\s*(?:19|20)?\d{2}\b", line))
        cleaned_line = _strip_dates_and_years_from_line(line)
        prev_has_keyword = idx > 0 and any(kw in lines[idx - 1].lower() for kw in INCOME_KEYWORDS)
        line_has_keyword = any(kw in lower_line for kw in INCOME_KEYWORDS)
        if line_has_keyword:
            in_income_table = True
        elif not has_year_range and not prev_has_keyword and line.strip():
            if not re.search(r"\d{1,3},\d{3}", cleaned_line):
                in_income_table = False

        has_income_keyword = line_has_keyword or prev_has_keyword or (in_income_table and has_year_range)

        currency_matches = re.findall(
            r"(?:rs\.?|inr|₹)\s*([\d,]+)(?:\s*/-)?",
            cleaned_line,
            flags=re.IGNORECASE,
        )
        for raw_num in currency_matches:
            digits = raw_num.replace(",", "")
            if digits.isdigit():
                val = int(digits)
                if val >= 1000:
                    currency_candidates.append(val)
                    if has_income_keyword:
                        keyword_candidates.append(val)

        if has_income_keyword:
            plain_matches = re.findall(r"\b(\d{1,3}(?:,\d{2,3})+|\d{4,8})(?:\s*/-)?\b", cleaned_line)
            for raw_num in plain_matches:
                digits = raw_num.replace(",", "")
                if digits.isdigit():
                    val = int(digits)
                    if val >= 1000 and not (1990 <= val <= 2035):
                        keyword_candidates.append(val)

        lakh_matches = re.findall(r"\b(\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3},\d{3})(?:\s*/-)?", cleaned_line)
        for raw_num in lakh_matches:
            digits = raw_num.replace(",", "")
            if digits.isdigit():
                val = int(digits)
                if val >= 1000:
                    indian_comma_candidates.append(val)

    if keyword_candidates:
        return keyword_candidates[-1]
    if currency_candidates:
        return currency_candidates[-1]
    if indian_comma_candidates:
        return indian_comma_candidates[-1]
    return None


def _evaluate_certificate_rules(
    name_text: str,
    date_texts: list[str],
    income_texts: list[str],
    profile_name: str,
    max_income: int,
    parent_name: str = "",
) -> tuple[list[str], date | None, int | None]:
    """Run shared name, issue-date, and income rules and return (error_codes, date, income)."""
    error_codes: list[str] = []

    if not is_name_match(name_text, profile_name, parent_name=parent_name):
        error_codes.append("NAME_MISMATCH")

    doc_date = None
    for candidate_text in date_texts:
        if candidate_text:
            doc_date = find_issue_date(candidate_text)
            if doc_date is not None:
                break
    if doc_date is None:
        error_codes.append("DATE_NOT_FOUND")
    elif (date.today() - doc_date).days > MAX_CERT_AGE_DAYS:
        error_codes.append("CERT_EXPIRED")

    detected_income = None
    for candidate_text in income_texts:
        if candidate_text:
            detected_income = find_annual_income(candidate_text)
            if detected_income is not None:
                break
    if detected_income is None:
        error_codes.append("INCOME_NOT_FOUND")
    elif detected_income > max_income:
        error_codes.append("INCOME_ABOVE_LIMIT")

    return error_codes, doc_date, detected_income


def check_income_certificate_text(
    text: str,
    profile_name: str,
    max_income: int,
    parent_name: str = "",
) -> dict:
    """Validate pasted income certificate text using the same rules and error codes as OCR."""
    normalized = (text or "").translate(DEVANAGARI_DIGITS).strip()
    if not normalized:
        return {
            "passed": False,
            "error_codes": ["UNREADABLE_IMAGE"],
            "detected_date": None,
            "detected_income": None,
            "raw_text": "",
        }

    error_codes, doc_date, detected_income = _evaluate_certificate_rules(
        name_text=normalized,
        date_texts=[normalized],
        income_texts=[normalized],
        profile_name=profile_name,
        max_income=max_income,
        parent_name=parent_name,
    )

    return {
        "passed": len(error_codes) == 0,
        "error_codes": error_codes,
        "detected_date": doc_date.isoformat() if doc_date else None,
        "detected_income": detected_income,
        "raw_text": normalized,
    }


def check_income_certificate(
    image_bytes: bytes,
    profile_name: str,
    max_income: int,
    parent_name: str = "",
) -> dict:
    """Validate an uploaded income certificate in memory and return rule error codes."""
    eng_texts, mar_texts, ocr_error = extract_text_by_lang(image_bytes)
    if ocr_error:
        return {
            "passed": False,
            "error_codes": [ocr_error],
            "detected_date": None,
            "detected_income": None,
            "raw_text": "",
        }

    eng_combined = "\n".join(eng_texts)
    mar_combined = "\n".join(mar_texts)
    all_combined = "\n".join(eng_texts + mar_texts)

    error_codes, doc_date, detected_income = _evaluate_certificate_rules(
        name_text=all_combined,
        date_texts=[eng_combined, mar_combined],
        income_texts=[eng_combined, mar_combined],
        profile_name=profile_name,
        max_income=max_income,
        parent_name=parent_name,
    )

    if mar_texts and _has_devanagari(mar_combined):
        display_text = mar_texts[-1]
    else:
        display_text = eng_texts[0] if eng_texts else mar_texts[0]

    return {
        "passed": len(error_codes) == 0,
        "error_codes": error_codes,
        "detected_date": doc_date.isoformat() if doc_date else None,
        "detected_income": detected_income,
        "raw_text": display_text,
    }


def is_upload_too_large(num_bytes: int, max_kb: int = MAX_UPLOAD_KB) -> bool:
    """Return True if an uploaded file is larger than max_kb kilobytes."""
    return num_bytes > max_kb * 1024


def check_aadhaar_text(text: str) -> dict:
    """Check if text contains a 12-digit number (optionally grouped in 4s); never return the number."""
    normalized = (text or "").translate(DEVANAGARI_DIGITS)
    return {"passed": bool(AADHAAR_PATTERN.search(normalized))}


def check_aadhaar_image(image_bytes: bytes) -> dict:
    """Run in-memory OCR for an Aadhaar image and return only pass/fail and optional error_code."""
    eng_texts, mar_texts, ocr_error = extract_text_by_lang(image_bytes)
    if ocr_error:
        return {"passed": False, "error_code": ocr_error}
    result = check_aadhaar_text("\n".join(eng_texts + mar_texts))
    return {"passed": result["passed"], "error_code": None}


def check_bank_passbook_text(text: str) -> dict:
    """Check if text contains an IFSC code matching [A-Z]{4}0[A-Z0-9]{6}."""
    normalized = (text or "").translate(DEVANAGARI_DIGITS)
    return {"passed": bool(IFSC_PATTERN.search(normalized))}


def check_bank_passbook_image(image_bytes: bytes) -> dict:
    """Run in-memory OCR for a bank passbook image and return pass/fail and optional error_code."""
    eng_texts, mar_texts, ocr_error = extract_text_by_lang(image_bytes)
    if ocr_error:
        return {"passed": False, "error_code": ocr_error}
    result = check_bank_passbook_text("\n".join(eng_texts + mar_texts))
    return {"passed": result["passed"], "error_code": None}

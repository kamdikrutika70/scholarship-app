from datetime import date, datetime
import json
from pathlib import Path

import streamlit as st
import notify
import ocr_check

CATEGORIES = ["Open", "OBC", "SC", "ST", "VJ/NT", "SBC", "EWS", "SEBC"]
GENDER_OPTIONS = ["female", "male", "other"]

# Demo-mode toggle in code: set to True to hide schemes with needs_verification=true
DEMO_MODE_HIDE_UNVERIFIED = False
MAX_EMAILS_PER_SESSION = 3
ASSETS_DIR = Path(__file__).parent / "assets"

# Small visual touches only (no frameworks). Nirmala UI / Mangal ship with Windows
# and render Devanagari well; the other fonts are fallbacks.
APP_CSS = """
<style>
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] {
    font-family: "Nirmala UI", "Noto Sans Devanagari", "Mangal", "Segoe UI", sans-serif;
}

/* Rounded scheme cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px;
}

/* Tabs: keep all four labels readable */
.stTabs [data-baseweb="tab"] {
    padding-left: 0.75rem;
    padding-right: 0.75rem;
}

/* Phone-width screens: tighter padding, easy-to-tap buttons */
@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"], .block-container {
        padding-left: 0.9rem;
        padding-right: 0.9rem;
        padding-top: 2.5rem;
    }
    .stButton > button, .stLinkButton a, [data-testid="stLinkButton"] a {
        width: 100%;
        min-height: 3rem;
        font-size: 1.05rem;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 0.88rem;
        padding-left: 0.5rem;
        padding-right: 0.5rem;
    }
    /* Illustrations: keep them small on phones */
    .st-key-header_illustration img { max-width: 140px; height: auto; }
    .st-key-certificate_illustration img { max-width: 100px; height: auto; }
    .st-key-empty_illustration img { max-width: 140px; height: auto; }
}
</style>
"""

UI_TEXT = {
    "en": {
        "title": "Scholarship Readiness System",
        "tagline": "Find schemes, check your certificate, and get ready to apply - all in one place.",
        "tab_eligibility": "1. Eligibility",
        "tab_certificate": "2. Certificate Check",
        "tab_checklist": "3. Checklist",
        "tab_email": "4. Email Reminder",
        "name_label": "Full Name (as on Aadhaar)",
        "parent_name_label": "Father / Guardian Name (if Income Certificate is in parent's name)",
        "income_label": "Annual Family Income (₹)",
        "category_label": "Category",
        "marks_label": "Last Exam Marks (out of 100)",
        "gender_label": "Gender",
        "gender_names": {"female": "Female", "male": "Male", "other": "Other"},
        "minority_label": "Minority Community?",
        "minority_yes": "Yes",
        "minority_no": "No",
        "eligible_header": "Eligible Schemes (Verified Amounts First)",
        "eligible_count": "Found {count} eligible scheme(s):",
        "expired_hidden_note": "{count} eligible scheme(s) hidden because their deadline has already passed.",
        "no_match": "No schemes match these details. Check your income, category, gender, minority status, or marks.",
        "amount_label": "Amount",
        "amount_unconfirmed": "Check official portal",
        "deadline_label": "Deadline",
        "deadline_not_announced_short": "Not announced yet",
        "who_for_label": "Who it's for",
        "who_for_students": "{categories} students",
        "who_for_income": "family income up to ₹{amount}",
        "who_for_girls": "girls only",
        "who_for_minority": "minority students",
        "days_left_short": "{days} days left",
        "deadline_passed": "Expired (Deadline passed)",
        "unverified_badge": "Unverified",
        "demo_mode_toggle": "Demo mode: hide unverified schemes",
        "demo_mode_empty": "All matching schemes are currently marked Unverified and are hidden by Demo Mode.",
        "source_link_label": "Official portal",
        "portal_path_label": "Portal path",
        "portal_path_unverified": "Not verified yet (check inside portal)",
        "proof_label": "Official proof",
        "verified_label": "Last verified",
        "not_verified_yet": "Not verified yet",
        "required_docs_label": "Required documents",
        "select_scheme_label": "Choose an eligible scheme to check against",
        "scheme_limit_info": "Income limit for this scheme: ₹{max_income:,}",
        "f2_marathi_ready": "OCR languages active: English + Marathi (Devanagari digits supported).",
        "f2_marathi_missing": "English OCR is active. To read Marathi certificates, place mar.traineddata in the project folder.",
        "upload_label": "Upload Income Certificate (PNG or JPG, max 5 MB)",
        "upload_tip": "Upload a clear, well-lit photo where the whole certificate is visible.",
        "technical_details_expander": "Technical details",
        "cert_result_placeholder": "Once you upload a certificate and press Check Document, the result will appear here.",
        "empty_certificate": "No eligible scheme found yet. Fill in your details in the Eligibility tab first, then come back here to check your income certificate.",
        "empty_checklist": "No eligible scheme found yet. Fill in your details in the Eligibility tab and your document checklist will appear here.",
        "empty_email": "No eligible scheme found yet. Fill in your details in the Eligibility tab to set up a deadline reminder.",
        "no_match_tip": "Tip: Double-check your category, gender and minority answer - they change which schemes match.",
        "change_scheme_hint": "Checking a different scheme? Change it in the Certificate Check tab.",
        "checklist_no_docs": "No documents are listed for this scheme yet. Please check the official portal.",
        "email_for_scheme": "Reminder for: {scheme}",
        "check_btn": "Check Document",
        "scanning": "Scanning document in memory... please wait.",
        "cert_passed": "Good news - this income certificate looks valid for the selected scheme.",
        "cert_issues_title": "A few things need fixing",
        "cert_read_error_title": "We couldn't read this document",
        "cert_retry_tip": "Tip: upload a clear, well-lit photo where the whole certificate is visible.",
        "cert_unknown_issue": "We found a problem with this document. Please check it once more.",
        "detected_date_label": "Issue date found",
        "detected_income_label": "Annual income found",
        "not_detected": "Not detected",
        "missing_inputs": "Please enter your full name and upload a PNG/JPG certificate.",
        "checklist_scheme": "Checklist for: {scheme}",
        "income_auto_ready": "Verified by OCR check",
        "income_auto_pending": "Verified by OCR only — pass Step 2 to tick",
        "have_it_short": "I have this",
        "all_docs_ready": "All documents ready",
        "still_pending": "Still pending: {docs}",
        "checklist_deadline": "Deadline: {deadline}  |  Days left: {days}",
        "checklist_deadline_unannounced": "Deadline not announced yet - check the official portal",
        "recipient_label": "Your Email Address",
        "recipient_placeholder": "student@example.com",
        "send_btn": "Send Reminder Email",
        "sending_email": "Sending reminder email...",
        "email_sent": "Reminder email sent to {email}!",
        "email_limit_reached": "Session limit reached: you can send at most 3 reminder emails per session.",
        "email_system_note": "Note: Reminders are sent from the system email address and may land in your Spam/Junk folder.",
        "email_invalid_recipient": "Please enter a valid email address (for example, name@example.com).",
        "email_demo_disabled": "Email reminders are turned off in this public demo.",
        "email_preview_title": "Preview of the reminder email",
        "email_missing_secrets": "Email reminders are turned off in this public demo.",
        "email_auth_failed": "Gmail sign-in failed. Check EMAIL_ADDRESS and your Gmail App Password in .streamlit/secrets.toml.",
        "email_send_failed": "Could not send email right now. Check your internet connection and try again.",
    },
    "mr": {
        "title": "शिष्यवृत्ती पूर्वतयारी प्रणाली",
        "tagline": "योजना शोधा, दाखला तपासा आणि अर्जासाठी तयार व्हा - सर्व एकाच ठिकाणी.",
        "tab_eligibility": "१. पात्रता",
        "tab_certificate": "२. दाखला तपासणी",
        "tab_checklist": "३. यादी",
        "tab_email": "४. ईमेल स्मरणपत्र",
        "name_label": "पूर्ण नाव (आधार कार्डप्रमाणे)",
        "parent_name_label": "वडील / पालकांचे नाव (उत्पन्नाचा दाखला पालकांच्या नावे असल्यास)",
        "income_label": "वार्षिक कौटुंबिक उत्पन्न (₹)",
        "category_label": "प्रवर्ग (Category)",
        "marks_label": "मागील परीक्षेचे गुण (१०० पैकी)",
        "gender_label": "लिंग (Gender)",
        "gender_names": {"female": "महिला (Female)", "male": "पुरुष (Male)", "other": "इतर (Other)"},
        "minority_label": "अल्पसंख्याक प्रवर्ग (Minority)?",
        "minority_yes": "होय (Yes)",
        "minority_no": "नाही (No)",
        "eligible_header": "पात्र शिष्यवृत्ती योजना (निश्चित रक्कम प्रथम)",
        "eligible_count": "{count} पात्र शिष्यवृत्ती योजना सापडल्या:",
        "expired_hidden_note": "अंतिम तारीख निघून गेल्यामुळे {count} योजना लपवल्या आहेत.",
        "no_match": "या माहितीनुसार कोणतीही योजना पात्र ठरत नाही. कृपया उत्पन्न, प्रवर्ग, लिंग, अल्पसंख्याक माहिती किंवा गुण तपासा.",
        "amount_label": "रक्कम",
        "amount_unconfirmed": "अधिकृत पोर्टलवर तपासा",
        "deadline_label": "अंतिम तारीख",
        "deadline_not_announced_short": "अद्याप जाहीर नाही",
        "who_for_label": "कोणासाठी",
        "who_for_students": "{categories} प्रवर्गातील विद्यार्थी",
        "who_for_income": "वार्षिक उत्पन्न ₹{amount} पर्यंत",
        "who_for_girls": "मुलींसाठी",
        "who_for_minority": "अल्पसंख्याक विद्यार्थ्यांसाठी",
        "days_left_short": "{days} दिवस शिल्लक",
        "deadline_passed": "मुदत संपली (अंतिम तारीख निघून गेली)",
        "unverified_badge": "अप्रमाणित (Unverified)",
        "demo_mode_toggle": "डेमो मोड: अप्रमाणित योजना लपवा",
        "demo_mode_empty": "सध्याच्या सर्व पात्र योजना अप्रमाणित असल्याने डेमो मोडमध्ये लपवल्या आहेत.",
        "source_link_label": "अधिकृत पोर्टल",
        "portal_path_label": "पोर्टल मार्ग (Portal path)",
        "portal_path_unverified": "अद्याप तपासलेले नाही (पोर्टलवर पहा)",
        "proof_label": "अधिकृत पुरावा",
        "verified_label": "शेवटची तपासणी",
        "not_verified_yet": "अद्याप तपासलेले नाही",
        "required_docs_label": "आवश्यक कागदपत्रे",
        "select_scheme_label": "तपासणीसाठी पात्र योजना निवडा",
        "scheme_limit_info": "या योजनेची कमाल उत्पन्न मर्यादा: ₹{max_income:,}",
        "f2_marathi_ready": "OCR भाषा उपलब्ध: इंग्रजी + मराठी (मराठी अंक ०-९ सह).",
        "f2_marathi_missing": "सध्या फक्त इंग्रजी OCR सुरू आहे. मराठी दाखले वाचण्यासाठी प्रोजेक्ट फोल्डरमध्ये mar.traineddata ठेवा.",
        "upload_label": "उत्पन्नाचा दाखला अपलोड करा (PNG किंवा JPG, कमाल 5 MB)",
        "upload_tip": "संपूर्ण दाखला दिसेल असा स्पष्ट, उजेडात काढलेला फोटो अपलोड करा.",
        "technical_details_expander": "तांत्रिक तपशील",
        "cert_result_placeholder": "तुम्ही दाखला अपलोड करून 'कागदपत्र तपासा' दाबल्यावर निकाल येथे दिसेल.",
        "empty_certificate": "अद्याप कोणतीही पात्र योजना नाही. आधी 'पात्रता' टॅबमध्ये तुमची माहिती भरा, नंतर येथे येऊन दाखला तपासा.",
        "empty_checklist": "अद्याप कोणतीही पात्र योजना नाही. आधी 'पात्रता' टॅबमध्ये माहिती भरा, मग तुमची कागदपत्रांची यादी येथे दिसेल.",
        "empty_email": "अद्याप कोणतीही पात्र योजना नाही. स्मरणपत्र ठेवण्यासाठी आधी 'पात्रता' टॅबमध्ये माहिती भरा.",
        "no_match_tip": "टीप: तुमचा प्रवर्ग, लिंग आणि अल्पसंख्याक उत्तर पुन्हा तपासा - त्यानुसार कोणत्या योजना जुळतात ते बदलते.",
        "change_scheme_hint": "दुसरी योजना तपासायची आहे? 'दाखला तपासणी' टॅबमध्ये ती बदला.",
        "checklist_no_docs": "या योजनेसाठी कागदपत्रांची यादी अद्याप उपलब्ध नाही. कृपया अधिकृत पोर्टलवर तपासा.",
        "email_for_scheme": "स्मरणपत्र यासाठी: {scheme}",
        "check_btn": "कागदपत्र तपासा",
        "scanning": "कागदपत्र तपासले जात आहे... कृपया थांबा.",
        "cert_passed": "छान बातमी - निवडलेल्या योजनेसाठी हा उत्पन्नाचा दाखला योग्य दिसतो.",
        "cert_issues_title": "काही गोष्टी दुरुस्त करायच्या आहेत",
        "cert_read_error_title": "हे कागदपत्र वाचता आले नाही",
        "cert_retry_tip": "टीप: संपूर्ण दाखला दिसेल असा स्पष्ट, उजेडात काढलेला फोटो अपलोड करा.",
        "cert_unknown_issue": "या कागदपत्रात समस्या आढळली. कृपया ते पुन्हा एकदा तपासा.",
        "detected_date_label": "आढळलेली तारीख",
        "detected_income_label": "आढळलेले वार्षिक उत्पन्न",
        "not_detected": "वाचता आले नाही",
        "missing_inputs": "कृपया तुमचे पूर्ण नाव लिहा आणि PNG/JPG दाखला अपलोड करा.",
        "checklist_scheme": "निवडलेली योजना: {scheme}",
        "income_auto_ready": "OCR तपासणीतून प्रमाणित",
        "income_auto_pending": "फक्त OCR द्वारे प्रमाणित — पायरी २ पूर्ण करा",
        "have_it_short": "माझ्याकडे आहे",
        "all_docs_ready": "सर्व कागदपत्रे तयार आहेत",
        "still_pending": "अजून बाकी असलेली कागदपत्रे: {docs}",
        "checklist_deadline": "अंतिम तारीख: {deadline}  |  शिल्लक दिवस: {days}",
        "checklist_deadline_unannounced": "अंतिम तारीख अद्याप जाहीर केलेली नाही - अधिकृत पोर्टलवर तपासा",
        "recipient_label": "तुमचा ईमेल पत्ता",
        "recipient_placeholder": "student@example.com",
        "send_btn": "स्मरणपत्र ईमेल पाठवा",
        "sending_email": "स्मरणपत्र ईमेल पाठवला जात आहे...",
        "email_sent": "{email} वर स्मरणपत्र ईमेल पाठवला आहे!",
        "email_limit_reached": "या सत्राची मर्यादा पूर्ण झाली आहे: एका सत्रात जास्तीत जास्त ३ स्मरणपत्र ईमेल पाठवता येतात.",
        "email_system_note": "टीप: हा ईमेल सिस्टमच्या ईमेल पत्त्यावरून पाठवला जातो आणि तो कदाचित तुमच्या Spam/Junk फोल्डरमध्ये येऊ शकतो.",
        "email_invalid_recipient": "कृपया वैध ईमेल पत्ता लिहा (उदा. name@example.com).",
        "email_demo_disabled": "या सार्वजनिक डेमोमध्ये ईमेल स्मरणपत्रे बंद आहेत.",
        "email_preview_title": "स्मरणपत्र ईमेलचे पूर्वावलोकन",
        "email_missing_secrets": "या सार्वजनिक डेमोमध्ये ईमेल स्मरणपत्रे बंद आहेत.",
        "email_auth_failed": "Gmail लॉगिन अयशस्वी झाले. कृपया .streamlit/secrets.toml मधील ईमेल व App Password तपासा.",
        "email_send_failed": "सध्या ईमेल पाठवता आला नाही. कृपया इंटरनेट कनेक्शन तपासून पुन्हा प्रयत्न करा.",
    },
}

DOC_LABELS_MR = {
    "Income certificate": "उत्पन्नाचा दाखला (Income certificate)",
    "Caste certificate": "जातीचा दाखला (Caste certificate)",
    "Non-Creamy Layer certificate": "नॉन-क्रीमी लेयर प्रमाणपत्र (Non-Creamy Layer certificate)",
    "CAP Allotment Letter": "CAP प्रवेश वाटप पत्र (CAP Allotment Letter)",
    "Fee Paid Receipt": "शुल्क भरल्याची पावती (Fee Paid Receipt)",
    "Marksheet": "गुणपत्रिका (Marksheet)",
    "Aadhaar card": "आधार कार्ड (Aadhaar card)",
    "Bank passbook": "बँक पासबुक (Bank passbook)",
}

ERROR_MESSAGES = {
    "en": {
        "UNREADABLE_IMAGE": "Could not read text from this image. Please upload a clearer, well-lit PNG or JPG photo.",
        "TESSERACT_ERROR": "The document reader is not available right now. Please try again in a little while or ask your college helpdesk for help.",
        "NAME_MISMATCH": "The name on the certificate does not match your profile name or father/guardian name.",
        "DATE_NOT_FOUND": "Could not find an anchored issue date (e.g., 'Date of Issue'). Please upload a clearer photo.",
        "CERT_EXPIRED": "The certificate was issued more than 365 days ago and may be expired (assumed 1-year validity; confirm on the portal).",
        "INCOME_NOT_FOUND": "Could not read the annual income amount. Please upload a clearer photo where the income figure is visible.",
        "INCOME_ABOVE_LIMIT": "The income on the certificate is above this scheme's maximum income limit.",
    },
    "mr": {
        "UNREADABLE_IMAGE": "या फोटोमधील मजकूर वाचता आला नाही. कृपया अधिक स्पष्ट आणि उजेडात काढलेला PNG किंवा JPG फोटो अपलोड करा.",
        "TESSERACT_ERROR": "कागदपत्र वाचणारी सुविधा सध्या उपलब्ध नाही. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा किंवा महाविद्यालयाच्या मदत कक्षाशी संपर्क साधा.",
        "NAME_MISMATCH": "दाखल्यावरील नाव तुमच्या प्रोफाइलमधील किंवा वडील/पालकांच्या नावाशी जुळत नाही.",
        "DATE_NOT_FOUND": "दाखला दिल्याची तारीख (दिनांक / Date of Issue) स्पष्ट सापडली नाही. कृपया स्पष्ट फोटो अपलोड करा.",
        "CERT_EXPIRED": "दाखला ३६५ दिवसांपेक्षा जुना आहे आणि कालबाह्य असू शकतो (१ वर्षाची वैधता गृहीत; पोर्टलवर खात्री करा).",
        "INCOME_NOT_FOUND": "दाखल्यावरील वार्षिक उत्पन्न वाचता आले नाही. कृपया उत्पन्न स्पष्ट दिसणारा फोटो अपलोड करा.",
        "INCOME_ABOVE_LIMIT": "दाखल्यावरील उत्पन्न या योजनेच्या कमाल उत्पन्न मर्यादेपेक्षा जास्त आहे.",
    },
}


def load_schemes(path: Path) -> list[dict]:
    """Load scholarship schemes from the local JSON file."""
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def calculate_days_left(deadline_str: str | None) -> int | None:
    """Return days until YYYY-MM-DD deadline, or None if deadline is null/unannounced."""
    if not deadline_str:
        return None
    clean = str(deadline_str).strip()
    try:
        deadline_date = datetime.strptime(clean, "%Y-%m-%d").date()
    except ValueError:
        return None
    return (deadline_date - date.today()).days


def _scheme_sort_key(scheme: dict) -> tuple[int, float]:
    amount = scheme.get("amount")
    if isinstance(amount, (int, float)):
        return (1, float(amount))
    return (0, 0.0)


def match_schemes(
    schemes: list[dict],
    income: int,
    category: str,
    marks: int,
    gender: str = "any",
    is_minority: bool = False,
    include_expired: bool = False,
    hide_unverified: bool = False,
) -> list[dict]:
    """Filter eligible non-expired schemes and rank verified amounts highest first."""
    eligible: list[dict] = []
    norm_gender = gender.strip().lower()

    for scheme in schemes:
        if hide_unverified and scheme.get("needs_verification", False):
            continue

        rules = scheme["eligibility"]
        if income > rules["max_income"]:
            continue
        if category not in rules["categories"]:
            continue
        if marks < rules["min_marks"]:
            continue

        scheme_gender = rules.get("gender", "any").lower()
        if scheme_gender != "any" and norm_gender != "any" and norm_gender != scheme_gender:
            continue

        if rules.get("minority_only", False) and not is_minority:
            continue

        days_left = calculate_days_left(scheme.get("deadline"))
        if not include_expired and days_left is not None and days_left < 0:
            continue

        eligible.append(scheme)

    return sorted(eligible, key=_scheme_sort_key, reverse=True)


def count_expired_matches(
    schemes: list[dict],
    income: int,
    category: str,
    marks: int,
    gender: str,
    is_minority: bool,
    hide_unverified: bool = False,
) -> int:
    """Count schemes matching profile rules whose verified deadline has passed."""
    all_matching = match_schemes(
        schemes,
        income,
        category,
        marks,
        gender=gender,
        is_minority=is_minority,
        include_expired=True,
        hide_unverified=hide_unverified,
    )
    active_ids = {
        s["id"]
        for s in match_schemes(
            schemes,
            income,
            category,
            marks,
            gender=gender,
            is_minority=is_minority,
            include_expired=False,
            hide_unverified=hide_unverified,
        )
    }
    return sum(1 for s in all_matching if s["id"] not in active_ids)


def build_checklist(
    required_docs: list[str],
    income_verified: bool,
    confirmed_docs: set[str],
) -> tuple[list[tuple[str, bool]], list[str]]:
    """Return (doc, is_ready) pairs and list of pending document names."""
    statuses: list[tuple[str, bool]] = []
    pending: list[str] = []
    for doc in required_docs:
        if doc.strip().lower() == "income certificate":
            ready = income_verified
        else:
            ready = doc in confirmed_docs
        statuses.append((doc, ready))
        if not ready:
            pending.append(doc)
    return statuses, pending


def format_doc_name(doc_name: str, lang: str) -> str:
    """Return localized display label for a required document."""
    if lang == "mr":
        return DOC_LABELS_MR.get(doc_name, doc_name)
    return doc_name


def format_amount(amount: object, t: dict) -> str:
    """Format numeric rupee amount or return unconfirmed notice."""
    if isinstance(amount, (int, float)):
        return f"₹{int(amount):,}"
    return t["amount_unconfirmed"]


def describe_who_it_is_for(scheme: dict, t: dict) -> str:
    """Build a one-line plain-language summary from a scheme's eligibility rules."""
    rules = scheme["eligibility"]
    categories = " / ".join(rules.get("categories", []))
    parts = [
        t["who_for_students"].format(categories=categories),
        t["who_for_income"].format(amount=f"{rules['max_income']:,}"),
    ]
    if rules.get("gender") == "female":
        parts.append(t["who_for_girls"])
    if rules.get("minority_only"):
        parts.append(t["who_for_minority"])
    return " · ".join(parts)


def load_email_credentials() -> tuple[str, str]:
    """Return optional sender credentials from Streamlit secrets without displaying them."""
    try:
        sender_email = str(st.secrets["EMAIL_ADDRESS"] or "").strip()
        app_password = str(st.secrets["EMAIL_PASSWORD"] or "").strip()
    except Exception:
        return "", ""
    return sender_email, app_password


def show_illustration(filename: str, width: int, key: str) -> None:
    """Show a small, centered illustration from assets/ (skips quietly if the file is missing)."""
    image_path = ASSETS_DIR / filename
    if not image_path.exists():
        return
    with st.container(key=key, horizontal_alignment="center"):
        st.image(str(image_path), width=width)


def main() -> None:
    st.markdown(APP_CSS, unsafe_allow_html=True)
    show_illustration("header.svg", width=200, key="header_illustration")

    lang_choice = st.radio("Language / भाषा", ["English", "मराठी"], horizontal=True)
    lang = "en" if lang_choice == "English" else "mr"
    t = UI_TEXT[lang]

    st.title(t["title"])
    st.caption(t["tagline"])

    tab_eligibility, tab_certificate, tab_checklist, tab_email = st.tabs(
        [
            t["tab_eligibility"],
            t["tab_certificate"],
            t["tab_checklist"],
            t["tab_email"],
        ]
    )

    # --- Tab 1: Eligibility Matching ---
    with tab_eligibility:
        name_col1, name_col2 = st.columns(2)
        with name_col1:
            user_name = st.text_input(t["name_label"])
        with name_col2:
            parent_name = st.text_input(t["parent_name_label"])

        col1, col2, col3 = st.columns(3)
        with col1:
            annual_income = st.number_input(t["income_label"], min_value=0, value=200000, step=10000)
        with col2:
            category = st.selectbox(t["category_label"], CATEGORIES)
        with col3:
            last_marks = st.number_input(t["marks_label"], min_value=0, max_value=100, value=60, step=1)

        col4, col5 = st.columns(2)
        with col4:
            gender = st.selectbox(
                t["gender_label"],
                GENDER_OPTIONS,
                format_func=lambda g: t["gender_names"][g],
            )
        with col5:
            minority_choice = st.radio(
                t["minority_label"],
                [t["minority_no"], t["minority_yes"]],
                horizontal=True,
            )
            is_minority = minority_choice == t["minority_yes"]

        hide_unverified = st.toggle(t["demo_mode_toggle"], value=DEMO_MODE_HIDE_UNVERIFIED)

        schemes_path = Path(__file__).parent / "scholarships.json"
        all_schemes = load_schemes(schemes_path)
        matched = match_schemes(
            all_schemes,
            int(annual_income),
            category,
            int(last_marks),
            gender=gender,
            is_minority=is_minority,
            hide_unverified=hide_unverified,
        )
        expired_hidden = count_expired_matches(
            all_schemes,
            int(annual_income),
            category,
            int(last_marks),
            gender=gender,
            is_minority=is_minority,
            hide_unverified=hide_unverified,
        )

        st.subheader(t["eligible_header"])
        if expired_hidden > 0:
            st.caption(t["expired_hidden_note"].format(count=expired_hidden))

        if matched:
            st.write(t["eligible_count"].format(count=len(matched)))
            for scheme in matched:
                deadline = scheme.get("deadline")
                days_left = calculate_days_left(deadline)
                amount_text = format_amount(scheme.get("amount"), t)

                with st.container(border=True):
                    name_line = f"**{scheme['name']}**"
                    if scheme.get("needs_verification", False):
                        name_line += f"  :orange-badge[{t['unverified_badge']}]"
                    st.markdown(name_line)

                    amount_col, deadline_col = st.columns(2)
                    with amount_col:
                        st.markdown(f"**{t['amount_label']}**  \n{amount_text}")
                    with deadline_col:
                        deadline_text = (
                            deadline if deadline else t["deadline_not_announced_short"]
                        )
                        st.markdown(f"**{t['deadline_label']}**  \n{deadline_text}")
                    if deadline and days_left is not None and days_left >= 0:
                        st.caption(t["days_left_short"].format(days=days_left))

                    st.caption(
                        f"**{t['who_for_label']}:** {describe_who_it_is_for(scheme, t)}"
                    )

                    with st.expander(t["required_docs_label"]):
                        for doc in scheme["required_docs"]:
                            st.markdown(f"- {format_doc_name(doc, lang)}")

                    source_url = scheme.get("source_url")
                    portal_path = scheme.get("portal_path")
                    proof_url = scheme.get("proof_url")
                    last_verified = scheme.get("last_verified")

                    if source_url:
                        st.link_button(t["source_link_label"], source_url)
                    path_text = portal_path if portal_path else t["portal_path_unverified"]
                    verified_text = last_verified if last_verified else t["not_verified_yet"]
                    caption_parts = [
                        f"{t['portal_path_label']}: {path_text}",
                        f"{t['verified_label']}: {verified_text}",
                    ]
                    if proof_url:
                        caption_parts.append(f"{t['proof_label']}: {proof_url}")
                    st.caption("  |  ".join(caption_parts))
        elif hide_unverified:
            st.info(t["demo_mode_empty"])
        else:
            show_illustration("empty.svg", width=180, key="empty_illustration")
            st.info(t["no_match"])
            st.caption(t["no_match_tip"])

    # --- Tab 2: Income Certificate Checker ---
    with tab_certificate:
        if not matched:
            st.info(t["empty_certificate"])
        else:
            scheme_options = {f"{s['id']} - {s['name']}": s for s in matched}
            selected_label = st.selectbox(t["select_scheme_label"], list(scheme_options.keys()))
            selected_scheme = scheme_options[selected_label]
            max_income = selected_scheme["eligibility"]["max_income"]
            st.caption(t["scheme_limit_info"].format(max_income=max_income))

            scheme_deadline = selected_scheme.get("deadline")
            scheme_days_left = calculate_days_left(scheme_deadline)

            cert_path = ASSETS_DIR / "certificate.svg"
            if cert_path.exists():
                img_col, tip_col = st.columns([1, 4], vertical_alignment="center")
                with img_col:
                    with st.container(key="certificate_illustration"):
                        st.image(str(cert_path), width=100, alt="")
                with tip_col:
                    st.caption(t["upload_tip"])
            else:
                st.caption(t["upload_tip"])

            uploaded_file = st.file_uploader(t["upload_label"], type=["jpg", "png", "jpeg"])

            if st.button(t["check_btn"], type="primary"):
                if user_name.strip() and uploaded_file is not None:
                    with st.spinner(t["scanning"]):
                        image_bytes = uploaded_file.getvalue()
                        result = ocr_check.check_income_certificate(
                            image_bytes,
                            user_name,
                            max_income,
                            parent_name=parent_name,
                        )
                    st.session_state["f2_result"] = {
                        "scheme_id": selected_scheme["id"],
                        "result": result,
                    }
                else:
                    st.warning(t["missing_inputs"])

            saved_f2 = st.session_state.get("f2_result")
            has_result = bool(saved_f2 and saved_f2["scheme_id"] == selected_scheme["id"])
            if has_result:
                result = saved_f2["result"]
                error_codes = result["error_codes"]
                read_errors = [
                    code
                    for code in error_codes
                    if code in ("UNREADABLE_IMAGE", "TESSERACT_ERROR")
                ]
                document_issues = [code for code in error_codes if code not in read_errors]

                if result["passed"]:
                    st.success(t["cert_passed"])

                if read_errors:
                    st.error(t["cert_read_error_title"])
                    for code in read_errors:
                        st.write(ERROR_MESSAGES[lang].get(code, t["cert_unknown_issue"]))
                    st.caption(t["cert_retry_tip"])

                if document_issues:
                    st.warning(t["cert_issues_title"])
                    for code in document_issues:
                        message = ERROR_MESSAGES[lang].get(code, t["cert_unknown_issue"])
                        st.markdown(f"- {message}")

                detected_date = result["detected_date"] or t["not_detected"]
                detected_income = (
                    f"₹{result['detected_income']:,}"
                    if result["detected_income"] is not None
                    else t["not_detected"]
                )
                st.caption(
                    f"**{t['detected_date_label']}:** {detected_date}  |  "
                    f"**{t['detected_income_label']}:** {detected_income}"
                )
            else:
                st.caption(t["cert_result_placeholder"])

            with st.expander(t["technical_details_expander"]):
                st.caption(
                    t["f2_marathi_ready"]
                    if ocr_check.has_marathi_ocr()
                    else t["f2_marathi_missing"]
                )

    # --- Tab 3: Document Checklist (single row per document) ---
    with tab_checklist:
        if not matched:
            st.info(t["empty_checklist"])
        else:
            st.write(t["checklist_scheme"].format(scheme=selected_scheme["name"]))
            st.caption(t["change_scheme_hint"])

            income_verified = bool(
                saved_f2
                and saved_f2["scheme_id"] == selected_scheme["id"]
                and saved_f2["result"]["passed"]
            )

            confirmed_other_docs: set[str] = set()
            for doc in selected_scheme["required_docs"]:
                doc_display = format_doc_name(doc, lang)
                mark_col, name_col, action_col = st.columns(
                    [1, 5, 3], vertical_alignment="center"
                )
                if doc.strip().lower() == "income certificate":
                    with mark_col:
                        st.markdown("✅" if income_verified else "❌")
                    with name_col:
                        st.markdown(f"**{doc_display}**")
                    with action_col:
                        note = (
                            t["income_auto_ready"]
                            if income_verified
                            else t["income_auto_pending"]
                        )
                        st.caption(note)
                else:
                    chk_key = f"chk_{selected_scheme['id']}_{doc}"
                    with action_col:
                        is_checked = st.checkbox(t["have_it_short"], key=chk_key)
                    if is_checked:
                        confirmed_other_docs.add(doc)
                    with mark_col:
                        st.markdown("✅" if is_checked else "❌")
                    with name_col:
                        st.markdown(f"**{doc_display}**")

            _, pending_docs = build_checklist(
                selected_scheme["required_docs"],
                income_verified,
                confirmed_other_docs,
            )

            if not selected_scheme["required_docs"]:
                st.info(t["checklist_no_docs"])
            elif pending_docs:
                pending_display = ", ".join(format_doc_name(doc, lang) for doc in pending_docs)
                st.warning(t["still_pending"].format(docs=pending_display))
            else:
                st.success(t["all_docs_ready"])

            if not scheme_deadline:
                st.write(t["checklist_deadline_unannounced"])
            else:
                days_display = (
                    str(scheme_days_left)
                    if (scheme_days_left is not None and scheme_days_left >= 0)
                    else t["deadline_passed"]
                )
                st.write(
                    t["checklist_deadline"].format(
                        deadline=scheme_deadline,
                        days=days_display,
                    )
                )

    # --- Tab 4: Email Reminder ---
    with tab_email:
        if not matched:
            st.info(t["empty_email"])
        else:
            st.session_state.setdefault("emails_sent_count", 0)
            sender_email, app_password = load_email_credentials()
            email_ready = notify.has_email_credentials(sender_email, app_password)
            st.caption(t["email_for_scheme"].format(scheme=selected_scheme["name"]))
            recipient_email = st.text_input(
                t["recipient_label"],
                placeholder=t["recipient_placeholder"],
            )

            if not email_ready:
                st.info(t["email_demo_disabled"])

            send_clicked = st.button(t["send_btn"], type="primary", disabled=not email_ready)
            st.caption(t["email_system_note"])

            with st.expander(t["email_preview_title"]):
                st.text(
                    notify.build_reminder_preview(
                        scheme_name=selected_scheme["name"],
                        deadline=scheme_deadline,
                        days_left=scheme_days_left,
                        pending_docs=[format_doc_name(doc, lang) for doc in pending_docs],
                        lang=lang,
                    )
                )

            if send_clicked:
                if st.session_state["emails_sent_count"] >= MAX_EMAILS_PER_SESSION:
                    st.warning(t["email_limit_reached"])
                else:
                    with st.spinner(t["sending_email"]):
                        sent_ok, status_code = notify.send_reminder(
                            recipient_email=recipient_email,
                            scheme_name=selected_scheme["name"],
                            deadline=scheme_deadline,
                            days_left=scheme_days_left,
                            pending_docs=pending_docs,
                            sender_email=sender_email,
                            app_password=app_password,
                        )

                    if sent_ok:
                        st.session_state["emails_sent_count"] += 1
                        st.success(t["email_sent"].format(email=recipient_email.strip()))
                    else:
                        status_map = {
                            "INVALID_RECIPIENT": t["email_invalid_recipient"],
                            "MISSING_SECRETS": t["email_missing_secrets"],
                            "AUTH_FAILED": t["email_auth_failed"],
                            "SEND_FAILED": t["email_send_failed"],
                        }
                        st.error(status_map.get(status_code, t["email_send_failed"]))


if __name__ == "__main__":
    main()
elif st.runtime.exists():
    main()

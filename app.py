from datetime import date, datetime
import html
import json
from pathlib import Path

import streamlit as st
import notify
import ocr_check

CATEGORIES = ["Open", "OBC", "SC", "ST", "VJ/NT", "SBC", "EWS", "SEBC"]
GENDER_OPTIONS = ["female", "male", "other"]
COURSE_LEVEL_OPTIONS = ["diploma", "ug", "pg"]

# Demo-mode toggle in code: set to True to hide schemes with needs_verification=true
DEMO_MODE_HIDE_UNVERIFIED = False
MAX_EMAILS_PER_SESSION = 3
ASSETS_DIR = Path(__file__).parent / "assets"

STEP_KEYS = ["eligibility", "certificate", "checklist", "email"]

# Clean light-mode purple-and-white dashboard CSS (no external libraries).
# Noto Sans Devanagari / Nirmala UI / Mangal render Marathi clearly.
APP_CSS = """
<style>
:root {
    --bg: #F5F3FF;
    --card: #FFFFFF;
    --border: #E5E0F8;
    --purple-dark: #5B21B6;
    --purple: #6D28D9;
    --purple-main: #7C3AED;
    --purple-bright: #9333EA;
    --purple-soft: #EDE9FE;
    --purple-tint: #F5F3FF;
    --text: #1E1B4B;
    --muted: #64607E;
    --green: #16A34A;
    --green-soft: #DCFCE7;
    --green-text: #166534;
    --warn: #D97706;
    --warn-soft: #FEF3C7;
    --warn-text: #92400E;
    --err: #DC2626;
    --err-soft: #FEE2E2;
    --err-text: #991B1B;
}

.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea,
.stApp button, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] {
    font-family: "Noto Sans Devanagari", "Nirmala UI", "Mangal", "Segoe UI", sans-serif;
}

.stApp {
    background-color: var(--bg);
}

/* Keep Streamlit's default header transparent and hide the Deploy button */
header[data-testid="stHeader"] {
    background: transparent !important;
}
.stAppDeployButton,
[data-testid="stAppDeployButton"],
[data-testid="stDeployButton"] {
    display: none !important;
}

/* Main content padding (clear the transparent header bar so top bar is never clipped) */
.block-container,
[data-testid="stMainBlockContainer"] {
    margin-top: 0;
    padding-top: 3.5rem;
    padding-bottom: 2.5rem;
    max-width: 1280px;
}

/* Floating vertical purple sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #6D28D9 0%, #5B21B6 100%);
    margin: 12px 0 12px 12px;
    border-radius: 22px;
    box-shadow: 0 14px 36px rgba(91, 33, 182, 0.24);
    border: none;
    height: calc(100vh - 24px);
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding: 1.25rem 1rem;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #EDE9FE;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.2);
    margin: 0.9rem 0;
}

/* Sidebar brand header */
.sb-brand {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.4rem 0.25rem 0.9rem 0.25rem;
    margin-bottom: 0.35rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.18);
}
.sb-logo {
    width: 42px;
    height: 42px;
    border-radius: 13px;
    background: rgba(255, 255, 255, 0.18);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.sb-title {
    color: #FFFFFF;
    font-size: 1rem;
    font-weight: 700;
    line-height: 1.2;
}
.sb-sub {
    color: #DDD6FE;
    font-size: 0.78rem;
    line-height: 1.2;
    margin-top: 2px;
}

/* Sidebar nav buttons: inactive vs active */
[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    justify-content: flex-start;
    text-align: left;
    border-radius: 12px;
    padding: 0.58rem 0.85rem;
    font-weight: 500;
    font-size: 0.92rem;
    transition: all 0.18s ease;
    border: 1px solid transparent;
    background: transparent;
    color: #EDE9FE;
}
[data-testid="stSidebar"] .stButton > button p {
    color: #EDE9FE;
    font-weight: 500;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255, 255, 255, 0.14);
    border-color: rgba(255, 255, 255, 0.22);
}
[data-testid="stSidebar"] .stButton > button:hover p {
    color: #FFFFFF;
}

/* Active sidebar navigation item */
.st-key-nav_active_eligibility button,
.st-key-nav_active_certificate button,
.st-key-nav_active_checklist button,
.st-key-nav_active_email button {
    background: #FFFFFF !important;
    border-color: #FFFFFF !important;
    box-shadow: 0 6px 16px rgba(46, 16, 101, 0.24) !important;
}
.st-key-nav_active_eligibility button p,
.st-key-nav_active_certificate button p,
.st-key-nav_active_checklist button p,
.st-key-nav_active_email button p,
.st-key-nav_active_eligibility button span,
.st-key-nav_active_certificate button span,
.st-key-nav_active_checklist button span,
.st-key-nav_active_email button span {
    color: #5B21B6 !important;
    font-weight: 700 !important;
}

/* Sidebar reset button */
.st-key-reset_profile_btn button {
    background: rgba(255, 255, 255, 0.12) !important;
    border: 1px solid rgba(255, 255, 255, 0.28) !important;
    justify-content: center !important;
}

/* Sidebar privacy note */
.sb-privacy {
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 12px;
    padding: 0.65rem 0.75rem;
    font-size: 0.78rem;
    line-height: 1.45;
    color: #EDE9FE;
    margin-top: 0.5rem;
}

/* Top header pills (exact vertical centering) */
.topbar-pills {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 0.6rem;
    flex-wrap: wrap;
}
.user-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 0.36rem 0.85rem 0.36rem 0.45rem;
    box-shadow: 0 3px 12px rgba(109, 40, 217, 0.06);
    line-height: 1.2;
}
.user-avatar {
    width: 30px;
    height: 30px;
    border-radius: 999px;
    background: linear-gradient(135deg, #7C3AED 0%, #9333EA 100%);
    color: #FFFFFF;
    font-size: 0.82rem;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.user-meta {
    display: inline-flex;
    flex-direction: column;
    justify-content: center;
}
.user-name {
    color: var(--text);
    font-size: 0.84rem;
    font-weight: 700;
    line-height: 1.15;
}
.user-cat {
    color: var(--muted);
    font-size: 0.72rem;
    line-height: 1.15;
}
.notif-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.35rem;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 0.5rem 0.85rem;
    color: var(--purple);
    font-size: 0.84rem;
    font-weight: 700;
    line-height: 1.2;
    box-shadow: 0 3px 12px rgba(109, 40, 217, 0.06);
}
.notif-dot {
    width: 8px;
    height: 8px;
    border-radius: 999px;
    background: var(--green);
    display: inline-block;
}

/* Top search input polish */
.st-key-top_search_input input {
    background-color: var(--card);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding-left: 1rem;
    box-shadow: 0 3px 12px rgba(109, 40, 217, 0.06);
}

/* Rounded purple hero banner */
.st-key-hero_banner {
    background: linear-gradient(125deg, #6D28D9 0%, #7C3AED 55%, #9333EA 100%);
    border: none;
    border-radius: 22px;
    padding: 1.5rem 1.85rem;
    box-shadow: 0 12px 30px rgba(109, 40, 217, 0.22);
    margin: 0.5rem 0 1.15rem 0;
}
.hero-date {
    color: #DDD6FE;
    font-size: 0.82rem;
    font-weight: 500;
    margin: 0 0 0.45rem 0;
}
.hero-greeting {
    color: #FFFFFF;
    font-size: 1.85rem;
    font-weight: 800;
    line-height: 1.2;
    margin: 0 0 0.35rem 0;
}
.hero-subtitle {
    color: #EDE9FE;
    font-size: 0.96rem;
    line-height: 1.5;
    margin: 0 0 1rem 0;
}
.hero-chip-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
}
.hero-chip {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.35rem;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.28);
    color: #FFFFFF;
    border-radius: 999px;
    padding: 0.32rem 0.78rem;
    font-size: 0.8rem;
    font-weight: 600;
    line-height: 1.2;
    white-space: nowrap;
}
.hero-chip-active {
    background: #FFFFFF;
    color: #5B21B6;
    border-color: #FFFFFF;
}

/* Dashboard cards */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: var(--card);
    border: 1px solid var(--border);
    border-radius: 18px;
    box-shadow: 0 5px 18px rgba(109, 40, 217, 0.055);
}

/* Metric cards */
.metric-card {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    padding: 0.15rem 0.1rem;
}
.metric-label {
    color: var(--muted);
    font-size: 0.82rem;
    font-weight: 600;
    line-height: 1.25;
}
.metric-value {
    color: var(--text);
    font-size: 1.6rem;
    font-weight: 800;
    line-height: 1.2;
    margin-top: 0.1rem;
}
.metric-sub {
    color: var(--purple-main);
    font-size: 0.78rem;
    font-weight: 600;
    line-height: 1.3;
}

/* Status & metadata pills (centered vertically) */
.pill-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem;
    margin: 0.25rem 0 0.55rem 0;
}
.status-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 999px;
    padding: 0.26rem 0.72rem;
    font-size: 0.78rem;
    font-weight: 700;
    line-height: 1.2;
    white-space: nowrap;
}
.pill-green {
    background: var(--green-soft);
    color: var(--green-text);
}
.pill-amber {
    background: var(--warn-soft);
    color: var(--warn-text);
}
.pill-purple {
    background: var(--purple-soft);
    color: var(--purple-dark);
}
.pill-gray {
    background: #F1F0F7;
    color: var(--muted);
}

/* Scheme card headline & amount */
.scheme-title {
    color: var(--text);
    font-size: 1.04rem;
    font-weight: 700;
    line-height: 1.35;
    margin: 0 0 0.35rem 0;
}
.scheme-amount {
    color: var(--purple-main);
    font-size: 1.3rem;
    font-weight: 800;
    line-height: 1.2;
    margin: 0.1rem 0;
}
.scheme-meta-label {
    color: var(--muted);
    font-size: 0.78rem;
    font-weight: 600;
    margin: 0;
}
.scheme-meta-val {
    color: var(--text);
    font-size: 0.94rem;
    font-weight: 600;
    margin: 0.15rem 0 0 0;
}

/* Notice & tip panel items */
.notice-item {
    background: var(--purple-tint);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 0.75rem 0.85rem;
    margin-bottom: 0.65rem;
}
.notice-title {
    color: var(--text);
    font-size: 0.88rem;
    font-weight: 700;
    line-height: 1.3;
    margin: 0 0 0.25rem 0;
}
.notice-body {
    color: var(--muted);
    font-size: 0.82rem;
    line-height: 1.45;
    margin: 0;
}
.tip-item {
    display: flex;
    align-items: flex-start;
    gap: 0.55rem;
    padding: 0.45rem 0;
    border-bottom: 1px solid #F1EEFA;
    font-size: 0.84rem;
    line-height: 1.45;
    color: var(--text);
}
.tip-item:last-child {
    border-bottom: none;
}
.tip-bullet {
    color: var(--purple-main);
    font-weight: 800;
    flex-shrink: 0;
}

/* Keep form labels clean & aligned across adjacent columns */
.st-key-profile_card [data-testid="stWidgetLabel"] p {
    font-weight: 600;
    font-size: 0.88rem;
    color: var(--text);
    line-height: 1.3;
}
.st-key-profile_card [data-testid="stCaptionContainer"] {
    margin-top: -0.35rem;
    margin-bottom: 0.2rem;
}

/* Checklist row spacing */
.doc-row-name {
    color: var(--text);
    font-weight: 700;
    font-size: 0.94rem;
    line-height: 1.35;
}
.doc-row-status {
    font-size: 1.15rem;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

/* Primary buttons */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #7C3AED 0%, #6D28D9 100%);
    color: #FFFFFF;
    border: none;
    border-radius: 12px;
    font-weight: 600;
    padding: 0.55rem 1.2rem;
    box-shadow: 0 6px 16px rgba(109, 40, 217, 0.22);
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #6D28D9 0%, #5B21B6 100%);
    color: #FFFFFF;
}

/* Link buttons */
.stLinkButton a, [data-testid="stLinkButton"] a {
    border-radius: 12px;
    font-weight: 600;
    border-color: var(--border);
    color: var(--purple-dark);
}

/* Subtle hover lift on scheme cards */
[class*="st-key-scheme_card_"] {
    transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}
[class*="st-key-scheme_card_"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(109, 40, 217, 0.12);
    border-color: #C4B5FD;
}

/* Phone & tablet responsiveness */
@media (max-width: 768px) {
    [data-testid="stSidebar"] {
        margin: 0;
        border-radius: 0;
        height: 100vh;
    }
    .block-container,
    [data-testid="stMainBlockContainer"] {
        margin-top: 0;
        padding-left: 0.9rem;
        padding-right: 0.9rem;
        padding-top: 3.5rem;
    }
    .st-key-hero_banner {
        padding: 1.15rem 1.2rem;
    }
    .hero-greeting {
        font-size: 1.4rem;
    }
    .topbar-pills {
        justify-content: flex-start;
    }
    .stButton > button, .stLinkButton a, [data-testid="stLinkButton"] a {
        width: 100%;
        min-height: 2.9rem;
        font-size: 0.98rem;
        border-radius: 12px;
    }
    .st-key-certificate_illustration img { max-width: 96px; height: auto; }
    .st-key-hero_illustration img { max-width: 150px; height: auto; }
}
</style>
"""

UI_TEXT = {
    "en": {
        "title": "Scholarship Readiness System",
        "brand_short": "Scholarship Hub",
        "brand_sub": "EDI Student Dashboard",
        "tagline": "Find schemes, check your certificate, and get ready to apply - all in one place.",
        "welcome_guest": "Welcome, Student!",
        "welcome_named": "Welcome back, {name}!",
        "hero_subtitle": "Find schemes you qualify for, check your certificate in memory, and keep every document ready step by step.",
        "hero_steps": ["1. Eligibility", "2. Certificate", "3. Checklist", "4. Reminder"],
        "search_label": "Search schemes",
        "search_placeholder": "Search eligible schemes, documents, or scheme ID (e.g. S04)...",
        "status_guest": "Student Guest",
        "notif_label": "{count} eligible",
        "reset_btn": "Reset details",
        "privacy_sidebar": "Your document is read in memory and never saved.",
        "lang_label": "Language / भाषा",
        "tab_eligibility": "1. Eligibility",
        "tab_certificate": "2. Certificate Check",
        "tab_checklist": "3. Checklist",
        "tab_email": "4. Email Reminder",
        "nav_section_label": "4-STEP WORKFLOW",
        "quick_section_label": "PREFERENCES",
        "metric_eligible": "Eligible Schemes",
        "metric_eligible_sub": "verified amounts first",
        "metric_income": "Income Limit",
        "metric_income_sub_scheme": "for {scheme_id}",
        "metric_income_sub_user": "your annual income",
        "metric_checklist": "Checklist Ready",
        "metric_checklist_sub": "{pending} still pending",
        "metric_checklist_all": "all documents ready",
        "metric_checklist_none": "select a scheme first",
        "notice_title": "Daily Notice",
        "notice_deadline_heading": "Selected scheme deadline",
        "notice_no_scheme": "No eligible scheme selected yet. Fill your details in Step 1 to see deadlines here.",
        "notice_expired_heading": "Expired deadlines hidden",
        "notice_demo_heading": "Demo mode active",
        "notice_demo_body": "Unverified schemes are currently hidden. Turn off Demo mode to view all matching schemes.",
        "notice_unverified_heading": "Verification reminder",
        "notice_unverified_body": "Some scheme amounts and deadlines are marked Unverified. Confirm final details on the official portal before applying.",
        "tips_title": "Quick Tips",
        "tips_by_step": {
            "eligibility": [
                "Enter your exact annual family income as printed on your income certificate.",
                "If your income certificate is in your parent's name, fill in Father / Guardian Name too.",
                "Use Demo mode if you want to hide schemes marked Unverified.",
            ],
            "certificate": [
                "Take the photo in bright light with all four corners of the certificate visible.",
                "Photo not readable? Expand the paste-text box to run the exact same checks.",
                "Files stay in memory only and are never saved to disk.",
            ],
            "checklist": [
                "Income certificate, Aadhaar card, and Bank passbook tick automatically after passing Step 2.",
                "Other documents stay self-declared — tick them only once you have them in hand.",
                "Check the official portal for any college-specific document requests.",
            ],
            "email": [
                "Use a personal email address you check often before the deadline.",
                "Reminders come from the system address, so check Spam or Junk if you don't see it.",
                "Preview the message first to confirm pending documents and deadline details.",
            ],
        },
        "profile_card_title": "Your Student Profile",
        "profile_card_sub": "Update your details below to refresh your eligible scholarships immediately.",
        "name_label": "Full Name",
        "name_hint": "as on Aadhaar",
        "parent_name_label": "Father / Guardian Name",
        "parent_name_hint": "if Income Certificate is in parent's name",
        "income_label": "Annual Family Income (₹)",
        "income_hint": "total yearly family income",
        "category_label": "Category",
        "category_hint": "your reservation / open category",
        "marks_label": "Last Exam Marks (out of 100)",
        "marks_hint": "enter marks from 0 to 100",
        "gender_label": "Gender",
        "gender_hint": "filters gender-specific schemes",
        "gender_names": {"female": "Female", "male": "Male", "other": "Other"},
        "minority_label": "Minority Community?",
        "minority_hint": "select Yes if you belong to a notified minority",
        "minority_yes": "Yes",
        "minority_no": "No",
        "disability_label": "Person with Disability (PwD)?",
        "disability_hint": "select Yes if applicable",
        "disability_yes": "Yes",
        "disability_no": "No",
        "course_level_label": "Course Level",
        "course_level_hint": "current enrolled course level",
        "course_level_names": {"diploma": "Diploma", "ug": "UG (Undergraduate)", "pg": "PG (Postgraduate)"},
        "eligible_header": "Eligible Schemes",
        "eligible_sub": "Verified amounts shown first",
        "eligible_count": "Found {count} eligible scheme(s):",
        "search_no_results": "No schemes match your search filter '{query}'. Clear the search box to see all matches.",
        "expired_hidden_note": "{count} eligible scheme(s) hidden because their deadline has already passed.",
        "no_match": "No schemes match these details. Check your income, category, gender, minority status, disability status, course level, or marks.",
        "almost_eligible_header": "Almost eligible",
        "almost_eligible_caption": "These schemes miss only one rule by a small margin. They are shown separately and are not included in eligible schemes.",
        "almost_reason_income": "Your income is ₹{diff:,} above the limit.",
        "almost_reason_marks": "Your marks are {diff} below the minimum required.",
        "status_qualify": "You qualify",
        "status_almost": "Almost eligible",
        "amount_label": "Amount",
        "amount_unconfirmed": "Check official portal",
        "deadline_label": "Deadline",
        "deadline_not_announced_short": "Not announced yet",
        "who_for_label": "Who it's for",
        "who_for_students": "{categories} students",
        "who_for_income": "family income up to ₹{amount}",
        "who_for_girls": "girls only",
        "who_for_minority": "minority students",
        "who_for_disability": "students with disabilities",
        "who_for_course_levels": "{levels} courses",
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
        "next_to_cert": "Next: Certificate Check →",
        "next_to_checklist": "Next: Checklist →",
        "next_to_email": "Next: Email Reminder →",
        "back_to_eligibility": "← Back to Eligibility",
        "back_to_cert": "← Back to Certificate Check",
        "back_to_checklist": "← Back to Checklist",
        "cert_card_title": "Income Certificate Verification",
        "checklist_card_title": "Document Checklist",
        "email_card_title": "Deadline Email Reminder",
        "select_scheme_label": "Choose an eligible scheme to check against",
        "scheme_limit_info": "Income limit for this scheme: ₹{max_income:,}",
        "f2_marathi_ready": "OCR languages active: English + Marathi (Devanagari digits supported).",
        "f2_marathi_missing": "English OCR is active. To read Marathi certificates, place mar.traineddata in the project folder.",
        "upload_label": "Upload Income Certificate (PNG or JPG, max 5 MB)",
        "upload_tip": "Upload a clear, well-lit photo where the whole certificate is visible.",
        "upload_size_warning": "This file is {size_kb} KB, which is larger than {max_kb} KB. The official portal may reject large files — consider compressing it before uploading there.",
        "paste_expander": "Photo not readable? Paste the certificate text",
        "paste_text_label": "Paste certificate text here",
        "paste_check_btn": "Check Pasted Text",
        "paste_missing_inputs": "Please enter your full name and paste the certificate text.",
        "extra_checks_header": "Other Document Checks",
        "aadhaar_check_title": "Aadhaar card check",
        "aadhaar_upload_label": "Upload Aadhaar card (PNG or JPG)",
        "aadhaar_paste_expander": "Or paste Aadhaar card text",
        "aadhaar_paste_label": "Paste Aadhaar card text here",
        "aadhaar_check_btn": "Check Aadhaar",
        "aadhaar_found": "Aadhaar number found",
        "aadhaar_not_found": "Aadhaar number not found",
        "aadhaar_privacy_note": "Only 'found' or 'not found' is shown. The number is never displayed, stored, or logged.",
        "aadhaar_missing_input": "Please upload an Aadhaar card photo or paste the text first.",
        "aadhaar_auto_ready": "Verified by check (Aadhaar number found)",
        "aadhaar_auto_pending": "Pass the Aadhaar check in Step 2 to tick",
        "bank_check_title": "Bank passbook check (IFSC)",
        "bank_upload_label": "Upload Bank passbook (PNG or JPG)",
        "bank_paste_expander": "Or paste Bank passbook text",
        "bank_paste_label": "Paste Bank passbook text here",
        "bank_check_btn": "Check Bank Passbook",
        "bank_found": "IFSC code found on passbook",
        "bank_not_found": "IFSC code not found on passbook",
        "bank_missing_input": "Please upload a passbook photo or paste the text first.",
        "bank_auto_ready": "Verified by check (IFSC found)",
        "bank_auto_pending": "Pass the Bank passbook check in Step 2 to tick",
        "self_declared_label": "Self-declared",
        "technical_details_expander": "Technical details",
        "cert_result_placeholder": "Once you upload a certificate and press Check Document, the result will appear here.",
        "empty_certificate": "No eligible scheme found yet. Fill in your details in Step 1 (Eligibility) first, then come back here to check your income certificate.",
        "empty_checklist": "No eligible scheme found yet. Fill in your details in Step 1 (Eligibility) and your document checklist will appear here.",
        "empty_email": "No eligible scheme found yet. Fill in your details in Step 1 (Eligibility) to set up a deadline reminder.",
        "no_match_tip": "Tip: Double-check your category, gender, minority, disability, and course level answers - they change which schemes match.",
        "change_scheme_hint": "Checking a different scheme? Change it in Step 2 (Certificate Check).",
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
        "brand_short": "शिष्यवृत्ती कक्ष",
        "brand_sub": "EDI विद्यार्थी डॅशबोर्ड",
        "tagline": "योजना शोधा, दाखला तपासा आणि अर्जासाठी तयार व्हा - सर्व एकाच ठिकाणी.",
        "welcome_guest": "स्वागत आहे, विद्यार्थी!",
        "welcome_named": "पुन्हा स्वागत आहे, {name}!",
        "hero_subtitle": "तुम्ही पात्र असलेल्या योजना शोधा, मेमरीमध्ये दाखला तपासा आणि सर्व कागदपत्रे टप्प्याटप्प्याने तयार ठेवा.",
        "hero_steps": ["१. पात्रता", "२. दाखला", "३. यादी", "४. स्मरणपत्र"],
        "search_label": "योजना शोधा",
        "search_placeholder": "पात्र योजना, कागदपत्रे किंवा योजना क्रमांक शोधा (उदा. S04)...",
        "status_guest": "विद्यार्थी",
        "notif_label": "{count} पात्र",
        "reset_btn": "माहिती रीसेट करा",
        "privacy_sidebar": "तुमचे कागदपत्र फक्त मेमरीमध्ये वाचले जाते आणि कधीही जतन केले जात नाही.",
        "lang_label": "Language / भाषा",
        "tab_eligibility": "१. पात्रता",
        "tab_certificate": "२. दाखला तपासणी",
        "tab_checklist": "३. यादी",
        "tab_email": "४. ईमेल स्मरणपत्र",
        "nav_section_label": "४ टप्प्यांची प्रक्रिया",
        "quick_section_label": "प्राधान्ये",
        "metric_eligible": "पात्र योजना",
        "metric_eligible_sub": "निश्चित रक्कम प्रथम",
        "metric_income": "उत्पन्न मर्यादा",
        "metric_income_sub_scheme": "{scheme_id} साठी",
        "metric_income_sub_user": "तुमचे वार्षिक उत्पन्न",
        "metric_checklist": "तयार कागदपत्रे",
        "metric_checklist_sub": "{pending} बाकी आहेत",
        "metric_checklist_all": "सर्व कागदपत्रे तयार आहेत",
        "metric_checklist_none": "आधी योजना निवडा",
        "notice_title": "दैनंदिन सूचना",
        "notice_deadline_heading": "निवडलेल्या योजनेची अंतिम तारीख",
        "notice_no_scheme": "अद्याप कोणतीही पात्र योजना निवडलेली नाही. अंतिम तारीख पाहण्यासाठी पायरी १ मध्ये माहिती भरा.",
        "notice_expired_heading": "मुदत संपलेल्या योजना लपवल्या",
        "notice_demo_heading": "डेमो मोड सुरू आहे",
        "notice_demo_body": "अप्रमाणित योजना सध्या लपवलेल्या आहेत. सर्व पात्र योजना पाहण्यासाठी डेमो मोड बंद करा.",
        "notice_unverified_heading": "तपासणी स्मरणपत्र",
        "notice_unverified_body": "काही योजनांची रक्कम आणि अंतिम तारीख अप्रमाणित आहेत. अर्ज करण्यापूर्वी अधिकृत पोर्टलवर नक्की खात्री करा.",
        "tips_title": "उपयुक्त टिप्स",
        "tips_by_step": {
            "eligibility": [
                "उत्पन्नाच्या दाखल्यावर लिहिलेले अचूक वार्षिक कौटुंबिक उत्पन्न भरा.",
                "उत्पन्नाचा दाखला पालकांच्या नावे असल्यास वडील / पालकांचे नाव अवश्य लिहा.",
                "अप्रमाणित योजना लपवण्यासाठी डेमो मोड वापरा.",
            ],
            "certificate": [
                "संपूर्ण दाखल्याचे चारही कोपरे दिसतील असा उजेडात काढलेला स्पष्ट फोटो अपलोड करा.",
                "फोटो वाचता येत नसेल तर 'मजकूर पेस्ट करा' पर्यायाने तीच तपासणी करा.",
                "अपलोड केलेल्या फायली फक्त मेमरीमध्येच वाचल्या जातात, जतन केल्या जात नाहीत.",
            ],
            "checklist": [
                "पायरी २ पूर्ण झाल्यावर उत्पन्नाचा दाखला, आधार आणि बँक पासबुक आपोआप टिक होतील.",
                "इतर कागदपत्रे स्वयं-घोषित आहेत — हातात तयार असल्यावरच टिक करा.",
                "महाविद्यालयाने मागितलेली अतिरिक्त कागदपत्रे अधिकृत पोर्टलवर तपासा.",
            ],
            "email": [
                "तुम्ही नियमित तपासता असा वैयक्तिक ईमेल पत्ता वापरा.",
                "ईमेल सिस्टमच्या पत्त्यावरून येतो, त्यामुळे Spam / Junk फोल्डरही तपासा.",
                "पाठवण्यापूर्वी पूर्वावलोकन पाहून अंतिम तारीख व कागदपत्रे तपासा.",
            ],
        },
        "profile_card_title": "विद्यार्थ्याची माहिती",
        "profile_card_sub": "तुमची पात्र शिष्यवृत्ती यादी तात्काळ पाहण्यासाठी खालील माहिती भरा.",
        "name_label": "पूर्ण नाव",
        "name_hint": "आधार कार्डप्रमाणे",
        "parent_name_label": "वडील / पालकांचे नाव",
        "parent_name_hint": "उत्पन्नाचा दाखला पालकांच्या नावे असल्यास",
        "income_label": "वार्षिक कौटुंबिक उत्पन्न (₹)",
        "income_hint": "एकूण वार्षिक कौटुंबिक उत्पन्न",
        "category_label": "प्रवर्ग (Category)",
        "category_hint": "तुमचा आरक्षित / खुला प्रवर्ग",
        "marks_label": "मागील परीक्षेचे गुण (१०० पैकी)",
        "marks_hint": "० ते १०० मधील गुण भरा",
        "gender_label": "लिंग (Gender)",
        "gender_hint": "विशेष योजनांसाठी लिंग निवडा",
        "gender_names": {"female": "महिला (Female)", "male": "पुरुष (Male)", "other": "इतर (Other)"},
        "minority_label": "अल्पसंख्याक प्रवर्ग (Minority)?",
        "minority_hint": "अल्पसंख्याक प्रवर्गातील असल्यास होय निवडा",
        "minority_yes": "होय (Yes)",
        "minority_no": "नाही (No)",
        "disability_label": "दिव्यांग विद्यार्थी (Disability)?",
        "disability_hint": "लागू असल्यास होय निवडा",
        "disability_yes": "होय (Yes)",
        "disability_no": "नाही (No)",
        "course_level_label": "अभ्यासक्रमाची पातळी (Course Level)",
        "course_level_hint": "सध्याच्या अभ्यासक्रमाची पातळी निवडा",
        "course_level_names": {"diploma": "डिप्लोमा (Diploma)", "ug": "पदवी (UG)", "pg": "पदव्युत्तर (PG)"},
        "eligible_header": "पात्र शिष्यवृत्ती योजना",
        "eligible_sub": "निश्चित रक्कम प्रथम दाखवली आहे",
        "eligible_count": "{count} पात्र शिष्यवृत्ती योजना सापडल्या:",
        "search_no_results": "'{query}' या शोधाशी कोणतीही योजना जुळत नाही. सर्व योजना पाहण्यासाठी शोध बॉक्स रिकामा करा.",
        "expired_hidden_note": "अंतिम तारीख निघून गेल्यामुळे {count} योजना लपवल्या आहेत.",
        "no_match": "या माहितीनुसार कोणतीही योजना पात्र ठरत नाही. कृपया उत्पन्न, प्रवर्ग, लिंग, अल्पसंख्याक माहिती, दिव्यांग माहिती, अभ्यासक्रमाची पातळी किंवा गुण तपासा.",
        "almost_eligible_header": "जवळपास पात्र (Almost eligible)",
        "almost_eligible_caption": "या योजना फक्त एका अटीमुळे थोडक्यात हुकल्या आहेत. या स्वतंत्रपणे दाखवल्या आहेत आणि त्या पात्र योजनांमध्ये मोजल्या जात नाहीत.",
        "almost_reason_income": "तुमचे उत्पन्न मर्यादेपेक्षा ₹{diff:,} जास्त आहे.",
        "almost_reason_marks": "तुमचे गुण किमान आवश्यक गुणांपेक्षा {diff} कमी आहेत.",
        "status_qualify": "तुम्ही पात्र आहात",
        "status_almost": "जवळपास पात्र",
        "amount_label": "रक्कम",
        "amount_unconfirmed": "अधिकृत पोर्टलवर तपासा",
        "deadline_label": "अंतिम तारीख",
        "deadline_not_announced_short": "अद्याप जाहीर नाही",
        "who_for_label": "कोणासाठी",
        "who_for_students": "{categories} प्रवर्गातील विद्यार्थी",
        "who_for_income": "वार्षिक उत्पन्न ₹{amount} पर्यंत",
        "who_for_girls": "मुलींसाठी",
        "who_for_minority": "अल्पसंख्याक विद्यार्थ्यांसाठी",
        "who_for_disability": "दिव्यांग विद्यार्थ्यांसाठी",
        "who_for_course_levels": "{levels} अभ्यासक्रम",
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
        "next_to_cert": "पुढे: दाखला तपासणी →",
        "next_to_checklist": "पुढे: कागदपत्र यादी →",
        "next_to_email": "पुढे: ईमेल स्मरणपत्र →",
        "back_to_eligibility": "← परत: पात्रता",
        "back_to_cert": "← परत: दाखला तपासणी",
        "back_to_checklist": "← परत: यादी",
        "cert_card_title": "उत्पन्नाचा दाखला तपासणी",
        "checklist_card_title": "कागदपत्रांची यादी",
        "email_card_title": "अंतिम तारीख ईमेल स्मरणपत्र",
        "select_scheme_label": "तपासणीसाठी पात्र योजना निवडा",
        "scheme_limit_info": "या योजनेची कमाल उत्पन्न मर्यादा: ₹{max_income:,}",
        "f2_marathi_ready": "OCR भाषा उपलब्ध: इंग्रजी + मराठी (मराठी अंक ०-९ सह).",
        "f2_marathi_missing": "सध्या फक्त इंग्रजी OCR सुरू आहे. मराठी दाखले वाचण्यासाठी प्रोजेक्ट फोल्डरमध्ये mar.traineddata ठेवा.",
        "upload_label": "उत्पन्नाचा दाखला अपलोड करा (PNG किंवा JPG, कमाल 5 MB)",
        "upload_tip": "संपूर्ण दाखला दिसेल असा स्पष्ट, उजेडात काढलेला फोटो अपलोड करा.",
        "upload_size_warning": "ही फाइल {size_kb} KB ची आहे, जी {max_kb} KB पेक्षा मोठी आहे. अधिकृत पोर्टलवर मोठी फाइल नाकारली जाऊ शकते — तेथे अपलोड करण्यापूर्वी ती छोटी करण्याचा विचार करा.",
        "paste_expander": "फोटो वाचता येत नाही? दाखल्याचा मजकूर पेस्ट करा",
        "paste_text_label": "दाखल्याचा मजकूर येथे पेस्ट करा",
        "paste_check_btn": "पेस्ट केलेला मजकूर तपासा",
        "paste_missing_inputs": "कृपया तुमचे पूर्ण नाव लिहा आणि दाखल्याचा मजकूर पेस्ट करा.",
        "extra_checks_header": "इतर कागदपत्र तपासणी",
        "aadhaar_check_title": "आधार कार्ड तपासणी",
        "aadhaar_upload_label": "आधार कार्ड अपलोड करा (PNG किंवा JPG)",
        "aadhaar_paste_expander": "किंवा आधार कार्डचा मजकूर पेस्ट करा",
        "aadhaar_paste_label": "आधार कार्डचा मजकूर येथे पेस्ट करा",
        "aadhaar_check_btn": "आधार तपासा",
        "aadhaar_found": "आधार क्रमांक आढळला",
        "aadhaar_not_found": "आधार क्रमांक आढळला नाही",
        "aadhaar_privacy_note": "फक्त 'आढळला' किंवा 'आढळला नाही' एवढेच दाखवले जाते. क्रमांक कधीही दाखवला, जतन केला किंवा नोंदवला जात नाही.",
        "aadhaar_missing_input": "कृपया आधी आधार कार्डचा फोटो अपलोड करा किंवा मजकूर पेस्ट करा.",
        "aadhaar_auto_ready": "तपासणीतून प्रमाणित (आधार क्रमांक आढळला)",
        "aadhaar_auto_pending": "टिक करण्यासाठी पायरी २ मधील आधार तपासणी पूर्ण करा",
        "bank_check_title": "बँक पासबुक तपासणी (IFSC)",
        "bank_upload_label": "बँक पासबुक अपलोड करा (PNG किंवा JPG)",
        "bank_paste_expander": "किंवा बँक पासबुक मजकूर पेस्ट करा",
        "bank_paste_label": "बँक पासबुकचा मजकूर येथे पेस्ट करा",
        "bank_check_btn": "बँक पासबुक तपासा",
        "bank_found": "पासबुकवर IFSC कोड आढळला",
        "bank_not_found": "पासबुकवर IFSC कोड आढळला नाही",
        "bank_missing_input": "कृपया आधी पासबुकचा फोटो अपलोड करा किंवा मजकूर पेस्ट करा.",
        "bank_auto_ready": "तपासणीतून प्रमाणित (IFSC आढळला)",
        "bank_auto_pending": "टिक करण्यासाठी पायरी २ मधील बँक पासबुक तपासणी पूर्ण करा",
        "self_declared_label": "स्वयं-घोषित",
        "technical_details_expander": "तांत्रिक तपशील",
        "cert_result_placeholder": "तुम्ही दाखला अपलोड करून 'कागदपत्र तपासा' दाबल्यावर निकाल येथे दिसेल.",
        "empty_certificate": "अद्याप कोणतीही पात्र योजना नाही. आधी पायरी १ (पात्रता) मध्ये तुमची माहिती भरा, नंतर येथे येऊन दाखला तपासा.",
        "empty_checklist": "अद्याप कोणतीही पात्र योजना नाही. आधी पायरी १ (पात्रता) मध्ये माहिती भरा, मग तुमची कागदपत्रांची यादी येथे दिसेल.",
        "empty_email": "अद्याप कोणतीही पात्र योजना नाही. स्मरणपत्र ठेवण्यासाठी आधी पायरी १ (पात्रता) मध्ये माहिती भरा.",
        "no_match_tip": "टीप: तुमचा प्रवर्ग, लिंग, अल्पसंख्याक, दिव्यांग आणि अभ्यासक्रमाची पातळी ही उत्तरे पुन्हा तपासा - त्यानुसार कोणत्या योजना जुळतात ते बदलते.",
        "change_scheme_hint": "दुसरी योजना तपासायची आहे? पायरी २ (दाखला तपासणी) मध्ये ती बदला.",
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


# ---------------------------------------------------------------------------
# Existing calculation & verification logic (unchanged)
# ---------------------------------------------------------------------------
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


def _failed_eligibility_rules(
    rules: dict,
    income: int,
    category: str,
    marks: int,
    gender: str = "any",
    is_minority: bool = False,
    has_disability: bool = False,
    course_level: str = "any",
) -> list[str]:
    """Return list of rule names failed by the student profile for a scheme."""
    failed: list[str] = []
    norm_gender = gender.strip().lower()
    norm_course = course_level.strip().lower()

    if income > rules["max_income"]:
        failed.append("income")
    if category not in rules["categories"]:
        failed.append("category")
    if marks < rules["min_marks"]:
        failed.append("marks")

    scheme_gender = rules.get("gender")
    if scheme_gender is not None:
        sg = str(scheme_gender).strip().lower()
        if sg not in ("", "any") and norm_gender != "any" and norm_gender != sg:
            failed.append("gender")

    if rules.get("minority_only") is True and not is_minority:
        failed.append("minority")

    if rules.get("disability_only") is True and not has_disability:
        failed.append("disability")

    course_levels = rules.get("course_levels")
    if course_levels:
        allowed_levels = {str(level).strip().lower() for level in course_levels if level}
        if allowed_levels and norm_course not in ("", "any") and norm_course not in allowed_levels:
            failed.append("course_level")

    return failed


def match_schemes(
    schemes: list[dict],
    income: int,
    category: str,
    marks: int,
    gender: str = "any",
    is_minority: bool = False,
    has_disability: bool = False,
    course_level: str = "any",
    include_expired: bool = False,
    hide_unverified: bool = False,
) -> list[dict]:
    """Filter eligible non-expired schemes and rank verified amounts highest first."""
    eligible: list[dict] = []

    for scheme in schemes:
        if hide_unverified and scheme.get("needs_verification", False):
            continue

        failed = _failed_eligibility_rules(
            scheme["eligibility"],
            income,
            category,
            marks,
            gender=gender,
            is_minority=is_minority,
            has_disability=has_disability,
            course_level=course_level,
        )
        if failed:
            continue

        days_left = calculate_days_left(scheme.get("deadline"))
        if not include_expired and days_left is not None and days_left < 0:
            continue

        eligible.append(scheme)

    return sorted(eligible, key=_scheme_sort_key, reverse=True)


def find_almost_eligible_schemes(
    schemes: list[dict],
    income: int,
    category: str,
    marks: int,
    gender: str = "any",
    is_minority: bool = False,
    has_disability: bool = False,
    course_level: str = "any",
    hide_unverified: bool = False,
) -> list[dict]:
    """Return non-expired schemes failing exactly one rule by a small income or marks margin."""
    almost: list[dict] = []

    for scheme in schemes:
        if hide_unverified and scheme.get("needs_verification", False):
            continue

        days_left = calculate_days_left(scheme.get("deadline"))
        if days_left is not None and days_left < 0:
            continue

        rules = scheme["eligibility"]
        failed = _failed_eligibility_rules(
            rules,
            income,
            category,
            marks,
            gender=gender,
            is_minority=is_minority,
            has_disability=has_disability,
            course_level=course_level,
        )
        if len(failed) != 1:
            continue

        only_failure = failed[0]
        if only_failure == "income":
            max_income = rules["max_income"]
            excess = income - max_income
            if max_income > 0 and excess * 10 <= max_income:
                almost.append({"scheme": scheme, "reason_type": "income", "diff": excess})
        elif only_failure == "marks":
            shortfall = rules["min_marks"] - marks
            if shortfall <= 5:
                almost.append({"scheme": scheme, "reason_type": "marks", "diff": shortfall})

    return almost


def count_expired_matches(
    schemes: list[dict],
    income: int,
    category: str,
    marks: int,
    gender: str,
    is_minority: bool,
    has_disability: bool = False,
    course_level: str = "any",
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
        has_disability=has_disability,
        course_level=course_level,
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
            has_disability=has_disability,
            course_level=course_level,
            include_expired=False,
            hide_unverified=hide_unverified,
        )
    }
    return sum(1 for s in all_matching if s["id"] not in active_ids)


def build_checklist(
    required_docs: list[str],
    income_verified: bool,
    confirmed_docs: set[str],
    aadhaar_verified: bool = False,
    bank_verified: bool = False,
) -> tuple[list[tuple[str, bool]], list[str]]:
    """Return (doc, is_ready) pairs and list of pending document names."""
    statuses: list[tuple[str, bool]] = []
    pending: list[str] = []
    for doc in required_docs:
        doc_key = doc.strip().lower()
        if doc_key == "income certificate":
            ready = income_verified
        elif doc_key == "aadhaar card":
            ready = aadhaar_verified
        elif doc_key == "bank passbook":
            ready = bank_verified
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
    if rules.get("minority_only") is True:
        parts.append(t["who_for_minority"])
    if rules.get("disability_only") is True:
        parts.append(t["who_for_disability"])
    course_levels = rules.get("course_levels")
    if course_levels:
        level_labels = [
            t["course_level_names"].get(str(lvl).strip().lower(), str(lvl))
            for lvl in course_levels
            if lvl
        ]
        if level_labels:
            parts.append(t["who_for_course_levels"].format(levels=" / ".join(level_labels)))
    return " · ".join(parts)


def warn_if_upload_too_large(uploaded_file: object, t: dict) -> None:
    """Show a non-blocking warning if an uploaded file exceeds ocr_check.MAX_UPLOAD_KB."""
    if uploaded_file is None:
        return
    file_size = len(uploaded_file.getvalue())
    if ocr_check.is_upload_too_large(file_size):
        size_kb = (file_size + 1023) // 1024
        st.warning(
            t["upload_size_warning"].format(
                size_kb=size_kb,
                max_kb=ocr_check.MAX_UPLOAD_KB,
            )
        )


def load_email_credentials() -> tuple[str, str]:
    """Return optional sender credentials from Streamlit secrets without displaying them."""
    try:
        sender_email = str(st.secrets["EMAIL_ADDRESS"] or "").strip()
        app_password = str(st.secrets["EMAIL_PASSWORD"] or "").strip()
    except Exception:
        return "", ""
    return sender_email, app_password


# ---------------------------------------------------------------------------
# Frontend helpers (UI only)
# ---------------------------------------------------------------------------
def _default_profile() -> dict:
    return {
        "user_name": "",
        "parent_name": "",
        "annual_income": 200000,
        "category": CATEGORIES[0],
        "last_marks": 60,
        "gender": GENDER_OPTIONS[0],
        "is_minority": False,
        "course_level": COURSE_LEVEL_OPTIONS[0],
        "has_disability": False,
        "hide_unverified": DEMO_MODE_HIDE_UNVERIFIED,
    }


def init_state() -> None:
    """Initialize persistent UI state so switching steps or languages keeps values."""
    st.session_state.setdefault("lang", "en")
    st.session_state.setdefault("active_step", "eligibility")
    st.session_state.setdefault("profile", _default_profile())
    st.session_state.setdefault("selected_scheme_id", None)
    st.session_state.setdefault("confirmed_docs", {})
    st.session_state.setdefault("search_query", "")
    st.session_state.setdefault("emails_sent_count", 0)


def filter_schemes_by_search(schemes: list[dict], query: str) -> list[dict]:
    """Pure UI search filter on an already-matched list of schemes."""
    clean = query.strip().lower()
    if not clean:
        return schemes
    filtered: list[dict] = []
    for scheme in schemes:
        haystack = " ".join(
            [
                str(scheme.get("id", "")),
                str(scheme.get("name", "")),
                " ".join(scheme.get("eligibility", {}).get("categories", [])),
                " ".join(scheme.get("required_docs", [])),
            ]
        ).lower()
        if clean in haystack:
            filtered.append(scheme)
    return filtered


def _go_to_step(step_key: str) -> None:
    st.session_state["active_step"] = step_key


def _reset_profile() -> None:
    st.session_state["profile"] = _default_profile()
    st.session_state["selected_scheme_id"] = None
    st.session_state["search_query"] = ""
    st.session_state["confirmed_docs"] = {}
    for key in list(st.session_state.keys()):
        if key.startswith(("inp_", "chk_")) or key in (
            "top_search_input",
            "cert_scheme_selector",
            "f2_result",
            "aadhaar_result",
            "bank_result",
        ):
            st.session_state.pop(key, None)


def _sync_language() -> None:
    choice = st.session_state.get("sidebar_lang_radio", "English")
    st.session_state["lang"] = "en" if choice == "English" else "mr"


def render_sidebar(t: dict, active_step: str) -> str:
    """Floating vertical purple sidebar with 4-step nav, language toggle, and actions."""
    nav_items = [
        ("eligibility", t["tab_eligibility"], ":material/school:"),
        ("certificate", t["tab_certificate"], ":material/document_scanner:"),
        ("checklist", t["tab_checklist"], ":material/checklist:"),
        ("email", t["tab_email"], ":material/notifications:"),
    ]

    with st.sidebar:
        cap_svg = (
            '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" '
            'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
            '<path d="M12 3L1 9L12 15L21 10.09V17H23V9L12 3Z" fill="#FFFFFF"/>'
            '<path d="M5 13.18V17.18L12 21L19 17.18V13.18L12 17L5 13.18Z" fill="#DDD6FE"/>'
            "</svg>"
        )
        st.markdown(
            f"""
            <div class="sb-brand">
                <span class="sb-logo">{cap_svg}</span>
                <div>
                    <div class="sb-title">{html.escape(t["brand_short"])}</div>
                    <div class="sb-sub">{html.escape(t["brand_sub"])}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.caption(t["nav_section_label"])
        for step_key, label, icon in nav_items:
            btn_key = f"nav_active_{step_key}" if step_key == active_step else f"nav_idle_{step_key}"
            st.button(
                label,
                icon=icon,
                key=btn_key,
                width="stretch",
                on_click=_go_to_step,
                args=(step_key,),
            )

        st.divider()
        st.caption(t["quick_section_label"])
        lang_choice = st.radio(
            t["lang_label"],
            ["English", "मराठी"],
            index=0 if st.session_state["lang"] == "en" else 1,
            horizontal=True,
            key="sidebar_lang_radio",
            on_change=_sync_language,
        )
        lang = "en" if lang_choice == "English" else "mr"
        st.session_state["lang"] = lang

        st.button(
            t["reset_btn"],
            icon=":material/restart_alt:",
            key="reset_profile_btn",
            width="stretch",
            on_click=_reset_profile,
        )

        st.markdown(
            f'<div class="sb-privacy">{html.escape(t["privacy_sidebar"])}</div>',
            unsafe_allow_html=True,
        )

    return lang


def render_top_bar(t: dict, profile: dict, eligible_count: int) -> str:
    """Top header bar with search filter, user/category pill, and notification indicator."""
    search_col, pills_col = st.columns([2.6, 1.5], vertical_alignment="center")
    with search_col:
        query = st.text_input(
            t["search_label"],
            value=st.session_state["search_query"],
            placeholder=t["search_placeholder"],
            label_visibility="collapsed",
            key="top_search_input",
        )
        st.session_state["search_query"] = query

    raw_name = profile["user_name"].strip()
    display_name = raw_name.split()[0] if raw_name else t["status_guest"]
    avatar_letter = display_name[0].upper() if display_name else "S"
    notif_text = t["notif_label"].format(count=eligible_count)

    with pills_col:
        st.markdown(
            f"""
            <div class="topbar-pills">
                <span class="notif-pill">
                    <span class="notif-dot"></span>
                    {html.escape(notif_text)}
                </span>
                <span class="user-pill">
                    <span class="user-avatar">{html.escape(avatar_letter)}</span>
                    <span class="user-meta">
                        <span class="user-name">{html.escape(display_name)}</span>
                        <span class="user-cat">{html.escape(profile["category"])}</span>
                    </span>
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return query


def render_hero_banner(t: dict, profile: dict, active_step: str, lang: str) -> None:
    """Rounded purple hero banner with greeting, subtitle, step chips, and academic illustration."""
    today = date.today()
    date_text = today.strftime("%B %d, %Y") if lang == "en" else today.strftime("दि. %d/%m/%Y")
    raw_name = profile["user_name"].strip()
    first_name = raw_name.split()[0] if raw_name else ""
    greeting = t["welcome_named"].format(name=first_name) if first_name else t["welcome_guest"]

    chips_html = []
    for step_key, chip_label in zip(STEP_KEYS, t["hero_steps"]):
        active_cls = " hero-chip-active" if step_key == active_step else ""
        chips_html.append(f'<span class="hero-chip{active_cls}">{html.escape(chip_label)}</span>')

    with st.container(key="hero_banner"):
        left_col, right_col = st.columns([3.1, 1.3], vertical_alignment="center")
        with left_col:
            st.markdown(
                f"""
                <p class="hero-date">{html.escape(date_text)}</p>
                <h1 class="hero-greeting">{html.escape(greeting)}</h1>
                <p class="hero-subtitle">{html.escape(t["hero_subtitle"])}</p>
                <div class="hero-chip-row">{"".join(chips_html)}</div>
                """,
                unsafe_allow_html=True,
            )
        with right_col:
            hero_path = ASSETS_DIR / "hero_student.svg"
            if hero_path.exists():
                with st.container(key="hero_illustration", horizontal_alignment="center"):
                    st.image(
                        str(hero_path),
                        width=205,
                        alt="Academic graduation cap and scholarship checklist illustration",
                    )


def render_metric_cards(
    t: dict,
    eligible_count: int,
    selected_scheme: dict | None,
    annual_income: int,
    ready_count: int,
    total_docs: int,
) -> None:
    """Three equal-height rounded metric cards with no percentages or scores."""
    c1, c2, c3 = st.columns(3, gap="medium")

    if selected_scheme is not None:
        income_val = f"₹{selected_scheme['eligibility']['max_income']:,}"
        income_sub = t["metric_income_sub_scheme"].format(scheme_id=selected_scheme["id"])
    else:
        income_val = f"₹{int(annual_income):,}"
        income_sub = t["metric_income_sub_user"]

    if total_docs > 0:
        pending_count = total_docs - ready_count
        checklist_val = f"{ready_count} / {total_docs}"
        checklist_sub = (
            t["metric_checklist_all"]
            if pending_count == 0
            else t["metric_checklist_sub"].format(pending=pending_count)
        )
    else:
        checklist_val = "0 / 0"
        checklist_sub = t["metric_checklist_none"]

    cards = [
        (t["metric_eligible"], str(eligible_count), t["metric_eligible_sub"]),
        (t["metric_income"], income_val, income_sub),
        (t["metric_checklist"], checklist_val, checklist_sub),
    ]

    for col, (label, value, sub) in zip((c1, c2, c3), cards):
        with col:
            with st.container(border=True, height="stretch"):
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <span class="metric-label">{html.escape(label)}</span>
                        <span class="metric-value">{html.escape(value)}</span>
                        <span class="metric-sub">{html.escape(sub)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_daily_notice_panel(
    t: dict,
    selected_scheme: dict | None,
    scheme_deadline: str | None,
    scheme_days_left: int | None,
    expired_hidden: int,
    hide_unverified: bool,
    active_step: str,
) -> None:
    """Right-side secondary panel for Daily Notice, deadlines, and Quick Tips."""
    with st.container(border=True):
        st.markdown(f"#### :material/campaign: {t['notice_title']}")
        if selected_scheme is None:
            st.markdown(
                f"""
                <div class="notice-item">
                    <p class="notice-title">{html.escape(t["notice_deadline_heading"])}</p>
                    <p class="notice-body">{html.escape(t["notice_no_scheme"])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            if not scheme_deadline:
                dl_body = t["checklist_deadline_unannounced"]
            elif scheme_days_left is not None and scheme_days_left >= 0:
                dl_body = f"{scheme_deadline} · {t['days_left_short'].format(days=scheme_days_left)}"
            else:
                dl_body = f"{scheme_deadline} · {t['deadline_passed']}"
            st.markdown(
                f"""
                <div class="notice-item">
                    <p class="notice-title">{html.escape(selected_scheme["id"])} — {html.escape(t["deadline_label"])}</p>
                    <p class="notice-body">{html.escape(dl_body)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if expired_hidden > 0:
            st.markdown(
                f"""
                <div class="notice-item">
                    <p class="notice-title">{html.escape(t["notice_expired_heading"])}</p>
                    <p class="notice-body">{html.escape(t["expired_hidden_note"].format(count=expired_hidden))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if hide_unverified:
            st.markdown(
                f"""
                <div class="notice-item">
                    <p class="notice-title">{html.escape(t["notice_demo_heading"])}</p>
                    <p class="notice-body">{html.escape(t["notice_demo_body"])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div class="notice-item">
                    <p class="notice-title">{html.escape(t["notice_unverified_heading"])}</p>
                    <p class="notice-body">{html.escape(t["notice_unverified_body"])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with st.container(border=True):
        st.markdown(f"#### :material/lightbulb: {t['tips_title']}")
        tips = t["tips_by_step"].get(active_step, [])
        tips_html = "".join(
            f'<div class="tip-item"><span class="tip-bullet">•</span><span>{html.escape(tip)}</span></div>'
            for tip in tips
        )
        st.markdown(tips_html, unsafe_allow_html=True)


def render_scheme_card(scheme: dict, t: dict, lang: str) -> None:
    """Render one eligible scholarship card with pills, amount, deadline, and docs expander."""
    deadline = scheme.get("deadline")
    days_left = calculate_days_left(deadline)
    amount_text = format_amount(scheme.get("amount"), t)
    deadline_text = deadline if deadline else t["deadline_not_announced_short"]

    pills = [f'<span class="status-pill pill-green">{html.escape(t["status_qualify"])}</span>']
    if scheme.get("needs_verification", False):
        pills.append(f'<span class="status-pill pill-amber">{html.escape(t["unverified_badge"])}</span>')
    pills.append(f'<span class="status-pill pill-purple">{html.escape(scheme["id"])}</span>')

    with st.container(border=True, key=f"scheme_card_{scheme['id']}"):
        st.markdown(
            f'<div class="pill-row">{"".join(pills)}</div>'
            f'<p class="scheme-title">{html.escape(scheme["name"])}</p>',
            unsafe_allow_html=True,
        )

        amount_col, deadline_col = st.columns(2)
        with amount_col:
            st.markdown(
                f'<p class="scheme-meta-label">{html.escape(t["amount_label"])}</p>'
                f'<p class="scheme-amount">{html.escape(amount_text)}</p>',
                unsafe_allow_html=True,
            )
        with deadline_col:
            dl_extra = (
                f" ({t['days_left_short'].format(days=days_left)})"
                if (deadline and days_left is not None and days_left >= 0)
                else ""
            )
            st.markdown(
                f'<p class="scheme-meta-label">{html.escape(t["deadline_label"])}</p>'
                f'<p class="scheme-meta-val">{html.escape(deadline_text + dl_extra)}</p>',
                unsafe_allow_html=True,
            )

        st.caption(f"**{t['who_for_label']}:** {describe_who_it_is_for(scheme, t)}")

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


def main() -> None:
    st.set_page_config(
        page_title="Scholarship Readiness System",
        page_icon=":material/school:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    init_state()
    st.markdown(APP_CSS, unsafe_allow_html=True)

    active_step = st.session_state["active_step"]
    lang = st.session_state["lang"]
    t = UI_TEXT[lang]

    # Floating purple sidebar navigation (updates lang & active_step)
    lang = render_sidebar(t, active_step)
    t = UI_TEXT[lang]
    active_step = st.session_state["active_step"]

    profile = st.session_state["profile"]

    # Run existing backend matching rules on every rerun using persisted profile
    schemes_path = Path(__file__).parent / "scholarships.json"
    all_schemes = load_schemes(schemes_path)
    matched = match_schemes(
        all_schemes,
        int(profile["annual_income"]),
        profile["category"],
        int(profile["last_marks"]),
        gender=profile["gender"],
        is_minority=profile["is_minority"],
        has_disability=profile["has_disability"],
        course_level=profile["course_level"],
        hide_unverified=profile["hide_unverified"],
    )
    almost_eligible = find_almost_eligible_schemes(
        all_schemes,
        int(profile["annual_income"]),
        profile["category"],
        int(profile["last_marks"]),
        gender=profile["gender"],
        is_minority=profile["is_minority"],
        has_disability=profile["has_disability"],
        course_level=profile["course_level"],
        hide_unverified=profile["hide_unverified"],
    )
    expired_hidden = count_expired_matches(
        all_schemes,
        int(profile["annual_income"]),
        profile["category"],
        int(profile["last_marks"]),
        gender=profile["gender"],
        is_minority=profile["is_minority"],
        has_disability=profile["has_disability"],
        course_level=profile["course_level"],
        hide_unverified=profile["hide_unverified"],
    )

    # Resolve currently selected scheme across all steps
    selected_scheme = None
    if matched:
        matched_by_id = {s["id"]: s for s in matched}
        saved_id = st.session_state.get("selected_scheme_id")
        if saved_id in matched_by_id:
            selected_scheme = matched_by_id[saved_id]
        else:
            selected_scheme = matched[0]
            st.session_state["selected_scheme_id"] = selected_scheme["id"]
    else:
        st.session_state["selected_scheme_id"] = None

    # Compute verification & checklist status for metric cards + checklist step
    saved_f2 = st.session_state.get("f2_result")
    income_verified = bool(
        selected_scheme
        and saved_f2
        and saved_f2["scheme_id"] == selected_scheme["id"]
        and saved_f2["result"]["passed"]
    )
    aadhaar_verified = bool(
        st.session_state.get("aadhaar_result")
        and st.session_state["aadhaar_result"]["passed"]
    )
    bank_verified = bool(
        st.session_state.get("bank_result")
        and st.session_state["bank_result"]["passed"]
    )

    if selected_scheme is not None:
        confirmed_map: dict = st.session_state["confirmed_docs"]
        confirmed_for_scheme: set[str] = set(confirmed_map.get(selected_scheme["id"], set()))
        checklist_rows, pending_docs = build_checklist(
            selected_scheme["required_docs"],
            income_verified,
            confirmed_for_scheme,
            aadhaar_verified=aadhaar_verified,
            bank_verified=bank_verified,
        )
        total_docs = len(checklist_rows)
        ready_count = sum(1 for _, is_ready in checklist_rows if is_ready)
        scheme_deadline = selected_scheme.get("deadline")
        scheme_days_left = calculate_days_left(scheme_deadline)
    else:
        confirmed_for_scheme = set()
        checklist_rows, pending_docs = [], []
        total_docs, ready_count = 0, 0
        scheme_deadline, scheme_days_left = None, None

    # Top header bar (search filter, notification count, user/category pill)
    search_query = render_top_bar(t, profile, len(matched))

    # Rounded purple hero banner
    render_hero_banner(t, profile, active_step, lang)

    # Metric cards row
    render_metric_cards(
        t,
        eligible_count=len(matched),
        selected_scheme=selected_scheme,
        annual_income=int(profile["annual_income"]),
        ready_count=ready_count,
        total_docs=total_docs,
    )

    st.space("small")

    # Main 2-column dashboard layout: active step card + right Daily Notice panel
    main_col, notice_col = st.columns([2.7, 1.15], gap="large")

    with notice_col:
        render_daily_notice_panel(
            t,
            selected_scheme=selected_scheme,
            scheme_deadline=scheme_deadline,
            scheme_days_left=scheme_days_left,
            expired_hidden=expired_hidden,
            hide_unverified=profile["hide_unverified"],
            active_step=active_step,
        )

    with main_col:
        # -------------------------------------------------------------------
        # STEP 1: Eligibility Matching
        # -------------------------------------------------------------------
        if active_step == "eligibility":
            with st.container(border=True, key="profile_card"):
                st.subheader(t["profile_card_title"])
                st.caption(t["profile_card_sub"])

                # Row 1: Short 1-line labels + caption hints keep inputs aligned
                name_col1, name_col2 = st.columns(2)
                with name_col1:
                    user_name = st.text_input(
                        t["name_label"],
                        value=profile["user_name"],
                        key="inp_user_name",
                    )
                    st.caption(t["name_hint"])
                with name_col2:
                    parent_name = st.text_input(
                        t["parent_name_label"],
                        value=profile["parent_name"],
                        key="inp_parent_name",
                    )
                    st.caption(t["parent_name_hint"])

                # Row 2: Income, Category, Marks
                col1, col2, col3 = st.columns(3)
                with col1:
                    annual_income = st.number_input(
                        t["income_label"],
                        min_value=0,
                        value=int(profile["annual_income"]),
                        step=10000,
                        key="inp_income",
                    )
                    st.caption(t["income_hint"])
                with col2:
                    cat_index = CATEGORIES.index(profile["category"]) if profile["category"] in CATEGORIES else 0
                    category = st.selectbox(
                        t["category_label"],
                        CATEGORIES,
                        index=cat_index,
                        key="inp_category",
                    )
                    st.caption(t["category_hint"])
                with col3:
                    last_marks = st.number_input(
                        t["marks_label"],
                        min_value=0,
                        max_value=100,
                        value=int(profile["last_marks"]),
                        step=1,
                        key="inp_marks",
                    )
                    st.caption(t["marks_hint"])

                # Row 3: Gender & Minority Community
                col4, col5 = st.columns(2)
                with col4:
                    g_index = GENDER_OPTIONS.index(profile["gender"]) if profile["gender"] in GENDER_OPTIONS else 0
                    gender = st.selectbox(
                        t["gender_label"],
                        GENDER_OPTIONS,
                        index=g_index,
                        format_func=lambda g: t["gender_names"][g],
                        key="inp_gender",
                    )
                    st.caption(t["gender_hint"])
                with col5:
                    min_opts = [False, True]
                    is_minority = st.radio(
                        t["minority_label"],
                        min_opts,
                        index=1 if profile["is_minority"] else 0,
                        format_func=lambda val: t["minority_yes"] if val else t["minority_no"],
                        horizontal=True,
                        key="inp_minority",
                    )
                    st.caption(t["minority_hint"])

                # Row 4: Course Level & Disability (PwD)
                col6, col7 = st.columns(2)
                with col6:
                    c_index = (
                        COURSE_LEVEL_OPTIONS.index(profile["course_level"])
                        if profile["course_level"] in COURSE_LEVEL_OPTIONS
                        else 0
                    )
                    course_level = st.selectbox(
                        t["course_level_label"],
                        COURSE_LEVEL_OPTIONS,
                        index=c_index,
                        format_func=lambda lvl: t["course_level_names"][lvl],
                        key="inp_course_level",
                    )
                    st.caption(t["course_level_hint"])
                with col7:
                    dis_opts = [False, True]
                    has_disability = st.radio(
                        t["disability_label"],
                        dis_opts,
                        index=1 if profile["has_disability"] else 0,
                        format_func=lambda val: t["disability_yes"] if val else t["disability_no"],
                        horizontal=True,
                        key="inp_disability",
                    )
                    st.caption(t["disability_hint"])

                hide_unverified = st.toggle(
                    t["demo_mode_toggle"],
                    value=bool(profile["hide_unverified"]),
                    key="inp_hide_unverified",
                )

                # Sync edited values back into persistent profile state
                new_profile = {
                    "user_name": user_name,
                    "parent_name": parent_name,
                    "annual_income": int(annual_income),
                    "category": category,
                    "last_marks": int(last_marks),
                    "gender": gender,
                    "is_minority": bool(is_minority),
                    "course_level": course_level,
                    "has_disability": bool(has_disability),
                    "hide_unverified": bool(hide_unverified),
                }
                if new_profile != profile:
                    st.session_state["profile"] = new_profile
                    st.rerun()

            st.subheader(t["eligible_header"])
            st.caption(t["eligible_sub"])

            shown_matched = filter_schemes_by_search(matched, search_query)
            if matched and shown_matched:
                st.write(t["eligible_count"].format(count=len(shown_matched)))
                for scheme in shown_matched:
                    render_scheme_card(scheme, t, lang)
                st.button(
                    t["next_to_cert"],
                    type="primary",
                    key="btn_go_cert",
                    on_click=_go_to_step,
                    args=("certificate",),
                )
            elif matched and not shown_matched:
                st.info(t["search_no_results"].format(query=search_query))
            elif profile["hide_unverified"]:
                st.info(t["demo_mode_empty"])
            else:
                st.info(t["no_match"])
                st.caption(t["no_match_tip"])

            shown_almost = filter_schemes_by_search(almost_eligible, search_query)
            if shown_almost:
                st.subheader(t["almost_eligible_header"])
                st.caption(t["almost_eligible_caption"])
                for entry in shown_almost:
                    scheme = entry["scheme"]
                    reason_key = (
                        "almost_reason_income"
                        if entry["reason_type"] == "income"
                        else "almost_reason_marks"
                    )
                    reason_text = t[reason_key].format(diff=entry["diff"])
                    pills = [f'<span class="status-pill pill-amber">{html.escape(t["status_almost"])}</span>']
                    if scheme.get("needs_verification", False):
                        pills.append(f'<span class="status-pill pill-gray">{html.escape(t["unverified_badge"])}</span>')
                    with st.container(border=True, key=f"scheme_card_almost_{scheme['id']}"):
                        st.markdown(
                            f'<div class="pill-row">{"".join(pills)}</div>'
                            f'<p class="scheme-title">{html.escape(scheme["name"])}</p>',
                            unsafe_allow_html=True,
                        )
                        st.warning(reason_text)
                        st.caption(
                            f"**{t['who_for_label']}:** {describe_who_it_is_for(scheme, t)}"
                        )
                        source_url = scheme.get("source_url")
                        if source_url:
                            st.link_button(t["source_link_label"], source_url)

        # -------------------------------------------------------------------
        # STEP 2: Income Certificate & Other Document Checks
        # -------------------------------------------------------------------
        elif active_step == "certificate":
            with st.container(border=True):
                st.subheader(t["cert_card_title"])
                if not matched or selected_scheme is None:
                    st.info(t["empty_certificate"])
                    st.button(
                        t["back_to_eligibility"],
                        key="btn_empty_cert_back",
                        on_click=_go_to_step,
                        args=("eligibility",),
                    )
                else:
                    scheme_options = {f"{s['id']} - {s['name']}": s for s in matched}
                    option_keys = list(scheme_options.keys())
                    current_idx = next(
                        (i for i, k in enumerate(option_keys) if scheme_options[k]["id"] == selected_scheme["id"]),
                        0,
                    )
                    selected_label = st.selectbox(
                        t["select_scheme_label"],
                        option_keys,
                        index=current_idx,
                        key="cert_scheme_selector",
                    )
                    selected_scheme = scheme_options[selected_label]
                    if selected_scheme["id"] != st.session_state.get("selected_scheme_id"):
                        st.session_state["selected_scheme_id"] = selected_scheme["id"]
                        st.rerun()

                    max_income = selected_scheme["eligibility"]["max_income"]
                    st.markdown(
                        f'<div class="pill-row">'
                        f'<span class="status-pill pill-purple">{html.escape(t["scheme_limit_info"].format(max_income=max_income))}</span>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                    cert_path = ASSETS_DIR / "certificate.svg"
                    if cert_path.exists():
                        img_col, tip_col = st.columns([1, 4], vertical_alignment="center")
                        with img_col:
                            with st.container(key="certificate_illustration"):
                                st.image(str(cert_path), width=95, alt="")
                        with tip_col:
                            st.caption(t["upload_tip"])
                    else:
                        st.caption(t["upload_tip"])

                    uploaded_file = st.file_uploader(t["upload_label"], type=["jpg", "png", "jpeg"])
                    warn_if_upload_too_large(uploaded_file, t)

                    if st.button(t["check_btn"], type="primary", key="check_income_cert_btn"):
                        if profile["user_name"].strip() and uploaded_file is not None:
                            with st.spinner(t["scanning"]):
                                image_bytes = uploaded_file.getvalue()
                                result = ocr_check.check_income_certificate(
                                    image_bytes,
                                    profile["user_name"],
                                    max_income,
                                    parent_name=profile["parent_name"],
                                )
                            st.session_state["f2_result"] = {
                                "scheme_id": selected_scheme["id"],
                                "result": result,
                            }
                            st.rerun()
                        else:
                            st.warning(t["missing_inputs"])

                    with st.expander(t["paste_expander"]):
                        pasted_cert_text = st.text_area(
                            t["paste_text_label"],
                            height=140,
                            key="income_cert_paste_text",
                        )
                        if st.button(t["paste_check_btn"], key="check_pasted_cert_btn"):
                            if profile["user_name"].strip() and pasted_cert_text.strip():
                                result = ocr_check.check_income_certificate_text(
                                    pasted_cert_text,
                                    profile["user_name"],
                                    max_income,
                                    parent_name=profile["parent_name"],
                                )
                                st.session_state["f2_result"] = {
                                    "scheme_id": selected_scheme["id"],
                                    "result": result,
                                }
                                st.rerun()
                            else:
                                st.warning(t["paste_missing_inputs"])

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

            if selected_scheme is not None:
                required_lower = {doc.strip().lower() for doc in selected_scheme["required_docs"]}
                needs_aadhaar_check = "aadhaar card" in required_lower
                needs_bank_check = "bank passbook" in required_lower

                if needs_aadhaar_check or needs_bank_check:
                    st.subheader(t["extra_checks_header"])

                if needs_aadhaar_check:
                    with st.container(border=True):
                        st.markdown(f"**{t['aadhaar_check_title']}**")
                        st.caption(t["aadhaar_privacy_note"])
                        aadhaar_file = st.file_uploader(
                            t["aadhaar_upload_label"],
                            type=["jpg", "png", "jpeg"],
                            key="aadhaar_uploader",
                        )
                        warn_if_upload_too_large(aadhaar_file, t)
                        with st.expander(t["aadhaar_paste_expander"]):
                            aadhaar_text = st.text_area(
                                t["aadhaar_paste_label"],
                                height=100,
                                key="aadhaar_paste_text",
                            )
                        if st.button(t["aadhaar_check_btn"], key="check_aadhaar_btn"):
                            if aadhaar_file is not None:
                                with st.spinner(t["scanning"]):
                                    a_res = ocr_check.check_aadhaar_image(aadhaar_file.getvalue())
                                st.session_state["aadhaar_result"] = {
                                    "passed": bool(a_res["passed"]),
                                    "error_code": a_res.get("error_code"),
                                }
                                st.rerun()
                            elif aadhaar_text.strip():
                                a_res = ocr_check.check_aadhaar_text(aadhaar_text)
                                st.session_state["aadhaar_result"] = {
                                    "passed": bool(a_res["passed"]),
                                    "error_code": None,
                                }
                                st.rerun()
                            else:
                                st.warning(t["aadhaar_missing_input"])

                        saved_aadhaar = st.session_state.get("aadhaar_result")
                        if saved_aadhaar:
                            if saved_aadhaar.get("error_code"):
                                st.error(
                                    ERROR_MESSAGES[lang].get(
                                        saved_aadhaar["error_code"],
                                        t["cert_unknown_issue"],
                                    )
                                )
                            elif saved_aadhaar["passed"]:
                                st.success(t["aadhaar_found"])
                            else:
                                st.warning(t["aadhaar_not_found"])

                if needs_bank_check:
                    with st.container(border=True):
                        st.markdown(f"**{t['bank_check_title']}**")
                        bank_file = st.file_uploader(
                            t["bank_upload_label"],
                            type=["jpg", "png", "jpeg"],
                            key="bank_uploader",
                        )
                        warn_if_upload_too_large(bank_file, t)
                        with st.expander(t["bank_paste_expander"]):
                            bank_text = st.text_area(
                                t["bank_paste_label"],
                                height=100,
                                key="bank_paste_text",
                            )
                        if st.button(t["bank_check_btn"], key="check_bank_btn"):
                            if bank_file is not None:
                                with st.spinner(t["scanning"]):
                                    b_res = ocr_check.check_bank_passbook_image(bank_file.getvalue())
                                st.session_state["bank_result"] = {
                                    "passed": bool(b_res["passed"]),
                                    "error_code": b_res.get("error_code"),
                                }
                                st.rerun()
                            elif bank_text.strip():
                                b_res = ocr_check.check_bank_passbook_text(bank_text)
                                st.session_state["bank_result"] = {
                                    "passed": bool(b_res["passed"]),
                                    "error_code": None,
                                }
                                st.rerun()
                            else:
                                st.warning(t["bank_missing_input"])

                        saved_bank = st.session_state.get("bank_result")
                        if saved_bank:
                            if saved_bank.get("error_code"):
                                st.error(
                                    ERROR_MESSAGES[lang].get(
                                        saved_bank["error_code"],
                                        t["cert_unknown_issue"],
                                    )
                                )
                            elif saved_bank["passed"]:
                                st.success(t["bank_found"])
                            else:
                                st.warning(t["bank_not_found"])

                nav_l, nav_r = st.columns(2)
                with nav_l:
                    st.button(
                        t["back_to_eligibility"],
                        key="cert_back_btn",
                        width="stretch",
                        on_click=_go_to_step,
                        args=("eligibility",),
                    )
                with nav_r:
                    st.button(
                        t["next_to_checklist"],
                        type="primary",
                        key="cert_next_btn",
                        width="stretch",
                        on_click=_go_to_step,
                        args=("checklist",),
                    )

        # -------------------------------------------------------------------
        # STEP 3: Document Checklist
        # -------------------------------------------------------------------
        elif active_step == "checklist":
            with st.container(border=True):
                st.subheader(t["checklist_card_title"])
                if not matched or selected_scheme is None:
                    st.info(t["empty_checklist"])
                    st.button(
                        t["back_to_eligibility"],
                        key="btn_empty_chk_back",
                        on_click=_go_to_step,
                        args=("eligibility",),
                    )
                else:
                    st.write(t["checklist_scheme"].format(scheme=selected_scheme["name"]))
                    st.caption(t["change_scheme_hint"])

                    updated_confirmed: set[str] = set()
                    for doc in selected_scheme["required_docs"]:
                        doc_display = format_doc_name(doc, lang)
                        doc_key = doc.strip().lower()
                        with st.container(border=True):
                            mark_col, name_col, action_col = st.columns(
                                [0.6, 4.4, 3.0], vertical_alignment="center"
                            )
                            if doc_key == "income certificate":
                                with mark_col:
                                    st.markdown(
                                        f'<span class="doc-row-status">{"✅" if income_verified else "❌"}</span>',
                                        unsafe_allow_html=True,
                                    )
                                with name_col:
                                    st.markdown(f'<span class="doc-row-name">{html.escape(doc_display)}</span>', unsafe_allow_html=True)
                                with action_col:
                                    st.caption(t["income_auto_ready"] if income_verified else t["income_auto_pending"])
                            elif doc_key == "aadhaar card":
                                with mark_col:
                                    st.markdown(
                                        f'<span class="doc-row-status">{"✅" if aadhaar_verified else "❌"}</span>',
                                        unsafe_allow_html=True,
                                    )
                                with name_col:
                                    st.markdown(f'<span class="doc-row-name">{html.escape(doc_display)}</span>', unsafe_allow_html=True)
                                with action_col:
                                    st.caption(t["aadhaar_auto_ready"] if aadhaar_verified else t["aadhaar_auto_pending"])
                            elif doc_key == "bank passbook":
                                with mark_col:
                                    st.markdown(
                                        f'<span class="doc-row-status">{"✅" if bank_verified else "❌"}</span>',
                                        unsafe_allow_html=True,
                                    )
                                with name_col:
                                    st.markdown(f'<span class="doc-row-name">{html.escape(doc_display)}</span>', unsafe_allow_html=True)
                                with action_col:
                                    st.caption(t["bank_auto_ready"] if bank_verified else t["bank_auto_pending"])
                            else:
                                chk_key = f"chk_{selected_scheme['id']}_{doc}"
                                default_checked = doc in confirmed_for_scheme
                                with action_col:
                                    is_checked = st.checkbox(
                                        t["have_it_short"],
                                        value=default_checked,
                                        key=chk_key,
                                    )
                                    st.caption(t["self_declared_label"])
                                if is_checked:
                                    updated_confirmed.add(doc)
                                with mark_col:
                                    st.markdown(
                                        f'<span class="doc-row-status">{"✅" if is_checked else "❌"}</span>',
                                        unsafe_allow_html=True,
                                    )
                                with name_col:
                                    st.markdown(f'<span class="doc-row-name">{html.escape(doc_display)}</span>', unsafe_allow_html=True)

                    if updated_confirmed != confirmed_for_scheme:
                        st.session_state["confirmed_docs"][selected_scheme["id"]] = updated_confirmed
                        st.rerun()

                    _, pending_docs = build_checklist(
                        selected_scheme["required_docs"],
                        income_verified,
                        updated_confirmed,
                        aadhaar_verified=aadhaar_verified,
                        bank_verified=bank_verified,
                    )

                    if not selected_scheme["required_docs"]:
                        st.info(t["checklist_no_docs"])
                    elif pending_docs:
                        pending_display = ", ".join(format_doc_name(doc, lang) for doc in pending_docs)
                        st.warning(t["still_pending"].format(docs=pending_display))
                    else:
                        st.success(t["all_docs_ready"])

                    if not scheme_deadline:
                        st.caption(t["checklist_deadline_unannounced"])
                    else:
                        days_display = (
                            str(scheme_days_left)
                            if (scheme_days_left is not None and scheme_days_left >= 0)
                            else t["deadline_passed"]
                        )
                        st.caption(
                            t["checklist_deadline"].format(
                                deadline=scheme_deadline,
                                days=days_display,
                            )
                        )

                    nav_l, nav_r = st.columns(2)
                    with nav_l:
                        st.button(
                            t["back_to_cert"],
                            key="chk_back_btn",
                            width="stretch",
                            on_click=_go_to_step,
                            args=("certificate",),
                        )
                    with nav_r:
                        st.button(
                            t["next_to_email"],
                            type="primary",
                            key="chk_next_btn",
                            width="stretch",
                            on_click=_go_to_step,
                            args=("email",),
                        )

        # -------------------------------------------------------------------
        # STEP 4: Email Reminder
        # -------------------------------------------------------------------
        elif active_step == "email":
            with st.container(border=True):
                st.subheader(t["email_card_title"])
                if not matched or selected_scheme is None:
                    st.info(t["empty_email"])
                    st.button(
                        t["back_to_eligibility"],
                        key="btn_empty_email_back",
                        on_click=_go_to_step,
                        args=("eligibility",),
                    )
                else:
                    st.session_state.setdefault("emails_sent_count", 0)
                    sender_email, app_password = load_email_credentials()
                    email_ready = notify.has_email_credentials(sender_email, app_password)
                    st.caption(t["email_for_scheme"].format(scheme=selected_scheme["name"]))
                    recipient_email = st.text_input(
                        t["recipient_label"],
                        placeholder=t["recipient_placeholder"],
                        key="email_recipient_input",
                    )

                    if not email_ready:
                        st.info(t["email_demo_disabled"])

                    send_clicked = st.button(
                        t["send_btn"],
                        type="primary",
                        disabled=not email_ready,
                        key="send_reminder_btn",
                    )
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

                    st.button(
                        t["back_to_checklist"],
                        key="email_back_btn",
                        on_click=_go_to_step,
                        args=("checklist",),
                    )


if __name__ == "__main__":
    main()
elif st.runtime.exists():
    main()

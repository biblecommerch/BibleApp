# ==========================================
# IMPORTS & DEPENDENCIES
# ==========================================
import re
from pathlib import Path
import pandas as pd
import streamlit as st
from styles import apply_global_styles
from auth_helper import render_sidebar_auth

# Import shared verse lookup and DRC Psalm numbering helpers so Psalm/Psalms
# spellings and shifted Douay-Rheims (DRC) Psalm chapters stay aligned across versions
from bible_helpers import lookup_verse_row

# ==========================================
# PAGE CONFIGURATION & STYLING
# ==========================================
st.set_page_config(page_title="Verse Versions | Mel's Bible Apps", page_icon="⚖️", layout="centered")
apply_global_styles()
render_sidebar_auth()

st.markdown(
    """
    <style>
    /* Keep 2-column card rows and 4-arrow button rows side-by-side on mobile & web */
    [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 0.45rem !important;
    }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        min-width: 0 !important;
        flex: 1 1 0% !important;
    }

    /* Compact arrow buttons so all 4 fit cleanly under narrow mobile cards */
    [data-testid="stHorizontalBlock"] [data-testid="stBaseButton-secondary"] {
        padding: 0.25rem 0.1rem !important;
        min-height: 2rem !important;
        font-size: 0.85rem !important;
    }

    /* Notepad Card Styling */
    .notepad-card {
        background-color: #FFFFFF;
        border: 1px solid #E2D9C8;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 8px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.04);
        min-height: 185px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .card-title {
        margin: 0 0 8px 0;
        font-weight: bold;
        color: #5C4B37;
        font-size: 1.0em;
        line-height: 1.25;
    }
    .card-verse {
        margin: 0;
        font-size: 0.98em;
        font-style: italic;
        line-height: 1.45;
    }

    @media (max-width: 480px) {
        .notepad-card {
            padding: 11px;
            min-height: 200px;
        }
        .card-title {
            font-size: 0.88em;
        }
        .card-verse {
            font-size: 0.86em;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# TRANSLATION DATA & PROFILES
# ==========================================
TRANSLATIONS = {
    "KJV": "KJV.csv",
    "ASV": "ASV.csv",
    "BSB": "BSB.csv",
    "YLT": "YLT.csv",
    "BBE": "BBE.csv",
    "DRC": "DRC.csv",
}

FULL_NAMES = {
    "KJV": "King James Version (KJV)",
    "ASV": "American Standard Version (ASV)",
    "BSB": "Berean Standard Bible (BSB)",
    "YLT": "Young's Literal Translation (YLT)",
    "BBE": "Bible in Basic English (BBE)",
    "DRC": "Douay-Rheims Catholic Bible (DRC)",
}

PROFILES = {
    "KJV": {
        "full": "King James Version (KJV)",
        "style": "Word-for-Word / Formal Equivalence",
        "desc": "The classic English translation known for its poetic rhythm, reverence, and historic influence. Uses traditional pronouns and translates from the Textus Receptus."
    },
    "ASV": {
        "full": "American Standard Version (ASV)",
        "style": "Strict Word-for-Word",
        "desc": "Prized by Bible students for extreme literal accuracy. Famous for rendering God's covenant name as 'Jehovah' throughout the Old Testament."
    },
    "BSB": {
        "full": "Berean Standard Bible (BSB)",
        "style": "Balanced Word-for-Word & Readability",
        "desc": "A clean, modern English translation blending accuracy to the original Hebrew and Greek with smooth phrasing for everyday reading."
    },
    "YLT": {
        "full": "Young's Literal Translation (YLT)",
        "style": "Ultra-Literal (Preserves Original Verb Tenses)",
        "desc": "Translated by Robert Young to mirror exact grammar and verb tenses of original texts, making it a powerful tool for deep word study."
    },
    "BBE": {
        "full": "Bible in Basic English (BBE)",
        "style": "Simple, Clear English (1,000-Word Vocabulary)",
        "desc": "Created using a focused vocabulary of 1,000 basic English words so Scripture is accessible and easy to grasp for readers of all ages."
    },
    "DRC": {
        "full": "Douay-Rheims Catholic Bible (DRC)",
        "style": "Translated from the Latin Vulgate (73 Books)",
        "desc": "The historic English Catholic Bible translated from St. Jerome's Latin Vulgate, including the 7 Deuterocanonical books."
    },
}

def _resolve_data_path(csv_filename):
    local_path = Path(csv_filename)
    if local_path.exists():
        return local_path
    root_path = Path(__file__).resolve().parent.parent / csv_filename
    return root_path if root_path.exists() else local_path

@st.cache_data
def load_bible_data(csv_filename):
    try:
        resolved = _resolve_data_path(csv_filename)
        df = pd.read_csv(resolved)
        df.columns = [col.strip() for col in df.columns]
        return df
    except Exception:
        return None

# Initialize Session State for Active Translations Order
if "active_order" not in st.session_state:
    st.session_state.active_order = ["KJV", "ASV", "BSB"]

# Include translation chosen on Home page when arriving via "Go Deeper"
if "selected_version" in st.session_state and "home_synced_ver" not in st.session_state:
    home_code = st.session_state.selected_version.split(" ")[0]
    if home_code in TRANSLATIONS and home_code not in st.session_state.active_order:
        st.session_state.active_order.insert(0, home_code)
    st.session_state.home_synced_ver = True

# ==========================================
# HEADER
# ==========================================
st.markdown(
    """
    <div class="header-box">
        <h1 style="margin:0;">Verse Versions</h1>
        <p style="margin-top:5px;">Compare and study your favorite verse across multiple translations.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 1. VERSE SEARCH (CLEAN INPUT)
# ==========================================
st.subheader("⚖️ Look Up a Verse")
verse_query = st.text_input(
    "Enter Verse Reference:",
    value="John 3:16",
    placeholder="e.g., John 3:16, Romans 8:28...",
)

# ==========================================
# 2. TRANSLATION CHECKBOXES SELECTOR
# ==========================================
st.write("Select which translations to display:")
chk_cols = st.columns(len(TRANSLATIONS))

if st.session_state.get("sync_checkboxes_from_order", False):
    for code_key in TRANSLATIONS.keys():
        st.session_state[f"chk_{code_key}"] = code_key in st.session_state.active_order
    st.session_state.sync_checkboxes_from_order = False


def toggle_translation(code):
    if st.session_state[f"chk_{code}"]:
        if code not in st.session_state.active_order:
            st.session_state.active_order.append(code)
    else:
        if code in st.session_state.active_order:
            st.session_state.active_order.remove(code)


for idx, code in enumerate(TRANSLATIONS.keys()):
    is_currently_active = code in st.session_state.active_order
    with chk_cols[idx]:
        st.checkbox(
            code,
            value=is_currently_active,
            key=f"chk_{code}",
            on_change=toggle_translation,
            args=(code,),
        )

# ==========================================
# 3. TWO-COLUMN NOTEPAD GRID (WITH CONTROLS)
# ==========================================
active_codes = list(st.session_state.active_order)

if verse_query and active_codes:
    match = re.match(r"^\s*([1-3]?\s*[A-Za-z]+)\s+(\d+):(\d+)\s*$", verse_query)
    if match:
        b_name, c_num, v_num = match.group(1).strip(), int(match.group(2)), int(match.group(3))
        st.write("")

        # Render cards in a 2-column grid on both web and mobile
        for i in range(0, len(active_codes), 2):
            grid_cols = st.columns(2)
            for j in range(2):
                idx = i + j
                if idx < len(active_codes):
                    code = active_codes[idx]
                    csv_file = TRANSLATIONS[code]
                    full_title = FULL_NAMES[code]

                    with grid_cols[j]:
                        df = load_bible_data(csv_file)
                        verse_text = "Verse not found in this translation."
                        formatted_book = b_name.title()
                        verse_ref_inline = f"{formatted_book} {c_num}:{v_num}"

                        # Use lookup_verse_row so Psalm/Psalms names match cleanly
                        # and DRC shifts KJV/ASV Psalm chapters (10–146) automatically
                        matched_row, queried_chap = lookup_verse_row(
                            df, b_name, c_num, v_num, code
                        )
                        if matched_row is not None:
                            t_col = "Text" if "Text" in matched_row.index else "text"
                            verse_text = matched_row[t_col]

                        # Show the DRC Psalm chapter inline if shifted from KJV/ASV
                        if queried_chap != c_num:
                            verse_ref_inline = (
                                f"{formatted_book} {queried_chap}:{v_num} "
                                f"(KJV/ASV {formatted_book} {c_num}:{v_num})"
                            )

                        st.markdown(
                            f"""
                            <div class="notepad-card">
                                <div>
                                    <p class="card-title">{full_title}</p>
                                    <p class="card-verse">
                                        "{verse_text}"
                                        <span style="font-style: italic; font-weight: normal; color: #5C4B37;"> — {verse_ref_inline}</span>
                                    </p>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        # Directional Controls (Left, Right, Up, Down)
                        c_l, c_r, c_u, c_d = st.columns(4)
                        with c_l:
                            if idx > 0 and idx % 2 == 1 and st.button("◀", key=f"left_{code}_{idx}", use_container_width=True, help="Move Left"):
                                active_codes[idx], active_codes[idx - 1] = active_codes[idx - 1], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()
                        with c_r:
                            if idx < len(active_codes) - 1 and idx % 2 == 0 and st.button("▶", key=f"right_{code}_{idx}", use_container_width=True, help="Move Right"):
                                active_codes[idx], active_codes[idx + 1] = active_codes[idx + 1], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()
                        with c_u:
                            if idx >= 2 and st.button("▲", key=f"up_{code}_{idx}", use_container_width=True, help="Move Up"):
                                active_codes[idx], active_codes[idx - 2] = active_codes[idx - 2], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()
                        with c_d:
                            if idx < len(active_codes) - 2 and st.button("▼", key=f"down_{code}_{idx}", use_container_width=True, help="Move Down"):
                                active_codes[idx], active_codes[idx + 2] = active_codes[idx + 2], active_codes[idx]
                                st.session_state.active_order = active_codes
                                st.rerun()

# ==========================================
# 4. PERSONAL STUDY NOTES & EXPANDED THEME TAGS
# ==========================================
# Default theme tag choices shown in the multi-select pills
DEFAULT_TAGS = [
    "Faith", "Grace", "Mercy", "Salvation", "Love", "Prayer", "Righteousness",
    "Truth", "Glory", "Wisdom", "Guidance", "Obedience", "Discipline",
    "Patience", "Humility", "Discernment", "Peace", "Comfort", "Hope", "Joy",
    "Strength", "Courage", "Rest", "Refuge", "Healing", "Provision",
]

# Core session state for tags, notes, and saved entries on this page
if "available_tags" not in st.session_state:
    st.session_state.available_tags = list(DEFAULT_TAGS)
if "selected_tags" not in st.session_state:
    st.session_state.selected_tags = []
if "saved_translation_entries" not in st.session_state:
    st.session_state.saved_translation_entries = []
if "study_notes_area" not in st.session_state:
    st.session_state.study_notes_area = ""

# Shared-style email session state: active email, records keyed by email for
# shared-device re-entry, confirmation toggle, and status message
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "saved_entries_by_email" not in st.session_state:
    st.session_state.saved_entries_by_email = {}
if "confirm_clear_email" not in st.session_state:
    st.session_state.confirm_clear_email = False
if "email_feedback_msg" not in st.session_state:
    st.session_state.email_feedback_msg = ""


def _normalize_email(raw_email: str) -> str:
    # Trim spaces and lowercase so email lookups are consistent
    return (raw_email or "").strip().lower()


def _is_valid_email(email: str) -> bool:
    # Basic check that an email has text before @ and a domain with a dot
    parts = email.split("@")
    return len(parts) == 2 and bool(parts[0]) and "." in parts[1]


def _load_entries_for_email(email: str):
    # Retrieve entries stored under this email (replace with DB query when connected)
    clean_email = _normalize_email(email)
    if not clean_email:
        return []
    return [dict(item) for item in st.session_state.saved_entries_by_email.get(clean_email, [])]


def _save_entry_for_active_email(entry_payload: dict):
    # Save entry to current visit list and store a copy under the active email if set
    st.session_state.saved_translation_entries.insert(0, entry_payload)
    active_email = _normalize_email(st.session_state.user_email)
    if active_email:
        existing = st.session_state.saved_entries_by_email.setdefault(active_email, [])
        existing.insert(0, dict(entry_payload))


def _apply_email_from_input(raw_value: str):
    # Validates and saves email whether the user presses Enter or clicks Save & Stay Updated
    cleaned = _normalize_email(raw_value)
    if not cleaned:
        st.session_state.email_feedback_msg = "Enter an email address to save progress."
        return
    if not _is_valid_email(cleaned):
        st.session_state.email_feedback_msg = "Please enter a valid email address."
        return
    st.session_state.user_email = cleaned
    st.session_state.confirm_clear_email = False
    st.session_state.email_feedback_msg = ""
    restored = _load_entries_for_email(cleaned)
    if restored:
        st.session_state.saved_translation_entries = restored


def _on_inline_email_enter():
    # Callback triggered when the user presses Enter inside the inline email box
    _apply_email_from_input(st.session_state.get("inline_save_email_input", ""))


def _switch_or_clear_email_session():
    # Clears active email and displayed entries on a shared screen while keeping
    # email-keyed entries intact for when that email is entered again later
    st.session_state.user_email = ""
    st.session_state.saved_translation_entries = []
    st.session_state.confirm_clear_email = False
    st.session_state.email_feedback_msg = ""


def _add_custom_tag():
    # Format and add a custom tag to available tags and active selection
    raw_val = st.session_state.get("custom_tag_input", "")
    cleaned_tag = " ".join(raw_val.strip().split()).title()
    if cleaned_tag:
        existing_map = {t.lower(): t for t in st.session_state.available_tags}
        final_tag = existing_map.get(cleaned_tag.lower(), cleaned_tag)
        if final_tag not in st.session_state.available_tags:
            st.session_state.available_tags.append(final_tag)
        if final_tag not in st.session_state.selected_tags:
            st.session_state.selected_tags.append(final_tag)
        st.session_state.custom_tag_input = ""


def _restore_saved_entry(entry_data):
    # Restore saved translation order, checkboxes, note text, and tags into top view
    restored_order = list(entry_data.get("card_order") or TRANSLATIONS.keys())
    st.session_state.active_order = restored_order
    st.session_state.sync_checkboxes_from_order = True
    st.session_state.pending_restore_note = entry_data.get("notes", "")
    st.session_state.pending_restore_tags = list(entry_data.get("tags") or [])
    if "pending_restore_note" in st.session_state:
        st.session_state.study_notes_area = st.session_state.pop("pending_restore_note")
    if "pending_restore_tags" in st.session_state:
        restored_tags = st.session_state.pop("pending_restore_tags")
        existing_map = {t.lower(): t for t in st.session_state.available_tags}
        normalized_tags = []
        for raw_tag in restored_tags:
            cleaned = " ".join(str(raw_tag).strip().split()).title()
            if not cleaned:
                continue
            matched_tag = existing_map.get(cleaned.lower(), cleaned)
            if matched_tag not in st.session_state.available_tags:
                st.session_state.available_tags.append(matched_tag)
                existing_map[matched_tag.lower()] = matched_tag
            if matched_tag not in normalized_tags:
                normalized_tags.append(matched_tag)
        st.session_state.selected_tags = normalized_tags
        st.session_state.note_theme_pills = list(normalized_tags)


# Divider and heading above Personal Study Notes
st.markdown("---")
st.subheader("📝 Personal Study Notes")
st.write(f"Jot down your thoughts and takeaways for **{verse_query}**:")

# Notes text area for the selected verse
user_notes = st.text_area(
    "Study Notes:",
    placeholder="Type your personal insights or observations here...",
    label_visibility="collapsed",
    key="study_notes_area",
)

# Multi-select theme pills synced with selected_tags
valid_defaults = [t for t in st.session_state.selected_tags if t in st.session_state.available_tags]
if "note_theme_pills" not in st.session_state:
    st.session_state.note_theme_pills = list(valid_defaults)
selected_themes = st.pills(
    "Tag Note Theme:",
    st.session_state.available_tags,
    selection_mode="multi",
    key="note_theme_pills",
)
st.session_state.selected_tags = list(selected_themes) if selected_themes else []

# Custom tag input and Add Tag button
st.text_input(
    "Add a tag name:",
    placeholder="Type a tag name and press Enter or click Add Tag",
    key="custom_tag_input",
    on_change=_add_custom_tag,
)
st.button("Add Tag", key="add_tag_btn", use_container_width=True, on_click=_add_custom_tag)

# Line bar between Add Tag and the save button (no comma after Notes)
st.markdown("---")
if st.button("Save Verse Layout, Notes & Tags", key="save_verse_layout_notes_tags_btn", use_container_width=True):
    if user_notes.strip():
        tags_list = list(st.session_state.selected_tags)
        layout_snapshot = list(active_codes)
        entry = {
            "verse": verse_query.strip(),
            "notes": user_notes.strip(),
            "tags": tags_list,
            "card_order": layout_snapshot,
        }
        _save_entry_for_active_email(entry)
        st.caption("Saved for this visit.")
    else:
        st.warning("Please add some notes before saving.")

active_email = _normalize_email(st.session_state.user_email)

if not active_email:
    # Shown only when no email is entered yet: session notice, unlabelled email box (Enter works),
    # submit button, and non-underlined Privacy Policy link pointing to /privacy
    st.caption(
        "**Saved for this visit only.** Verse layout, notes, and tags reset if you refresh or "
        "close the tab. Enter your email to save your progress and get notified when new features launch."
    )
    st.text_input(
        "Email address",
        placeholder="you@example.com",
        label_visibility="collapsed",
        key="inline_save_email_input",
        on_change=_on_inline_email_enter,
    )
    if st.session_state.email_feedback_msg:
        st.caption(st.session_state.email_feedback_msg)
    if st.button("Save & Stay Updated", key="inline_save_email_btn", use_container_width=True):
        _apply_email_from_input(st.session_state.get("inline_save_email_input", ""))
        st.rerun()
    st.markdown(
        '<div style="margin-top: 0.25rem; font-size: 0.85rem;">'
        '<a href="/privacy" target="_self" style="text-decoration: none; color: inherit;">'
        "🔒 Privacy Policy</a></div>",
        unsafe_allow_html=True,
    )
else:
    # Once an email is entered, hide the session-only notice and Privacy Policy link;
    # show active email status and Change / Sign Out with high-contrast white text
    st.markdown(
        """
        <style>
        .stButton > button[kind="primary"] {
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    col_status, col_change = st.columns([3, 1])
    with col_status:
        st.caption(f"Saved under **{active_email}** for this session.")
    with col_change:
        if st.button("Switch / Sign Out", key="change_email_btn", type="primary", use_container_width=True):
            st.session_state.confirm_clear_email = True

    # Shared-device warning before clearing active session data
    if st.session_state.confirm_clear_email:
        st.warning(
            "Switching or signing out removes the active email and clears saved items "
            "shown on this screen so someone else on a shared device won't see them. "
            "Once database saving is connected, entering this email again will bring your "
            "saved data back."
        )
        c_yes, c_no = st.columns(2)
        with c_yes:
            if st.button("Clear & Switch", key="confirm_clear_email_yes", type="primary", use_container_width=True):
                _switch_or_clear_email_session()
                st.rerun()
        with c_no:
            if st.button("Cancel", key="confirm_clear_email_no", use_container_width=True):
                st.session_state.confirm_clear_email = False
                st.rerun()

# Render saved verse version entries (no extra divider bar added above this block)
if st.session_state.saved_translation_entries:
    st.markdown("---")
    st.markdown("### 📌 Your Saved Verse Versions")
    pill_style = (
        "display:inline-block; background-color:#EFE9DC; color:#3B3228; "
        "border:1px solid #D6CBB7; border-radius:999px; padding:2px 10px; "
        "font-size:0.82rem; font-weight:500; margin:2px 4px 2px 0;"
    )
    for idx_entry, item in enumerate(st.session_state.saved_translation_entries):
        if idx_entry > 0:
            st.markdown("---")
        order_list = item["card_order"] if item["card_order"] else list(TRANSLATIONS.keys())
        order_display = " → ".join(order_list)
        st.markdown(f"**{item['verse']}** `{order_display}`")
        st.write(item["notes"])
        if item["tags"]:
            pills_html = "".join(f'<span style="{pill_style}">{tag_name}</span>' for tag_name in item["tags"])
            st.markdown(f"<div>{pills_html}</div>", unsafe_allow_html=True)
        st.write("")
        with st.expander("↩ Load This Card Layout", expanded=False):
            saved_match = re.match(r"^\s*([1-3]?\s*[A-Za-z]+)\s+(\d+):(\d+)\s*$", item["verse"])
            for card_idx, code_key in enumerate(order_list):
                if code_key not in TRANSLATIONS:
                    continue
                full_ver_title = FULL_NAMES[code_key]
                card_verse_text = "Verse not found in this translation."
                card_ref_inline = item["verse"]
                if saved_match:
                    sb_name = saved_match.group(1).strip()
                    sc_num = int(saved_match.group(2))
                    sv_num = int(saved_match.group(3))
                    s_df = load_bible_data(TRANSLATIONS[code_key])
                    s_row, s_chap = lookup_verse_row(s_df, sb_name, sc_num, sv_num, code_key)
                    if s_row is not None:
                        st_col = "Text" if "Text" in s_row.index else "text"
                        card_verse_text = s_row[st_col]
                        fmt_book = sb_name.title()
                        card_ref_inline = f"{fmt_book} {s_chap}:{sv_num}"
                        if s_chap != sc_num:
                            card_ref_inline = (
                                f"{fmt_book} {s_chap}:{sv_num} "
                                f"(KJV/ASV {fmt_book} {sc_num}:{sv_num})"
                            )
                st.markdown(
                    f"""
                    <div class="notepad-card">
                        <div>
                            <p class="card-title">{full_ver_title}</p>
                            <p class="card-verse">
                                "{card_verse_text}"
                                <span style="font-style: italic; font-weight: normal; color: #5C4B37;"> — {card_ref_inline}</span>
                            </p>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            st.button(
                "Apply This Card Order to Top Grid",
                key=f"apply_layout_{idx_entry}",
                on_click=_restore_saved_entry,
                args=(item,),
            )

# ==========================================
# 5. PAGE NAVIGATION FOOTER
# ==========================================
# Note: Separate bottom navigation block so returning to Home stays independent of study notes.
st.markdown("---")
if st.button("← Back to Home", use_container_width=True):
    st.switch_page("pages/home.py")

import re
from pathlib import Path
import pandas as pd
import streamlit as st
from styles import apply_global_styles
from auth_helper import render_sidebar_auth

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
                        if df is not None and not df.empty:
                            b_col = "Book" if "Book" in df.columns else "book"
                            c_col = "Chapter" if "Chapter" in df.columns else "chapter"
                            v_col = "Verse" if "Verse" in df.columns else "verse"
                            t_col = "Text" if "Text" in df.columns else "text"

                            hit = df[
                                (df[b_col].astype(str).str.lower() == b_name.lower()) &
                                (df[c_col].astype(int) == c_num) &
                                (df[v_col].astype(int) == v_num)
                            ]
                            if not hit.empty:
                                verse_text = hit.iloc[0][t_col]

                        st.markdown(
                            f"""
                            <div class="notepad-card">
                                <div>
                                    <p class="card-title">{full_title}</p>
                                    <p class="card-verse">"{verse_text}"</p>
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
        DEFAULT_TAGS = [
            "Faith", "Grace", "Mercy", "Salvation", "Love",
            "Prayer", "Righteousness", "Truth", "Glory",
            "Wisdom", "Guidance", "Obedience", "Discipline",
            "Patience", "Humility", "Discernment",
            "Peace", "Comfort", "Hope", "Joy",
            "Strength", "Courage", "Rest", "Refuge",
            "Healing", "Provision",
        ]

        if "available_tags" not in st.session_state:
            st.session_state.available_tags = list(DEFAULT_TAGS)
        if "selected_tags" not in st.session_state:
            st.session_state.selected_tags = []
        if "saved_translation_entries" not in st.session_state:
            st.session_state.saved_translation_entries = []

        st.markdown("---")
        st.subheader("📝 Personal Study Notes")
        st.write(f"Jot down your thoughts and takeaways for **{verse_query}**:")

        user_notes = st.text_area(
            "Study Notes:",
            placeholder="Type your personal insights or observations here...",
            label_visibility="collapsed",
        )

        selected_themes = st.pills(
            "Tag Note Theme:",
            st.session_state.available_tags,
            default=st.session_state.selected_tags,
            selection_mode="multi",
            key="note_theme_pills",
        )
        st.session_state.selected_tags = list(selected_themes) if selected_themes else []

        new_tag_input = st.text_input(
            "Add a tag name:",
            placeholder="Type a custom tag and click Add Tag...",
            key="custom_tag_input",
        )
        if st.button("Add Tag", key="add_tag_btn", use_container_width=True):
            cleaned_tag = " ".join(new_tag_input.strip().split()).title()
            if cleaned_tag:
                existing_map = {t.lower(): t for t in st.session_state.available_tags}
                final_tag = existing_map.get(cleaned_tag.lower(), cleaned_tag)
                if final_tag not in st.session_state.available_tags:
                    st.session_state.available_tags.append(final_tag)
                if final_tag not in st.session_state.selected_tags:
                    st.session_state.selected_tags.append(final_tag)
                st.rerun()

        custom_tags = [t for t in st.session_state.available_tags if t not in DEFAULT_TAGS]
        if custom_tags:
            st.caption("Custom tags (click × to remove):")
            for tag_idx, custom_tag in enumerate(custom_tags):
                pill_col, del_col = st.columns([5, 1])
                with pill_col:
                    st.markdown(
                        f"<span style='display:inline-block;padding:4px 12px;border-radius:999px;"
                        f"background-color:#F3ECE0;border:1px solid #D8CBB5;color:#4A3B2C;font-size:0.9rem;'>"
                        f"{custom_tag}</span>",
                        unsafe_allow_html=True,
                    )
                with del_col:
                    if st.button("×", key=f"del_tag_{tag_idx}_{custom_tag}", help=f"Remove {custom_tag}"):
                        st.session_state.available_tags = [
                            t for t in st.session_state.available_tags if t != custom_tag
                        ]
                        st.session_state.selected_tags = [
                            t for t in st.session_state.selected_tags if t != custom_tag
                        ]
                        st.session_state.note_theme_pills = list(st.session_state.selected_tags)
                        st.rerun()

        if st.button("💾 Save Verse & Notes", use_container_width=True):
            if user_notes.strip():
                tags_list = list(st.session_state.selected_tags)
                themes_str = ", ".join(tags_list) if tags_list else "None"
                layout_snapshot = list(active_codes)

                entry = {
                    "verse": verse_query.strip(),
                    "notes": user_notes.strip(),
                    "tags": tags_list,
                    "card_order": layout_snapshot,
                }
                st.session_state.saved_translation_entries.insert(0, entry)
                st.success(
                    f"Saved {verse_query} with tags [{themes_str}] and layout ({' → '.join(layout_snapshot)}) for this session."
                )
            else:
                st.warning("Please add some notes before saving.")

        if st.session_state.saved_translation_entries:
            st.markdown("### 📌 Saved Notes, Tags & Layouts")
            for idx_entry, item in enumerate(st.session_state.saved_translation_entries):
                tags_display = ", ".join(item["tags"]) if item["tags"] else "None"
                order_display = " → ".join(item["card_order"]) if item["card_order"] else "Default"
                st.markdown(f"**{item['verse']}** — *Layout:* `{order_display}`")
                st.write(item["notes"])
                st.caption(f"Tags: {tags_display}")
                if st.button("↩ Load This Card Layout", key=f"restore_layout_{idx_entry}"):
                    st.session_state.active_order = list(item["card_order"])
                    for code_key in TRANSLATIONS.keys():
                        st.session_state[f"chk_{code_key}"] = code_key in item["card_order"]
                    st.rerun()
                st.markdown("---")

# ==========================================
# 5. PAGE NAVIGATION FOOTER
# ==========================================
# Note: Separate bottom navigation block so returning to Home stays independent of study notes.
st.markdown("---")
if st.button("← Back to Home", use_container_width=True):
    st.switch_page("pages/home.py")

import re

# ==========================================
# CENTRALIZED SITE BRANDING & ANCHOR CONFIG
# ==========================================
# Update APP_NAME and taglines in this one place to reflect across pages
# that import from site_config.py.
APP_NAME = "Mel's Goods"
APP_TAGLINE = "Study, Play, Grow in the Word. Shop the Goods."
APP_FOOTER_TAGLINE = "Daily Tools, Games, and Study for the Word. Goods for Your Walk."


def name_to_anchor(text: str) -> str:
    """Converts heading text into a clean HTML anchor ID (e.g., 'Mel's Bible Apps' -> '#mel-s-bible-apps')."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return f"#{slug}"

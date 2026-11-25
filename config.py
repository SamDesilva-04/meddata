"""Brand tokens and runtime settings for MHL MEDDATA."""
import os
try:
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass

VERSION     = "1.1.0"

APP_NAME    = "MHL MEDDATA"
ORG_NAME    = "Micro Health Laboratories"
TAGLINE     = "Precision you can trust. Diagnostics that make a difference."
DISCLAIMER  = "AI-assisted summary for information only. It does not replace advice from a qualified clinician."

# Official MHL contact details (source: microhealthcare.com)
MHL_WEBSITE       = "https://microhealthcare.com"
MHL_PHONE         = "+974 5571 6793"
MHL_EMAIL         = "info@microhealthcare.com"
MHL_HQ_ADDRESS    = "Al Darwish Building, C Ring Road, New Salata, Doha, Qatar"
MHL_LOCATIONS     = "Doha, Qatar  ·  Kozhikode, Kerala  ·  Dubai, UAE"
MHL_ACCREDITATIONS = ["CAP Accredited", "JCI (USA) Accredited"]

BRAND = {
    "ink": "#0B2A43",
    "ink_soft": "#3B5568",
    "teal": "#0E8F8B",
    "teal_dark": "#0A6E6B",
    "aqua": "#8FE0D6",
    "mist": "#EAF4F4",
    "paper": "#F6F9FA",
    "line": "#D9E5E8",
}
STATE = {
    "normal":     {"color": "#1E9E6A", "icon": "●", "label": "Normal"},
    "borderline": {"color": "#D99A0B", "icon": "▲", "label": "Borderline"},
    "abnormal":   {"color": "#E4572E", "icon": "◆", "label": "Abnormal"},
    "critical":   {"color": "#B3203A", "icon": "✖", "label": "Critical"},
    "unknown":    {"color": "#8A9BA8", "icon": "○", "label": "No range"},
}
RISK = {"LOW": "#1E9E6A", "MEDIUM": "#D99A0B", "HIGH": "#E4572E"}
SERIES = ["#0E8F8B", "#2E6FD8", "#E4572E", "#8A5CC2", "#D99A0B", "#5B7083"]

# Groq (free tier, OpenAI-compatible)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

ROLES = ("patient", "clinician", "admin", "family")
DEMO_SEED = os.getenv("DEMO_SEED", "1") == "1"

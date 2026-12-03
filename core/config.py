"""Central configuration: loads .env once and exposes shared credentials."""
import os
from dotenv import load_dotenv

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH = os.getenv("TWILIO_AUTH_TOKEN")

SARVAM_API_BASE = "https://api.sarvam.ai"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


def sarvam_headers(json_content=False):
    """Auth headers for Sarvam AI endpoints."""
    headers = {"api-subscription-key": SARVAM_API_KEY}
    if json_content:
        headers["Content-Type"] = "application/json"
    return headers

import base64
import logging
import os
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")

def synthesize_speech(text, language_code="ta-IN"): # Defaulted to Hindi for Sahay
    url = "https://api.sarvam.ai/text-to-speech"
    
    payload = {
        "inputs": [text],
        "target_language_code": language_code,
        "speaker": "abhilash", 
        "model": "bulbul:v2"
    }
    
    headers = {
        "Content-Type": "application/json", 
        "api-subscription-key": SARVAM_API_KEY
    }

    if not SARVAM_API_KEY:
        logger.error("SARVAM_API_KEY not found in .env")
        return None

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        if response.status_code != 200:
            logger.error("Sarvam TTS failed with status %d: %s", response.status_code, response.text)
            return None

        result = response.json()
        logger.debug("Sarvam TTS response: %s", result)

        # Sarvam Bulbul:v2 returns 'audio_codes' which is a list of base64 strings;
        # older responses may use 'audios' or 'audio'
        audio_base64 = (
            next(iter(result.get('audio_codes') or []), None)
            or next(iter(result.get('audios') or []), None)
            or result.get('audio')
        )

        if audio_base64:
            # 1. Decode the base64 string into actual audio bytes
            audio_bytes = base64.b64decode(audio_base64)
            
            # 2. Save it as a wav file for the browser to play
            output_path = os.path.join("temp_audio", "output.wav")
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            
            return output_path
        else:
            logger.error("Sarvam TTS response has no audio data: %s", result)
            return None

    except Exception:
        logger.exception("Sarvam TTS request failed")
        return None

if __name__ == "__main__":
    # Quick Test
    path = synthesize_speech("Namaste, main Sahay AI hoon.")
    print(f"Audio saved at: {path}")
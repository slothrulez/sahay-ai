import requests
import base64

from core.config import SARVAM_API_BASE, sarvam_headers
from core.audio_utils import save_audio_bytes

def synthesize_speech(text, language_code="ta-IN"): # Defaulted to Hindi for Sahay
    url = f"{SARVAM_API_BASE}/text-to-speech"
    
    payload = {
        "inputs": [text],
        "target_language_code": language_code,
        "speaker": "abhilash", 
        "model": "bulbul:v2"
    }
    
    headers = sarvam_headers(json_content=True)

    try:
        response = requests.post(url, json=payload, headers=headers)
        result = response.json()

        # --- DEBUGGING LAYER ---
        # print(f"DEBUG: Sarvam TTS Response: {result}")

        # Sarvam Bulbul:v2 returns 'audio_codes' which is a list of base64 strings
        audio_base64 = result.get('audio_codes', [None])[0]

        if not audio_base64:
            # Fallback check for older 'audios' key or 'audio' key
            audio_base64 = result.get('audios', [None])[0] or result.get('audio')

        if audio_base64:
            # Decode the base64 string and save it as a wav file for the browser to play
            audio_bytes = base64.b64decode(audio_base64)
            return save_audio_bytes(audio_bytes, "output.wav")
        else:
            print(f"TTS Error: No audio data in response. Full response: {result}")
            return None

    except Exception as e:
        print(f"TTS Pipeline Error: {str(e)}")
        return None

if __name__ == "__main__":
    # Quick Test
    path = synthesize_speech("Namaste, main Sahay AI hoon.")
    print(f"Audio saved at: {path}")
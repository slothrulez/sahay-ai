import logging
import os
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Get your API key from the .env file
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")

def transcribe_audio(file_path):
    """
    Sends audio to Sarvam AI and extracts the transcript.
    Returns the transcript string, or None if transcription failed.
    """
    url = "https://api.sarvam.ai/speech-to-text"

    if not SARVAM_API_KEY:
        logger.error("SARVAM_API_KEY not found in .env")
        return None

    headers = {
        "api-subscription-key": SARVAM_API_KEY
    }

    # Opening the file in binary mode
    try:
        with open(file_path, 'rb') as audio_file:
            files = {
                'file': (os.path.basename(file_path), audio_file, 'audio/wav')
            }
            # Add the language code (defaulting to Malayalam for Sahay)
            data = {
                'language_code': 'ml-IN',
                'model': 'saaras:v3'
            }

            response = requests.post(url, headers=headers, files=files, data=data, timeout=60)

            if response.status_code != 200:
                logger.error("Sarvam STT failed with status %d: %s", response.status_code, response.text)
                return None

            result = response.json()
            logger.debug("Sarvam raw response: %s", result)

            transcript = result.get('transcript') or result.get('text')
            if not transcript:
                logger.error("Sarvam STT response has no transcript: %s", result)
                return None

            return transcript

    except Exception:
        logger.exception("Sarvam STT request failed for %s", file_path)
        return None

if __name__ == "__main__":
    # Quick local test
    print(transcribe_audio("temp_audio/web_input.wav"))
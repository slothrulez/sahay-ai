import base64
import os
from unittest.mock import MagicMock, patch

import pytest

from core import tts_engine

AUDIO_BYTES = b"RIFF-fake-wav-data"
AUDIO_B64 = base64.b64encode(AUDIO_BYTES).decode()


@pytest.fixture(autouse=True)
def work_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    os.makedirs("temp_audio")
    return tmp_path


def make_response(json_data):
    resp = MagicMock()
    resp.json.return_value = json_data
    return resp


class TestSynthesizeSpeech:
    @patch("core.tts_engine.requests.post")
    def test_audio_codes_response(self, mock_post):
        mock_post.return_value = make_response({"audio_codes": [AUDIO_B64]})

        path = tts_engine.synthesize_speech("Namaste")

        assert path == os.path.join("temp_audio", "output.wav")
        with open(path, "rb") as f:
            assert f.read() == AUDIO_BYTES

    @patch("core.tts_engine.requests.post")
    def test_audios_fallback_key(self, mock_post):
        mock_post.return_value = make_response({"audios": [AUDIO_B64]})

        path = tts_engine.synthesize_speech("Namaste")

        assert path is not None
        with open(path, "rb") as f:
            assert f.read() == AUDIO_BYTES

    @patch("core.tts_engine.requests.post")
    def test_audio_fallback_key(self, mock_post):
        mock_post.return_value = make_response({"audio": AUDIO_B64})

        path = tts_engine.synthesize_speech("Namaste")

        assert path is not None
        with open(path, "rb") as f:
            assert f.read() == AUDIO_BYTES

    @patch("core.tts_engine.requests.post")
    def test_no_audio_in_response(self, mock_post):
        mock_post.return_value = make_response({"request_id": "abc"})

        assert tts_engine.synthesize_speech("Namaste") is None

    @patch("core.tts_engine.requests.post")
    def test_network_error_returns_none(self, mock_post):
        mock_post.side_effect = ConnectionError("network down")

        assert tts_engine.synthesize_speech("Namaste") is None

    @patch("core.tts_engine.requests.post")
    def test_request_payload(self, mock_post):
        mock_post.return_value = make_response({"audio_codes": [AUDIO_B64]})

        tts_engine.synthesize_speech("Vanakkam", language_code="hi-IN")

        payload = mock_post.call_args.kwargs["json"]
        assert payload == {
            "inputs": ["Vanakkam"],
            "target_language_code": "hi-IN",
            "speaker": "abhilash",
            "model": "bulbul:v2",
        }

    @patch("core.tts_engine.requests.post")
    def test_default_language_code(self, mock_post):
        mock_post.return_value = make_response({"audio_codes": [AUDIO_B64]})

        tts_engine.synthesize_speech("Namaste")

        payload = mock_post.call_args.kwargs["json"]
        assert payload["target_language_code"] == "ta-IN"

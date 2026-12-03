from unittest.mock import MagicMock, patch

import pytest

from core import stt_engine


@pytest.fixture
def audio_file(tmp_path):
    path = tmp_path / "input.wav"
    path.write_bytes(b"fake-audio-bytes")
    return str(path)


def make_response(status_code, json_data):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    return resp


class TestTranscribeAudio:
    def test_missing_api_key(self, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", None)

        result = stt_engine.transcribe_audio(audio_file)

        assert result == "Error: SARVAM_API_KEY not found in .env"

    @patch("core.stt_engine.requests.post")
    def test_successful_transcription(self, mock_post, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")
        mock_post.return_value = make_response(200, {"transcript": "namaskaram"})

        assert stt_engine.transcribe_audio(audio_file) == "namaskaram"

    @patch("core.stt_engine.requests.post")
    def test_falls_back_to_text_key(self, mock_post, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")
        mock_post.return_value = make_response(200, {"text": "vanakkam"})

        assert stt_engine.transcribe_audio(audio_file) == "vanakkam"

    @patch("core.stt_engine.requests.post")
    def test_missing_transcript_key(self, mock_post, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")
        mock_post.return_value = make_response(200, {"request_id": "abc"})

        result = stt_engine.transcribe_audio(audio_file)

        assert result == "Error: Response received but no transcript key found."

    @patch("core.stt_engine.requests.post")
    def test_api_error_status(self, mock_post, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")
        mock_post.return_value = make_response(403, {"error": "Invalid key"})

        assert stt_engine.transcribe_audio(audio_file) == "Error 403: Invalid key"

    @patch("core.stt_engine.requests.post")
    def test_api_error_without_error_key(self, mock_post, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")
        mock_post.return_value = make_response(500, {})

        assert stt_engine.transcribe_audio(audio_file) == "Error 500: Unknown Error"

    def test_missing_file(self, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")

        result = stt_engine.transcribe_audio("nonexistent/path.wav")

        assert result.startswith("Pipeline Connection Error:")

    @patch("core.stt_engine.requests.post")
    def test_request_payload(self, mock_post, audio_file, monkeypatch):
        monkeypatch.setattr(stt_engine, "SARVAM_API_KEY", "test-key")
        mock_post.return_value = make_response(200, {"transcript": "ok"})

        stt_engine.transcribe_audio(audio_file)

        kwargs = mock_post.call_args.kwargs
        assert kwargs["headers"] == {"api-subscription-key": "test-key"}
        assert kwargs["data"] == {"language_code": "ml-IN", "model": "saaras:v3"}
        assert kwargs["files"]["file"][0] == "input.wav"

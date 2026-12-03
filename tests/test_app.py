import os
from unittest.mock import MagicMock, patch

import pytest

import app as app_module


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as client:
        yield client


class TestVoiceEntry:
    def test_returns_greeting_and_record(self, client):
        res = client.post("/voice")
        body = res.get_data(as_text=True)

        assert res.status_code == 200
        assert "<Say" in body
        assert "Namaste" in body
        assert "<Record" in body
        assert 'action="/process-voice"' in body


class TestTelephonyPipeline:
    def test_missing_recording_url(self, client):
        res = client.post("/process-voice", data={})
        body = res.get_data(as_text=True)

        assert "Audio not detected." in body

    @patch("app.requests.get")
    @patch("app.time.sleep")
    def test_download_auth_failure(self, mock_sleep, mock_get, client):
        mock_get.return_value = MagicMock(status_code=401)

        res = client.post(
            "/process-voice",
            data={"RecordingUrl": "https://api.twilio.com/rec/RE123"},
        )

        assert "Cloud authentication failed." in res.get_data(as_text=True)
        assert mock_get.call_args.args[0].endswith(".wav")

    @patch("app.transcribe_audio")
    @patch("app.condition_audio")
    @patch("app.requests.get")
    @patch("app.time.sleep")
    def test_transcription_error_says_apology(
        self, mock_sleep, mock_get, mock_condition, mock_transcribe, client
    ):
        mock_get.return_value = MagicMock(status_code=200, content=b"audio")
        mock_condition.return_value = "clean.wav"
        mock_transcribe.return_value = "Error 403: Invalid key"

        res = client.post(
            "/process-voice",
            data={"RecordingUrl": "https://api.twilio.com/rec/RE123.wav"},
        )

        assert "Maaf kijiye, awaaz samajh nahi aayi." in res.get_data(as_text=True)

    @patch("app.synthesize_speech")
    @patch("app.simplify_query")
    @patch("app.transcribe_audio")
    @patch("app.condition_audio")
    @patch("app.requests.get")
    @patch("app.time.sleep")
    def test_full_pipeline_success(
        self,
        mock_sleep,
        mock_get,
        mock_condition,
        mock_transcribe,
        mock_simplify,
        mock_synthesize,
        client,
    ):
        mock_get.return_value = MagicMock(status_code=200, content=b"audio")
        mock_condition.return_value = "clean.wav"
        mock_transcribe.return_value = "What is water?"
        mock_simplify.return_value = "Water is H2O."
        out_file = os.path.join("temp_audio", "tts_test_output.wav")
        with open(out_file, "wb") as f:
            f.write(b"tts-audio")
        mock_synthesize.return_value = out_file

        res = client.post(
            "/process-voice",
            data={"RecordingUrl": "https://api.twilio.com/rec/RE123.wav"},
        )
        body = res.get_data(as_text=True)

        assert "Jawaab suniye." in body
        assert "<Play" in body
        assert "/static/telephony_output.wav" in body
        mock_simplify.assert_called_once_with("What is water?")
        mock_synthesize.assert_called_once_with("Water is H2O.")
        assert os.path.exists(os.path.join("static", "telephony_output.wav"))

    @patch("app.requests.get")
    @patch("app.time.sleep")
    def test_unhandled_exception_says_system_error(self, mock_sleep, mock_get, client):
        mock_get.side_effect = RuntimeError("boom")

        res = client.post(
            "/process-voice",
            data={"RecordingUrl": "https://api.twilio.com/rec/RE123.wav"},
        )

        assert "System error." in res.get_data(as_text=True)


class TestConditionAudio:
    @patch("app.AudioSegment")
    def test_conditions_to_16khz_mono(self, mock_audio_segment):
        mock_audio = MagicMock()
        mock_audio_segment.from_file.return_value = mock_audio
        mock_audio.set_frame_rate.return_value = mock_audio
        mock_audio.set_channels.return_value = mock_audio
        mock_audio.set_sample_width.return_value = mock_audio

        result = app_module.condition_audio("raw.wav")

        assert result == os.path.join("temp_audio", "conditioned_telephony.wav")
        mock_audio.set_frame_rate.assert_called_once_with(16000)
        mock_audio.set_channels.assert_called_once_with(1)
        mock_audio.set_sample_width.assert_called_once_with(2)
        mock_audio.export.assert_called_once_with(result, format="wav")

    @patch("app.AudioSegment")
    def test_dsp_error_returns_input_path(self, mock_audio_segment):
        mock_audio_segment.from_file.side_effect = RuntimeError("ffmpeg missing")

        assert app_module.condition_audio("raw.wav") == "raw.wav"


class TestServeStatic:
    def test_serves_file_with_ngrok_header(self):
        os.makedirs("static", exist_ok=True)
        with open(os.path.join("static", "sample_test_asset.txt"), "w") as f:
            f.write("hello")
        try:
            with app_module.app.test_request_context():
                res = app_module.serve_static("sample_test_asset.txt")
                res.direct_passthrough = False

                assert res.status_code == 200
                assert res.headers["ngrok-skip-browser-warning"] == "true"
                assert res.get_data() == b"hello"
        finally:
            os.remove(os.path.join("static", "sample_test_asset.txt"))

    def test_missing_file_returns_404(self):
        with app_module.app.test_request_context():
            body, status = app_module.serve_static("no_such_file.txt")

            assert status == 404

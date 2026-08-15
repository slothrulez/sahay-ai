from unittest.mock import MagicMock, patch

from core import reasoning


def make_response(json_data):
    resp = MagicMock()
    resp.json.return_value = json_data
    return resp


MODELS_RESPONSE = {
    "models": [
        {
            "name": "models/gemini-2.5-pro",
            "supportedGenerationMethods": ["generateContent"],
        },
        {
            "name": "models/gemini-2.5-flash",
            "supportedGenerationMethods": ["generateContent"],
        },
        {
            "name": "models/embedding-001",
            "supportedGenerationMethods": ["embedContent"],
        },
    ]
}

GENERATION_RESPONSE = {
    "candidates": [
        {"content": {"parts": [{"text": "Simple answer."}]}}
    ]
}


class TestSimplifyQuery:
    @patch("core.reasoning.requests.post")
    @patch("core.reasoning.requests.get")
    def test_returns_generated_text(self, mock_get, mock_post):
        mock_get.return_value = make_response(MODELS_RESPONSE)
        mock_post.return_value = make_response(GENERATION_RESPONSE)

        assert reasoning.simplify_query("What is water?") == "Simple answer."

    @patch("core.reasoning.requests.post")
    @patch("core.reasoning.requests.get")
    def test_prefers_flash_model(self, mock_get, mock_post):
        mock_get.return_value = make_response(MODELS_RESPONSE)
        mock_post.return_value = make_response(GENERATION_RESPONSE)

        reasoning.simplify_query("question")

        url = mock_post.call_args.args[0]
        assert "models/gemini-2.5-flash:generateContent" in url

    @patch("core.reasoning.requests.post")
    @patch("core.reasoning.requests.get")
    def test_falls_back_to_first_model_without_flash(self, mock_get, mock_post):
        models = {
            "models": [
                {
                    "name": "models/gemini-2.5-pro",
                    "supportedGenerationMethods": ["generateContent"],
                }
            ]
        }
        mock_get.return_value = make_response(models)
        mock_post.return_value = make_response(GENERATION_RESPONSE)

        reasoning.simplify_query("question")

        url = mock_post.call_args.args[0]
        assert "models/gemini-2.5-pro:generateContent" in url

    @patch("core.reasoning.requests.get")
    def test_no_models_available(self, mock_get):
        mock_get.return_value = make_response({"models": []})

        assert reasoning.simplify_query("q") == "Technical error: No models available."

    @patch("core.reasoning.requests.get")
    def test_no_generate_content_models(self, mock_get):
        models = {
            "models": [
                {
                    "name": "models/embedding-001",
                    "supportedGenerationMethods": ["embedContent"],
                }
            ]
        }
        mock_get.return_value = make_response(models)

        assert reasoning.simplify_query("q") == "Technical error: No models available."

    @patch("core.reasoning.requests.post")
    @patch("core.reasoning.requests.get")
    def test_generation_failure_returns_apology(self, mock_get, mock_post):
        mock_get.return_value = make_response(MODELS_RESPONSE)
        mock_post.return_value = make_response({"error": {"message": "quota"}})

        assert reasoning.simplify_query("q") == "Maaf kijiye, system me thodi deri hai."

    @patch("core.reasoning.requests.get")
    def test_network_error_returns_offline(self, mock_get):
        mock_get.side_effect = ConnectionError("network down")

        assert reasoning.simplify_query("q") == "Reasoning system offline."

    @patch("core.reasoning.requests.post")
    @patch("core.reasoning.requests.get")
    def test_prompt_includes_user_text(self, mock_get, mock_post):
        mock_get.return_value = make_response(MODELS_RESPONSE)
        mock_post.return_value = make_response(GENERATION_RESPONSE)

        reasoning.simplify_query("How do crops grow?")

        payload = mock_post.call_args.kwargs["json"]
        prompt = payload["contents"][0]["parts"][0]["text"]
        assert "How do crops grow?" in prompt

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, text=""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON body")
        return self._json_data


class TestAiGateway(unittest.TestCase):
    def test_default_model_is_gpt_oss_20b_when_not_configured(self):
        from eduplay.core.ai_service import AIService
        from eduplay.core.settings_manager import SettingsManager

        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(SettingsManager, "_get_settings_directory", return_value=Path(tmp)):
                manager = SettingsManager()
                manager.set("ai_settings.groq_model", "")
                with patch.dict(os.environ, {"GROQ_MODEL": ""}, clear=False):
                    service = AIService(settings_manager=manager)
                self.assertEqual(service.default_model, "openai/gpt-oss-20b")

    def test_check_ready_fast_uses_server_config(self):
        from eduplay.core.ai_service import AIService
        from eduplay.core.settings_manager import SettingsManager

        with tempfile.TemporaryDirectory() as tmp:
            settings_dir = Path(tmp)
            with patch.object(SettingsManager, "_get_settings_directory", return_value=settings_dir):
                manager = SettingsManager()
                manager.set("ai_settings.server_base_url", "https://site--eduplay-ai--sx2zlgv27rbh.code.run/openai/v1")

                service = AIService(settings_manager=manager)

                self.assertTrue(service.check_ready_fast())

    def test_setup_ai_does_not_block_on_server_wakeup(self):
        from eduplay.core.ai_service import AIService
        from eduplay.core.settings_manager import SettingsManager

        with tempfile.TemporaryDirectory() as tmp:
            settings_dir = Path(tmp)
            with patch.object(SettingsManager, "_get_settings_directory", return_value=settings_dir):
                manager = SettingsManager()
                manager.set("ai_settings.server_base_url", "https://site--eduplay-ai--sx2zlgv27rbh.code.run/openai/v1")
                service = AIService(settings_manager=manager)

                with patch("eduplay.core.ai_service.requests.post") as mocked_post:
                    self.assertTrue(service.setup_ai())
                    mocked_post.assert_not_called()

    def test_chat_messages_retries_while_server_is_waking_up(self):
        from eduplay.core.ai_service import AIService
        from eduplay.core.settings_manager import SettingsManager

        with tempfile.TemporaryDirectory() as tmp:
            settings_dir = Path(tmp)
            with patch.object(SettingsManager, "_get_settings_directory", return_value=settings_dir):
                manager = SettingsManager()
                manager.set("ai_settings.server_base_url", "https://site--eduplay-ai--sx2zlgv27rbh.code.run/openai/v1")
                service = AIService(settings_manager=manager)
                self.assertTrue(service.setup_ai())

                events = []
                attempts = {"chat": 0}

                def fake_post(url, headers=None, json=None, timeout=None):
                    if url.endswith("/chat/completions"):
                        attempts["chat"] += 1
                        self.assertTrue(str((headers or {}).get("X-Device-Id") or "").startswith("dev_"))
                        self.assertNotIn("Authorization", headers or {})
                        self.assertNotIn("X-Device-Key", headers or {})
                        self.assertNotIn("X-Machine-Fingerprint", headers or {})
                        if attempts["chat"] == 1:
                            return _FakeResponse(503, json_data={"error": {"message": "server_starting"}}, text="server_starting")
                        return _FakeResponse(
                            200,
                            json_data={"choices": [{"message": {"content": "Xin chao tu AI"}}]},
                            text='{"choices":[{"message":{"content":"Xin chao tu AI"}}]}',
                        )
                    raise AssertionError("Unexpected URL: " + str(url))

                with patch("eduplay.core.ai_service.requests.post", side_effect=fake_post):
                    with patch("eduplay.core.ai_service.time.sleep", return_value=None):
                        result = service.chat_messages(
                            [{"role": "user", "content": "Xin chao"}],
                            progress_cb=events.append,
                        )

                self.assertEqual(result, "Xin chao tu AI")
                self.assertEqual(attempts["chat"], 2)
                joined = " | ".join(str(item) for item in events)
                self.assertIn("khởi động", joined.lower())

    def test_legacy_server_url_is_normalized_to_current_server(self):
        from eduplay.core.ai_service import AIService
        from eduplay.core.settings_manager import SettingsManager

        with tempfile.TemporaryDirectory() as tmp:
            settings_dir = Path(tmp)
            with patch.object(SettingsManager, "_get_settings_directory", return_value=settings_dir):
                manager = SettingsManager()
                manager.set("ai_settings.server_base_url", "https://site--eduplay-ai--sx2zlgv27rbh.code.run/openai/v1")

                service = AIService(settings_manager=manager)

                self.assertEqual(
                    service.base_url,
                    "https://eduplay-ai.onrender.com/openai/v1",
                )


if __name__ == "__main__":
    unittest.main()

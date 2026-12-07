"""Han gio cho lenh AI: khong duoc doi hang phut khi may chu ket.

Khong goi mang trong test - chi kiem logic han gio.
"""
import os
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from eduplay.core.ai_service import AIService  # noqa: E402


class _NoNetworkService(AIService):
    """AIService khong bao gio doi mang."""

    def _resolve_base_url(self) -> str:
        return "https://example.invalid/v1"

    def _resolve_default_model(self) -> str:
        return self.LIGHT_MODEL


class TestAIDeadline(unittest.TestCase):
    def setUp(self):
        self.svc = _NoNetworkService()

    def tearDown(self):
        self.svc._deadline_clear()

    def test_default_deadline_is_set_on_request(self):
        self.assertFalse(self.svc.deadline_exceeded())
        self.svc._deadline_start(120)
        self.assertFalse(self.svc.deadline_exceeded())

    def test_exceeded_deadline_is_detected(self):
        self.svc._deadline_start(120)
        # Gia lap: da het 121 giay.
        self.svc._deadline_ts = time.monotonic() - 1
        self.assertTrue(self.svc.deadline_exceeded())

    def test_deadline_is_clamped_to_sane_range(self):
        self.svc._deadline_start(1)          # qua ngan -> keo len 30s
        remaining = self.svc._deadline_ts - time.monotonic()
        self.assertGreaterEqual(remaining, 25)
        self.svc._deadline_start(99999)      # qua lon -> keo ve <= 600s
        remaining2 = self.svc._deadline_ts - time.monotonic()
        self.assertLessEqual(remaining2, 601)

    def test_no_deadline_means_never_expired(self):
        self.svc._deadline_clear()
        self.assertFalse(self.svc.deadline_exceeded())

    def test_fallback_entry_points_return_empty_when_expired(self):
        self.svc._deadline_ts = time.monotonic() - 1
        messages = [{"role": "user", "content": "xin chao"}]

        def _no_network(*_args, **_kwargs):
            raise AssertionError(
                "test khong duoc goi mang - guard han gio phai chan truoc khi goi")

        with mock.patch("eduplay.core.ai_service.requests.post",
                        side_effect=_no_network):
            self.assertEqual(self.svc._try_empero_fallback(messages), "")
            self.assertEqual(
                self.svc._try_openai_compatible_fallback(
                    "https://example.invalid/v1", ["m"], "Test", messages),
                "",
            )
            self.assertEqual(
                self.svc._try_any_nvidia_before_gemini(messages), "",
            )

    def test_deadline_message_is_localized(self):
        vi = self.svc._deadline_message("vi")
        en = self.svc._deadline_message("en")
        self.assertIn("lâu", vi)
        self.assertIn("too long", en)

    def test_default_deadline_seconds_are_reasonable(self):
        value = AIService.REQUEST_DEADLINE_SECONDS
        self.assertGreaterEqual(value, 60)
        self.assertLessEqual(value, 300)


if __name__ == "__main__":
    unittest.main()
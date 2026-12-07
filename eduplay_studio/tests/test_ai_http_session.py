"""Session HTTP dung lai cho AI: dung chung ket noi + lui an toan."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from eduplay.core.ai_service import AIService  # noqa: E402


class TestAIHttpSession(unittest.TestCase):
    def setUp(self):
        # Reset session dung chung de test khong anh huong nhau.
        AIService._http_session = None

    def tearDown(self):
        session = AIService._http_session
        if session is not None:
            try:
                session.close()
            except Exception:
                pass
        AIService._http_session = None

    def test_session_is_created_once_and_reused(self):
        with mock.patch("eduplay.core.ai_service.requests.Session") as session_cls:
            first = AIService._get_http_session()
            second = AIService._get_http_session()
        self.assertIsNotNone(first)
        self.assertIs(first, second, "phai DUNG LAI session, khong tao moi")
        self.assertEqual(session_cls.call_count, 1)

    def test_post_goes_through_session(self):
        with mock.patch("eduplay.core.ai_service.requests.Session") as session_cls:
            session = session_cls.return_value
            session.post.return_value = "resp"
            result = AIService._http_post("https://x.invalid/v1/chat/completions",
                                          json={"a": 1})
        self.assertEqual(result, "resp")
        session.post.assert_called_once()

    def test_broken_session_falls_back_to_plain_post(self):
        with mock.patch("eduplay.core.ai_service.requests.Session") as session_cls:
            session = session_cls.return_value
            session.post.side_effect = RuntimeError("session hong")
            with mock.patch("eduplay.core.ai_service.requests.post",
                            return_value="fallback") as plain:
                result = AIService._http_post("https://x.invalid/v1")
        self.assertEqual(result, "fallback")
        plain.assert_called_once()

    def test_session_pools_connections(self):
        """Session phai co adapter de giu ket noi (Connection: keep-alive)."""
        session = AIService._get_http_session()
        self.assertIsNotNone(session)
        adapters = getattr(session, "adapters", {})
        self.assertIn("https://", adapters, "thieu adapter HTTPS -> khong tai ket noi")


if __name__ == "__main__":
    unittest.main()
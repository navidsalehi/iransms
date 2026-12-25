import unittest
from unittest.mock import patch

from django.conf import settings

if not settings.configured:
    settings.configure(
        IRANSMS_CONFIG={
            "provider": "farazsms",
            "farazsms_api_key": "test-api-key",
            "farazsms_from_number": "90008361",
        }
    )

from iransms.config import Config
from iransms.providers.farazsms import FarazSMS
from iransms.sms_sender import SMSSender


class SMSSenderFarazSMSTests(unittest.TestCase):
    def setUp(self):
        Config.SMS_CONFIG = {
            "provider": "farazsms",
            "farazsms_api_key": "test-api-key",
            "farazsms_from_number": "90008361",
        }
        Config.PROVIDER = "farazsms"

    def test_sms_sender_selects_farazsms_provider(self):
        sender = SMSSender()
        self.assertIsInstance(sender.provider, FarazSMS)
        self.assertEqual(sender.provider.config["api_key"], "test-api-key")
        self.assertEqual(sender.provider._line_number(), "90008361")

    @patch("iransms.providers.farazsms.requests.post")
    def test_sms_sender_send_sms_delegates_to_farazsms(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": "success",
            "message": "",
            "data": {"id": 11, "type": "simple"},
        }
        mock_post.return_value.text = ""

        sender = SMSSender()
        result = sender.send_sms("09120000000", "Hello from IranSMS")

        self.assertTrue(result["success"])
        self.assertEqual(result["provider"], "farazsms")
        mock_post.assert_called_once()
        self.assertEqual(
            mock_post.call_args.args[0],
            "https://api.farazsms.com/ws/v1/sms/simple",
        )
        self.assertEqual(
            mock_post.call_args.kwargs["headers"]["Api-Key"],
            "test-api-key",
        )

    @patch("iransms.providers.farazsms.requests.post")
    def test_sms_sender_send_pattern_delegates_to_farazsms(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": "success",
            "message": "",
            "data": {"id": 12, "type": "pattern"},
        }
        mock_post.return_value.text = ""

        sender = SMSSender()
        result = sender.send_pattern("09120000000", "SJ3FgPrE0C", {"code": "12345"})

        self.assertTrue(result["success"])
        mock_post.assert_called_once()
        self.assertEqual(
            mock_post.call_args.args[0],
            "https://api.farazsms.com/ws/v1/sms/pattern",
        )
        self.assertEqual(
            mock_post.call_args.kwargs["json"]["attributes"],
            {"code": "12345"},
        )

    def test_validate_requires_farazsms_credentials(self):
        Config.SMS_CONFIG = {"provider": "farazsms"}
        Config.PROVIDER = "farazsms"
        with self.assertRaises(ValueError):
            Config.validate()

    def test_package_exports_farazsms(self):
        import iransms

        self.assertTrue(hasattr(iransms, "FarazSMS"))
        self.assertTrue(hasattr(iransms, "SMSSender"))


if __name__ == "__main__":
    unittest.main()

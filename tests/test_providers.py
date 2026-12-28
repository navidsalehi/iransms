import unittest
from unittest.mock import Mock, patch

from django.conf import settings

if not settings.configured:
    settings.configure(
        IRANSMS_CONFIG={
            "provider": "farazsms",
            "farazsms_api_key": "test-api-key",
            "farazsms_from_number": "90008361",
        }
    )

from iransms.providers.farazsms import FarazSMS


FARAZ_CONFIG = {
    "api_key": "test-api-key",
    "from_number": "90008361",
    "line_number": "90008361",
}

EXPECTED_HEADERS = {
    "Api-Key": "test-api-key",
    "Content-Type": "application/json",
    "Accept": "application/json",
}


def _json_response(status_code=200, payload=None, text=""):
    response = Mock()
    response.status_code = status_code
    response.text = text or ("" if payload is None else str(payload))
    if payload is None:
        response.json.side_effect = ValueError("No JSON")
    else:
        response.json.return_value = payload
    return response


class FarazSMSTests(unittest.TestCase):
    def setUp(self):
        self.provider = FarazSMS(**FARAZ_CONFIG)

    def test_default_base_url(self):
        self.assertEqual(self.provider.base_url, "https://api.farazsms.com")

    def test_custom_base_url_strips_trailing_slash(self):
        provider = FarazSMS(**FARAZ_CONFIG, url="https://api.farazsms.com/")
        self.assertEqual(provider.base_url, "https://api.farazsms.com")

    def test_headers_include_api_key_and_json_content_types(self):
        self.assertEqual(self.provider._headers(), EXPECTED_HEADERS)

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_sms_posts_simple_payload_and_headers(self, mock_post):
        mock_post.return_value = _json_response(
            payload={
                "status": "success",
                "message": "",
                "data": {"id": 6976329, "type": "simple", "status": "in-queue"},
            }
        )

        result = self.provider.send_sms("09120000000", "Hello from Faraz SMS")

        mock_post.assert_called_once_with(
            "https://api.farazsms.com/ws/v1/sms/simple",
            json={
                "text": "Hello from Faraz SMS",
                "recipients": ["09120000000"],
                "line_number": "90008361",
                "number_format": "english",
            },
            headers=EXPECTED_HEADERS,
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["provider"], "farazsms")
        self.assertEqual(result["status_code"], 200)
        self.assertEqual(result["data"]["id"], 6976329)

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_sms_accepts_recipient_list(self, mock_post):
        mock_post.return_value = _json_response(
            payload={"status": "success", "message": "", "data": {"id": 1}}
        )

        self.provider.send_sms(["09120000000", "09120000002"], "Bulk hello")

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["recipients"], ["09120000000", "09120000002"])

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_pattern_posts_otp_payload_and_headers(self, mock_post):
        mock_post.return_value = _json_response(
            payload={
                "status": "success",
                "message": "",
                "data": {"id": 6976329, "type": "pattern", "status": "in-queue"},
            }
        )

        result = self.provider.send_pattern(
            "09120000000",
            "SJ3FgPrE0C",
            {"code": "12345"},
        )

        mock_post.assert_called_once_with(
            "https://api.farazsms.com/ws/v1/sms/pattern",
            json={
                "code": "SJ3FgPrE0C",
                "attributes": {"code": "12345"},
                "recipient": "09120000000",
                "line_number": "90008361",
                "number_format": "english",
            },
            headers=EXPECTED_HEADERS,
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["provider"], "farazsms")
        self.assertEqual(result["data"]["type"], "pattern")

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_pattern_defaults_attributes_to_empty_dict(self, mock_post):
        mock_post.return_value = _json_response(
            payload={"status": "success", "message": "", "data": {"id": 2}}
        )

        self.provider.send_pattern("09120000000", "SJ3FgPrE0C")

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["attributes"], {})

    @patch("iransms.providers.farazsms.requests.get")
    def test_get_balance_uses_account_endpoint_and_headers(self, mock_get):
        mock_get.return_value = _json_response(
            payload={
                "status": "success",
                "message": None,
                "data": {
                    "balanceAmount": 5000,
                    "balanceCount": 25,
                    "details": [{"count": 25, "rate": 200, "amount": 5000}],
                },
            }
        )

        result = self.provider.get_balance()

        mock_get.assert_called_once_with(
            "https://api.farazsms.com/ws/v1/account/balance",
            headers=EXPECTED_HEADERS,
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["balanceAmount"], 5000)
        self.assertEqual(result["data"]["balanceCount"], 25)

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_sms_http_error_returns_failure(self, mock_post):
        mock_post.return_value = _json_response(
            status_code=401,
            payload={"status": "error", "data": None, "message": "Unauthorized"},
            text="Unauthorized",
        )

        result = self.provider.send_sms("09120000000", "Hello")

        self.assertFalse(result["success"])
        self.assertEqual(result["provider"], "farazsms")
        self.assertEqual(result["status_code"], 401)
        self.assertIn("Unauthorized", result["message"])

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_sms_api_error_status_returns_failure(self, mock_post):
        mock_post.return_value = _json_response(
            status_code=200,
            payload={"status": "error", "message": "Invalid line number", "data": None},
        )

        result = self.provider.send_sms("09120000000", "Hello")

        self.assertFalse(result["success"])
        self.assertIn("Invalid line number", result["message"])

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_pattern_http_error_returns_failure(self, mock_post):
        mock_post.return_value = _json_response(
            status_code=400,
            payload={"status": "error", "message": "Invalid pattern code", "data": None},
            text="Invalid pattern code",
        )

        result = self.provider.send_pattern("09120000000", "bad-code", {"code": "1"})

        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 400)
        self.assertIn("Invalid pattern code", result["message"])

    @patch("iransms.providers.farazsms.requests.get")
    def test_get_balance_http_error_returns_failure(self, mock_get):
        mock_get.return_value = _json_response(
            status_code=401,
            payload={"status": "error", "data": None, "message": "Unauthorized"},
            text="Unauthorized",
        )

        result = self.provider.get_balance()

        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 401)
        self.assertIn("Failed to retrieve balance", result["message"])

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_sms_network_error_returns_failure(self, mock_post):
        mock_post.side_effect = Exception("connection timeout")

        result = self.provider.send_sms("09120000000", "Hello")

        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 500)
        self.assertIn("connection timeout", result["message"])

    @patch("iransms.providers.farazsms.requests.post")
    def test_send_pattern_network_error_returns_failure(self, mock_post):
        mock_post.side_effect = Exception("connection timeout")

        result = self.provider.send_pattern("09120000000", "SJ3FgPrE0C", {"code": "1"})

        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 500)
        self.assertIn("connection timeout", result["message"])

    @patch("iransms.providers.farazsms.requests.get")
    def test_get_balance_network_error_returns_failure(self, mock_get):
        mock_get.side_effect = Exception("connection timeout")

        result = self.provider.get_balance()

        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 500)
        self.assertIn("connection timeout", result["message"])

    def test_line_number_falls_back_to_from_number(self):
        provider = FarazSMS(api_key="test-api-key", from_number="50002178584000")
        self.assertEqual(provider._line_number(), "50002178584000")


if __name__ == "__main__":
    unittest.main()

import requests
from .provider_base import SMSProviderBase


class FarazSMS(SMSProviderBase):
    DEFAULT_BASE_URL = "https://api.farazsms.com"
    SIMPLE_PATH = "/ws/v1/sms/simple"
    PATTERN_PATH = "/ws/v1/sms/pattern"
    BALANCE_PATH = "/ws/v1/account/balance"
    PROVIDER_NAME = "farazsms"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.base_url = (self.config.get("url") or self.DEFAULT_BASE_URL).rstrip("/")

    def _headers(self):
        return {
            "Api-Key": self.config["api_key"],
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _line_number(self):
        return self.config.get("line_number") or self.config.get("from_number")

    def _number_format(self):
        return self.config.get("number_format", "english")

    def _result(self, success, message, status_code, extra=None):
        payload = {
            "success": success,
            "message": message,
            "provider": self.PROVIDER_NAME,
            "status_code": status_code,
        }
        if extra:
            payload.update(extra)
        return payload

    def _parse_response(self, response, success_message, failure_prefix):
        try:
            body = response.json()
        except ValueError:
            body = None

        api_status = body.get("status") if isinstance(body, dict) else None
        api_message = body.get("message") if isinstance(body, dict) else None

        if response.status_code == 200 and api_status != "error":
            extra = {}
            if isinstance(body, dict) and "data" in body:
                extra["data"] = body.get("data")
            return self._result(True, success_message, response.status_code, extra)

        failure_detail = api_message or response.text
        return self._result(
            False,
            f"{failure_prefix}: {failure_detail}",
            response.status_code,
        )

    def send_sms(self, to_number, message):
        recipients = to_number if isinstance(to_number, (list, tuple)) else [to_number]
        payload = {
            "text": message,
            "recipients": list(recipients),
            "line_number": self._line_number(),
            "number_format": self._number_format(),
        }
        try:
            response = requests.post(
                f"{self.base_url}{self.SIMPLE_PATH}",
                json=payload,
                headers=self._headers(),
            )
            return self._parse_response(
                response, "SMS sent successfully", "Failed to send SMS"
            )
        except Exception as e:
            return self._result(False, f"An error occurred: {str(e)}", 500)

    def send_pattern(self, to_number, code, attributes=None):
        payload = {
            "code": code,
            "attributes": attributes or {},
            "recipient": to_number,
            "line_number": self._line_number(),
            "number_format": self._number_format(),
        }
        try:
            response = requests.post(
                f"{self.base_url}{self.PATTERN_PATH}",
                json=payload,
                headers=self._headers(),
            )
            return self._parse_response(
                response, "SMS sent successfully", "Failed to send SMS"
            )
        except Exception as e:
            return self._result(False, f"An error occurred: {str(e)}", 500)

    def get_balance(self):
        try:
            response = requests.get(
                f"{self.base_url}{self.BALANCE_PATH}",
                headers=self._headers(),
            )
            return self._parse_response(
                response,
                "Balance retrieved successfully",
                "Failed to retrieve balance",
            )
        except Exception as e:
            return self._result(False, f"An error occurred: {str(e)}", 500)

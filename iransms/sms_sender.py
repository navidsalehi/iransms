from .config import Config
from .providers.kavenegar import Kavenegar
from .providers.dnspanel import DnsPanel
from .providers.ippanel import IPPanel

class SMSSender:
    def __init__(self):
        Config.validate()
        self.provider = self._get_provider()

    def _get_provider(self):
        if Config.PROVIDER == "farazsms":
            from .providers.farazsms import FarazSMS
            provider_config = Config.get_provider_config(Config.PROVIDER)
            return FarazSMS(**provider_config)
        provider_config = Config.get_provider_config(Config.PROVIDER)
        if Config.PROVIDER == "kavenegar":
            return Kavenegar(**provider_config)
        elif Config.PROVIDER == "dnspanel":
            return DnsPanel(**provider_config)
        elif Config.PROVIDER == "ippanel":
            return IPPanel(**provider_config)
        else:
            raise ValueError("Unsupported provider")

    def send_sms(self, to_number, message):
        return self.provider.send_sms(to_number, message)

    def send_pattern(self, to_number, code, attributes=None):
        send_pattern = getattr(self.provider, "send_pattern", None)
        if send_pattern is None:
            raise NotImplementedError("Pattern SMS is not supported by the selected provider")
        return send_pattern(to_number, code, attributes)

    def get_balance(self):
        get_balance = getattr(self.provider, "get_balance", None)
        if get_balance is None:
            raise NotImplementedError("Balance check is not supported by the selected provider")
        return get_balance()

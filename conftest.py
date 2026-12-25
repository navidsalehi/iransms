from django.conf import settings

if not settings.configured:
    settings.configure(
        IRANSMS_CONFIG={
            "provider": "farazsms",
            "farazsms_api_key": "test-api-key",
            "farazsms_from_number": "90008361",
        }
    )

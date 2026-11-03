import hashlib
import hmac
from urllib.parse import parse_qsl
from typing import Dict, Any, Optional

def validate_telegram_init_data(init_data_str: str, bot_token: str) -> Optional[Dict[str, Any]]:
    """
    Telegram Mini App yuborgan initData qatorini rasmiy HMAC-SHA256
    algoritmi bilan tekshiradi.
    """
    try:
        parsed_data = dict(parse_qsl(init_data_str, keep_blank_values=True))
        if "hash" not in parsed_data:
            return None

        received_hash = parsed_data.pop("hash")
        
        # Alfavit tartibida kalit=qiymat qilib yig'ish
        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed_data.items()))
        
        # Maxfiy kalit yaratish (WebAppData ustida bot_token)
        secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            return None

        return parsed_data
    except Exception:
        return None

# api/deps.py
import hmac

from fastapi import Header, HTTPException

import config.settings as _settings_module


async def verify_api_key(
    x_api_key: str | None = Header(None, alias="X-API-Key"),
) -> None:
    secret = _settings_module.settings.api_secret_key
    if not secret:
        return   # auth disabled when key not configured (dev/test mode)
    if not hmac.compare_digest(x_api_key or "", secret):
        raise HTTPException(status_code=403, detail="Invalid API key")

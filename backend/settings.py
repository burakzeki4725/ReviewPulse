"""Read server-only analysis credentials using the deployment's encryption key."""

import os

from cryptography.fernet import Fernet, InvalidToken

from . import database
from .models import AppSetting

GEMINI_KEY = "gemini_key"


def settings_cipher():
    try:
        return Fernet(os.environ["REVIEWPULSE_SETTINGS_KEY"])
    except (KeyError, ValueError):
        raise RuntimeError("Configure a valid REVIEWPULSE_SETTINGS_KEY") from None


def gemini_key():
    if os.getenv("REVIEWPULSE_SETTINGS_KEY"):
        with database.get_session_local()() as db:
            setting = db.get(AppSetting, GEMINI_KEY)
            if setting:
                try:
                    return settings_cipher().decrypt(setting.value.encode()).decode()
                except InvalidToken:
                    raise RuntimeError(
                        "The server could not read its Gemini credentials"
                    ) from None
    return os.getenv("GEMINI_API_KEY")

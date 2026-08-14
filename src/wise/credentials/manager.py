# src/wise/credentials/manager.py
import os

import keyring
import keyring.errors

SERVICE_NAME = "wise-agents"
KEY_NAME = "api-key"


class CredentialManager:
    def set_key(self, key: str):
        keyring.set_password(SERVICE_NAME, KEY_NAME, key)

    def get_key(self) -> str | None:
        key = keyring.get_password(SERVICE_NAME, KEY_NAME)
        if key:
            return key
        return os.environ.get("WISE_API_KEY")

    def clear_key(self):
        try:
            keyring.delete_password(SERVICE_NAME, KEY_NAME)
        except keyring.errors.PasswordDeleteError:
            pass

    def get_key_status(self) -> str:
        key = self.get_key()
        if key:
            masked = key[:4] + "..." + "****" if len(key) > 4 else "****"
            return f"已配置 ({masked})"
        return "未配置"

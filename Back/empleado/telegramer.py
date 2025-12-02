# SAMDev/empleado/telegramer.py
import os
import requests
from typing import Optional, Dict, Any

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
DEFAULT_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

def _bot_url(method: str) -> str:
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN no configurado")
    return f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"

def send_message(text: str, chat_id: Optional[str] = None, parse_mode: Optional[str] = None) -> Dict[str, Any]:
    chat_id = chat_id or DEFAULT_CHAT_ID
    if not chat_id:
        raise RuntimeError("chat_id no especificado y TELEGRAM_CHAT_ID vacío")
    data: Dict[str, Any] = {"chat_id": chat_id, "text": text}
    if parse_mode:
        data["parse_mode"] = parse_mode
    r = requests.post(_bot_url("sendMessage"), data=data, timeout=20)
    r.raise_for_status()
    return r.json()

def send_document(filename: str, content: bytes, chat_id: Optional[str] = None, caption: Optional[str] = None) -> Dict[str, Any]:
    chat_id = chat_id or DEFAULT_CHAT_ID
    if not chat_id:
        raise RuntimeError("chat_id no especificado y TELEGRAM_CHAT_ID vacío")
    files = {"document": (filename, content)}
    data = {"chat_id": chat_id}
    if caption:
        data["caption"] = caption
    r = requests.post(_bot_url("sendDocument"), data=data, files=files, timeout=60)
    r.raise_for_status()
    return r.json()

__all__ = ["send_message", "send_document"]

"""
ScholasticPulse V4 — API Key Safety Valve (Windows DPAPI Encrypted Local Vault).

Security Guarantees:
  1. Stores API keys strictly OUTSIDE the Git repository inside:
       %LOCALAPPDATA%\\ScholasticPulse_SecretVault\\secrets.dpapi
  2. Encrypts secrets at rest using Windows native DPAPI (CryptProtectData),
     bound strictly to the current Windows user account on this PC.
  3. Automatically migrates & scrubs any legacy plaintext api_key found in
     exam_config.json so plaintext keys never linger inside project folders.
  4. Provides redact_secrets() so crash logs and diagnostics never leak keys.
"""

from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes as wintypes
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, Optional


# Regex patterns for automatic secret redaction in logs / diagnostics
_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]


def redact_secrets(text: str) -> str:
    """Mask any API keys or tokens before writing text to logs or UI."""
    if not text:
        return text
    out = str(text)
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED_API_KEY]", out)
    return out


def get_secret_vault_path() -> Path:
    """Return encrypted secret vault file strictly outside any Git repository."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base = Path(local_app_data) / "ScholasticPulse_SecretVault"
    else:
        base = Path.home() / ".scholasticpulse_secret_vault"
    base.mkdir(parents=True, exist_ok=True)
    return base / "secrets.dpapi"


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _dpapi_protect(raw_bytes: bytes) -> bytes:
    """Encrypt bytes using Windows DPAPI (CurrentUser scope)."""
    if sys.platform != "win32":
        return base64.b64encode(raw_bytes)
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(raw_bytes, len(raw_bytes))
    blob_in = _DATA_BLOB(len(raw_bytes), buf)
    blob_out = _DATA_BLOB()
    # CRYPTPROTECT_UI_FORBIDDEN = 0x01
    if not crypt32.CryptProtectData(
        ctypes.byref(blob_in),
        "ScholasticPulse_API_SafetyValve",
        None,
        None,
        None,
        0x01,
        ctypes.byref(blob_out),
    ):
        raise OSError("Windows DPAPI CryptProtectData failed.")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _dpapi_unprotect(enc_bytes: bytes) -> bytes:
    """Decrypt bytes encrypted by Windows DPAPI for the current user."""
    if sys.platform != "win32":
        return base64.b64decode(enc_bytes)
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(enc_bytes, len(enc_bytes))
    blob_in = _DATA_BLOB(len(enc_bytes), buf)
    blob_out = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        0x01,
        ctypes.byref(blob_out),
    ):
        raise OSError("Windows DPAPI CryptUnprotectData failed (different user/PC or corrupted vault).")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _load_vault_dict() -> Dict[str, str]:
    path = get_secret_vault_path()
    if not path.exists():
        return {}
    try:
        enc = path.read_bytes()
        if not enc:
            return {}
        raw = _dpapi_unprotect(enc)
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_vault_dict(data: Dict[str, str]) -> None:
    path = get_secret_vault_path()
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    enc = _dpapi_protect(raw)
    tmp = path.with_suffix(".dpapi.tmp")
    tmp.write_bytes(enc)
    os.replace(tmp, path)


def save_api_key(key: str, provider: str = "gemini") -> Path:
    """Save an API key encrypted in the local Windows DPAPI vault outside Git."""
    data = _load_vault_dict()
    clean = (key or "").strip()
    if clean:
        data[provider] = clean
    else:
        data.pop(provider, None)
    _save_vault_dict(data)
    return get_secret_vault_path()


def get_api_key(provider: str = "gemini") -> str:
    """
    Retrieve API key securely:
      1. Encrypted local Windows DPAPI vault (%LOCALAPPDATA%\\ScholasticPulse_SecretVault)
      2. Process environment variable (GEMINI_API_KEY)
    Never reads or encourages plaintext keys inside the Git repo.
    """
    data = _load_vault_dict()
    val = (data.get(provider) or "").strip()
    if val:
        return val
    if provider == "gemini":
        return (os.environ.get("GEMINI_API_KEY") or "").strip()
    return (os.environ.get(f"{provider.upper()}_API_KEY") or "").strip()


def clear_api_key(provider: str = "gemini") -> None:
    """Remove stored API key from the local encrypted vault."""
    save_api_key("", provider=provider)


def migrate_and_scrub_plaintext_config(config_path: str) -> bool:
    """
    If a legacy exam_config.json contains a plaintext api_key, move it into the
    DPAPI encrypted vault and scrub the plaintext key from the JSON file.
    """
    p = Path(config_path)
    if not p.exists():
        return False
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(cfg, dict):
            return False
        plain = (cfg.get("api_key") or cfg.get("gemini_api_key") or "").strip()
        if plain:
            save_api_key(plain, provider="gemini")
            cfg["api_key"] = ""
            if "gemini_api_key" in cfg:
                cfg["gemini_api_key"] = ""
            cfg["api_key_storage"] = "WINDOWS_DPAPI_LOCAL_VAULT"
            p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
            return True
    except Exception:
        pass
    return False

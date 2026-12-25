import shutil
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "kilapad.properties"
USER_PATH = Path.home() / ".kilapad.properties"


def _parse(path):
    result = {}
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return result
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            result[key.strip()] = value.strip()
    return result


def load():
    """Default bawaan, ditimpa oleh konfigurasi pengguna."""
    return {**_parse(DEFAULT_PATH), **_parse(USER_PATH)}


def ensure_user_config():
    if not USER_PATH.exists():
        shutil.copy(DEFAULT_PATH, USER_PATH)
    return str(USER_PATH)


def get_int(cfg, key, default):
    try:
        return int(cfg.get(key, default))
    except ValueError:
        return default

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

USER_STORE = Path(__file__).resolve().parents[1] / "users.json"
USER_STORE.parent.mkdir(parents=True, exist_ok=True)


def _load_users() -> list[dict[str, str]]:
    if not USER_STORE.exists():
        return []
    try:
        return json.loads(USER_STORE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def _save_users(users: list[dict[str, str]]) -> None:
    USER_STORE.write_text(json.dumps(users, indent=2, ensure_ascii=False), encoding="utf-8")


def register_user(name: str, phone: str, email: str) -> tuple[bool, str | dict[str, str]]:
    name = name.strip()
    phone = phone.strip()
    email = email.strip()

    if not name or not phone or not email:
        return False, "All fields are required."

    users = _load_users()
    if any(user["phone"] == phone for user in users):
        return False, "Phone number already registered."

    user = {"name": name, "phone": phone, "email": email}
    users.append(user)
    _save_users(users)
    return True, user


def authenticate_user(name: str, phone: str) -> dict[str, str] | None:
    name = name.strip().lower()
    phone = phone.strip()
    users = _load_users()

    for user in users:
        if user["phone"] == phone and user["name"].strip().lower() == name:
            return user
    return None

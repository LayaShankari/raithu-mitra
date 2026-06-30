from __future__ import annotations

import json
import importlib
from pathlib import Path
import sys
from typing import Any

USER_STORE = Path(__file__).resolve().parents[1] / "users.json"
USER_STORE.parent.mkdir(parents=True, exist_ok=True)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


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

    farmer_id = _save_farmer_to_db(name, phone, email)
    user = {"name": name, "phone": phone, "email": email, "farmer_id": str(farmer_id)}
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


def _save_farmer_to_db(name: str, phone: str, email: str) -> int:
    store = importlib.import_module("backend.src.db.store")
    if not hasattr(store, "save_farmer"):
        store = importlib.reload(store)

    return store.save_farmer(name=name, phone=phone, email=email)

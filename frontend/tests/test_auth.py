import sys
from pathlib import Path

FRONTEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONTEND_ROOT))

from src.auth import authenticate_user, register_user


def test_register_and_authenticate_user():
    # Clean up any existing user store for a deterministic test run.
    user_store = FRONTEND_ROOT / "src" / "users.json"
    if user_store.exists():
        user_store.unlink()

    success, user = register_user("Test User", "9999999999", "test@example.com")
    assert success is True
    assert user["name"] == "Test User"
    assert user["phone"] == "9999999999"
    assert user["email"] == "test@example.com"

    authenticated = authenticate_user("Test User", "9999999999")
    assert authenticated is not None
    assert authenticated["name"] == "Test User"

    assert authenticate_user("Wrong Name", "9999999999") is None
    assert authenticate_user("Test User", "0000000000") is None

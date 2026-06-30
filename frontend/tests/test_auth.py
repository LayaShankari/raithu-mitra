import sys
import src.auth as auth  # noqa: E402
from src.auth import authenticate_user, register_user  # noqa: E402
from pathlib import Path

FRONTEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONTEND_ROOT))



def test_register_and_authenticate_user(tmp_path, monkeypatch):
    user_store = tmp_path / "users.json"
    monkeypatch.setattr(auth, "USER_STORE", user_store)

    import backend.src.db.store as store

    monkeypatch.setattr(store, "_DEFAULT_DB_PATH", tmp_path / "test.db")

    success, user = register_user("Test User", "9999999999", "test@example.com")
    assert success is True
    assert user["name"] == "Test User"
    assert user["phone"] == "9999999999"
    assert user["email"] == "test@example.com"
    assert user["farmer_id"]

    with store._connect() as conn:
        farmer = conn.execute(
            "SELECT name, phone, email FROM farmers WHERE id = ?",
            (user["farmer_id"],),
        ).fetchone()
    assert dict(farmer) == {
        "name": "Test User",
        "phone": "9999999999",
        "email": "test@example.com",
    }

    authenticated = authenticate_user("Test User", "9999999999")
    assert authenticated is not None
    assert authenticated["name"] == "Test User"

    assert authenticate_user("Wrong Name", "9999999999") is None
    assert authenticate_user("Test User", "0000000000") is None

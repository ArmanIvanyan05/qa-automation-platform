import jwt
import pytest

from app.core.config import Settings
from app.core.security import create_token, decode_token, hash_password, verify_password


def test_password_hash_roundtrip() -> None:
    encoded = hash_password("correct horse battery staple")
    assert encoded != "correct horse battery staple"
    assert verify_password("correct horse battery staple", encoded)
    assert not verify_password("wrong", encoded)


def test_jwt_types_and_signature() -> None:
    settings = Settings(secret_key="a-secure-test-signing-key-of-32-characters")
    access = create_token("42", "access", settings)
    assert decode_token(access, "access", settings) == "42"
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(access, "refresh", settings)
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(
            access, "access", Settings(secret_key="another-secure-signing-key-32-characters")
        )

import pytest

from app.core.exceptions import AppError
from app.utils.urls import validate_target_url


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "http://127.0.0.1",
        "http://169.254.169.254/latest",
        "ftp://example.com",
        "https://user:pass@example.com",
    ],
)
def test_blocks_unsafe_targets(url: str) -> None:
    with pytest.raises(AppError):
        validate_target_url(url)


def test_normalizes_public_and_development_targets() -> None:
    assert validate_target_url("https://8.8.8.8/path") == "https://8.8.8.8/path"
    assert (
        validate_target_url("http://127.0.0.1:9000/path", allow_private=True)
        == "http://127.0.0.1:9000/path"
    )

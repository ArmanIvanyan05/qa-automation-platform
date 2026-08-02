import ipaddress
import socket
from urllib.parse import urlsplit

from app.core.exceptions import AppError


def validate_target_url(url: str, *, allow_private: bool = False, resolve_dns: bool = True) -> str:
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
    ):
        raise AppError("unsafe_target", "Target must be an HTTP(S) URL without credentials")
    if parsed.fragment:
        raise AppError("unsafe_target", "Target URL must not contain a fragment")
    addresses: set[str] = set()
    try:
        addresses.add(str(ipaddress.ip_address(parsed.hostname)))
    except ValueError:
        if resolve_dns:
            try:
                addresses.update(
                    str(item[4][0])
                    for item in socket.getaddrinfo(parsed.hostname, parsed.port or 443)
                )
            except socket.gaierror as exc:
                raise AppError(
                    "target_unresolvable", "Target hostname could not be resolved"
                ) from exc
    if not allow_private:
        for address in addresses:
            ip = ipaddress.ip_address(address)
            if not ip.is_global:
                raise AppError(
                    "unsafe_target", "Private, local, reserved, and link-local targets are blocked"
                )
    normalized = f"{parsed.scheme}://{parsed.hostname}"
    if parsed.port:
        normalized += f":{parsed.port}"
    return normalized + parsed.path.rstrip("/")

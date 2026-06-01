from __future__ import annotations

from urllib.parse import urlencode

from .service import public_ip


def proxy_secret(cfg: dict) -> str:
    fake_tls_domain = cfg.get("fake_tls_domain", "").strip()
    if fake_tls_domain:
        return "ee" + cfg["secret"] + fake_tls_domain.encode("ascii").hex()
    return "dd" + cfg["secret"]


def proxy_link(cfg: dict, host: str | None = None) -> str:
    server = host or public_ip() or cfg["host"]
    query = urlencode(
        {
            "server": server,
            "port": str(cfg["port"]),
            "secret": proxy_secret(cfg),
        }
    )
    return f"tg://proxy?{query}"

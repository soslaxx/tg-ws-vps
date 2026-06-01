from __future__ import annotations

import json
import os
import secrets
import stat

from pathlib import Path
from typing import Any, Dict, List


APP_DIR = Path(os.environ.get("TGWS_APP_DIR", "/var/tg-ws-vps"))
CONFIG_PATH = Path(os.environ.get("TGWS_CONFIG", APP_DIR / "config.json"))
LOG_DIR = Path(os.environ.get("TGWS_LOG_DIR", APP_DIR / "logs"))
LOG_FILE = LOG_DIR / "proxy.log"


DEFAULT_DC_IP = [
    "2:149.154.167.220",
    "4:149.154.167.220",
]


def default_config(port: int = 1443) -> Dict[str, Any]:
    return {
        "host": "0.0.0.0",
        "port": port,
        "secret": secrets.token_hex(16),
        "dc_ip": list(DEFAULT_DC_IP),
        "buf_kb": 256,
        "pool_size": 4,
        "cfproxy_enabled": False,
        "cfproxy_user_domains": [],
        "cfproxy_worker_domains": [],
        "fake_tls_domain": "",
        "proxy_protocol": False,
        "verbose": False,
        "log_file": str(LOG_FILE),
        "log_max_mb": 10,
        "log_backups": 3,
    }


def ensure_dirs() -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def load_config(path: Path = CONFIG_PATH) -> Dict[str, Any]:
    if not path.exists():
        cfg = default_config()
        save_config(cfg, path)
        return cfg

    with path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)

    cfg = default_config()
    cfg.update(raw)
    normalize_config(cfg)
    return cfg


def save_config(cfg: Dict[str, Any], path: Path = CONFIG_PATH) -> None:
    ensure_dirs()
    normalize_config(cfg)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
    tmp.replace(path)


def normalize_config(cfg: Dict[str, Any]) -> None:
    cfg["host"] = str(cfg.get("host") or "0.0.0.0")
    cfg["port"] = validate_port(cfg.get("port", 1443))
    cfg["secret"] = validate_secret(cfg.get("secret", ""))
    cfg["dc_ip"] = validate_dc_list(cfg.get("dc_ip") or DEFAULT_DC_IP)
    cfg["buf_kb"] = max(4, int(cfg.get("buf_kb", 256)))
    cfg["pool_size"] = max(0, int(cfg.get("pool_size", 4)))
    cfg["cfproxy_enabled"] = bool(cfg.get("cfproxy_enabled", False))
    cfg["cfproxy_user_domains"] = normalize_domains(
        cfg.get("cfproxy_user_domains", [])
    )
    cfg["cfproxy_worker_domains"] = normalize_domains(
        cfg.get("cfproxy_worker_domains", [])
    )
    cfg["fake_tls_domain"] = str(cfg.get("fake_tls_domain", "")).strip()
    cfg["proxy_protocol"] = bool(cfg.get("proxy_protocol", False))
    cfg["verbose"] = bool(cfg.get("verbose", False))
    cfg["log_file"] = str(cfg.get("log_file") or LOG_FILE)
    cfg["log_max_mb"] = max(1, int(cfg.get("log_max_mb", 10)))
    cfg["log_backups"] = max(0, int(cfg.get("log_backups", 3)))


def validate_port(value: Any) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Port must be a number") from exc
    if not 1 <= port <= 65535:
        raise ValueError("Port must be in range 1..65535")
    return port


def validate_secret(value: Any) -> str:
    secret = str(value or "").strip().lower()
    if len(secret) != 32:
        raise ValueError("Secret must contain exactly 32 hex chars")
    try:
        bytes.fromhex(secret)
    except ValueError as exc:
        raise ValueError("Secret must be valid hex") from exc
    return secret


def validate_dc_list(value: Any) -> List[str]:
    if isinstance(value, str):
        items = [part.strip() for part in value.replace(",", " ").split()]
    else:
        items = [str(part).strip() for part in value]

    result: List[str] = []
    for item in items:
        if not item:
            continue
        if ":" not in item:
            raise ValueError(f"Invalid DC entry {item!r}, expected DC:IP")
        dc, ip = item.split(":", 1)
        int(dc)
        octets = ip.split(".")
        if len(octets) != 4 or any(
            not p.isdigit() or not 0 <= int(p) <= 255 for p in octets
        ):
            raise ValueError(f"Invalid IP in DC entry {item!r}")
        result.append(f"{int(dc)}:{ip}")

    if not result:
        raise ValueError("At least one DC entry is required")
    return result


def normalize_domains(value: Any) -> List[str]:
    if isinstance(value, str):
        raw = value.replace(",", " ").replace(";", " ").split()
    else:
        raw = []
        for item in value or []:
            raw.extend(str(item).replace(",", " ").replace(";", " ").split())

    seen = set()
    result: List[str] = []
    for item in raw:
        domain = item.strip().lower()
        if not domain or domain in seen:
            continue
        seen.add(domain)
        result.append(domain)
    return result

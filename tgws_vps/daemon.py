from __future__ import annotations

import argparse
import logging
import logging.handlers
import sys

from pathlib import Path

from proxy.config import coerce_domain_list, parse_dc_ip_list, proxy_config
from proxy.tg_ws_proxy import run_proxy

from .config import CONFIG_PATH, ensure_dirs, load_config


def apply_config(cfg: dict) -> None:
    proxy_config.host = cfg["host"]
    proxy_config.port = cfg["port"]
    proxy_config.secret = cfg["secret"]
    proxy_config.dc_redirects = parse_dc_ip_list(cfg["dc_ip"])
    proxy_config.buffer_size = max(4, cfg["buf_kb"]) * 1024
    proxy_config.pool_size = max(0, cfg["pool_size"])
    proxy_config.fallback_cfproxy = bool(cfg["cfproxy_enabled"])
    proxy_config.cfproxy_user_domains = coerce_domain_list(
        cfg["cfproxy_user_domains"]
    )
    proxy_config.cfproxy_worker_domains = coerce_domain_list(
        cfg["cfproxy_worker_domains"]
    )
    proxy_config.fake_tls_domain = cfg["fake_tls_domain"].strip()
    proxy_config.proxy_protocol = bool(cfg["proxy_protocol"])


def setup_logging(cfg: dict) -> None:
    ensure_dirs()
    level = logging.DEBUG if cfg["verbose"] else logging.INFO
    fmt = logging.Formatter(
        "%(asctime)s  %(levelname)-5s  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(fmt)
    root.addHandler(stream)

    log_file = cfg.get("log_file")
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max(32 * 1024, int(cfg["log_max_mb"] * 1024 * 1024)),
            backupCount=max(0, int(cfg["log_backups"])),
            encoding="utf-8",
        )
        file_handler.setFormatter(fmt)
        root.addHandler(file_handler)

    logging.getLogger("asyncio").setLevel(logging.WARNING)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run tg-ws-vps daemon")
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help="Path to config.json",
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    setup_logging(cfg)
    apply_config(cfg)

    logging.getLogger("tg-ws-vps").info(
        "Starting service from %s", args.config
    )
    run_proxy()


if __name__ == "__main__":
    main()

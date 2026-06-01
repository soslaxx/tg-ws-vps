from __future__ import annotations

import os
import shutil
import subprocess
import urllib.request

from pathlib import Path
from typing import Iterable, Optional

from .config import CONFIG_PATH


SERVICE_NAME = "tg-ws-vps.service"
SERVICE_PATH = Path("/etc/systemd/system") / SERVICE_NAME
INSTALL_DIR = Path("/var/tg-ws-vps")
VENV_PYTHON = INSTALL_DIR / "venv/bin/python"
TGWS_BIN = Path("/usr/local/bin/tgws")


def require_root(action: str) -> None:
    if os.geteuid() != 0:
        raise PermissionError(f"{action} requires root. Run with sudo.")


def run(cmd: Iterable[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        list(cmd),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=check,
    )


def systemctl(*args: str, check: bool = False) -> subprocess.CompletedProcess:
    return run(["systemctl", *args, SERVICE_NAME], check=check)


def service_unit() -> str:
    return f"""[Unit]
Description=Telegram MTProto to Telegram WebSocket proxy for VPS
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory={INSTALL_DIR}
ExecStart={VENV_PYTHON} -m tgws_vps.daemon --config {CONFIG_PATH}
Restart=always
RestartSec=3
User=root
AmbientCapabilities=CAP_NET_BIND_SERVICE
NoNewPrivileges=false

[Install]
WantedBy=multi-user.target
"""


def write_service_unit() -> None:
    require_root("Writing systemd service")
    SERVICE_PATH.write_text(service_unit(), encoding="utf-8")
    run(["systemctl", "daemon-reload"], check=True)


def write_tgws_wrapper() -> None:
    require_root("Installing tgws command")
    wrapper = f"""#!/usr/bin/env sh
cd {INSTALL_DIR} || exit 1
exec {VENV_PYTHON} -m tgws_vps.cli "$@"
"""
    TGWS_BIN.write_text(wrapper, encoding="utf-8")
    TGWS_BIN.chmod(0o755)


def restart_service() -> str:
    require_root("Restarting service")
    write_service_unit()
    result = systemctl("restart", check=False)
    return result.stdout


def enable_service() -> str:
    require_root("Enabling service")
    write_service_unit()
    result = run(["systemctl", "enable", "--now", SERVICE_NAME], check=False)
    return result.stdout


def service_status() -> str:
    result = systemctl("status", "--no-pager", "--lines=12", check=False)
    return result.stdout


def journal(lines: int = 80) -> str:
    result = run(
        ["journalctl", "-u", SERVICE_NAME, "--no-pager", f"--lines={lines}"],
        check=False,
    )
    return result.stdout


def public_ip(timeout: float = 2.0) -> Optional[str]:
    for url in (
        "https://api.ipify.org",
        "https://ifconfig.me/ip",
    ):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                ip = resp.read().decode("ascii", errors="ignore").strip()
            if ip:
                return ip
        except Exception:
            pass

    if shutil.which("hostname"):
        out = run(["hostname", "-I"], check=False).stdout.split()
        if out:
            return out[0]
    return None

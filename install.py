from __future__ import annotations

import os
import shutil
import subprocess
import sys

from pathlib import Path


SOURCE_DIR = Path(__file__).resolve().parent
INSTALL_DIR = Path("/var/tg-ws-vps")
VENV_DIR = INSTALL_DIR / "venv"
SERVICE_NAME = "tg-ws-vps.service"
RESET = "\033[0m"
TITLE = "\033[1;38;5;51m"
PROMPT = "\033[1;38;5;220m"
SUCCESS = "\033[1;32m"
ERROR = "\033[1;31m"


def paint(style: str, text: str) -> str:
    return f"{style}{text}{RESET}"


def step(text: str) -> None:
    print(paint(PROMPT, f"==> {text}"))


def ok(text: str) -> None:
    print(paint(SUCCESS, text))


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print(paint(TITLE, "$ " + " ".join(cmd)))
    subprocess.run(cmd, cwd=cwd, check=True)


def require_root() -> None:
    if os.geteuid() != 0:
        print(paint(ERROR, "Run installer as root: sudo python3 install.py"))
        sys.exit(1)


def ask_port() -> int:
    while True:
        raw = input("MTProto listen port [1443]: ").strip() or "1443"
        try:
            port = int(raw)
        except ValueError:
            print("Port must be a number.")
            continue
        if 1 <= port <= 65535:
            return port
        print("Port must be in range 1..65535.")


def install_apt_deps() -> None:
    step("Installing apt dependencies")
    run(["apt-get", "update"])
    run(
        [
            "apt-get",
            "install",
            "-y",
            "python3",
            "python3-venv",
            "python3-pip",
            "ca-certificates",
        ]
    )


def copy_tree() -> None:
    step(f"Copying files to {INSTALL_DIR}")
    if SOURCE_DIR.resolve() == INSTALL_DIR.resolve():
        ok("Already running from install directory.")
        return

    INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    for item in SOURCE_DIR.iterdir():
        if item.name in {".git", "__pycache__", "venv"}:
            continue
        dst = INSTALL_DIR / item.name
        if item.resolve() == INSTALL_DIR.resolve():
            continue
        if dst.exists():
            if dst.is_dir():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)


def setup_venv() -> None:
    step("Preparing Python virtualenv")
    run(["python3", "-m", "venv", str(VENV_DIR)])
    run([str(VENV_DIR / "bin/python"), "-m", "pip", "install", "--upgrade", "pip"])
    run(
        [
            str(VENV_DIR / "bin/python"),
            "-m",
            "pip",
            "install",
            "-r",
            str(INSTALL_DIR / "requirements.txt"),
        ]
    )


def write_initial_config(port: int) -> None:
    step("Writing config")
    sys.path.insert(0, str(INSTALL_DIR))
    from tgws_vps.config import CONFIG_PATH, default_config, load_config, save_config

    if CONFIG_PATH.exists():
        cfg = load_config()
        cfg["port"] = port
    else:
        cfg = default_config(port)
    save_config(cfg)


def setup_system() -> None:
    step("Writing systemd service and tgws command")
    sys.path.insert(0, str(INSTALL_DIR))
    from tgws_vps.service import enable_service, write_service_unit, write_tgws_wrapper

    write_service_unit()
    write_tgws_wrapper()
    print(enable_service())


def main() -> None:
    require_root()
    print(paint(TITLE, "tg-ws-vps installer by soslaxx"))
    port = ask_port()
    install_apt_deps()
    copy_tree()
    setup_venv()
    write_initial_config(port)
    setup_system()

    print("")
    ok("Installed.")
    print("Menu: sudo tgws")
    print("Status: tgws status")
    print("Service:", SERVICE_NAME)


if __name__ == "__main__":
    main()

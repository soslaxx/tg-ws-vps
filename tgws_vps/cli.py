from __future__ import annotations

import getpass
import os
import secrets
import subprocess
import sys

from typing import Callable

from .config import CONFIG_PATH, load_config, normalize_domains, save_config
from .links import proxy_link, proxy_secret
from .service import (
    SERVICE_NAME,
    enable_service,
    journal,
    require_root,
    restart_service,
    service_status,
    systemctl,
    write_service_unit,
    write_tgws_wrapper,
)


ANSI_RESET = "\033[0m"
ANSI_TITLE = "\033[1;38;5;51m"
ANSI_BORDER = "\033[1;38;5;45m"
ANSI_MENU = "\033[38;5;159m"
ANSI_PROMPT = "\033[1;38;5;220m"
ANSI_SUCCESS = "\033[1;32m"
ANSI_ERROR = "\033[1;31m"
ANSI_MUTED = "\033[38;5;246m"
ANSI_BYLINE = "\033[1;38;5;214m"


class Theme:
    def __init__(self) -> None:
        self.color = os.environ.get("NO_COLOR", "") == ""

    def paint(self, style: str, text: str) -> str:
        if not self.color:
            return text
        return f"{style}{text}{ANSI_RESET}"

    def title(self, text: str) -> str:
        return self.paint(ANSI_TITLE, text)

    def border(self, text: str) -> str:
        return self.paint(ANSI_BORDER, text)

    def menu(self, text: str) -> str:
        return self.paint(ANSI_MENU, text)

    def prompt(self, text: str) -> str:
        return self.paint(ANSI_PROMPT, text)

    def success(self, text: str) -> str:
        return self.paint(ANSI_SUCCESS, text)

    def error(self, text: str) -> str:
        return self.paint(ANSI_ERROR, text)

    def muted(self, text: str) -> str:
        return self.paint(ANSI_MUTED, text)

    def byline(self, text: str) -> str:
        return self.paint(ANSI_BYLINE, text)

    def splash(self) -> None:
        if self.color:
            print("\033[2J\033[H", end="")
        print(self.border("+------------------------------------------------------------+"))
        print(self.border("|                  TG-WS VPS TERMINAL                        |"))
        print(self.border("+------------------------------------------------------------+"))
        print(self.title(" _____ ____      __        ______    __     ______  ____  "))
        print(self.title("|_   _/ ___|     \\ \\      / / ___|   \\ \\   / /  _ \\/ ___| "))
        print(self.title("  | || |  _ _____ \\ \\ /\\ / /\\___ \\____\\ \\ / /| |_) \\___ \\ "))
        print(self.title("  | || |_| |_____ |\\ V  V /  ___) |____\\ V / |  __/ ___) |"))
        print(self.title("  |_| \\____|       \\_/\\_/  |____/      \\_/  |_|   |____/ "))
        print(self.byline("                         by soslaxx"))
        print(self.border("+------------------------------------------------------------+"))
        print()


theme = Theme()


def pause() -> None:
    input(theme.muted("\nPress Enter to continue..."))


def header(title: str) -> None:
    print()
    print(theme.border("+------------------------------------------------------------+"))
    print(theme.title(f"  {title}"))
    print(theme.border("+------------------------------------------------------------+"))


def ask(prompt: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    value = input(theme.prompt(f"{prompt}{suffix}: ")).strip()
    return value if value else (default or "")


def yes_no(prompt: str, default: bool) -> bool:
    marker = "Y/n" if default else "y/N"
    value = input(theme.prompt(f"{prompt} [{marker}]: ")).strip().lower()
    if not value:
        return default
    return value in ("y", "yes", "1", "true", "on", "da", "d")


def print_error(exc: object) -> None:
    print(theme.error(f"Error: {exc}"))


def mutate_config(mutator: Callable[[dict], None]) -> None:
    require_root("Changing configuration")
    cfg = load_config()
    mutator(cfg)
    save_config(cfg)
    print(theme.success(f"Config saved: {CONFIG_PATH}"))
    if yes_no("Restart service now", True):
        print(restart_service())


def show_status() -> None:
    header("Service Status")
    print(service_status())
    pause()


def start_service() -> None:
    require_root("Starting service")
    write_service_unit()
    print(systemctl("start", check=False).stdout)
    print(theme.success("Service start requested."))
    pause()


def stop_service() -> None:
    require_root("Stopping service")
    print(systemctl("stop", check=False).stdout)
    print(theme.success("Service stop requested."))
    pause()


def restart() -> None:
    print(restart_service())
    print(theme.success("Service restart requested."))
    pause()


def show_connection() -> None:
    cfg = load_config()
    header("Connection")
    print(theme.menu(f"Listen:        {cfg['host']}:{cfg['port']}"))
    print(theme.menu(f"Secret:        {proxy_secret(cfg)}"))
    print(theme.menu(f"Telegram link: {proxy_link(cfg)}"))
    pause()


def show_config() -> None:
    cfg = load_config()
    header("Current Config")
    rows = [
        ("Host", cfg["host"]),
        ("Port", cfg["port"]),
        ("Pool size", cfg["pool_size"]),
        ("Buffer KB", cfg["buf_kb"]),
        ("CF proxy fallback", "on" if cfg["cfproxy_enabled"] else "off"),
        ("Custom CF domains", ", ".join(cfg["cfproxy_user_domains"]) or "-"),
        ("CF worker domains", ", ".join(cfg["cfproxy_worker_domains"]) or "-"),
        ("DC IP", ", ".join(cfg["dc_ip"])),
        ("Fake TLS domain", cfg["fake_tls_domain"] or "-"),
        ("Verbose logs", "on" if cfg["verbose"] else "off"),
        ("Config file", CONFIG_PATH),
    ]
    for key, value in rows:
        print(theme.menu(f"{key:<20} {value}"))
    pause()


def edit_port() -> None:
    def apply(cfg: dict) -> None:
        cfg["port"] = int(ask("MTProto listen port", str(cfg["port"])))

    mutate_config(apply)


def edit_secret() -> None:
    def apply(cfg: dict) -> None:
        header("Secret")
        print(theme.menu("1) Generate new secret"))
        print(theme.menu("2) Enter manually"))
        choice = ask("Select option", "1")
        if choice == "2":
            cfg["secret"] = getpass.getpass("Secret, 32 hex chars: ").strip()
        else:
            cfg["secret"] = secrets.token_hex(16)
            print(theme.success("Generated."))

    mutate_config(apply)


def edit_dc() -> None:
    def apply(cfg: dict) -> None:
        print(theme.muted("Use comma-separated DC:IP values."))
        print(theme.muted("Example: 2:149.154.167.220,4:149.154.167.220"))
        raw = ask("DC IP list", ",".join(cfg["dc_ip"]))
        cfg["dc_ip"] = [part.strip() for part in raw.split(",") if part.strip()]

    mutate_config(apply)


def edit_cfproxy() -> None:
    def apply(cfg: dict) -> None:
        cfg["cfproxy_enabled"] = yes_no(
            "Enable Cloudflare proxy fallback", cfg["cfproxy_enabled"]
        )
        raw = ask(
            "Custom CF domains, empty for auto",
            ",".join(cfg["cfproxy_user_domains"]),
        )
        cfg["cfproxy_user_domains"] = normalize_domains(raw)
        raw_workers = ask(
            "CF worker domains, empty to disable",
            ",".join(cfg["cfproxy_worker_domains"]),
        )
        cfg["cfproxy_worker_domains"] = normalize_domains(raw_workers)

    mutate_config(apply)


def edit_runtime() -> None:
    def apply(cfg: dict) -> None:
        cfg["pool_size"] = int(ask("WS pool size", str(cfg["pool_size"])))
        cfg["buf_kb"] = int(ask("Socket buffer KB", str(cfg["buf_kb"])))
        cfg["verbose"] = yes_no("Verbose logs", cfg["verbose"])

    mutate_config(apply)


def edit_fake_tls() -> None:
    def apply(cfg: dict) -> None:
        print(theme.muted("Leave empty for normal dd-secret mode."))
        cfg["fake_tls_domain"] = ask(
            "Fake TLS SNI domain", cfg["fake_tls_domain"]
        ).strip()

    mutate_config(apply)


def print_menu(title: str, actions: dict[str, tuple[str, Callable | None]]) -> None:
    header(title)
    for key, (name, _) in actions.items():
        print(theme.menu(f"{key}) {name}"))


def settings_menu() -> None:
    actions = {
        "1": ("Show config", show_config),
        "2": ("Change port", edit_port),
        "3": ("Change secret", edit_secret),
        "4": ("Change DC IP list", edit_dc),
        "5": ("CF proxy settings", edit_cfproxy),
        "6": ("Pool, buffer, logs", edit_runtime),
        "7": ("Fake TLS domain", edit_fake_tls),
        "0": ("Back", None),
    }
    while True:
        print_menu("Settings", actions)
        choice = ask("Select option", "0")
        if choice == "0":
            return
        action = actions.get(choice)
        if action and action[1]:
            action[1]()
        elif not action:
            print(theme.error("Invalid option"))


def show_logs() -> None:
    lines = ask("Lines", "80")
    try:
        n = int(lines)
    except ValueError:
        n = 80
    header("Logs")
    print(journal(n))
    pause()


def repair_install() -> None:
    require_root("Repairing install")
    write_service_unit()
    write_tgws_wrapper()
    print(enable_service())
    print(theme.success("Service and tgws command repaired."))
    pause()


def main() -> None:
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "status":
            print(service_status())
            return
        if command == "link":
            cfg = load_config()
            print(proxy_link(cfg))
            return
        if command == "logs":
            print(journal(120))
            return

    actions = {
        "1": ("Status", show_status),
        "2": ("Start", start_service),
        "3": ("Stop", stop_service),
        "4": ("Restart", restart),
        "5": ("Connection link", show_connection),
        "6": ("Settings", settings_menu),
        "7": ("Logs", show_logs),
        "8": ("Repair service and tgws command", repair_install),
        "0": ("Exit", None),
    }

    theme.splash()
    while True:
        print_menu(f"Control Panel :: {SERVICE_NAME}", actions)
        print(theme.muted("Run as root for changes: sudo tgws"))
        choice = ask("Select option", "1")
        if choice in ("0", "q", "Q", "exit"):
            return
        action = actions.get(choice)
        if not action:
            print(theme.error("Invalid option"))
            continue
        try:
            if action[1]:
                action[1]()
        except PermissionError as exc:
            print_error(exc)
            pause()
        except subprocess.CalledProcessError as exc:
            print_error(exc.stdout or exc)
            pause()
        except Exception as exc:
            print_error(exc)
            pause()


if __name__ == "__main__":
    main()

"""Generate a read-only configuration for a new WhatsApp MCP installation."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import sys


def make_config(host):
    host = host.strip().lower()
    if (len(host) > 253 or "." not in host or host.endswith(".example.com")
            or host == "example.com" or not host.split(".")[-1].isalpha()
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
                   for part in host.split("."))):
        raise ValueError("Enter your own DNS hostname, e.g. mcp.yourdomain.org, without https:// or a path.")
    owner = secrets.token_urlsafe(24)
    api_key = secrets.token_hex(32)
    return owner, {
        "PUBLIC_URL": "https://" + host,
        "OAUTH_CLIENTS": "chatgpt,claude,gemini,gemini-cli",
        "OWNER_NAME": "the owner",
        "OWNER_PASSWORD_SHA256": hashlib.sha256(owner.encode()).hexdigest(),
        "WAHA_API_KEY": api_key,
        "WAHA_API_KEY_HASH": "sha512:" + hashlib.sha512(api_key.encode()).hexdigest(),
        "WAHA_WEBHOOK_HMAC": secrets.token_hex(32),
        "WAHA_DASHBOARD_PASSWORD": secrets.token_urlsafe(24),
        "ALLOWED_CHATS": "synthetic:test",
        "SEND_CHATS": "synthetic:test",
        "SEND_ENABLED": "false",
        "SEND_NEW_CHATS": "false",
        "SEND_DAILY_CAP": "300",
        "RETENTION_DAYS": "1",
    }


def save(path, values):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        for name, value in values.items():
            file.write(f"{name}={value}\n")


def main():
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.exit("Run this interactively in a private terminal.")
    host = input("Your public hostname without https:// or /mcp > ")
    try:
        owner, values = make_config(host)
        save(Path(__file__).resolve().with_name(".env"), values)
    except FileExistsError:
        sys.exit("An .env file already exists. It was left unchanged.")
    except ValueError as exc:
        sys.exit(str(exc))
    print("Private .env created. Store these credentials in a password manager.")
    print("Owner password (shown only once)    ", owner)
    print("WAHA dashboard username             admin")
    print("WAHA dashboard password             ", values["WAHA_DASHBOARD_PASSWORD"])
    print("WAHA API key                        ", values["WAHA_API_KEY"])
    print("MCP server URL                      ", values["PUBLIC_URL"] + "/mcp")
    print("Sending is disabled. Only synthetic:test is allowed.")


if __name__ == "__main__":
    main()

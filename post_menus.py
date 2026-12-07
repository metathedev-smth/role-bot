"""
Posts (or updates) every menu from config.py in its channel.

Run this on your own computer after editing config.py:

    pip install requests
    python post_menus.py

It needs DISCORD_BOT_TOKEN, either in a .env file next to this script or set
as an environment variable. Message IDs are remembered in menu_state.json so
re-running updates the existing messages instead of posting duplicates.
"""

import json
import os
import sys
from pathlib import Path

import requests

from config import ROLE_MENUS, build_components, build_embed, validate_config

API = "https://discord.com/api/v10"
HERE = Path(__file__).parent
STATE_FILE = HERE / "menu_state.json"


def load_env() -> None:
    env_file = HERE / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def main() -> None:
    load_env()
    token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        sys.exit("Missing DISCORD_BOT_TOKEN. Put it in a .env file (see .env.example).")

    validate_config()
    headers = {"Authorization": f"Bot {token}"}
    state = load_state()

    for menu in ROLE_MENUS:
        body = {"embeds": [build_embed(menu)], "components": build_components(menu)}
        channel_id = menu["channel_id"]
        message_id = state.get(menu["id"])

        if message_id:
            r = requests.patch(
                f"{API}/channels/{channel_id}/messages/{message_id}",
                headers=headers, json=body, timeout=15,
            )
            if r.status_code == 200:
                print(f"[{menu['id']}] updated")
                continue
            if r.status_code != 404:
                print(f"[{menu['id']}] update failed: {r.status_code} {r.text}")
                continue
            # 404: the old message was deleted, so post a fresh one below.

        r = requests.post(
            f"{API}/channels/{channel_id}/messages",
            headers=headers, json=body, timeout=15,
        )
        if r.ok:
            state[menu["id"]] = r.json()["id"]
            print(f"[{menu['id']}] posted")
        else:
            print(f"[{menu['id']}] post failed: {r.status_code} {r.text}")

    STATE_FILE.write_text(json.dumps(state, indent=2))


if __name__ == "__main__":
    main()

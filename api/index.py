"""
Discord role-menu bot as a Vercel serverless function.

Instead of holding a gateway connection open (which Vercel can't do), Discord
sends an HTTP POST to this endpoint every time someone uses a dropdown.
"""

import os
import sys
import time

import requests
from flask import Flask, jsonify, request
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import ROLE_MENUS, build_components  # noqa: E402

API = "https://discord.com/api/v10"
PUBLIC_KEY = os.environ.get("DISCORD_PUBLIC_KEY", "")
BOT_TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "")

MENUS = {m["id"]: m for m in ROLE_MENUS}

app = Flask(__name__)


def verify_signature(req) -> bool:
    signature = req.headers.get("X-Signature-Ed25519")
    timestamp = req.headers.get("X-Signature-Timestamp")
    if not signature or not timestamp or not PUBLIC_KEY:
        return False
    try:
        VerifyKey(bytes.fromhex(PUBLIC_KEY)).verify(
            timestamp.encode() + req.get_data(), bytes.fromhex(signature)
        )
        return True
    except (BadSignatureError, ValueError):
        return False


def discord_request(method: str, path: str, reason: str = None, **kwargs):
    headers = {"Authorization": f"Bot {BOT_TOKEN}"}
    if reason:
        headers["X-Audit-Log-Reason"] = reason
    return requests.request(method, API + path, headers=headers, timeout=2, **kwargs)


def reply(content: str):
    # type 4 = respond with a message, flags 64 = only visible to the member
    return jsonify({"type": 4, "data": {"content": content, "flags": 64}})


def handle_menu_click(payload: dict):
    started = time.monotonic()

    custom_id = payload["data"]["custom_id"]
    menu = MENUS.get(custom_id.split(":", 1)[1])
    if menu is None:
        return reply("This menu is no longer configured.")

    member = payload.get("member")
    if not member:
        return reply("Role menus only work inside a server.")

    guild_id = payload["guild_id"]
    user_id = member["user"]["id"]

    managed = {str(o["role_id"]) for o in menu["options"]}
    chosen = set(payload["data"].get("values", [])) & managed
    current = set(member.get("roles", []))

    to_add = sorted(chosen - current)
    to_remove = sorted((managed - chosen) & current)

    added, removed, failed = [], [], []
    base = f"/guilds/{guild_id}/members/{user_id}/roles"

    for role_id in to_add:
        try:
            r = discord_request("PUT", f"{base}/{role_id}", reason="Role menu")
            (added if r.status_code in (200, 204) else failed).append(role_id)
        except requests.RequestException:
            failed.append(role_id)

    for role_id in to_remove:
        try:
            r = discord_request("DELETE", f"{base}/{role_id}", reason="Role menu")
            (removed if r.status_code in (200, 204) else failed).append(role_id)
        except requests.RequestException:
            failed.append(role_id)

    # Reset the dropdown's displayed selection so it doesn't look "stuck".
    # Best effort, and skipped if we're close to Discord's 3 second deadline.
    if time.monotonic() - started < 1.5:
        try:
            discord_request(
                "PATCH",
                f"/channels/{payload['channel_id']}/messages/{payload['message']['id']}",
                json={"components": build_components(menu)},
            )
        except requests.RequestException:
            pass

    lines = []
    if added:
        lines.append("Added: " + ", ".join(f"<@&{r}>" for r in added))
    if removed:
        lines.append("Removed: " + ", ".join(f"<@&{r}>" for r in removed))
    if failed:
        lines.append(
            "Couldn't change: "
            + ", ".join(f"<@&{r}>" for r in failed)
            + "\nAn admin needs to move my role above these roles and give me Manage Roles."
        )
    if not lines:
        lines.append("No changes.")
    return reply("\n".join(lines))


@app.route("/", defaults={"path": ""}, methods=["GET", "POST"])
@app.route("/<path:path>", methods=["GET", "POST"])
def interactions(path):
    if request.method == "GET":
        return "Role menu bot is running."

    if not verify_signature(request):
        return "invalid request signature", 401

    payload = request.get_json(force=True)
    kind = payload.get("type")

    if kind == 1:  # PING, sent by Discord when you save the endpoint URL
        return jsonify({"type": 1})

    if kind == 3 and payload["data"].get("custom_id", "").startswith("rolemenu:"):
        return handle_menu_click(payload)

    return reply("Unsupported interaction.")

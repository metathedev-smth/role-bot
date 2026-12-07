"""
Role menu configuration. This is the file you edit.

Each entry in ROLE_MENUS becomes one message with one dropdown.

  id           unique short name (letters/numbers/underscores). Never change it
               after posting, or the old message will stop working.
  channel_id   channel where the menu gets posted
  title        embed title
  description  embed text shown above the dropdown
  placeholder  grey text shown on the closed dropdown
  multi        True  = members can pick several roles from this menu
               False = members can pick only one (picking another swaps it)
  options      up to 25 entries, each with:
                 label        text shown in the dropdown
                 role_id      ID of the role to give
                 description  (optional) small text under the label
                 emoji        (optional) "🔴" or a custom emoji "<:name:123456>"

Tip: enable Developer Mode in Discord (Settings > Advanced), then right-click
a channel or role and choose "Copy ID".

After editing: redeploy to Vercel AND run `python post_menus.py` again.
"""

import re

ROLE_MENUS = [
    {
        "id": "colors",
        "channel_id": 123456789012345678,
        "title": "Pick your color",
        "description": "Choose one color role from the dropdown below.",
        "placeholder": "Select a color...",
        "multi": False,
        "options": [
            {"label": "Red", "role_id": 111111111111111111, "description": "A bold red name", "emoji": "🔴"},
            {"label": "Blue", "role_id": 222222222222222222, "description": "A calm blue name", "emoji": "🔵"},
            {"label": "Green", "role_id": 333333333333333333, "description": "A fresh green name", "emoji": "🟢"},
        ],
    },
    {
        "id": "pings",
        "channel_id": 123456789012345678,
        "title": "Notification roles",
        "description": "Pick any pings you want to receive. Deselect to remove.",
        "placeholder": "Select your pings...",
        "multi": True,
        "options": [
            {"label": "Announcements", "role_id": 444444444444444444, "emoji": "📣"},
            {"label": "Events", "role_id": 555555555555555555, "emoji": "🎉"},
            {"label": "Giveaways", "role_id": 666666666666666666, "emoji": "🎁"},
        ],
    },
]

# ---------------------------------------------------------------------------
# Helpers (no need to edit below this line)
# ---------------------------------------------------------------------------

_CUSTOM_EMOJI = re.compile(r"^<(a?):(\w+):(\d+)>$")


def validate_config() -> None:
    seen = set()
    for menu in ROLE_MENUS:
        mid = menu["id"]
        if mid in seen:
            raise ValueError(f"Duplicate menu id: {mid}")
        seen.add(mid)
        n = len(menu["options"])
        if not 1 <= n <= 25:
            raise ValueError(f"Menu '{mid}' needs 1-25 options (has {n}).")


def parse_emoji(value):
    if not value:
        return None
    m = _CUSTOM_EMOJI.match(value)
    if m:
        return {"name": m.group(2), "id": m.group(3), "animated": bool(m.group(1))}
    return {"name": value}


def build_embed(menu: dict) -> dict:
    return {
        "title": menu["title"],
        "description": menu["description"],
        "color": 0x5865F2,
    }


def build_components(menu: dict) -> list:
    options = []
    for o in menu["options"]:
        opt = {"label": o["label"], "value": str(o["role_id"])}
        if o.get("description"):
            opt["description"] = o["description"]
        emoji = parse_emoji(o.get("emoji"))
        if emoji:
            opt["emoji"] = emoji
        options.append(opt)

    multi = menu.get("multi", True)
    return [
        {
            "type": 1,  # action row
            "components": [
                {
                    "type": 3,  # string select
                    "custom_id": f"rolemenu:{menu['id']}",
                    "placeholder": menu.get("placeholder", "Select roles..."),
                    "min_values": 0,
                    "max_values": len(options) if multi else 1,
                    "options": options,
                }
            ],
        }
    ]

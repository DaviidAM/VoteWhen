"""Voter emoji palette and deterministic fallback assignment."""

EMOJIS = [
    "🦊",
    "🐼",
    "🐨",
    "🐯",
    "🦁",
    "🐸",
    "🐙",
    "🦄",
    "🐧",
    "🐢",
    "🦋",
    "🐝",
    "🐳",
    "🦉",
    "🐺",
    "🦝",
    "🐹",
    "🐰",
    "🐻",
    "🐮",
    "🐷",
    "🐔",
    "🦆",
    "🦅",
    "🦜",
    "🐬",
    "🦭",
    "🦔",
    "🦦",
    "🐿️",
    "🦌",
    "🐫",
    "🦒",
    "🦓",
    "🐘",
    "🦏",
    "🦍",
    "🐕",
    "🐈",
    "🦩",
]


def emoji_for_name(name: str) -> str:
    """Return a stable emoji for a voter name.

    Mirrors the FNV-1a implementation used by the browser so existing ballots
    keep the same emoji when they are backfilled by the migration.
    """
    h = 2166136261
    for ch in name.strip().lower():
        code = ord(ch)
        if code > 0xFFFF:
            code -= 0x10000
            units = [0xD800 + (code >> 10), 0xDC00 + (code & 0x3FF)]
        else:
            units = [code]
        for unit in units:
            h ^= unit
            h = (h * 16777619) & 0xFFFFFFFF
    return EMOJIS[h % len(EMOJIS)]

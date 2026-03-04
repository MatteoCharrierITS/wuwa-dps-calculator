# engine/utils/logger.py
"""
Centralized rich console & helpers for all simulation output.
"""

from rich.console import Console
from rich.theme import Theme
from engine.utils.attributes import Attribute
from engine.utils.damage_types import DamageType

# ── theme ──────────────────────────────────────────────────────────────────
_THEME = Theme({
    "ts":      "dim cyan",          # timestamp
    "label":   "bold white",        # section labels
    "hit":     "bold red",          # HIT keyword
    "hp":      "dim green",         # HP values
    "entity":  "bold white",        # entity ids
    "info":    "bold blue",         # generic info
    "success": "bold green",
    "warn":    "bold yellow",
    "err":     "bold red",
})

console = Console(theme=_THEME, highlight=False)

# ── element / attribute color map ──────────────────────────────────────────
ATTRIBUTE_COLOR: dict[Attribute, str] = {
    Attribute.GLACIO:   "bright_cyan",
    Attribute.SPECTRO:  "bright_white",
    Attribute.HAVOC:    "magenta",
    Attribute.FUSION:   "bright_red",
    Attribute.AERO:     "bright_green",
    Attribute.ELECTRO:  "bright_yellow",
}

DAMAGE_TYPE_LABEL: dict[DamageType, str] = {
    DamageType.BASIC_DMG: "Basic",
}


def attr_color(attr: Attribute) -> str:
    """Return the rich color string for a given Attribute."""
    return ATTRIBUTE_COLOR.get(attr, "white")


def dmg_type_label(dt: DamageType) -> str:
    """Return a short human-readable label for a DamageType."""
    return DAMAGE_TYPE_LABEL.get(dt, dt.name)

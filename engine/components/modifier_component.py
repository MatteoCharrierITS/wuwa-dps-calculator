# engine/components/modifier_component.py

from engine.ecs.component import Component


class ModifierComponent(Component):
    """
    Dati: lista di modifier dicts caricati da JSON.

    Ogni modifier ha forma:
    {
        "id":          str,
        "description": str,
        "applies_to":  "mv_multiplier" | "def_ignore_add" | ...,
        "value":       float,
        "condition": {
            "attacker_state_active": str | None,
            "event_tags_any_of":     list[str] | None,
        }
    }
    La logica di filtering è nel DamageSystem (puri dati qui).
    """

    def __init__(self, modifiers: list[dict] | None = None) -> None:
        self.modifiers: list[dict] = modifiers if modifiers is not None else []

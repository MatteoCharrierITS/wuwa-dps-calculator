# engine/components/cooldown_component.py

from engine.ecs.component import Component


class CooldownComponent(Component):
    """
    Dati dei cooldown per-azione di un'entità.
    { action_id: end_ms }  — un'azione è in cooldown se current_time_ms < cooldowns[action_id].
    """

    def __init__(self) -> None:
        self.cooldowns: dict[str, int] = {}  # {action_id: end_ms}

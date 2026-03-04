# engine/events/state_changed_event.py

from engine.ecs.event import Event


class StateChangedEvent(Event):
    """
    Emesso ogni volta che uno stato viene attivato o disattivato su un'entità.
    enabled=True  →  stato attivato
    enabled=False →  stato disattivato
    trigger       →  motivo leggibile (es. "rule: final_bow_when_substance_full")
    """

    def __init__(
        self,
        source_entity,
        timestamp: int,
        actor: int,
        state_id: str,
        enabled: bool,
        expiry_ms: int | None = None,
        trigger: str = "",
    ) -> None:
        super().__init__(source_entity, timestamp)
        self.actor     = actor
        self.state_id  = state_id
        self.enabled   = enabled
        self.expiry_ms = expiry_ms
        self.trigger   = trigger

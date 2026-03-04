# engine/events/resource_events.py

from engine.ecs.event import Event


class ResourceChangedEvent(Event):
    """
    Emitted whenever a resource on an entity changes (gain or cost).
    delta > 0  →  gain
    delta < 0  →  cost
    """

    def __init__(
        self,
        source_entity,
        timestamp: int,
        actor: int,
        resource_id: str,
        delta: int,
        new_value: int,
    ) -> None:
        super().__init__(source_entity, timestamp)
        self.actor = actor
        self.resource_id = resource_id
        self.delta = delta
        self.new_value = new_value

    def __repr__(self) -> str:
        sign = "+" if self.delta >= 0 else ""
        return (
            f"ResourceChangedEvent("
            f"actor={self.actor}, "
            f"{self.resource_id} {sign}{self.delta} → {self.new_value})"
        )

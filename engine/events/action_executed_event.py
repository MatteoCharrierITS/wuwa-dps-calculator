# engine/events/action_executed_event.py

from engine.ecs.event import Event


class ActionExecutedEvent(Event):
    """
    Emesso quando un'azione viene eseguita correttamente (dopo tutti i check).
    Usato dal DamageLogSystem per stampare l'intestazione dell'azione.
    """

    def __init__(
        self,
        source_entity,
        timestamp: int,
        actor: int,
        action_id: str,
        kind: str,
        tags: list[str],
    ) -> None:
        super().__init__(source_entity, timestamp)
        self.actor      = actor
        self.action_id  = action_id
        self.kind       = kind
        self.tags       = tags

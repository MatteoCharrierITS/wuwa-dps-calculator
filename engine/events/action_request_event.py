from engine.ecs.event import Event
from engine.utils.action_types import ActionType

class ActionRequestEvent(Event):
    def __init__(self, source_entity: int, timestamp: int, actor: int, action_id: str, params: dict | None = None):
        super().__init__(source_entity, timestamp)
        self.actor = actor
        self.action_id = action_id
        self.params = params
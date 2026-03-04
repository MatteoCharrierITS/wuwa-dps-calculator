from engine.ecs.event import Event
from engine.utils.damage_types import DamageType
from engine.utils.attributes import Attribute


class HitEvent(Event):
    def __init__(
            self,
            source_entity,
            timestamp,
            target,
            damage_attribute: Attribute,
            damage_types: list[DamageType],
            mv: float = 0.0,
            tags: list[str] | None = None,      # tag JSON dell'azione (es. ["LIB", "ERA_OF_NEW_WAVE"])
            action_id: str = "",                # action_id originale (per logging)
        ) -> None:
        super().__init__(source_entity, timestamp)

        self.mv: float = mv
        self.target = target
        self.damage_types: list[DamageType] = damage_types
        self.damage_attribute: Attribute = damage_attribute
        self.tags: list[str] = tags if tags is not None else []
        self.action_id: str = action_id
from engine.ecs.event import Event
from engine.utils.damage_types import DamageType
from engine.utils.attributes import Attribute

class DamageEvent(Event):
    def __init__(
            self, 
            source_entity, 
            timestamp,
            actor,
            target,
            base_damage: float,
            damage_type: DamageType,
            attribute: Attribute
        ) -> None:

        super().__init__(source_entity, timestamp)
        self.base_damage: float = base_damage
        self.damage_type = damage_type
        self.attribute = attribute
        self.actor = actor
        self.target = target
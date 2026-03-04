from engine.ecs.event import Event
from engine.utils.damage_types import DamageType
from engine.utils.attributes import Attribute


class DamageDealtEvent(Event):
    def __init__(
            self,
            source_entity,
            timestamp,
            target,
            amount: float,
            damage_types: list[DamageType],
            damage_attribute: Attribute,
            # ── breakdown fields ─────────────────────────────────────
            tags: list[str] | None = None,
            action_id: str = "",
            mv_base: float = 0.0,
            mv_multiplier: float = 1.0,     # da modifier (es. x1.8 Final Bow)
            base_dmg: float = 0.0,
            res_mult: float = 1.0,
            bonus_mult: float = 1.0,
            applied_modifiers: list[str] | None = None,
        ) -> None:

        super().__init__(source_entity, timestamp)
        self.target = target
        self.amount: float = amount
        self.damage_types: list[DamageType] = damage_types
        self.damage_attribute: Attribute = damage_attribute
        self.tags: list[str] = tags if tags is not None else []
        self.action_id: str = action_id
        self.mv_base: float = mv_base
        self.mv_multiplier: float = mv_multiplier
        self.base_dmg: float = base_dmg
        self.res_mult: float = res_mult
        self.bonus_mult: float = bonus_mult
        self.applied_modifiers: list[str] = applied_modifiers if applied_modifiers is not None else []
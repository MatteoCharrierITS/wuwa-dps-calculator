# engine/systems/damage_system.py

from typing import cast, Optional
from engine.ecs.system import System
from engine.events.combat_events.damage_dealt_event import DamageDealtEvent
from engine.components.character_attack_stats_component import CharacterAttackStatsComponent as StatsComponent
from engine.components.character_state_component import CharacterStateComponent
from engine.components.modifier_component import ModifierComponent
from engine.components.target_stats_component import TargetStatsComponent
from engine.events.combat_events.hit_event import HitEvent
from engine.utils.damage_types import BonusType, DamageType
from engine.utils.attributes import Attribute
from engine.combat import damage_resolver as resolver


# map DamageType -> BonusType
_DMG_TYPE_TO_BONUS: dict[DamageType, BonusType] = {
    DamageType.BASIC_DMG:      BonusType.BASIC_DMG,
    DamageType.HEAVY_DMG:      BonusType.HEAVY_DMG,
    DamageType.SKILL_DMG:      BonusType.SKILL_DMG,
    DamageType.LIBERATION_DMG: BonusType.LIBERATION_DMG,
}

# map Attribute -> BonusType
_ATTR_TO_BONUS: dict[Attribute, BonusType] = {
    Attribute.GLACIO:   BonusType.GLACIO,
    Attribute.SPECTRO:  BonusType.SPECTRO,
    Attribute.HAVOC:    BonusType.HAVOC,
    Attribute.FUSION:   BonusType.FUSION,
    Attribute.AERO:     BonusType.AERO,
    Attribute.ELECTRO:  BonusType.ELECTRO,
}


class DamageSystem(System):
    """
    Converte HitEvent → DamageDealtEvent.

    Legge ModifierComponent dall'attaccante, filtra i modifier che matchano
    le condizioni (stato attivo + tag), e li applica al calcolo:
      - mv_multiplier  →  moltiplica il MV prima del base_dmg
      - def_ignore_add →  si somma al def_ignore del personaggio
    """

    def update(self, world) -> None:
        now = world.current_time_ms

        for hit in world.events(HitEvent):
            actor  = hit.source_entity
            target = hit.target

            if not world.entity_exists(actor) or not world.entity_exists(target):
                continue

            stats = cast(Optional[StatsComponent], world.get_component(actor, StatsComponent))
            if stats is None:
                continue

            target_stats = cast(Optional[TargetStatsComponent], world.get_component(target, TargetStatsComponent))
            state_comp   = world.get_component(actor, CharacterStateComponent)
            mod_comp     = world.get_component(actor, ModifierComponent)

            # ── applica modifier data-driven ──────────────────────────────────
            mv_multiplier:    float      = 1.0
            def_ignore_add:   float      = 0.0
            applied_modifier_ids: list[str] = []

            if mod_comp is not None:
                for mod in mod_comp.modifiers:
                    if self._modifier_matches(mod, hit.tags, state_comp, now):
                        applies_to = mod.get("applies_to", "")
                        value      = float(mod.get("value", 1.0))
                        if applies_to == "mv_multiplier":
                            mv_multiplier *= value
                        elif applies_to == "def_ignore_add":
                            def_ignore_add += value
                        applied_modifier_ids.append(mod["id"])

            # ── bonus type aggregation ────────────────────────────────────────
            relevant_bonus_keys: list[BonusType] = [BonusType.ALL]
            for dt in hit.damage_types:
                bk = _DMG_TYPE_TO_BONUS.get(dt)
                if bk:
                    relevant_bonus_keys.append(bk)
            attr_bonus_key = _ATTR_TO_BONUS.get(hit.damage_attribute)
            if attr_bonus_key:
                relevant_bonus_keys.append(attr_bonus_key)

            relevant_bonuses: dict[str, float] = {}
            for key in relevant_bonus_keys:
                if key in stats.dmg_bonus:
                    relevant_bonuses[key.name] = stats.dmg_bonus[key]

            relevant_amplify: dict[str, float] = {}
            for key in relevant_bonus_keys:
                if key in stats.dmg_amplify:
                    relevant_amplify[key.name] = stats.dmg_amplify[key]
            for k, v in (target_stats.negative_amplifiers if target_stats else {}).items():
                relevant_amplify[f"target_{k}"] = v

            base_res   = target_stats.base_res if target_stats else 0.0
            lvl_target = target_stats.level    if target_stats else 90

            # ── calcolo con modifier applicati ────────────────────────────────
            effective_mv         = hit.mv * mv_multiplier
            effective_def_ignore = stats.def_ignore + def_ignore_add

            base_dmg = resolver.base_damage(
                flat_dmg=stats.flat_dmg,
                percent_flat_bonus=stats.flat_dmg_bonus_pct,
                attribute_scaling_value=stats.atk,
                mv=effective_mv,
            )
            res_mult = resolver.resistance(
                base_res_enemy=base_res,
                res_pen_attacker=stats.res_pen,
                lvl_attacker=stats.level,
                def_ignore=effective_def_ignore,
                lvl_target=lvl_target,
                dmg_reduction_base=0.0,
                dmg_reduction_bonus=0.0,
                el_reduction_base=0.0,
                el_reduction_bonus=0.0,
            )
            bonus_mult = resolver.bonus(
                bonus=relevant_bonuses,
                amplify=relevant_amplify,
                special=stats.special_dmg,
                crit_damage=stats.crit_dmg,
                crit_rate=stats.crit_rate,
            )
            amount = round(base_dmg * res_mult * bonus_mult, 2)

            world.emit(
                DamageDealtEvent(
                    source_entity=actor,
                    target=target,
                    amount=amount,
                    damage_types=hit.damage_types,
                    damage_attribute=hit.damage_attribute,
                    tags=hit.tags,
                    action_id=hit.action_id,
                    timestamp=now,
                    mv_base=hit.mv,
                    mv_multiplier=mv_multiplier,
                    base_dmg=base_dmg,
                    res_mult=res_mult,
                    bonus_mult=bonus_mult,
                    applied_modifiers=applied_modifier_ids,
                )
            )

    # ── helpers ───────────────────────────────────────────────────────────────

    def _modifier_matches(
        self,
        mod: dict,
        hit_tags: list[str],
        state_comp: CharacterStateComponent | None,
        now: int,
    ) -> bool:
        cond = mod.get("condition", {})

        # attacker_state_active
        req_state = cond.get("attacker_state_active")
        if req_state is not None:
            if state_comp is None:
                return False
            if req_state not in state_comp.states:
                return False
            expiry = state_comp.states[req_state]
            if expiry is not None and now >= expiry:
                return False

        # event_tags_any_of
        req_tags = cond.get("event_tags_any_of")
        if req_tags is not None:
            if not any(t in hit_tags for t in req_tags):
                return False

        return True


# map DamageType -> BonusType
_DMG_TYPE_TO_BONUS: dict[DamageType, BonusType] = {
    DamageType.BASIC_DMG:      BonusType.BASIC_DMG,
    DamageType.HEAVY_DMG:      BonusType.HEAVY_DMG,
    DamageType.SKILL_DMG:      BonusType.SKILL_DMG,
    DamageType.LIBERATION_DMG: BonusType.LIBERATION_DMG,
}

# map Attribute -> BonusType
_ATTR_TO_BONUS: dict[Attribute, BonusType] = {
    Attribute.GLACIO:   BonusType.GLACIO,
    Attribute.SPECTRO:  BonusType.SPECTRO,
    Attribute.HAVOC:    BonusType.HAVOC,
    Attribute.FUSION:   BonusType.FUSION,
    Attribute.AERO:     BonusType.AERO,
    Attribute.ELECTRO:  BonusType.ELECTRO,
}
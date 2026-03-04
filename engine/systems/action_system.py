# engine/systems/action_system.py

from engine.ecs.system import System
from engine.components.action_lock_component import ActionLockComponent
from engine.components.character_id_component import CharacterIdComponent
from engine.components.character_state_component import CharacterStateComponent
from engine.components.cooldown_component import CooldownComponent
from engine.components.resource_component import ResourceComponent
from engine.components.skills_level_components import SkillLevelComponent
from engine.components.target_component import TargetComponent
from engine.events.action_executed_event import ActionExecutedEvent
from engine.events.action_request_event import ActionRequestEvent
from engine.events.combat_events.hit_event import HitEvent
from engine.events.resource_events import ResourceChangedEvent
from engine.events.state_changed_event import StateChangedEvent
from engine.utils.attributes import Attribute
from engine.utils.damage_types import DamageType


# action kind → chiave in SkillLevelComponent.skill_levels
_KIND_TO_SKILL_KEY: dict[str, str] = {
    "basic":          "basic_attack",
    "dodge_counter":  "basic_attack",
    "skill":          "resonance_skill",
    "forte":          "forte_circuit",
    "intro":          "intro_skill",
    "outro":          "intro_skill",
    "liberation":     "resonance_liberation",
    "lib_followup":   "resonance_liberation",
    "lib_finisher":   "resonance_liberation",
}

# tag JSON → DamageType
_TAG_TO_DAMAGE_TYPE: dict[str, DamageType] = {
    "BASIC_DMG":      DamageType.BASIC_DMG,
    "HEAVY_DMG":      DamageType.HEAVY_DMG,
    "SKILL_DMG":      DamageType.SKILL_DMG,
    "LIBERATION_DMG": DamageType.LIBERATION_DMG,
}

# tag JSON → Attribute
_TAG_TO_ATTRIBUTE: dict[str, Attribute] = {
    "GLACIO":  Attribute.GLACIO,
    "SPECTRO": Attribute.SPECTRO,
    "HAVOC":   Attribute.HAVOC,
    "FUSION":  Attribute.FUSION,
    "AERO":    Attribute.AERO,
    "ELECTRO": Attribute.ELECTRO,
}


class ActionSystem(System):
    """
    Traduce ActionRequestEvent in HitEvent schedulati.

    Flusso per ogni richiesta:
      1. Verifica esistenza entità, char_id, action_id nel catalogo.
      2. Controlla ActionLock (personaggio occupato).
      3. Controlla CooldownComponent (skill in cooldown).
      4. Risolve il livello della skill tramite SkillLevelComponent.
      5. Controlla le conditions (risorse, stati).
      6. Emette ActionExecutedEvent (per logging).
      7. Applica resource costs  → emette ResourceChangedEvent.
      8. Applica resource gains  → emette ResourceChangedEvent (con blocco tango).
      9. Applica state_changes e apply_debuff → emette StateChangedEvent.
     10. Applica rules dal resources.json (es. final_bow quando substance piena).
     11. Applica cooldown_effects.
     12. Setta cooldown di questa azione.
     13. Aggiorna ActionLock.
     14. Schedula HitEvent (con tags) per ogni hit_segment × repeat.
    """

    def update(self, world) -> None:
        now = world.current_time_ms

        for req in world.events(ActionRequestEvent):
            actor = req.actor
            if not world.entity_exists(actor):
                continue

            # ── char id ──────────────────────────────────────────────────────
            char_id_comp = world.get_component(actor, CharacterIdComponent)
            if char_id_comp is None:
                continue
            char_id = char_id_comp.character_id

            # ── action catalog ───────────────────────────────────────────────
            char_data    = world.game_data.action_catalog.get(char_id)
            if char_data is None:
                continue
            actions_json  = char_data["actions"]
            resources_json = char_data["resources"]
            action_def    = actions_json["actions"].get(req.action_id)
            if action_def is None:
                continue

            # ── action lock ──────────────────────────────────────────────────
            lock = world.get_component(actor, ActionLockComponent)
            if lock is not None and now < lock.locked_until_ms:
                continue

            # ── cooldown check ───────────────────────────────────────────────
            cd_comp = world.get_component(actor, CooldownComponent)
            if cd_comp is not None:
                if now < cd_comp.cooldowns.get(req.action_id, 0):
                    continue

            # ── skill level ──────────────────────────────────────────────────
            kind      = action_def.get("kind", "basic")
            skill_key = _KIND_TO_SKILL_KEY.get(kind, "basic_attack")
            skill_lvl_comp = world.get_component(actor, SkillLevelComponent)
            skill_level = (
                skill_lvl_comp.skill_levels.get(skill_key, 1)
                if skill_lvl_comp is not None else 1
            )

            # ── resource & state components ──────────────────────────────────
            resource_comp = world.get_component(actor, ResourceComponent)
            state_comp    = world.get_component(actor, CharacterStateComponent)

            # ── condition checks ──────────────────────────────────────────────
            params = req.params or {}
            if not self._check_conditions(action_def, resource_comp, state_comp, params, now):
                continue

            # ── target ───────────────────────────────────────────────────────
            target_comp = world.get_component(actor, TargetComponent)
            if target_comp is None:
                continue
            target = target_comp.target_entity_id
            if not world.entity_exists(target):
                continue

            # ── tags, damage type & attribute ─────────────────────────────────
            tags     = action_def.get("tags", [])
            defaults = actions_json.get("defaults", {})
            damage_types, damage_attribute = self._parse_tags(tags, defaults)

            # ── 6. ActionExecutedEvent ────────────────────────────────────────
            world.emit(ActionExecutedEvent(
                source_entity=actor,
                timestamp=now,
                actor=actor,
                action_id=req.action_id,
                kind=kind,
                tags=tags,
            ))

            # ── 7. resource costs ─────────────────────────────────────────────
            if resource_comp is not None:
                for cost in action_def.get("resource_costs", []):
                    rid    = cost["resource_id"]
                    amount = self._resolve_amount(cost, params)
                    entry  = resource_comp.resources.get(rid)
                    if entry is None:
                        continue
                    new_val = max(0, entry["value"] - amount)
                    entry["value"] = new_val
                    world.emit(ResourceChangedEvent(
                        source_entity=actor, timestamp=now,
                        actor=actor, resource_id=rid,
                        delta=-amount, new_value=new_val,
                    ))

            # ── 8. resource gains (con blocco regole) ─────────────────────────
            if resource_comp is not None:
                blocked_resources = self._get_blocked_resources(
                    resources_json, state_comp, now
                )
                for gain in action_def.get("resource_gains", []):
                    rid    = gain["resource_id"]
                    if rid in blocked_resources:
                        continue
                    amount = self._resolve_amount(gain, params)
                    entry  = resource_comp.resources.setdefault(
                        rid, {"value": 0, "max": None}
                    )
                    new_val = entry["value"] + amount
                    cap     = entry["max"]
                    if cap is not None:
                        new_val = min(new_val, cap)
                    entry["value"] = new_val
                    world.emit(ResourceChangedEvent(
                        source_entity=actor, timestamp=now,
                        actor=actor, resource_id=rid,
                        delta=amount, new_value=new_val,
                    ))

            # ── 9. state changes (set_state + apply_debuff) ───────────────────
            if state_comp is not None:
                for sc in action_def.get("state_changes", []):

                    # set_state standard
                    if "set_state" in sc:
                        s        = sc["set_state"]
                        state_id = s.get("state_id")
                        enabled  = s.get("enabled", False)
                        duration = s.get("duration_ms")
                        expiry   = (now + duration) if duration is not None else None
                        if state_id is None:
                            continue
                        if enabled:
                            state_comp.states[state_id] = expiry
                        else:
                            state_comp.states.pop(state_id, None)
                        world.emit(StateChangedEvent(
                            source_entity=actor, timestamp=now,
                            actor=actor, state_id=state_id,
                            enabled=enabled, expiry_ms=expiry,
                            trigger=f"action:{req.action_id}",
                        ))

                    # apply_debuff → trattato come set_state sull'attaccante
                    elif "apply_debuff" in sc:
                        d        = sc["apply_debuff"]
                        state_id = d.get("debuff_id")
                        duration = d.get("duration_ms")
                        expiry   = (now + duration) if duration is not None else None
                        if state_id is None:
                            continue
                        state_comp.states[state_id] = expiry
                        world.emit(StateChangedEvent(
                            source_entity=actor, timestamp=now,
                            actor=actor, state_id=state_id,
                            enabled=True, expiry_ms=expiry,
                            trigger=f"debuff:{req.action_id}",
                        ))

            # ── 10. rules dal resources.json ──────────────────────────────────
            if resource_comp is not None and state_comp is not None:
                self._apply_rules(
                    resources_json, resource_comp, state_comp,
                    actor, now, world
                )

            # ── 11. cooldown effects ──────────────────────────────────────────
            if cd_comp is not None:
                for effect in action_def.get("cooldown_effects", []):
                    rc            = effect.get("reduce_cooldown", {})
                    target_action = rc.get("target_action")
                    amount_ms     = rc.get("amount_ms", 0)
                    if target_action and target_action in cd_comp.cooldowns:
                        cd_comp.cooldowns[target_action] = max(
                            now, cd_comp.cooldowns[target_action] - amount_ms
                        )

            # ── 12. cooldown di questa azione ─────────────────────────────────
            cd_ms = action_def.get("cooldown_ms", 0)
            if cd_ms > 0:
                if cd_comp is None:
                    cd_comp = CooldownComponent()
                    world.add_component(actor, cd_comp)
                cd_comp.cooldowns[req.action_id] = now + cd_ms

            # ── 13. action lock ───────────────────────────────────────────────
            duration_ms = action_def.get("duration_ms", 0)
            if lock is None:
                world.add_component(actor, ActionLockComponent(locked_until_ms=now + duration_ms))
            else:
                lock.locked_until_ms = now + duration_ms

            # ── 14. schedule HitEvents ────────────────────────────────────────
            level_key = str(skill_level)
            for segment in action_def.get("hit_segments", []):
                offset_ms = segment.get("offset_ms", 0)
                repeat    = segment.get("repeat", 1)
                hit_time  = now + offset_ms

                if "mv" in segment:
                    mv_base = float(segment["mv"])
                else:
                    mv_by_level = segment.get("mv_by_level", {})
                    mv_base = float(mv_by_level.get(level_key, mv_by_level.get("1", 0.0)))

                for _ in range(repeat):
                    world.schedule_at(
                        HitEvent(
                            source_entity=actor,
                            timestamp=hit_time,
                            target=target,
                            damage_types=damage_types,
                            damage_attribute=damage_attribute,
                            mv=mv_base,
                            tags=tags,
                            action_id=req.action_id,
                        ),
                        hit_time,
                    )

    # ── helpers ───────────────────────────────────────────────────────────────

    def _get_blocked_resources(
        self,
        resources_json: dict,
        state_comp: CharacterStateComponent | None,
        now: int,
    ) -> set[str]:
        """Ritorna l'insieme di resource_id bloccati dalle regole attive."""
        blocked: set[str] = set()
        if state_comp is None:
            return blocked
        for rule in resources_json.get("rules", []):
            when   = rule.get("when", {})
            effect = rule.get("effect", {})
            if "state_active" in when:
                sid = when["state_active"]
                if sid in state_comp.states:
                    expiry = state_comp.states[sid]
                    if expiry is None or now < expiry:
                        blocked.update(effect.get("block_resource_gain", []))
        return blocked

    def _apply_rules(
        self,
        resources_json: dict,
        resource_comp: ResourceComponent,
        state_comp: CharacterStateComponent,
        actor: int,
        now: int,
        world,
    ) -> None:
        """
        Applica le regole derivate dallo stato delle risorse.
        Attualmente: set_state quando una risorsa raggiunge una soglia.
        """
        for rule in resources_json.get("rules", []):
            when   = rule.get("when", {})
            effect = rule.get("effect", {})

            if "resource_at_least" in when:
                c      = when["resource_at_least"]
                rid    = c["resource_id"]
                thresh = c["value"]
                current = resource_comp.resources.get(rid, {}).get("value", 0)

                if "set_state" in effect:
                    s        = effect["set_state"]
                    state_id = s["state_id"]
                    enabled  = s.get("enabled", True)
                    should_be_active = current >= thresh

                    currently_active = (
                        state_id in state_comp.states
                        and ((expiry := state_comp.states[state_id]) is None or now < expiry)
                    )

                    # Le regole attivano uno stato quando la soglia è raggiunta,
                    # ma NON lo disattivano se la risorsa scende (es. Final Bow
                    # rimane attivo anche dopo che il Forte consuma la Substance).
                    if should_be_active and not currently_active:
                        state_comp.states[state_id] = None   # permanente finché non disattivato esplicitamente
                        world.emit(StateChangedEvent(
                            source_entity=actor, timestamp=now,
                            actor=actor, state_id=state_id,
                            enabled=True, expiry_ms=None,
                            trigger=f"rule:{rule.get('id', '?')} ({rid}={current}/{thresh})",
                        ))

    def _check_conditions(
        self,
        action_def: dict,
        resource_comp: ResourceComponent | None,
        state_comp: CharacterStateComponent | None,
        params: dict,
        now: int,
    ) -> bool:
        for cond in action_def.get("conditions", []):

            if "resource_at_least" in cond:
                c   = cond["resource_at_least"]
                if resource_comp is None:
                    return False
                val = resource_comp.resources.get(c["resource_id"], {}).get("value", 0)
                if val < c["value"]:
                    return False

            elif "resource_at_least_param" in cond:
                c        = cond["resource_at_least_param"]
                required = params.get(c["param"], 0)
                if resource_comp is None:
                    return False
                val = resource_comp.resources.get(c["resource_id"], {}).get("value", 0)
                if val < required:
                    return False

            elif "state_active" in cond:
                state_id = cond["state_active"]
                if state_comp is None:
                    return False
                if state_id not in state_comp.states:
                    return False
                expiry = state_comp.states[state_id]
                if expiry is not None and now >= expiry:
                    return False

        return True

    def _resolve_amount(self, entry: dict, params: dict) -> int:
        if "amount" in entry:
            return int(entry["amount"])
        if "amount_param" in entry:
            return int(params.get(entry["amount_param"], 0))
        if "amount_mul" in entry:
            cfg = entry["amount_mul"]
            return int(params.get(cfg["param"], 0) * cfg["multiplier"])
        return 0

    def _parse_tags(
        self, tags: list[str], defaults: dict
    ) -> tuple[list[DamageType], Attribute]:
        damage_types: list[DamageType] = []
        damage_attribute: Attribute | None = None

        for tag in tags:
            if tag in _TAG_TO_DAMAGE_TYPE:
                damage_types.append(_TAG_TO_DAMAGE_TYPE[tag])
            if tag in _TAG_TO_ATTRIBUTE:
                damage_attribute = _TAG_TO_ATTRIBUTE[tag]

        if not damage_types:
            key = defaults.get("damage_type", "skill_dmg").upper()
            damage_types.append(_TAG_TO_DAMAGE_TYPE.get(key, DamageType.SKILL_DMG))

        if damage_attribute is None:
            key = defaults.get("attribute", "glacio").upper()
            damage_attribute = _TAG_TO_ATTRIBUTE.get(key, Attribute.GLACIO)

        return damage_types, damage_attribute


# action kind → chiave in SkillLevelComponent.skill_levels
_KIND_TO_SKILL_KEY: dict[str, str] = {
    "basic":          "basic_attack",
    "dodge_counter":  "basic_attack",
    "skill":          "resonance_skill",
    "forte":          "forte_circuit",
    "intro":          "intro_skill",
    "outro":          "intro_skill",
    "liberation":     "resonance_liberation",
    "lib_followup":   "resonance_liberation",
    "lib_finisher":   "resonance_liberation",
}

# tag JSON → DamageType
_TAG_TO_DAMAGE_TYPE: dict[str, DamageType] = {
    "BASIC_DMG":      DamageType.BASIC_DMG,
    "HEAVY_DMG":      DamageType.HEAVY_DMG,
    "SKILL_DMG":      DamageType.SKILL_DMG,
    "LIBERATION_DMG": DamageType.LIBERATION_DMG,
}

# tag JSON → Attribute
_TAG_TO_ATTRIBUTE: dict[str, Attribute] = {
    "GLACIO":  Attribute.GLACIO,
    "SPECTRO": Attribute.SPECTRO,
    "HAVOC":   Attribute.HAVOC,
    "FUSION":  Attribute.FUSION,
    "AERO":    Attribute.AERO,
    "ELECTRO": Attribute.ELECTRO,
}

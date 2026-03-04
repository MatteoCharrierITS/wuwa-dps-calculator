# tools/test_basic_attack.py

from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich.text import Text

from engine.actions.game_data import GameData
from engine.components.character_id_component import CharacterIdComponent
from engine.components.character_attack_stats_component import CharacterAttackStatsComponent
from engine.components.character_state_component import CharacterStateComponent
from engine.components.cooldown_component import CooldownComponent
from engine.components.resource_component import ResourceComponent
from engine.components.skills_level_components import SkillLevelComponent
from engine.components.target_component import TargetComponent
from engine.components.target_stats_component import TargetStatsComponent
from engine.components.action_lock_component import ActionLockComponent
from engine.components.modifier_component import ModifierComponent

from engine.world.world import World
from engine.simulation.simulator import Simulator

from engine.systems.action_system import ActionSystem
from engine.systems.damage_system import DamageSystem
from engine.systems.damage_log_system import DamageLogSystem

from engine.events.action_request_event import ActionRequestEvent

from engine.utils.logger import console
from engine.utils.damage_types import BonusType

SIM_DURATION_MS = 13300

# Rotation standard Carlotta  —  finestra 13.3s
# CD condiviso AoV/Chromatic: 8s (matchato nel JSON)
# twilight_tango: 4500ms  →  scade a t=9800ms (prima del secondo AoV)
# deconstruction_debuff: 5000ms  →  copre tutti i hit lib fino alla fatal_finale
#
# Timeline chiave:
#   t=  900  AoV (CD 8s → exp 8900ms)
#   t= 2000  Chromatic (CD 8s → exp 10000ms)
#   t= 3700  Forte  (riduce CD AoV di 7s → exp 1900ms)
#   t= 5300  Lib EoNW (tango 4500ms → scade 9800ms, debuff 5000ms → scade 10300ms)
#   t= 9300  Fatal Finale (tango ancora attivo: 9300 < 9800 ✓, lock fino 10200ms)
#   t=10300  AoV  (lock fatale scaduto @10200ms ✓, tango scaduto @9800ms ✓)
#   t=11400  Chromatic  (AoV lock @11400ms ✓, CD exp @10000ms ✓, 3 crystals ✓)
#   t=12700  Outro  →  hit a 12950ms < 13300ms  ✓
_TEST_ROTATION: list[tuple[str, int, dict]] = [
    # (action_id, t_ms, params)
    ("intro_wintertime_aria",     0,     {}),                     # +3 crystals, +30 sub → 60 tot
    ("skill_art_of_violence",     900,   {}),                     # +3 crystals → 6, CD→8900ms
    ("skill_chromatic_splendor",  2000,  {"consume_crystals": 6}),# −6 crystals, +60 sub → 120, Final Bow, CD→10000ms
    ("forte_imminent_oblivion",   3700,  {}),                     # −120 sub, riduce CD AoV (8900−7000=1900ms)
    ("lib_era_of_new_wave",       5300,  {}),                     # tango 4500ms→9800ms, debuff 5000ms→10300ms
    ("lib_death_knell",           6500,  {}),                     # +1 meta_vector → 1
    ("lib_death_knell",           7200,  {}),                     # +1 meta_vector → 2
    ("lib_death_knell",           7900,  {}),                     # +1 meta_vector → 3
    ("lib_death_knell",           8600,  {}),                     # +1 meta_vector → 4
    ("lib_fatal_finale",          9300,  {}),                     # −4 meta_vectors, tango @9300<9800 ✓
    ("skill_art_of_violence",     10300, {}),                     # lock fatale scade 10200ms ✓, tango scaduto @9800 ✓, +3 crystals
    ("skill_chromatic_splendor",  11400, {"consume_crystals": 3}),# AoV lock scade 11400ms ✓, CD exp @10000ms ✓, −3 crystals
    ("outro_closing_remark",      12700, {}),                     # Chromatic lock scade 12700ms ✓, hit @12950ms < 13300ms ✓
]


def main():
    # ── header ────────────────────────────────────────────────────────────
    console.print(
        Panel(
            Text("WuWa DPS Simulator", style="bold magenta", justify="center"),
            subtitle="[dim]test_basic_attack[/dim]",
            border_style="magenta",
            expand=False,
            padding=(0, 4),
        )
    )

    game_data = GameData(characters_to_load=["carlotta"])
    world = World(game_data=game_data)
    sim = Simulator(world)

    # Systems order matters
    sim.systems.append(ActionSystem())
    sim.systems.append(DamageSystem())
    damage_log = DamageLogSystem()
    sim.systems.append(damage_log)

    # Create entities
    actor = world.create_entity()
    enemy = world.create_entity()

    # ── actor components ──────────────────────────────────────────────────
    world.add_component(actor, CharacterIdComponent(character_id="carlotta"))

    world.add_component(actor, CharacterAttackStatsComponent(
        level=90,
        atk=3200.0,
        crit_dmg=3.458 + 0.25,
        crit_rate=0.5 + 0.125,
        dmg_bonus={
            BonusType.SKILL_DMG: 1.134,
            BonusType.GLACIO: 1.0,
            BonusType.ALL: 0.24 + 0.1,
        },
        dmg_amplify={
            BonusType.ALL: 0.15 + 0.15,
        },
        special_dmg=1.0,
        res_pen=0.0,
        def_ignore=0.18,
    ))

    world.add_component(actor, SkillLevelComponent(
        basic_attack_level=10,
        resonance_skill_level=10,
        resonance_liberation_level=10,
        forte_circuit_level=10,
        intro_skill_level=10,
    ))

    # Costruisce ResourceComponent dai dati del personaggio
    resources_json = game_data.action_catalog["carlotta"]["resources"]
    resource_comp = ResourceComponent({
        r["resource_id"]: {"value": r.get("start", 0), "max": r.get("max", None)}
        for r in resources_json.get("resources", [])
    })
    # Rotation standard parte con 30 Substance già accumulati
    resource_comp.resources["substance"]["value"] = 30
    world.add_component(actor, resource_comp)

    world.add_component(actor, CharacterStateComponent())
    world.add_component(actor, CooldownComponent())
    modifiers_json = game_data.action_catalog["carlotta"]["modifiers"]
    world.add_component(actor, ModifierComponent(modifiers=modifiers_json.get("modifiers", [])))
    world.add_component(actor, ActionLockComponent(locked_until_ms=0))
    world.add_component(actor, TargetComponent(target_entity_id=enemy))

    # ── enemy components ──────────────────────────────────────────────────
    world.add_component(enemy, TargetStatsComponent(
        base_res=0.1,
        level=90,
        negative_amplifiers={},
    ))

    # ── schedule rotation ─────────────────────────────────────────────────
    for action_id, t_ms, params in _TEST_ROTATION:
        sim.scheduler.schedule_at(
            ActionRequestEvent(
                source_entity=actor,
                timestamp=t_ms,
                actor=actor,
                action_id=action_id,
                params=params if params else None,
            ),
            t_ms,
            current_time_ms=0,
        )

    # ── combat log header ─────────────────────────────────────────────────
    console.print()
    console.print(Rule("[bold]Combat Log[/bold]", style="dim"))
    console.print()

    # ── run simulation ────────────────────────────────────────────────────
    sim.run_until(SIM_DURATION_MS)

    # ── summary ───────────────────────────────────────────────────────────
    console.print()
    console.print(Rule("[bold]Summary[/bold]", style="dim"))

    dps = damage_log.total_damage / (SIM_DURATION_MS / 1000) if SIM_DURATION_MS > 0 else 0.0

    table = Table(show_header=True, header_style="bold cyan", border_style="dim", expand=False)
    table.add_column("Metric", style="bold white", no_wrap=True)
    table.add_column("Value", style="bold green", justify="right")

    table.add_row("Sim duration",   f"{SIM_DURATION_MS} ms")
    table.add_row("Total hits",     str(damage_log.hit_count))
    table.add_row("Total damage",   f"{damage_log.total_damage:,.1f}")
    table.add_row("DPS",            f"{dps:,.1f}")

    console.print(table)
    console.print()


if __name__ == "__main__":
    main()
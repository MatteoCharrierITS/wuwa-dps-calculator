# engine/systems/damage_log_system.py

from rich.text import Text
from engine.ecs.system import System
from engine.events.action_executed_event import ActionExecutedEvent
from engine.events.combat_events.damage_dealt_event import DamageDealtEvent
from engine.events.resource_events import ResourceChangedEvent
from engine.events.state_changed_event import StateChangedEvent
from engine.utils.logger import console, attr_color, dmg_type_label

_PAD = "                 "   # indentazione righe di dettaglio


class DamageLogSystem(System):
    """
    Legge ActionExecutedEvent, StateChangedEvent, ResourceChangedEvent
    e DamageDealtEvent per produrre un log leggibile e dettagliato.
    """

    def __init__(self) -> None:
        super().__init__()
        self.total_damage: float = 0.0
        self.hit_count: int = 0

    def update(self, world) -> None:

        # ── 1. azione eseguita (intestazione sezione) ─────────────────────────
        for ev in world.events(ActionExecutedEvent):
            console.print()
            line = Text()
            line.append(f" t={ev.timestamp:>6}ms ", style="dim cyan")
            line.append(" │ ", style="dim white")
            line.append(" ACTION ", style="bold black on bright_white")
            line.append(f"  {ev.action_id}", style="bold white")
            line.append(f"  [{ev.kind.upper()}]", style="dim yellow")
            tags_str = "  ".join(ev.tags)
            if tags_str:
                line.append(f"  {tags_str}", style="dim cyan")
            console.print(line)

        # ── 2. state changes ──────────────────────────────────────────────────
        for ev in world.events(StateChangedEvent):
            arrow = "▲" if ev.enabled else "▼"
            color = "green" if ev.enabled else "red"
            badge_style = "bold white on dark_green" if ev.enabled else "bold white on dark_red"
            line = Text()
            line.append(f" t={ev.timestamp:>6}ms ", style="dim cyan")
            line.append(" │ ", style="dim white")
            line.append(f" STATE{arrow} ", style=badge_style)
            line.append(f"  {ev.state_id}", style=f"bold {color}")
            if ev.expiry_ms is not None:
                line.append(f"  (until {ev.expiry_ms}ms)", style="dim white")
            if ev.trigger:
                line.append(f"  ← {ev.trigger}", style="dim white")
            console.print(line)

        # ── 3. resource changes ───────────────────────────────────────────────
        for ev in world.events(ResourceChangedEvent):
            sign  = "+" if ev.delta >= 0 else ""
            color = "green" if ev.delta >= 0 else "red"
            badge_style = "bold white on dark_green" if ev.delta >= 0 else "bold white on dark_red"
            line = Text()
            line.append(f" t={ev.timestamp:>6}ms ", style="dim cyan")
            line.append(" │ ", style="dim white")
            line.append(" RES ", style=badge_style)
            line.append(f"  {ev.resource_id:<22}", style="white")
            line.append(f"{sign}{ev.delta:>+4}", style=f"bold {color}")
            line.append("  →  ", style="dim white")
            line.append(f"{ev.new_value}", style=f"bold {color}")
            console.print(line)

        # ── 4. hit events ─────────────────────────────────────────────────────
        for ev in world.events(DamageDealtEvent):
            self.total_damage += ev.amount
            self.hit_count    += 1
            color = attr_color(ev.damage_attribute)

            # riga principale
            line = Text()
            line.append(f" t={ev.timestamp:>6}ms ", style="dim cyan")
            line.append(" │ ", style="dim white")
            line.append(" HIT ", style="bold white on red")
            line.append(f"  {ev.amount:>10,.1f}", style=f"bold {color}")
            line.append("  ", style="")
            types_str = " + ".join(dmg_type_label(dt) for dt in ev.damage_types)
            line.append(types_str, style=color)
            line.append(f" [{ev.damage_attribute.name}]", style=f"dim {color}")
            line.append("   │  ", style="dim white")
            line.append(f"#{ev.source_entity}", style="bold white")
            line.append(" → ", style="dim white")
            line.append(f"#{ev.target}", style="bold white")
            console.print(line)

            # riga breakdown MV
            mv_eff = ev.mv_base * ev.mv_multiplier
            detail = Text()
            detail.append(_PAD, style="")
            detail.append(" │  ", style="dim white")
            detail.append("MV ", style="dim white")
            detail.append(f"{ev.mv_base:.4f}", style="dim yellow")
            if ev.mv_multiplier != 1.0:
                detail.append(f" × {ev.mv_multiplier:.2f}", style="bold yellow")
                detail.append(f" = {mv_eff:.4f}", style="yellow")
            detail.append("   base ", style="dim white")
            detail.append(f"{ev.base_dmg:>10,.1f}", style="dim yellow")
            detail.append("   ×res ", style="dim white")
            detail.append(f"{ev.res_mult:.4f}", style="dim cyan")
            detail.append("   ×bonus ", style="dim white")
            detail.append(f"{ev.bonus_mult:.4f}", style="dim magenta")
            console.print(detail)

            # riga modifier attivi (se presenti)
            if ev.applied_modifiers:
                mod_line = Text()
                mod_line.append(_PAD, style="")
                mod_line.append(" │  ", style="dim white")
                mod_line.append("modifiers: ", style="dim white")
                mod_line.append("  ".join(ev.applied_modifiers), style="bold yellow")
                console.print(mod_line)
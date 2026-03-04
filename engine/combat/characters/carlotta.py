"""
Carlotta — Burst Rotation (13.3s)
Standalone: legge game_data/characters/carlotta.json e stampa la rotation completa.
"""

from __future__ import annotations
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich.text import Text
from rich import box

# ── config ──────────────────────────────────────────────────────────────────
CHARACTER_LEVEL: int = 90       # livello del personaggio
SKILL_LEVEL: int = 10           # livello delle skill (1-10)

# ── costanti per Final Bow ────────────────────────────────────────────────────
FINAL_BOW_MV_BONUS: float = 0.80   # +80% MV su Era, Death Knell, Fatal Finale

# ── path JSON ────────────────────────────────────────────────────────────────
_JSON_PATH = Path(__file__).parents[3] / "game_data" / "characters" / "carlotta.json"

console = Console(highlight=False)


# ── dataclasses ──────────────────────────────────────────────────────────────
@dataclass
class HitInstance:
    name: str
    mv_pct: float           # MV% dal JSON (es. 72.49)
    mv_multiplier: float    # moltiplicatore extra (es. 1.80 con Final Bow)
    hit_count: int
    damage_type: str
    attribute: str
    timestamp_ms: int       # ms relativi all'inizio dell'azione

    @property
    def effective_mv_pct(self) -> float:
        return self.mv_pct * self.mv_multiplier


@dataclass
class ResourceDelta:
    substance: int = 0
    moldable_crystals: int = 0
    meta_vectors: int = 0
    notes: list[str] = field(default_factory=list)


@dataclass
class RotationStep:
    step_name: str
    duration_ms: int
    hits: list[HitInstance]
    resource_delta: ResourceDelta
    section_notes: list[str] = field(default_factory=list)


# ── helpers ───────────────────────────────────────────────────────────────────
def _load_json() -> dict:
    with open(_JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def _interpolate_atk(level: int, breakpoints: list[dict]) -> float:
    """Interpola linearmente base ATK per un dato livello."""
    # Ogni coppia di breakpoint consecutivi con lo stesso ascensionPhase
    # forma un segmento. Troviamo quello che contiene `level`.
    for i in range(len(breakpoints) - 1):
        lo, hi = breakpoints[i], breakpoints[i + 1]
        lo_lvl = int(lo["level"].split("/")[0])
        hi_lvl = int(hi["level"].split("/")[1])
        lo_max = int(lo["level"].split("/")[1])

        # Stesso segmento: level va da lo_min a lo_max (fase lo)
        # oppure da lo_max a hi_max (fase hi)
        lo_min = int(lo["level"].split("/")[0])
        if lo_min <= level <= lo_max:
            t = (level - lo_min) / (lo_max - lo_min) if lo_max != lo_min else 0
            return lo["baseATK"] + t * (hi["baseATK"] - lo["baseATK"])

    # Fallback: max level
    return breakpoints[-1]["baseATK"]


def _get_hits(skill_data: dict, skill_level: int) -> list[dict]:
    """Ritorna la lista di hits per il livello skill richiesto."""
    lvl_key = str(skill_level)
    if "levels" in skill_data and lvl_key in skill_data["levels"]:
        return skill_data["levels"][lvl_key]["hits"]
    if "hits" in skill_data:   # outroSkill non ha livelli
        return skill_data["hits"]
    return []


def _spread_timestamps(hits_data: list[dict], duration_ms: int) -> list[int]:
    """Distribuisce i hit linealmente nell'arco della durata."""
    total_hits = sum(h["hitCount"] for h in hits_data)
    if total_hits == 0:
        return []
    if total_hits == 1:
        return [duration_ms // 2]

    step = duration_ms / (total_hits - 1) if total_hits > 1 else duration_ms
    timestamps: list[int] = []
    idx = 0
    for h in hits_data:
        for _ in range(h["hitCount"]):
            timestamps.append(round(idx * step))
            idx += 1
    return timestamps


def _make_hits(hits_data: list[dict], duration_ms: int,
               damage_type: str, attribute: str,
               mv_multiplier: float = 1.0) -> list[HitInstance]:
    """Costruisce la lista di HitInstance da raw JSON hits."""
    timestamps = _spread_timestamps(hits_data, duration_ms)
    result: list[HitInstance] = []
    ts_idx = 0
    for h in hits_data:
        for _ in range(h["hitCount"]):
            result.append(HitInstance(
                name=h["name"],
                mv_pct=h["multiplierPct"],
                mv_multiplier=mv_multiplier,
                hit_count=1,
                damage_type=damage_type,
                attribute=attribute,
                timestamp_ms=timestamps[ts_idx],
            ))
            ts_idx += 1
    return result


# ── build rotation ────────────────────────────────────────────────────────────
def build_rotation(data: dict, char_level: int, skill_level: int) -> tuple[list[RotationStep], float]:
    skills = data["skills"]
    attr  = "GLACIO"   # "Attribute.GLACIO" → strip per display
    dtype = "SKILL_DMG"

    # Durate in ms — somma = 13300ms (13.3s)
    # Distribuite manualmente per corrispondere all'animazione reale
    DURATIONS = {
        "intro":           1200,
        "skill1":          1200,
        "chromatic1":      1500,
        "midair":           300,
        "forte":           2500,
        "ult_initial":      500,
        "death_knell_1":    500,
        "death_knell_2":    500,
        "death_knell_3":    500,
        "death_knell_4":    500,
        "fatal_finale":     500,
        "skill2":          1200,
        "chromatic2":      1100,
        "echo_swap":        300,
        "outro":            500,
    }
    # Verifica: sum = 12800ms
    assert sum(DURATIONS.values()) == 12800, f"Durate totali = {sum(DURATIONS.values())}ms, attese 12800ms"

    lib  = skills["resonanceLiberation"]
    sk   = skills["resonanceSkill"]
    ba   = skills["basicAttack"]
    ft   = skills["forteCircuit"]
    intr = skills["introSkill"]
    outr = skills["outroSkill"]

    lib_hits = _get_hits(lib, skill_level)
    sk_hits  = _get_hits(sk,  skill_level)
    ba_hits  = _get_hits(ba,  skill_level)
    ft_hits  = _get_hits(ft,  skill_level)
    in_hits  = _get_hits(intr, skill_level)

    # Estrai hit specifici dalla liberation
    ult_initial  = [h for h in lib_hits if "Era of New Wave" in h["name"]]
    death_knell  = [h for h in lib_hits if "Death Knell"     in h["name"]]
    fatal        = [h for h in lib_hits if "Fatal Finale"    in h["name"]]

    art_of_violence = [h for h in sk_hits if "Art of Violence" in h["name"]]
    chromatic       = [h for h in sk_hits if "Chromatic"        in h["name"]]
    mid_air_hit     = [h for h in ba_hits if h["name"] == "Mid-air Attack"]

    rotation: list[RotationStep] = []

    # 1 ─ Intro: Wintertime Aria ─────────────────────────────────────────────
    rotation.append(RotationStep(
        step_name="Intro: Wintertime Aria",
        duration_ms=DURATIONS["intro"],
        hits=_make_hits(in_hits, DURATIONS["intro"], dtype, attr),
        resource_delta=ResourceDelta(substance=30, moldable_crystals=3,
                                     notes=["+30 Substance", "+3 Moldable Crystals"]),
    ))

    # 2 ─ Skill: Art of Violence ─────────────────────────────────────────────
    rotation.append(RotationStep(
        step_name="Skill: Art of Violence",
        duration_ms=DURATIONS["skill1"],
        hits=_make_hits(art_of_violence, DURATIONS["skill1"], dtype, attr),
        resource_delta=ResourceDelta(moldable_crystals=3,
                                     notes=["+3 Moldable Crystals"]),
    ))

    # 3 ─ Skill: Chromatic Splendor (consuma 6 MC → +60 Sub → Final Bow) ────
    rotation.append(RotationStep(
        step_name="Skill: Chromatic Splendor",
        duration_ms=DURATIONS["chromatic1"],
        hits=_make_hits(chromatic, DURATIONS["chromatic1"], dtype, attr),
        resource_delta=ResourceDelta(substance=60, moldable_crystals=-6,
                                     notes=["Consume 6 MC → +60 Substance (→ 120)", "Enter FINAL BOW"]),
        section_notes=["Final Bow attivo: +80% MV su Ult, Death Knell, Fatal Finale"],
    ))

    # 4 ─ Mid-Air Attack ──────────────────────────────────────────────────────
    rotation.append(RotationStep(
        step_name="Mid-Air Attack",
        duration_ms=DURATIONS["midair"],
        hits=_make_hits(mid_air_hit, DURATIONS["midair"], dtype, attr),
        resource_delta=ResourceDelta(notes=["Ritorno a terra"]),
    ))

    # 5 ─ Forte: Imminent Oblivion (consuma 120 Substance) ───────────────────
    rotation.append(RotationStep(
        step_name="Forte: Imminent Oblivion",
        duration_ms=DURATIONS["forte"],
        hits=_make_hits(ft_hits, DURATIONS["forte"], dtype, attr),
        resource_delta=ResourceDelta(substance=-120,
                                     notes=["Consume 120 Substance"]),
        section_notes=["Riduce CD di Resonance Skill"],
    ))

    # 6 ─ Ult: Era of New Wave (Final Bow → +80% MV) ─────────────────────────
    rotation.append(RotationStep(
        step_name="Ultimate: Era of New Wave",
        duration_ms=DURATIONS["ult_initial"],
        hits=_make_hits(ult_initial, DURATIONS["ult_initial"], dtype, attr,
                        mv_multiplier=1 + FINAL_BOW_MV_BONUS),
        resource_delta=ResourceDelta(notes=["Twilight Tango inizia", "Final Bow → +80% MV"]),
    ))

    # 7-10 ─ Death Knell x4 ───────────────────────────────────────────────────
    for i in range(1, 5):
        key = f"death_knell_{i}"
        rotation.append(RotationStep(
            step_name=f"Ultimate: Death Knell #{i}",
            duration_ms=DURATIONS[key],
            hits=_make_hits(death_knell, DURATIONS[key], dtype, attr,
                            mv_multiplier=1 + FINAL_BOW_MV_BONUS),
            resource_delta=ResourceDelta(meta_vectors=1,
                                         notes=["+1 Meta Vector"]),
        ))

    # 11 ─ Fatal Finale ───────────────────────────────────────────────────────
    rotation.append(RotationStep(
        step_name="Ultimate: Fatal Finale",
        duration_ms=DURATIONS["fatal_finale"],
        hits=_make_hits(fatal, DURATIONS["fatal_finale"], dtype, attr,
                        mv_multiplier=1 + FINAL_BOW_MV_BONUS),
        resource_delta=ResourceDelta(meta_vectors=-4, notes=["Consume 4 Meta Vectors"]),
    ))

    # 12 ─ Skill: Art of Violence 2 ───────────────────────────────────────────
    rotation.append(RotationStep(
        step_name="Skill: Art of Violence (2)",
        duration_ms=DURATIONS["skill2"],
        hits=_make_hits(art_of_violence, DURATIONS["skill2"], dtype, attr),
        resource_delta=ResourceDelta(moldable_crystals=3,
                                     notes=["+3 Moldable Crystals"]),
    ))

    # 13 ─ Skill: Chromatic Splendor 2 (consuma 3 MC → +30 Sub) ──────────────
    rotation.append(RotationStep(
        step_name="Skill: Chromatic Splendor (2)",
        duration_ms=DURATIONS["chromatic2"],
        hits=_make_hits(chromatic, DURATIONS["chromatic2"], dtype, attr),
        resource_delta=ResourceDelta(substance=30, moldable_crystals=-3,
                                     notes=["Consume 3 MC → +30 Substance"]),
    ))

    # 14 ─ Echo / Swap Cancel ─────────────────────────────────────────────────
    rotation.append(RotationStep(
        step_name="Echo (Swap Cancel)",
        duration_ms=DURATIONS["echo_swap"],
        hits=[],
        resource_delta=ResourceDelta(notes=["No damage — animation cancel"]),
    ))

    # 15 ─ Outro ─────────────────────────────────────────────────────────────
    outro_hit = _get_hits(outr, skill_level)
    rotation.append(RotationStep(
        step_name="Outro: Closing Remark",
        duration_ms=DURATIONS["outro"],
        hits=_make_hits(outro_hit, DURATIONS["outro"], dtype, attr),
        resource_delta=ResourceDelta(notes=["Off-field swap"]),
    ))

    total_s = sum(DURATIONS.values()) / 1000
    return rotation, total_s


# ── print ─────────────────────────────────────────────────────────────────────
def _resource_bar(value: int, max_val: int, width: int = 12) -> str:
    filled = int(round(value / max_val * width))
    return "█" * filled + "░" * (width - filled)


def print_rotation(rotation: list[RotationStep], base_atk: float,
                   char_level: int, skill_level: int, total_s: float) -> None:

    console.print()
    console.print(Panel(
        Text(f"Carlotta  ·  Burst Rotation  ·  {total_s:.1f}s",
             style="bold magenta", justify="center"),
        subtitle=f"[dim]Lv {char_level}  |  Skill Lv {skill_level}  |  Base ATK {base_atk:.1f}[/dim]",
        border_style="magenta", expand=False, padding=(0, 4),
    ))

    # Stato risorse
    substance = 30
    mc = 0
    meta = 0
    t_ms = 0

    for step_idx, step in enumerate(rotation, start=1):
        # ── header azione ──
        console.print()
        console.print(Rule(
            f"[bold cyan]{step_idx:02d}[/bold cyan]  "
            f"[bold white]{step.step_name}[/bold white]  "
            f"[dim]{step.duration_ms}ms[/dim]",
            style="dim",
        ))

        # ── note sezione ──
        for note in step.section_notes:
            console.print(f"  [bold yellow]⚑ {note}[/bold yellow]")

        if step.hits:
            tbl = Table(
                box=box.SIMPLE_HEAD,
                show_header=True,
                header_style="bold dim",
                border_style="dim",
                expand=False,
                padding=(0, 1),
            )
            tbl.add_column("t (ms)", style="dim cyan",   justify="right", no_wrap=True)
            tbl.add_column("Hit name",                   no_wrap=False)
            tbl.add_column("MV%",     style="bold green", justify="right", no_wrap=True)
            tbl.add_column("×MV",     style="dim yellow", justify="right", no_wrap=True)
            tbl.add_column("Eff MV%", style="bold bright_green", justify="right", no_wrap=True)
            tbl.add_column("Type",    style="dim white",  no_wrap=True)
            tbl.add_column("Attr",    style="cyan",       no_wrap=True)

            for hit in step.hits:
                abs_t = t_ms + hit.timestamp_ms
                mult_str = f"×{hit.mv_multiplier:.2f}" if hit.mv_multiplier != 1.0 else "—"
                eff = f"{hit.effective_mv_pct:.2f}%"
                tbl.add_row(
                    str(abs_t),
                    hit.name,
                    f"{hit.mv_pct:.2f}%",
                    mult_str,
                    eff,
                    hit.damage_type,
                    hit.attribute,
                )
            console.print(tbl)
        else:
            console.print("  [dim](nessun hit)[/dim]")

        # ── aggiorna risorse ──
        rd = step.resource_delta
        substance   = max(0, min(120, substance   + rd.substance))
        mc          = max(0, min(6,   mc          + rd.moldable_crystals))
        meta        = max(0, min(4,   meta        + rd.meta_vectors))
        t_ms       += step.duration_ms

        # ── barra risorse ──
        res_line = Text()
        res_line.append("  Substance  ", style="dim")
        sub_color = "bright_green" if substance == 120 else "green" if substance > 60 else "yellow"
        res_line.append(_resource_bar(substance, 120), style=sub_color)
        res_line.append(f" {substance}/120  ", style=sub_color)
        res_line.append("  MC  ", style="dim")
        res_line.append("◆" * mc + "◇" * (6 - mc), style="bright_cyan")
        res_line.append(f" {mc}/6", style="bright_cyan")
        if meta > 0:
            res_line.append("  Meta  ", style="dim")
            res_line.append("▲" * meta + "△" * (4 - meta), style="bright_yellow")
            res_line.append(f" {meta}/4", style="bright_yellow")
        if rd.notes:
            res_line.append("  [dim]← " + "  |  ".join(rd.notes) + "[/dim]")
        console.print(res_line)

    console.print()
    console.print(Rule("[bold]Fine rotation[/bold]", style="dim"))
    console.print(f"  [dim]Durata totale:[/dim] [bold white]{total_s:.1f}s[/bold white]")
    console.print()


# ── entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Permette di passare il livello come argomento: python carlotta.py 90 10
    char_level  = int(sys.argv[1]) if len(sys.argv) > 1 else CHARACTER_LEVEL
    skill_level = int(sys.argv[2]) if len(sys.argv) > 2 else SKILL_LEVEL

    data = _load_json()
    base_atk = _interpolate_atk(char_level, data["baseStatsScaling"]["breakpoints"])
    rotation, total_s = build_rotation(data, char_level, skill_level)
    print_rotation(rotation, base_atk, char_level, skill_level, total_s)

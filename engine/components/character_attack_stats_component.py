from __future__ import annotations
from engine.ecs.component import Component
from engine.utils.damage_types import BonusType


class CharacterAttackStatsComponent(Component):
    def __init__(
            self,
            # ── Base DMG ──────────────────────────────────────────────
            atk: float = 0.0,
            flat_dmg: float = 0.0,          # Flat Damage (additive, pre-bonus)
            flat_dmg_bonus_pct: float = 0.0, # % Flat DMG Bonus

            # ── Crit ─────────────────────────────────────────────────
            crit_rate: float = 0.0,         # 0.0 – 1.0
            crit_dmg: float = 1.5,          # moltiplicatore (1.5 = +150%)

            # ── DMG Bonuses (somma nel system prima del resolver) ─────
            # dict[BonusType, float]  es. {BonusType.BASIC_DMG: 0.20, BonusType.FUSION: 0.15}
            dmg_bonus: dict[BonusType, float] | None = None,

            # ── Amplify ───────────────────────────────────────────────
            dmg_amplify: dict[BonusType, float] | None = None,       # moltiplicatore (1.0 = nessun amplify)

            # ── Special DMG ───────────────────────────────────────────
            special_dmg: float = 1.0,       # moltiplicatore speciale

            # ── Penetration / Ignore ──────────────────────────────────
            res_pen: float = 0.0,           # RES PEN (riduce REStot nemico)
            def_ignore: float = 0.0,        # DEF Ignore (0.0 – 1.0)

            # ── Livello attaccante (per Def Multiplier) ───────────────
            level: int = 1,
        ):

        self.atk = atk
        self.flat_dmg = flat_dmg
        self.flat_dmg_bonus_pct = flat_dmg_bonus_pct

        self.crit_rate = crit_rate
        self.crit_dmg = crit_dmg

        self.dmg_bonus: dict[BonusType, float] = dmg_bonus if dmg_bonus is not None else {}

        self.dmg_amplify: dict[BonusType, float] = dmg_amplify if dmg_amplify is not None else {}
        self.special_dmg = special_dmg

        self.res_pen = res_pen
        self.def_ignore = def_ignore

        self.level = level
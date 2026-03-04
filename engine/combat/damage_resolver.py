def damage(
        flat_dmg: float,
        percent_flat_bonus: float,
        attribute_scaling_value: float,
        mv: float,
        base_res_enemy: float,
        res_pen_attacker: float,
        lvl_attacker: int,
        def_ignore: float,
        lvl_target: int,
        dmg_reduction_base: float,
        dmg_reduction_bonus: float,
        el_reduction_base: float,
        el_reduction_bonus: float,
        bonuses: dict[str, float],
        amplifyes: dict[str, float],
        special_dmg_multiplier: float,
        crit_dmg: float,
        crit_rate: float
):
    return round(
        base_damage(
            flat_dmg,
            percent_flat_bonus,
            attribute_scaling_value,
            mv
        ) * resistance(
            base_res_enemy,
            res_pen_attacker,
            lvl_attacker,
            def_ignore,
            lvl_target,
            dmg_reduction_base,
            dmg_reduction_bonus,
            el_reduction_base,
            el_reduction_bonus
        ) * bonus(
            bonuses,
            amplifyes,
            special_dmg_multiplier,
            crit_dmg,
            crit_rate,
        ),
        2,
    )


def base_damage(flat_dmg=0.0, percent_flat_bonus=0.0, attribute_scaling_value=0.0, mv=0.0):
    # Base DMG = Base Ability DMG * (1 + %flat_bonus) + flat_dmg
    return base_ability_damage(attribute_scaling_value, mv) * (1 + percent_flat_bonus) + flat_dmg


def base_ability_damage(attr: float, mv: float):
    return attr * mv


def resistance_value(
        base_res_enemy: float,
        res_pen_attacker: float,
        lvl_attacker: int,
        def_ignore: float,
        lvl_target: int,
        dmg_reduction_base: float,
        dmg_reduction_bonus: float,
        el_reduction_base: float,
        el_reduction_bonus: float
) -> float:
    """Alias che restituisce solo il moltiplicatore di resistenza (res + def), per il breakdown."""
    return resistance(
        base_res_enemy, res_pen_attacker,
        lvl_attacker, def_ignore, lvl_target,
        dmg_reduction_base, dmg_reduction_bonus,
        el_reduction_base, el_reduction_bonus,
    )


def resistance(
        base_res_enemy: float,
        res_pen_attacker: float,
        lvl_attacker: int,
        def_ignore: float,
        lvl_target: int,
        dmg_reduction_base: float,
        dmg_reduction_bonus: float,
        el_reduction_base: float,
        el_reduction_bonus: float
):
    return (
        res_multiplier(res_tot(base_res_enemy, res_pen_attacker))
        * def_multiplier(lvl_attacker, def_ignore, lvl_target)
        * dmg_reduction(dmg_reduction_base, dmg_reduction_bonus)
        * el_reduction(el_reduction_base, el_reduction_bonus)
    )


def res_multiplier(res_tot: float):
    if res_tot < 0:
        return 1 - (res_tot / 2)
    if res_tot < 0.8:
        return 1 - res_tot
    return 1 / (1 + 5 * res_tot)


def res_tot(base_res_enemy: float, res_pen_attacker: float):
    return base_res_enemy - res_pen_attacker


def def_multiplier(lvl_attacker: int, def_ignore: float, lvl_target: int):
    mod_atk = 800 + 8 * lvl_attacker
    return mod_atk / (mod_atk + eff_def_target(lvl_target) * (1 - def_ignore))


def eff_def_target(lvl_target: int):
    return 8 * lvl_target + 792


def dmg_reduction(dmg_reduction_base: float, dmg_reduction_bonus: float):
    return 1 - (dmg_reduction_base + dmg_reduction_bonus)


def el_reduction(el_reduction_base: float, el_reduction_bonus: float):
    return 1 - (el_reduction_base + el_reduction_bonus)


def bonus(bonus, amplify, special: float, crit_damage: float, crit_rate: float):
    if bonus is None:
        bonus = {}
    if amplify is None:
        amplify = {}

    dmg_bonus = 1.0
    dmg_amplify = 1.0
    dmg_special = special

    for v in bonus.values():
        dmg_bonus += v

    for v in amplify.values():
        dmg_amplify += v

    return dmg_bonus * dmg_amplify * dmg_special * crit_damage


if __name__ == "__main__":
    ATK = 2011
    MV = 6.4433 * (1 + 1.26) * (1 + 0.8)
    BASE_RES_ENEMY = 0.1
    BASE_PEN_ATTACKER = 0
    LVL_ATTACKER = 90
    DEF_IGNORE = 0.18
    LVL_ENEMY = 90
    DMG_REDUCTION_BASE = 0
    DMG_REDUCTION_BONUS = 0
    EL_REDUCTION_BASE = 0
    EL_REDUCTION_BONUS = 0
    SPECIAL_DMG_MULTIPLIER = 1.0

    FLAT_DMG = 0
    PERCENT_FLAT_BONUS = 0.0

    BONUSES = {
        "bonus": 2.134
    }
    AMPLIFYES = {
        "amp": 0.0
    }
    CRIT_DMG = 3.458
    CRIT_RATE = 0.5

    from rich import print
    dmg_value = round(
        damage(
            flat_dmg=FLAT_DMG,
            percent_flat_bonus=PERCENT_FLAT_BONUS,
            attribute_scaling_value=ATK,
            mv=MV,
            base_res_enemy=BASE_RES_ENEMY,
            res_pen_attacker=BASE_PEN_ATTACKER,
            lvl_attacker=LVL_ATTACKER,
            def_ignore=DEF_IGNORE,
            lvl_target=LVL_ENEMY,
            dmg_reduction_base=DMG_REDUCTION_BASE,
            dmg_reduction_bonus=DMG_REDUCTION_BONUS,
            el_reduction_base=EL_REDUCTION_BASE,
            el_reduction_bonus=EL_REDUCTION_BONUS,
            bonuses=BONUSES,
            amplifyes=AMPLIFYES,
            special_dmg_multiplier=SPECIAL_DMG_MULTIPLIER,
            crit_dmg=CRIT_DMG,
            crit_rate=CRIT_RATE
        ), 2

        
    )
    print(f"Damage: {dmg_value}")

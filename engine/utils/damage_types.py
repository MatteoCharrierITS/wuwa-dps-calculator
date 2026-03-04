import enum

class DamageType(enum.Enum):
    BASIC_DMG       = 1
    HEAVY_DMG       = 2
    SKILL_DMG       = 3
    LIBERATION_DMG  = 4


class BonusType(enum.Enum):
    """Chiavi per il dict dmg_bonus in StatsComponent."""
    # generici
    ALL             = 0   # si somma sempre, qualunque hit
    # per tipo di azione
    BASIC_DMG       = 1
    HEAVY_DMG       = 2
    SKILL_DMG       = 3
    LIBERATION_DMG  = 4
    # per elemento
    GLACIO          = 10
    SPECTRO         = 11
    HAVOC           = 12
    FUSION          = 13
    AERO            = 14
    ELECTRO         = 15
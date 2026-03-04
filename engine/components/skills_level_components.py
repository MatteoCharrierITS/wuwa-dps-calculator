
from engine.ecs.component import Component


class SkillLevelComponent(Component):
    def __init__(
        self,
        basic_attack_level: int = 1,
        resonance_skill_level: int = 1,
        resonance_liberation_level: int = 1,
        forte_circuit_level: int = 1,
        intro_skill_level: int = 1,
    ):
        self.skill_levels: dict[str, int] = {
            "basic_attack":        basic_attack_level,
            "resonance_skill":     resonance_skill_level,
            "resonance_liberation": resonance_liberation_level,
            "forte_circuit":       forte_circuit_level,
            "intro_skill":         intro_skill_level,
        }
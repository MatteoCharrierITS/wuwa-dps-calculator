from engine.ecs.component import Component

class TargetStatsComponent(Component):
    def __init__(
            self, 
            base_res: float,
            level: int,
            negative_amplifiers: dict[str, float]
        ):
        self.base_res = base_res
        self.level = level
        self.negative_amplifiers = negative_amplifiers
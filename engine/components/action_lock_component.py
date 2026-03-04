from engine.ecs.component import Component

class ActionLockComponent(Component):
    def __init__(self, locked_until_ms: int = 0):
        self.locked_until_ms: int = locked_until_ms
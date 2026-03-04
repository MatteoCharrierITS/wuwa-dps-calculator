from engine.ecs.component import Component

class ActiveCharacterComponent(Component):
    def __init__(self, initial_state_is_active: bool = False):
        self.is_active: bool = initial_state_is_active
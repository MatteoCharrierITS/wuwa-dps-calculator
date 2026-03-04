from engine.ecs.component import Component

class CharacterIdComponent(Component):
    def __init__(self, character_id: str = ""):
        self.character_id: str = character_id
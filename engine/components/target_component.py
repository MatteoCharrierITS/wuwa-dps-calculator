from engine.ecs.component import Component

class TargetComponent(Component):
    def __init__(self, target_entity_id):
        self.target_entity_id = target_entity_id
from engine.ecs.entity import Entity

class EntityManager:
    def  __init__(self) -> None:
        self.next_entity_id = 0

        self.entities = set()

    # Create a new entity and returns the ID of the newly created entity.
    def create_entity(self) -> int:  
        new_entity_id = self.next_entity_id
        self.next_entity_id += 1

        self.entities.add(Entity(new_entity_id))

        return new_entity_id
    
    # Remove an entity
    def remove_entity(self, entity: Entity) -> None:
        if entity in self.entities:
            self.entities.remove(entity)

    def get_entities(self) -> list[int]:
        entities = list(self.entities)
        return [entity.id for entity in entities]
    
    def entity_exists(self, entity: Entity) -> bool:
        return entity in self.entities
    


from __future__ import annotations
from typing import Iterator, Type, TypeVar, Optional
from engine.ecs.entity import Entity
from engine.world import component_store, entity_manager, event_bus

T = TypeVar("T")

class World:
    def __init__(self, scheduler=None, game_data=None):
        self.component_store = component_store.ComponentStore()
        self.entity_manager = entity_manager.EntityManager()
        self.event_bus = event_bus.EventBus()

        self.scheduler = scheduler   # Set by Simulator when the World is passed to it
        self.game_data = game_data

        self.current_time_ms: int = 0

        self.destroy_queue: set[int] = set()

    
    # ------ time ------
    def set_time(self, time_ms: int) -> None:
        self.current_time_ms = time_ms

    def advance_time(self, delta_ms: int) -> None:
        self.current_time_ms += delta_ms

    # ------ entity management ------
    def create_entity(self) -> int:
        return self.entity_manager.create_entity()
    
    def destroy_entity(self, entity_id: int) -> None:
        if self.entity_manager.entity_exists(Entity(entity_id)):
            self.destroy_queue.add(entity_id)

    def entity_exists(self, entity_id: int) -> bool:
        return self.entity_manager.entity_exists(Entity(entity_id))
    
    # ------ component management ------
    def add_component(self, entity_id: int, component_instance) -> None:
        if not self.entity_manager.entity_exists(Entity(entity_id)):
            raise ValueError(f"Entity {entity_id} does not exist")
        
        self.component_store.add_component(entity_id, component_instance)

    def remove_component(self, entity_id: int, component_type: Type) -> None:
        if not self.entity_manager.entity_exists(Entity(entity_id)):
            raise ValueError(f"Entity {entity_id} does not exist")
        
        self.component_store.remove_component(entity_id, component_type)

    def get_component(self, entity_id: int, component_type: Type) -> Optional[object]:
        if not self.entity_manager.entity_exists(Entity(entity_id)):
            raise ValueError(f"Entity {entity_id} does not exist")
        
        return self.component_store.get_component(entity_id, component_type)
    
    def has_component(self, entity_id: int, component_type: Type) -> bool:
        if not self.entity_manager.entity_exists(Entity(entity_id)):
            raise ValueError(f"Entity {entity_id} does not exist")
        
        return self.component_store.has_component(entity_id, component_type)
    
    def iter_components(self, component_type: Type) -> Iterator[tuple[int, object]]:
        """Itera su (entity_id, component_instance) per quel tipo."""
        return self.component_store.get_entities_with_component(component_type)
    

    # ------ event management ------
    def emit(self, event: object) -> None:
        self.event_bus.emit(event)

    def events(self, event_type: Type[T]) -> Iterator[T]:
        return self.event_bus.iter_events(event_type)
    
    # ------ end of tick ------
    def end_tick(self) -> None:
        """
        Fine tick:
        - applica distruzioni deferred
        - pulisce events
        """
        # destroy entities
        if self.destroy_queue:
            for entity_id in list(self.destroy_queue):
                # rimuovi componenti
                self.component_store.remove_all_components(entity_id)
                # rimuovi entity dal manager
                self.entity_manager.remove_entity(Entity(entity_id))
            self.destroy_queue.clear()

        # clear transient events
        self.event_bus.clear()

    # ------ scheduler access ------
    def schedule_in(self, event: object, delay_ms: int):
        if self.scheduler is None:
            raise RuntimeError("World has no scheduler")
        
        self.scheduler.schedule_in(event, delay_ms, self.current_time_ms)

    def schedule_at(self, event: object, time_ms: int):
        if self.scheduler is None:
            raise RuntimeError("World has no scheduler")
        
        self.scheduler.schedule_at(event, time_ms, self.current_time_ms)



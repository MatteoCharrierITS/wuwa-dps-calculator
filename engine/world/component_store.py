class ComponentStore:
    def __init__(self):
        self.stores = {
            # ComponentTypeA: {entity_id: component_instance, ...},
            # ComponentTypeB: {entity_id: component_instance, ...},
        }
    
    # Add a component instance to an entity. Raises an error if the entity already has a component of the same type.
    def add_component(self, entity_id, component_instance):
        if component_instance is None:
            raise ValueError("Component instance cannot be None")

        component_type = type(component_instance)

        if component_type not in self.stores:
            self.stores[component_type] = {}

        if entity_id in self.stores[component_type]:
            raise ValueError(f"Entity {entity_id} already has a component of type {component_type}")
        

        
        self.stores[component_type][entity_id] = component_instance


    # Remove a component instance from an entity. Raises an error if the entity does not have a component of the specified type.
    def remove_component(self, entity_id, component_type):
        if component_type not in self.stores:
            return False
        
        if entity_id not in self.stores[component_type]:
            return False
        
        del self.stores[component_type][entity_id]
        return True

    # Get a component instance of a specific type for an entity. Raises an error if the entity does not have a component of the specified type.
    def get_component(self, entity_id, component_type):
        if component_type not in self.stores:
            return None
        
        if entity_id not in self.stores[component_type]:
            return None
        
        return self.stores[component_type][entity_id]
    
    # Check if an entity has a component of a specific type. Raises an error if the component type does not exist in the component store.
    def has_component(self, entity_id, component_type):
        if component_type not in self.stores:
            return False
        
        return entity_id in self.stores[component_type]

    # Get a iterable of all entities that have a component of a specific type. Raises an error if the component type does not exist in the component store.    
    def get_entities_with_component(self, component_type):
        if component_type not in self.stores:
            yield from []
            return
        
        for (entity_id, component_instance)  in self.stores[component_type].items():
            yield (entity_id, component_instance)
    
    #remove all components associated with an entity. Raises an error if the entity ID is invalid.
    def remove_all_components(self, entity_id):
        
        for _ , entity_dict in self.stores.items():
            if entity_id in entity_dict:
                del entity_dict[entity_id]
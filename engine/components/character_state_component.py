# engine/components/character_state_component.py

from engine.ecs.component import Component


class CharacterStateComponent(Component):
    """
    Dati degli stati booleani di un'entità.
    { state_id: expiry_ms | None }  — None = permanente fino a disattivazione esplicita.
    """

    def __init__(self) -> None:
        # { state_id: expiry_ms | None }
        self.states: dict[str, int | None] = {}

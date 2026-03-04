class Entity:
    def __init__(self, id: int):
        self.id = id

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Entity):
            return self.id == other.id
        return NotImplemented

    def __repr__(self) -> str:
        return f"Entity({self.id})"
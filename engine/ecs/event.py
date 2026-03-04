class Event():
    def __init__(self, source_entity: int, timestamp: int, tags: list[str] = []) -> None:
        self.source_entity = source_entity
        self.timestamp = timestamp
        self.tags = tags 
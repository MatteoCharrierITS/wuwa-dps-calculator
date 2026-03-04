from dataclasses import dataclass

@dataclass
class Settings:
    # JSON path settings
    character_data_default_path: str = "game_data/characters/"
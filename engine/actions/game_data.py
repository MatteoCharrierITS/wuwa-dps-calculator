import json

from settings import Settings


class GameData(object):
    def __init__(self, characters_to_load: list[str] | None = None):

        if characters_to_load is None:
            characters_to_load = []

        self.action_catalog: dict[str, dict] = {}

        for character in characters_to_load:
            self.action_catalog[character] = {
                "character": load_character_data(character_id=character),
                "actions":   load_character_action_data(character_id=character),
                "resources": load_character_resource_data(character_id=character),
                "modifiers": load_character_modifier_data(character_id=character),
            }


def load_character_data(file_path: str = Settings.character_data_default_path, character_id: str = "") -> dict:

    character_path = f"{file_path}{character_id}/engine/"

    with open(f"{character_path}{character_id}.character.json", 'r') as f:
        data = json.load(f)
        print(
            f"Loaded character data for '{character_id}' from '{character_path}'")
        print(data)
    return data


def load_character_action_data(file_path: str = Settings.character_data_default_path, character_id: str = "") -> dict:

    character_path = f"{file_path}{character_id}/engine/"

    with open(f"{character_path}{character_id}.actions.json", 'r') as f:
        data = json.load(f)
        print(
            f"Loaded character action data for '{character_id}' from '{character_path}'")
    return data

def load_character_resource_data(file_path: str = Settings.character_data_default_path, character_id: str = "") -> dict:

    character_path = f"{file_path}{character_id}/engine/"

    with open(f"{character_path}{character_id}.resources.json", 'r') as f:
        data = json.load(f)
        print(
            f"Loaded character resource data for '{character_id}' from '{character_path}'")
    return data


def load_character_modifier_data(file_path: str = Settings.character_data_default_path, character_id: str = "") -> dict:

    character_path = f"{file_path}{character_id}/engine/"

    with open(f"{character_path}{character_id}.modifiers.json", 'r') as f:
        data = json.load(f)
        print(
            f"Loaded character modifier data for '{character_id}' from '{character_path}'")
    return data


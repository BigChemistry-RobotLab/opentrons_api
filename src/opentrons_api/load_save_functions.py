# Imports

## Packages
import os
import json

def load_settings(file_path: str):
    """
    Load settings from json file

    :param file_name: File name to load settings from
    """
    if os.path.exists(file_path):
        with open(file_path, "r") as file:
            return json.load(file)

def save_settings(settings, file_path="settings.json"):
    """
    Save settings to json file

    :param settings: Settings to save
    :param file_path: str
    """
    with open(file_path, "w") as file:
        json.dump(settings, file, indent=4)



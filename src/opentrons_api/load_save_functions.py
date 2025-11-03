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

def save_settings(settings, file_path: str = None):
    """
    Save settings to json file

    :param settings: Settings to save
    """
    if file_path is None:
        file_path = f"{settings['OUTPUT_FOLDER']}/{settings['EXP_TAG']}/{settings['META_DATA_FOLDER']}/settings.json"
    with open(file_path, "w") as file:
        json.dump(settings, file, indent=4)



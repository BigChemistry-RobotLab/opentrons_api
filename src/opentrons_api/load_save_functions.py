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
    file_settings = settings["file_settings"]
    if file_path is None:
        file_path = f"{file_settings['output_folder']}/{file_settings['exp_tag']}/{file_settings['meta_data_folder']}/settings.json"
    with open(file_path, "w") as file:
        json.dump(settings, file, indent=4)



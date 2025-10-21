# Imports

## Packages
import os
import json
import csv
import pandas as pd

def load_settings(file_path="config/settings.json"):
    """
    Load settings from json file

    :param file_name: File name to load settings from
    """
    if os.path.exists(file_path):
        with open(file_path, "r") as file:
            return json.load(file)

# def save_settings(settings, file_name="settings.json"):
#     """
#     Save settings to json file

#     :param settings: Settings to save
#     :param file_name: File name to save settings to
#     """
#     file_path = f"settings/{file_name}"
#     with open(file_path, "w") as file:
#         json.dump(settings, file, indent=4)


# def save_settings_meta_data(settings: dict):
#     file_path = f"experiments/{settings['EXPERIMENT_NAME']}/meta_data/settings.json"
#     with open(file_path, "w") as file:
#         json.dump(settings, file, indent=4)


# def save_instances_to_csv(instances, filename):
#     # Get the attribute names from the first instance
#     fieldnames = [attr for attr in vars(instances[0])]

#     with open(filename, mode="w", newline="") as file:
#         writer = csv.DictWriter(file, fieldnames=fieldnames)

#         # Write the header
#         writer.writeheader()

#         # Write the data rows
#         for instance in instances:
#             writer.writerow(vars(instance))


# def load_info(file_name: str):
#     settings = load_settings()
#     file_path = f"{settings['OUTPUT_FOLDER']}/meta_data"
#     return pd.read_csv(f"{file_path}/{file_name}")



if __name__ == "__main__":
    settings = load_settings()
    print(settings)

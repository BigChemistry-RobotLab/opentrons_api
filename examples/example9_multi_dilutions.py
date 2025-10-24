import pandas as pd
import os
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings, set output folder and import formulation info
experiment_name = "example9"
settings = load_settings(file_path="config/settings.json")
settings["OUTPUT_FOLDER"] = f"data/{experiment_name}"
dilution_info_dir = "config/multi_dilution_rounds"
n_rounds = len([name for name in os.listdir(dilution_info_dir)
                if os.path.isdir(os.path.join(dilution_info_dir, name))])

# initialise platform
api = HttpAPI(settings=settings)
api.initialise()
config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()
formulator = Formulater(
    settings=settings,
    left_pipette=left_pipette,
    right_pipette=right_pipette,
    containers=containers,
)

# home robot
api.home()

# protocol
for round in range(1, n_rounds+1):
    stock_info = pd.read_csv(f"{dilution_info_dir}/round{round}/stock_info.csv")
    formulation_info = pd.read_csv(f"{dilution_info_dir}/round{round}/formulation_info.csv")
    formulator.formulate_from_csv(
        stock_info=stock_info,
        formulation_info=formulation_info,
        # mix_repeats=2
    )

# save metadata
config.save_layout_final()
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")

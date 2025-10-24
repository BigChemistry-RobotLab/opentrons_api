import pandas as pd
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings, set output folder and import formulation info
experiment_name = "example8"
settings = load_settings(file_path="config/settings.json")
settings["OUTPUT_FOLDER"] = f"data/{experiment_name}"
stock_info = pd.read_csv("config/stock_info_example.csv")
formulation_info = pd.read_csv("config/formulation_info_example.csv")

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
formulator.formulate_from_csv(
    stock_info=stock_info,
    formulation_info=formulation_info,
    # mix_repeats=2
)

# save metadata
config.save_layout_final()
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")

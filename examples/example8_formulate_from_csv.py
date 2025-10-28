import pandas as pd
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings['EXP_TAG'] = "example8"

# import stock and formulation information
stock_info = pd.read_csv("config/stock_info_example.csv")
formulation_info = pd.read_csv("config/formulation_info_example.csv")

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

# home robot
config.home()

# protocol
formulator.formulate_from_csv(
    stock_info=stock_info,
    formulation_info=formulation_info,
    # mix_repeats=2
)

# save metadata
config.save_layout_final()
save_settings(settings)
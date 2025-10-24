from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config

# import settings and set output folder
experiment_name = "example3"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"data/{experiment_name}"

# initialise platform
api = HttpAPI(settings=settings)
api.initialise()
config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()

# home robot
api.home()

# protocol
left_pipette.pick_up_tip()
left_pipette.transfer(volume=14, source=containers["2A3"], destination=containers["6A1"], touch_tip=True)
left_pipette.drop_tip()

# save meta data
config.save_layout_final()
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")
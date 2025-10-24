from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config

# import settings and set output folder
experiment_name = "example2"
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
right_pipette.pick_up_tip()
right_pipette.aspirate(volume=100, source=containers["2A3"], touch_tip=True)
right_pipette.mixing(container=containers["2A3"], volume_mix=50, repeat=3)
right_pipette.dispense(volume=100, destination=containers["6A1"], touch_tip=True, blow_out=True)
right_pipette.drop_tip()

# save meta data
config.save_layout_final()
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")

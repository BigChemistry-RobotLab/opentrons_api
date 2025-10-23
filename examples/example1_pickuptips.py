from src.utils.load_save_functions import load_settings, save_settings
from src.opentrons.http_api import HttpAPI
from src.opentrons.config import Config

# import settings and set output folder
example_name = "example1"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"examples/{example_name}"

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
left_pipette.drop_tip()
right_pipette.pick_up_tip()
right_pipette.drop_tip()

# save meta data
config.save_containers()
save_settings(settings, file_path=f"examples/{example_name}/meta_data/settings.json")

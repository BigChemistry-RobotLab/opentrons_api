from src.utils.load_save_functions import load_settings, save_settings
from src.opentrons.http_api import HttpAPI
from src.opentrons.config import Config

example_name = "example2"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"examples/{example_name}"

api = HttpAPI(settings=settings)
api.initialise()

config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()

api.home()

right_pipette.pick_up_tip()
right_pipette.aspirate(volume=100, source=containers["2A3"], touch_tip=True)
right_pipette.mixing(container=containers["2A3"], volume_mix=50, repeat=3)
right_pipette.dispense(volume=100, destination=containers["3A1"], touch_tip=True, blow_out=True)
right_pipette.drop_tip()

config.save_containers()
save_settings(settings, file_path=f"examples/{example_name}/meta_data/settings.json")

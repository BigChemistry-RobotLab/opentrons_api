from src.utils.load_save_functions import load_settings
from src.opentrons.http_api import HttpAPI
from src.opentrons.config import Config

settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = "examples/example3"

api = HttpAPI(settings=settings)
api.initialise()

config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()

api.home()

left_pipette.pick_up_tip()
left_pipette.transfer(volume=14, source=containers["2A3"], destination=containers["3A1"], touch_tip=True)
left_pipette.drop_tip()

config.save_containers()

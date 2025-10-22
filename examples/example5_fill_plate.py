from src.utils.load_save_functions import load_settings, save_settings
from src.opentrons.http_api import HttpAPI
from src.opentrons.config import Config
from src.opentrons.formulater import Formulater

example_name = "example5"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"examples/{example_name}"

api = HttpAPI(settings=settings)
api.initialise()

config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

api.home()

formulator.fill_plate(well_volume=100, well_id_stock="2A3", plate_location=3, volume_mix=50) 

config.save_containers()
save_settings(settings, file_path=f"examples/{example_name}/meta_data/settings.json")
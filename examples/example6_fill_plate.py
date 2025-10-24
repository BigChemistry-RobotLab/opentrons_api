from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set output folder
experiment_name = "example6"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"data/{experiment_name}"

# initialise platform
api = HttpAPI(settings=settings)
api.initialise()
config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

# home robot
api.home()

# protocol
formulator.fill_plate(well_volume=100, well_id_stock="2A3", plate_location=6, rows=1, cols=2)

# save metadata
config.save_layout_final()
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")
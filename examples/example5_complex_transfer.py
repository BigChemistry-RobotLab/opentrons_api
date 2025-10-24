from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set output folder
experiment_name = "example5"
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
formulator.complex_transfer(volume=20, source=containers["2A3"], destination=containers["6A1"], mix_repeat=3)
formulator.complex_transfer(volume=100, source=containers["2A3"], destination=containers["6A2"], mix_repeat=1)
formulator.complex_transfer(volume=1000, source=containers["2A3"], destination=containers["2B1"])

# save meta data
config.save_layout_final()
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")
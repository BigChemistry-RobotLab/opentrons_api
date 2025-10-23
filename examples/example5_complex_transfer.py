from src.utils.load_save_functions import load_settings, save_settings
from src.opentrons.http_api import HttpAPI
from src.opentrons.config import Config
from src.opentrons.formulater import Formulater

# import settings and set output folder
example_name = "example5"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"examples/{example_name}"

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
save_settings(settings, file_path=f"examples/{example_name}/meta_data/settings.json")
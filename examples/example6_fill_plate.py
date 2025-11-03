from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings['EXP_TAG'] = "example6"

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

# home robot
config.home()

# protocol
formulator.fill_plate(well_volume=100, well_id_stock="2A3", plate_location=6, rows=1, cols=2)

# save metadata
config.save_layout_final()
save_settings(settings)

# Log the protocol summary at the end
config.log_protocol_summary()
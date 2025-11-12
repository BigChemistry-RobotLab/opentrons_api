from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings["file_settings"]["exp_tag"] = "example7_serial_dilution"

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

# home robot
config.home()

# protocol
formulator.serial_dilution(
    row_id="6A",
    stock_id="2B1",
    solvent_id="2A3",
    well_volume=150,
    n_dil=3,
    dilution_factor=3
)

# save metadata
config.save_layout_final()
save_settings(settings)

# Log the protocol summary at the end
config.log_protocol_summary()
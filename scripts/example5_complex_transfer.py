from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings["file_settings"]["exp_tag"] = "example5_complex_transfer"

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

# home robot
config.home()

# protocol
formulator.complex_transfer(volume=20, source=containers["2A3"], destination=containers["6A1"], mix_repeat=3)
formulator.complex_transfer(volume=100, source=containers["2A3"], destination=containers["6A2"], mix_repeat=1)
formulator.complex_transfer(volume=1000, source=containers["2A3"], destination=containers["2B1"])

# save meta data
config.save_layout_final()
save_settings(settings)

# Log the protocol summary at the end
config.log_protocol_summary()
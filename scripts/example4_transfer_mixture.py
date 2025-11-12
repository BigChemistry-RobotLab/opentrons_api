from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.utils import get_well_ids_compounds

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings["file_settings"]["exp_tag"] = "example4_transfer_mixture"

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()

# home robot
config.home()

# set compounds to transfer
compounds = ["SDS", "CTAB", "C12E3"]

# protocol
for compound in compounds:
    well_id_compound = get_well_ids_compounds(containers=containers, compound=compound)[0]
    right_pipette.pick_up_tip()
    right_pipette.transfer(volume=100, source=containers[well_id_compound], destination=containers["6A1"])
    right_pipette.drop_tip()

# save meta data
config.save_layout_final()
save_settings(settings)

# Log the protocol summary at the end
config.log_protocol_summary()
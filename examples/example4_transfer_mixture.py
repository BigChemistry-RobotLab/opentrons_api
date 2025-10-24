from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config
from opentrons_api.search_containers import get_well_ids_compounds

# import settings and set output folder
experiment_name = "example4"
settings = load_settings(file_path="config/settings.json")
settings['OUTPUT_FOLDER'] = f"data/{experiment_name}"

# initialise platform
api = HttpAPI(settings=settings)
api.initialise()
config = Config(settings=settings, http_api=api)
labware = config.load_labware()
containers = config.load_containers()
left_pipette, right_pipette = config.load_pipettes()

# home robot
api.home()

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
save_settings(settings, file_path=f"data/{experiment_name}/meta_data/settings.json")

from src.http_communications import Opentrons_http_api
from src.configuration import Configuration

# initialize
api = Opentrons_http_api()
api.initialise()
config = Configuration(http_api=api)
labware = config.load_labware()
pipettes = config.load_pipettes()
containers = config.load_containers()
right_pipette = pipettes["right"]
left_pipette = pipettes["left"]

print(containers)
#! executables
# api.home()
# right_pipette.pick_up_tip()
# right_pipette.drop_tip()
"""
Example 10: Protocol Summary
This example demonstrates the protocol summary feature that logs:
- Total protocol duration
- Number of tips used by each pipette
"""

from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.pipette import Pipette

# Import settings and set experiment tag
settings = load_settings(file_path="config/settings.json")
settings['EXP_TAG'] = "example10"

# Initialize platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()

# Example protocol: Simple transfers
print("Starting protocol with transfers...")

# Get some containers using well_id (deck_position + well)
source = containers["2A3"]  # Stock rack slot 2, well A3
destination_plate = [containers[f"6A{i}"] for i in range(1, 9)]  # Plate slot 6, wells A1-A8

# Use left pipette for some transfers
for i, dest in enumerate(destination_plate[:4]):
    left_pipette.pick_up_tip()
    left_pipette.aspirate(volume=10, source=source)
    left_pipette.dispense(volume=10, destination=dest)
    left_pipette.drop_tip()

# Use right pipette for some transfers
for i, dest in enumerate(destination_plate[4:]):
    right_pipette.pick_up_tip()
    right_pipette.aspirate(volume=50, source=source)
    right_pipette.dispense(volume=50, destination=dest)
    right_pipette.drop_tip()

print("\nProtocol complete!")

# Log the protocol summary at the end
config.log_protocol_summary(left_pipette=left_pipette, right_pipette=right_pipette)

# Save metadata
config.save_layout_final()
save_settings(settings)

print("\nCheck the log file for the protocol summary!")

import pandas as pd
import os
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.http_api import HttpAPI
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

import pandas as pd
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings["file_settings"]["exp_tag"] = "example9_multi_dilutions"

# import dilution rounds
dilution_info_dir = "config/formulation_csv_multi"
n_rounds = len([name for name in os.listdir(dilution_info_dir)
                if os.path.isdir(os.path.join(dilution_info_dir, name))])

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)

# home robot
config.home()

# protocol
for round in range(1, n_rounds+1):
    stock_info = pd.read_csv(f"{dilution_info_dir}/round{round}/stock_info.csv")
    formulation_info = pd.read_csv(f"{dilution_info_dir}/round{round}/formulation_info.csv")
    formulator.formulate_from_csv(
        stock_info=stock_info,
        formulation_info=formulation_info,
        # mix_repeats=2
    )

# save metadata
config.save_layout_final()
save_settings(settings)

# Log the protocol summary at the end
config.log_protocol_summary()
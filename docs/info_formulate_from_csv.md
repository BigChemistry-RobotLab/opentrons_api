# Formulate from CSV using Custom API
## Input
We need a two csv file to inform the protocol which steps to take:
### 1. Stock information
This is the stock solutions from which the samples will be formulated from. You can find an example [here](config/stock_info_example.csv).
### 2. Formulation info
This is the formulation information how much of each stock should go to a particular container, identified by the well id. You can find an example [here](config/formulation_info_example.csv). Important is that the stock ids match. FYI motivation for stock ID is that you can have multiple containers containing the same compound but different concentration. We need to define which container we should take.
### 3. Settings
You could add these csv filepaths in `settings.json`:
```json
{
    "file_settings": {
        "stock_info_filepath": "config/formulation_csv/stock_info_example.csv",
        "formulation_info_filepath": "config/formulation_csv/formulation_info_example.csv"
    }
}
```
Alternatively, you could load in the csv files with pandas and pass it as arguments.
## Initialise platform
We need to import a formulator additionally now:
```python
import pandas as pd
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config
from opentrons_api.formulater import Formulater

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings['file_settings']['exp_tag'] = "example8"

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
formulator = Formulater(settings=settings, left_pipette=left_pipette, right_pipette=right_pipette, containers=containers)
```
## Protocol
To formulate now, is extremely simple:
```python
# protocol
formulator.formulate_from_csv(
    mix_repeats=2 # optional
)
```
The arg mix_repeats defines how many we mix after formulation.
## Output
This is exactly the same as before.
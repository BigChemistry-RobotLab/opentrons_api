# opentrons_api
`opentrons_api` is a python package to interact with Opentrons robots in a more modular way. This API is able to 1) send atomic HTTP commands to your Opentrons platform, 2) have higher abstraction object such as pipettes or containers to easily interface with 3) is able to track content in containers, including compounds and corresponding concentrations.
## Motivation
Why not use opentrons own API? The reason why I build this is to have a more modular way to use the opentrons. For example, using this API, one might easily implement:
- camera
- sensor
- robotarm
- notification system

Furthermore, you have more freedom in the API itself. You can create more complex commands, exemplified in [formulater.py](src/opentrons_api/formulater.py), in which:
- a transfer command which can take higher volumes than the maximum volumes of the pipettes
- serial dilution
- formulate from csv file

## Installation

Follow these steps to set up the `opentrons_api` package locally:

1. **Clone the repository**  
   Open your terminal and run:  
   ```bash
   git clone https://github.com/BigChemistry-RobotLab/opentrons_api
   ```
2. **Activate your virtual environment**  
   If you are using conda:
   ```bash
   conda activate myenv
   ```
   Or with venv (Linux/MacOS):
   ```bash
    python -m venv myenv
    source myenv/bin/activate
   ```
3. **Navigate to the repository folder**  
    ```bash
    cd opentrons_api
    ```
4. **Install the package**
   ```bash
   pip install .
   ```

## Usages
### Necessary files to provide
To use this package, three things needs to be provided:  
1. settings file (json)
2. layout file (csv)
3. folder with all custom labware definitions (json)  
#### Settings.json
In this settings file we define general settings of the robotic platform as well as the certain paths for the import and export of data:
```json
{
    "ROBOT_IP": "169.254.xxx.xx",
    "ROBOT_TYPE": "OT2",
    "LEFT_PIPETTE_NAME": "p20_single_gen2",
    "RIGHT_PIPETTE_NAME": "p300_single_gen2",
    "LEFT_PIPETTE_OFFSET": {
        "x": 0,
        "y": 0,
        "z": 0
    },
    "RIGHT_PIPETTE_OFFSET": {
        "x": 0,
        "y": 0,
        "z": 0
    },
    "CONFIG_FILEPATH": "config/layout_example.csv",
    "OUTPUT_FOLDER": "data",
    "EXP_TAG": "example",
    "CUSTOM_LABWARE_FOLDER": "config/custom_labware"
}
```
#### Layout.csv
You can check a complete example layout file [here](config/layout_example.csv). Few important remarks:  
- The labware file name needs to match with either a standard labware file or the custom labware file.
- labware name should contain 'plate', 'tube rack 50 mL', 'tube rack 15 mL', 'eppendorf rack', 'glass vial rack' or 'tips'.
- Multiple tip racks can be given. This should be number as 'tips P20, 1' and 'tips P20, 2'.
- Function is either tips or container (can be extended to each module).
- Initial volume is important as this determines the initial height to aspirate from.
- Mixtures are possible in containers. Compound 1 corresponds to concentration 1 and etc. You can say the well is empty and if it only contains water you can say the concentration is pure.

#### Folder with custom labware definitions
This folder must contain all custom labware definitions (json files, can be created [here](https://labware.opentrons.com/#/create)). The path to this folder is defined in the `settings.json` file.

### Initialise the platform
Now things are relatively straight forward :) To initialise the robotic platform, you can run:
```python
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config

# import settings and set exp tag 
settings = load_settings(file_path="config/settings.json")
settings['EXP_TAG'] = "example1"

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()

```





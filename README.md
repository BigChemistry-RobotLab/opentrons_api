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
### Input
To use this package, three things needs to be provided:  
1. settings file (json)
2. layout file (csv)
3. folder with all custom labware definitions (json)  
#### Settings.json
In this settings file (example can be found [here](config/settings_example.json)) we define general settings of the robotic platform as well as the certain paths for the import and export of data. The settings are organized into three subsections:

**General Settings:**
```json
"general_settings": {
    "simulate": true
}
```

**Robot Settings:**
```json
"robot_settings": {
    "robot_ip": "169.254.xxx.xx",
    "robot_type": "OT2",
    "left_pipette_name": "p20_single_gen2",
    "right_pipette_name": "p300_single_gen2",
    "left_pipette_offset": {
        "x": 0,
        "y": 0,
        "z": 0
    },
    "right_pipette_offset": {
        "x": 0,
        "y": 0,
        "z": 0
    },
    "well_depth_mm": 0.8
}
```

**File Settings:**
```json
"file_settings": {
    "exp_tag": "example",
    "output_folder": "output",
    "meta_data_folder": "meta_data",
    "container_data_folder": "container_data",
    "config_filepath": "config/layouts/layout_example.csv",
    "custom_labware_folder": "config/custom_labware",
    "stock_info_filepath": "config/formulation_csv/stock_info_example.csv",
    "formulation_info_filepath": "config/formulation_csv/formulation_info_example.csv"
}
```
#### Layout.csv
You can check a complete example layout file [here](config/layout_example.csv). Few important remarks:  
- The labware file name needs to match with either a standard labware file or the custom labware file.
- labware name should contain 'plate', 'tube rack 50 mL', 'tube rack 15 mL', 'eppendorf rack', 'glass vial rack' or 'tips'.
- Multiple tip racks can be given. The labware name should be then 'tips P20, 1' and 'tips P20, 2'.
- Function is either tips or container (can be extended for other modules, i.e. lightholder).
- Initial volume is important as this determines the initial height to aspirate from.
- Mixtures are possible in containers. Compound 1 corresponds to concentration 1 and etc. If container only contains water compound1 = 'water' and concentration = 'pure' (see example).
    
#### Folder with custom labware definitions
This folder must contain all custom labware definitions (json files, can be created [here](https://labware.opentrons.com/#/create)). The path to this folder is defined in the `settings.json` file under `file_settings.custom_labware_folder`.

### Simulate protocol
It is a good idea to simulate your protocol first to check for any obvious errors. This is easy to do, you just have to set the simulate variable to true in `settings.json`:
```json
{
    "general_settings": {
        "simulate": true
    }
}
```
### Initialise the platform
Now things are relatively straight forward :) To initialise the robotic platform, you can run:
```python
from opentrons_api.load_save_functions import load_settings, save_settings
from opentrons_api.config import Config

# import settings and set exp tag 
settings = load_settings(file_path="PATH_TO_SETTINGS/settings.json")

# initialise platform
config = Config(settings=settings)
left_pipette, right_pipette, containers = config.load_all()
```
Important here is that you give the path to the `settings.json` file.
### Protocol
Many functions are available in this API, definitely have a look to all the [examples](examples). Just to give an ultra simple example here:
```python
# protocol
config.home() # always home the robot first
right_pipette.pick_up_tip()
right_pipette.aspirate(volume=100, source=containers["2A3"], touch_tip=True)
right_pipette.dispense(volume=100, destination=containers["6A1"], touch_tip=True, blow_out=True)
right_pipette.drop_tip()
```
Important here is that the source or destination (which a container instance), is provided by the dict containers, keyed by well_id. Well_ids are unique identifiers for containers, create by combining the location and the well. For example, well A1 on plate located on position 2 has a well id of '2A1'.
### End of protocol
The settings and final layout, in which all containers are updated with the corresponding compounds, concentrations and volumes, can be saved:
```python
# save meta data
config.save_layout_final()
save_settings(settings)
```
### Output
In your specified output folder (`file_settings.output_folder` in `settings.json`), you can find a folder with your specified experimental tag (`file_settings.exp_tag` in `settings.json`). In here you can find two folders: `container_data` and `meta_data`. In `container data`, you can find the log file of each container. If you make module from this package, it could be usefull to store here measurement data (like pictures, spectra, etc) and key it with the well_id and labware name. In `meta_data` you can find the protocol log file, settings used in that experiment, the intitial layout file and the final layout file.

### Formulate from a csv file
See the guide for this [here](docs/info_formulate_from_csv.md).

## For devs
You can implement extra functionalities yourself, and we can merge it later. During development, run [`run_all_examples.py`](scripts/run_all_examples.py) - first in simulation, last step on opentrons itself - as unit tests.

## Notes
- only circular containers allowed at the moment
- no duplicate names for labware allowed. More specific, you can not make a custom labware with the same name as a standard opentrons labware

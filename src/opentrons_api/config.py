#TODO
# - empty plate -> 96 containers

# Imports

## Packages
import pandas as pd
import os

## Custom code
from opentrons_api.containers import *
from opentrons_api.pipette import Pipette
from opentrons_api.logger import Logger
from opentrons_api.http_api import HttpAPI
from opentrons_api.mock_http_api import MockHttpAPI

class Config:
    """
    Configuration handler for loading labware, pipettes, and containers.

    This class is responsible for:
    - Loading pipettes, type and mount specified in the settings
    - Loading labware and containers according to a configuration layout (csv file)
    - Saving the final layout to a csv file.

    Attributes:
        http_api (HttpAPI): Instance of HttpAPI used to communicate with the robot.
        settings (dict): Configuration dictionary containing paths, robot type, and pipette names.
        CUSTOM_LABWARE_FOLDER (str): Folder path for custom labware definitions.
        ROBOT_TYPE (str): Robot type, e.g., 'OT2' or 'Flex'.
        CONFIG_FILEPATH (str): Path to the configuration CSV file.
        LAYOUT (pd.DataFrame): DataFrame representing the initial protocol layout.
        RIGHT_PIPETTE_NAME (str): Name of the right pipette.
        LEFT_PIPETTE_NAME (str): Name of the left pipette.
        right_pipette_id (str | None): Loaded right pipette ID.
        left_pipette_id (str | None): Loaded left pipette ID.
        labware (dict): Loaded labware objects keyed by labware name.
        containers (dict): Loaded container objects keyed by well ID.
        logger (Logger): Logger instance for protocol events.
    """
    def __init__(self, settings: dict):
        """
        Initialize the configuration with settings and an HttpAPI instance.

        Args:
            settings (dict): Dictionary containing configuration parameters.
        
        Actions:
            - Reads layout CSV file into `self.LAYOUT`.
            - Initializes logger.
            - Saves initial layout CSV in output folder.
        """
        self.settings = settings
        if self.settings["SIMULATE"]:
            self.http_api = MockHttpAPI(settings=settings)
        else:
            self.http_api = HttpAPI(settings=settings)

        self.CUSTOM_LABWARE_FOLDER = self.settings["CUSTOM_LABWARE_FOLDER"]
        self.ROBOT_TYPE = self.settings["ROBOT_TYPE"]
        self.CONFIG_FILEPATH = self.settings["CONFIG_FILEPATH"]
        self.LAYOUT = self._load_config_file()
        self.RIGHT_PIPETTE_NAME = self.settings["RIGHT_PIPETTE_NAME"]
        self.LEFT_PIPETTE_NAME = self.settings["LEFT_PIPETTE_NAME"]
        self.right_pipette_id = None
        self.left_pipette_id = None
        self.labware = None
        self.containers = None
        self.logger = Logger(
            name="protocol",
            file_path=f"{self.settings['OUTPUT_FOLDER']}/{self.settings['EXP_TAG']}/meta_data",
        )
        # save config file in output folder
        self.LAYOUT.to_csv(f"{settings['OUTPUT_FOLDER']}/{self.settings['EXP_TAG']}/meta_data/layout_initial.csv", index=False)
    
    def load_all(self):
        labware = self.load_labware()
        containers = self.load_containers()
        left_pipette, right_pipette = self.load_pipettes()
        return left_pipette, right_pipette, containers

    def home(self):
        self.http_api.home()

    def load_pipettes(self):
        """
        Load the left and right pipettes on the robot and return their Pipette instances.

        Returns:
            tuple(Pipette, Pipette) | None: Left and right Pipette instances if successful, None on failure.
        """
        try:
            self.right_pipette_id = self.http_api.load_pipette(
                name=self.RIGHT_PIPETTE_NAME, mount="right"
            )
            right_pipette = Pipette(
                http_api=self.http_api,
                settings=self.settings,
                mount="right",
                pipette_name=self.RIGHT_PIPETTE_NAME,
                pipette_id=self.right_pipette_id,
                tips_info=self._find_tips_info(pipette_name = self.RIGHT_PIPETTE_NAME),
            )

            self.left_pipette_id = self.http_api.load_pipette(
                name=self.LEFT_PIPETTE_NAME, mount="left"
            )
            left_pipette = Pipette(
                http_api=self.http_api,
                settings=self.settings,
                mount="left",
                pipette_name=self.LEFT_PIPETTE_NAME,
                pipette_id=self.left_pipette_id,
                tips_info=self._find_tips_info(pipette_name = self.LEFT_PIPETTE_NAME),
            )
            self.logger.info("Pipettes loaded successfully.")
            return left_pipette, right_pipette
        except Exception as e:
            self.logger.error(f"Error loading pipettes: {e}")
            return None

    def load_labware(self):
        """
        Load all labware on the deck according to the protocol layout.

        Returns:
            dict: Dictionary of labware info keyed by labware name.
        
        Notes:
            - Uses `self._check_if_custom_labware` to determine custom labware.
            - Stores loaded labware in `self.labware`.
        """
        #TODO - check if no labware occupies same spot
        layout = self.LAYOUT
        labware = {}

        try:
            for position in layout["deck position"].unique():

                # robot type causes different position (int or str)
                if self.ROBOT_TYPE == "OT2":
                    position = int(position)
                elif self.ROBOT_TYPE == "Flex":
                    position = str(position)
                else:
                    self.logger.error("Robot type not known.")

                labware_df = layout[layout["deck position"] == position]
                labware_file = labware_df["labware file"].values[0]
                labware_name = labware_df["labware name"].values[0]

                # check if labware is custom
                custom_labware = self._check_if_custom_labware(labware_file)

                labware_info = self.http_api.load_labware(
                    labware_name=labware_name,
                    labware_file=labware_file,
                    location=position,
                    custom_labware=custom_labware,
                )
                labware[labware_name] = labware_info

                self.labware = labware
            self.logger.info("Labware loaded successfully.")
            return self.labware
        except Exception as e:
            self.logger.error(f"Error loading labware: {e}")

    def load_containers(self):
        """
        Initialize container objects for each well in the protocol layout.

        Returns:
            dict: Dictionary of container objects keyed by well ID.
        
        Notes:
            - Uses `_find_type` to determine the correct container class.
        """
        try:
            containers = {}
            layout = self.LAYOUT
            for i, function in enumerate(layout["function"]):
                labware_name = layout.loc[i, "labware name"]
                labware_info = self.labware[labware_name]
                location = labware_info["location"]
                well = layout.loc[i, "well"]
                initial_volume = layout.loc[i, "initial volume (mL)"]
                content = {}
                for col in layout.columns:
                    if "compound" in col:
                        compound = layout.loc[i, col]
                        concentration_col = col.replace("compound", "concentration")
                        concentration_value = layout.loc[i, concentration_col]
                        if pd.notna(compound) and pd.notna(concentration_value):
                            content[compound] = concentration_value

                if function == "container":
                    container_class = self._find_type(labware_name=labware_name)
                    if container_class:
                        well_id = f"{location}{well}"
                        containers[well_id] = container_class(
                            labware_info=labware_info,
                            well=well,
                            settings = self.settings,
                            initial_volume_mL=initial_volume,
                            content=content
                        )

            self.logger.info("Containers loaded successfully.")
            self.containers = containers
            return containers

        except Exception as e:
            self.logger.error(f"Error loading containers: {e}")
            return None

    def save_layout_final(self, layout_filename: str = 'layout_final'):
        """
        Save the final layout CSV including updated container volumes and compounds.

        Args:
            layout_filename (str): Filename for the output CSV (default: 'layout_final').
        
        Notes:
            - Dynamically adds compound and concentration columns to match maximum compounds.
            - Writes numeric concentrations as floats and missing values as NaN.
            - Vibe coded
        """
        # collect summary info and determine max number of compounds across containers
        data = []
        max_compounds = 0

        for well_id, container in (self.containers or {}).items():
            row = {
                key: vars(container).get(key, "")
                for key in vars(container)
                if key in ["WELL", "LOCATION", "LABWARE_NAME", "volume_mL"]
            }
            if hasattr(container, "content") and isinstance(container.content, dict):
                max_compounds = max(max_compounds, len(container.content))
            data.append(row)

        # build container dataframe (optional save point if needed)
        df = pd.DataFrame(data)

        out_folder = f'{self.settings["OUTPUT_FOLDER"]}/{self.settings["EXP_TAG"]}/meta_data'
        os.makedirs(out_folder, exist_ok=True)

        if self.LAYOUT is None:
            self.logger.error("No layout loaded; cannot update layout CSV.")
            return

        updated = self.LAYOUT.copy()
        for col in updated.columns:
            cname = col.lower().strip()
            if cname.startswith("compound"):
                updated[col] = updated[col].astype(object)
            elif cname.startswith("concentration"):
                updated[col] = pd.to_numeric(updated[col], errors="coerce")

        # detect how many compound/concentration columns already exist
        existing_compounds = [c for c in updated.columns if c.lower().strip().startswith("compound")]
        existing_concs = [c for c in updated.columns if c.lower().strip().startswith("concentration")]
        existing_max = max(len(existing_compounds), len(existing_concs))

        # add missing columns up to max_compounds (compound = text, concentration = numeric)
        for i in range(existing_max + 1, max_compounds + 1):
            updated[f'compound {i}'] = ""
            updated[f'concentration {i}'] = np.nan

        # update each row from containers
        for idx in updated.index:
            try:
                labware_name = updated.at[idx, "labware name"]
            except Exception:
                continue

            labware_info = self.labware.get(labware_name) if self.labware else None
            if not labware_info:
                continue

            location = labware_info["location"]
            well = updated.at[idx, "well"]
            well_id = f"{location}{well}"

            container = (self.containers or {}).get(well_id)
            if not container:
                continue

            # update initial volume column if present in layout
            if "initial volume (mL)" in updated.columns:
                updated.at[idx, "initial volume (mL)"] = container.volume_mL

            # clear compound/concentration cells for this row up to max_compounds
            for i in range(1, max_compounds + 1):
                updated.at[idx, f'compound {i}'] = ""
                updated.at[idx, f'concentration {i}'] = np.nan

            # write container content into compound / concentration columns
            if hasattr(container, "content") and isinstance(container.content, dict):
                for i, (compound_name, conc) in enumerate(container.content.items(), start=1):
                    updated.at[idx, f'compound {i}'] = compound_name
                    try:
                        updated.at[idx, f'concentration {i}'] = float(conc)
                    except Exception:
                        updated.at[idx, f'concentration {i}'] = np.nan

        # Save updated layout CSV
        updated.to_csv(f'{out_folder}/{layout_filename}.csv', index=False)
        self.logger.info("Saved final layout to a csv file.")

    def _load_config_file(self):
        try:
            return pd.read_csv(self.CONFIG_FILEPATH)
        except FileNotFoundError:
            self.logger.error(
                f"Configuration file not found at {self.CONFIG_FILEPATH}"
            )
            return None

    def _check_if_custom_labware(self, labware_file: str) -> bool:
        list_of_custom_labware = os.listdir(self.CUSTOM_LABWARE_FOLDER)
        for custom_labware in list_of_custom_labware:
            if labware_file == custom_labware[:-5]:
                return True
        return False

    def _find_type(self, labware_name):
        if "tube rack 15 mL" in labware_name:
            return FalconTube15
        elif "glass vial rack" in labware_name:
            return GlassVial
        elif "tube rack 50 mL" in labware_name:
            return FalconTube50
        elif "eppendorf rack" in labware_name:
            return Eppendorf
        elif "plate" in labware_name:
            return PlateWell
        else:
            self.logger.warning(
                f"labware {labware_name} is container, but type is not found!"
            )
            return None

    def _find_tips_info(self, pipette_name: str):

        map_name2keyword = {
            "p20_single_gen2": "tips P20",
            "p1000_single_gen2": "tips P1000",
            "p300_single_gen2": "tips P300",
        }
        key_word = map_name2keyword[pipette_name]
        tips_info = {}
        for labware_name in self.labware.keys():
            if key_word in labware_name:
                tips_info[labware_name] = self.labware[labware_name]
        if not tips_info:
            self.logger.error(f"No tips found for {key_word}")
        return tips_info

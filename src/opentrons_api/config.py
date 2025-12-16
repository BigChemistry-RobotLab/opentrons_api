# Imports

## Packages
import pandas as pd
import numpy as np
import os
import json
import time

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
        self.file_settings = settings["file_settings"]
        self.robot_settings = settings["robot_settings"]
        self.general_settings = settings["general_settings"]

        # Initialize logger first, before loading config
        self.logger = Logger(
            name="protocol",
            file_path=f"{self.file_settings['output_folder']}/{self.file_settings['exp_tag']}/{self.file_settings['meta_data_folder']}",
        )
        
        if self.general_settings["simulate"]:
            self.http_api = MockHttpAPI(settings=settings)
        else:
            self.http_api = HttpAPI(settings=settings)

        self.CUSTOM_LABWARE_FOLDER = self.file_settings["custom_labware_folder"]
        self.ROBOT_TYPE = self.robot_settings["robot_type"]
        self.CONFIG_FILEPATH = self.file_settings["config_filepath"]
        self.LAYOUT = self._load_config_file()
        self.RIGHT_PIPETTE_NAME = self.robot_settings["right_pipette_name"]
        self.LEFT_PIPETTE_NAME = self.robot_settings["left_pipette_name"]
        self.right_pipette_id = None
        self.left_pipette_id = None
        self.LEFT_PIPETTE = None
        self.RIGHT_PIPETTE = None
        self.labware = None
        self.containers = None
        
        # Protocol tracking
        self.protocol_start_time = time.time()
        
        # save config file in output folder (only if layout loaded successfully)
        if self.LAYOUT is not None:
            self.LAYOUT.to_csv(f"{self.file_settings['output_folder']}/{self.file_settings['exp_tag']}/{self.file_settings['meta_data_folder']}/layout_initial.csv", index=False)
    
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
            
            # Store pipettes as attributes
            self.LEFT_PIPETTE = left_pipette
            self.RIGHT_PIPETTE = right_pipette
            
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
            - Validates that each deck position is used only once.
        """
        layout = self.LAYOUT
        labware = {}

        # Validate unique deck positions
        if not self._validate_unique_deck_positions(layout):
            self.logger.error("Labware loading aborted due to duplicate deck positions.")
            return None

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
            - Validates that all container well IDs are unique.
        """
        try:
            containers = {}
            layout = self.LAYOUT
            
            # Collect all well IDs first to check for duplicates
            well_ids = []
            
            for i, function in enumerate(layout["function"]):
                if function == "container":
                    labware_name = layout.loc[i, "labware name"]
                    if labware_name not in self.labware:
                        continue
                    labware_info = self.labware[labware_name]
                    location = labware_info["location"]
                    well = layout.loc[i, "well"]
                    well_id = f"{location}{well}"
                    well_ids.append(well_id)
            
            # Validate unique well IDs
            if not self._validate_unique_well_ids(well_ids):
                self.logger.error("Container loading aborted due to duplicate well IDs.")
                return None
            
            # Now create the containers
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
                        # Only add non-empty compounds with valid concentrations
                        if pd.notna(compound) and pd.notna(concentration_value) and str(compound).strip() != '':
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

    def save_layout_final(self, filepath: str = None):
        """
        Save the final layout CSV including updated container volumes and compounds.

        Args:
            layout_filename (str): Filename for the output CSV (default: 'layout_final').
        
        Notes:
            - Dynamically adds compound and concentration columns to match maximum compounds.
            - Writes numeric concentrations as floats and missing values as NaN.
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

        out_folder = f'{self.file_settings["output_folder"]}/{self.file_settings["exp_tag"]}/{self.file_settings["meta_data_folder"]}'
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
        if filepath is None:
            filepath = f'{out_folder}/layout_final.csv'
        updated.to_csv(filepath, index=False)
        self.logger.info("Saved final layout to a csv file.")
        final_layout = updated
        return final_layout

    def log_protocol_summary(self):
        """
        Log a summary of the protocol including duration and tip usage.
        Uses the stored LEFT_PIPETTE and RIGHT_PIPETTE attributes.
        """
        protocol_duration = time.time() - self.protocol_start_time
        
        # Format duration
        hours = int(protocol_duration // 3600)
        minutes = int((protocol_duration % 3600) // 60)
        seconds = int(protocol_duration % 60)
        
        if hours > 0:
            duration_str = f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            duration_str = f"{minutes}m {seconds}s"
        else:
            duration_str = f"{seconds}s"
        
        # Count tips used
        left_tips = 0
        right_tips = 0
        
        if self.LEFT_PIPETTE is not None:
            left_tips = self.LEFT_PIPETTE.well_index
            
        if self.RIGHT_PIPETTE is not None:
            right_tips = self.RIGHT_PIPETTE.well_index
        
        total_tips = left_tips + right_tips
        
        # Log summary
        self.logger.info("=" * 60)
        self.logger.info("PROTOCOL SUMMARY")
        self.logger.info("=" * 60)
        self.logger.info(f"Protocol duration: {duration_str}")
        self.logger.info(f"Total tips used: {total_tips}")
        if self.LEFT_PIPETTE is not None:
            self.logger.info(f"  - Left pipette ({self.LEFT_PIPETTE.PIPETTE_NAME}): {left_tips} tips")
        if self.RIGHT_PIPETTE is not None:
            self.logger.info(f"  - Right pipette ({self.RIGHT_PIPETTE.PIPETTE_NAME}): {right_tips} tips")
        self.logger.info("=" * 60)

    def _load_config_file(self):
        try:
            layout = pd.read_csv(self.CONFIG_FILEPATH)
            
            # Validate for duplicate wells in the original CSV (before expansion)
            if not self._validate_no_duplicate_wells_in_csv(layout):
                self.logger.error("Layout loading aborted due to duplicate wells in CSV.")
                return None
            
            # Expand labware to include all wells automatically
            layout = self._expand_labware_wells(layout)
            return layout
        except FileNotFoundError:
            self.logger.error(
                f"Configuration file not found at {self.CONFIG_FILEPATH}"
            )
            return None

    def _validate_no_duplicate_wells_in_csv(self, layout: pd.DataFrame) -> bool:
        """
        Validate that no well is defined multiple times in the original CSV for the same labware.
        This check happens before auto-expansion.
        
        Args:
            layout (pd.DataFrame): Layout dataframe to validate
            
        Returns:
            bool: True if no duplicate wells found, False otherwise
        """
        # Only check container rows with non-null wells
        container_rows = layout[layout['function'] == 'container'].copy()
        container_rows = container_rows[container_rows['well'].notna()]
        
        if container_rows.empty:
            return True
        
        # Group by labware (deck position + labware name) and check for duplicate wells
        grouped = container_rows.groupby(['deck position', 'labware name'])
        
        has_duplicates = False
        for (position, labware_name), group in grouped:
            well_counts = group['well'].value_counts()
            duplicates = well_counts[well_counts > 1]
            
            if not duplicates.empty:
                has_duplicates = True
                for well, count in duplicates.items():
                    self.logger.error(
                        f"Well '{well}' in labware '{labware_name}' at position {position} "
                        f"is defined {count} times in the CSV. Each well can only be defined once."
                    )
        
        return not has_duplicates
    
    def _validate_unique_deck_positions(self, layout: pd.DataFrame) -> bool:
        """
        Validate that each deck position is used only once.
        
        Args:
            layout (pd.DataFrame): Layout dataframe to validate
            
        Returns:
            bool: True if all deck positions are unique, False otherwise
        """
        # Group by deck position and count unique labware at each position
        position_labware = layout.groupby('deck position')['labware name'].nunique()
        
        # Check if any position has more than one labware
        duplicate_positions = position_labware[position_labware > 1]
        
        if not duplicate_positions.empty:
            for position, count in duplicate_positions.items():
                labware_at_position = layout[layout['deck position'] == position]['labware name'].unique()
                self.logger.error(
                    f"Deck position {position} has {count} different labware items: {', '.join(labware_at_position)}. "
                    f"Each deck position must have only one labware."
                )
            return False
        
        return True
    
    def _validate_unique_well_ids(self, well_ids: list) -> bool:
        """
        Validate that all container well IDs are unique.
        
        Args:
            well_ids (list): List of well IDs to check
            
        Returns:
            bool: True if all well IDs are unique, False otherwise
        """
        # Find duplicates
        seen = set()
        duplicates = set()
        
        for well_id in well_ids:
            if well_id in seen:
                duplicates.add(well_id)
            seen.add(well_id)
        
        if duplicates:
            self.logger.error(
                f"Duplicate well IDs found: {', '.join(sorted(duplicates))}. "
                f"Each container must have a unique well ID (location + well)."
            )
            return False
        
        return True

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
        elif "small eppendorf rack" in labware_name:
            return SmallEppendorf
        elif "big eppendorf rack" in labware_name:
            return BigEppendorf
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

    def _expand_labware_wells(self, layout: pd.DataFrame) -> pd.DataFrame:
        """
        Expand labware entries to include all wells automatically.
        
        If a labware is defined with only some wells (or no well specified), 
        this method will automatically add rows for all wells in that labware.
        Wells that are already defined (e.g., pre-filled) will keep their properties,
        while undefined wells will be marked as empty.
        
        Args:
            layout (pd.DataFrame): Initial layout dataframe
            
        Returns:
            pd.DataFrame: Expanded layout with all wells for container labware
        """
        expanded_rows = []
        
        # Group by labware (deck position + labware name combination)
        grouped = layout.groupby(['deck position', 'labware name', 'labware file'])
        
        for (position, labware_name, labware_file), group in grouped:
            function = group['function'].iloc[0]
            
            # Only expand container labware, not tips
            if function == 'container':
                # Get the ordering (well list) for this labware
                ordering = self._get_labware_ordering(labware_file)
                
                if ordering:
                    # Get wells that are already defined in the layout
                    defined_wells = set(group['well'].dropna().astype(str))
                    
                    # Add rows for all wells in the ordering
                    for well in ordering:
                        if well in defined_wells:
                            # Use existing definition for pre-filled wells
                            existing_row = group[group['well'] == well].iloc[0]
                            expanded_rows.append(existing_row)
                        else:
                            # Create new empty well entry
                            new_row = {
                                'labware file': labware_file,
                                'labware name': labware_name,
                                'function': function,
                                'deck position': position,
                                'well': well,
                                'initial volume (mL)': 0,
                                'compound 1': 'empty',
                                'concentration 1': 'n.a.',
                                'compound 2': '',
                                'concentration 2': '',
                            }
                            # Add any additional compound/concentration columns from original layout
                            for col in group.columns:
                                if col not in new_row and col not in ['labware file', 'labware name', 'function', 'deck position', 'well', 'initial volume (mL)', 'compound 1', 'concentration 1', 'compound 2', 'concentration 2']:
                                    if 'compound' in col.lower():
                                        new_row[col] = ''
                                    elif 'concentration' in col.lower():
                                        new_row[col] = ''
                                    else:
                                        new_row[col] = ''
                            
                            expanded_rows.append(pd.Series(new_row))
                else:
                    # If we can't get ordering, keep original rows
                    for _, row in group.iterrows():
                        expanded_rows.append(row)
            else:
                # For non-container labware (like tips), keep original rows
                for _, row in group.iterrows():
                    expanded_rows.append(row)
        
        expanded_layout = pd.DataFrame(expanded_rows).reset_index(drop=True)
        return expanded_layout
    
    def _get_labware_ordering(self, labware_file: str) -> list:
        """
        Get the well ordering for a labware by reading its definition file.
        
        Args:
            labware_file (str): Name of the labware file (without .json extension)
            
        Returns:
            list: Flattened list of well names in column-wise order, or empty list if not found
        """
        # Check if it's custom labware
        custom_labware = self._check_if_custom_labware(labware_file)
        
        if custom_labware:
            labware_path = os.path.join(self.CUSTOM_LABWARE_FOLDER, f"{labware_file}.json")
            try:
                with open(labware_path, 'r') as f:
                    labware_def = json.load(f)
                    ordering_2d = labware_def.get("ordering", [])
                    # Flatten ordering, column-wise
                    ordering = [well for column in ordering_2d for well in column]
                    return ordering
            except FileNotFoundError:
                self.logger.warning(f"Labware definition file not found: {labware_path}")
                return []
            except Exception as e:
                self.logger.error(f"Error reading labware definition: {e}")
                return []
        else:
            # For standard Opentrons labware, generate common orderings
            # This is a simplified approach - you may want to extend this
            if "96" in labware_file:
                rows = ["A", "B", "C", "D", "E", "F", "G", "H"]
                cols = range(1, 13)
                return [f"{row}{col}" for col in cols for row in rows]
            elif "24" in labware_file:
                rows = ["A", "B", "C", "D"]
                cols = range(1, 7)
                return [f"{row}{col}" for col in cols for row in rows]
            elif "6" in labware_file:
                rows = ["A", "B"]
                cols = range(1, 4)
                return [f"{row}{col}" for col in cols for row in rows]
            else:
                self.logger.warning(f"Unknown standard labware format: {labware_file}")
                return []

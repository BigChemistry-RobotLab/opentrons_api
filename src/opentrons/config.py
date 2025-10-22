#TODO
#

# Imports

## Packages
import pandas as pd
import os

## Custom code
from src.opentrons.containers import *
from src.opentrons.pipette import Pipette
from src.utils.logger import Logger
from src.opentrons.http_api import HttpAPI


class Config:
    def __init__(self, settings: dict, http_api: HttpAPI):
        self.http_api = http_api
        self.settings = settings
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
            file_path=f'{self.settings["OUTPUT_FOLDER"]}/meta_data',
        )

    def load_pipettes(self):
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
                containers=self.containers,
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
                containers=self.containers,
                # needle_info=self._find_needle_info, #TODO: pendant drop dependent
            )
            self.logger.info("Pipettes loaded successfully.")
            return left_pipette, right_pipette
        except Exception as e:
            self.logger.error(f"Error loading pipettes: {e}")
            return None

    def load_labware(self):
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
                    if "solution" in col:
                        solution_name = layout.loc[i, col]
                        concentration_col = col.replace("solution", "concentration")
                        concentration_value = layout.loc[i, concentration_col]
                        if pd.notna(solution_name) and pd.notna(concentration_value):
                            content[solution_name] = concentration_value

                #TODO specific to pendant drop
                # if function == "drop_stage":
                #     containers[labware_name] = DropStage(labware_info=labware_info)

                # elif function == "light_holder":
                #     containers[labware_name] = LightHolder(labware_info=labware_info)

                # elif function == "sponge":
                #     containers[labware_name] = Sponge(labware_info=labware_info)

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

    def save_containers(self, filename: str = 'containers_final_config'):
        data = []
        max_solutions = 0

        for well_id in self.containers:
            container = self.containers[well_id]
            row = {key: vars(container).get(key, '') for key in vars(container) if key  in ['WELL', 'LOCATION', 'LABWARE_NAME', 'volume_mL']}
            
            if 'content' in vars(container):
                max_solutions = max(max_solutions, len(container.content))
                for i in range(1, max_solutions + 1):
                    solution_key = f'solution {i}'
                    concentration_key = f'concentration {i}'
                    if i <= len(container.content):
                        solution_name = list(container.content.keys())[i - 1]
                        row[solution_key] = solution_name
                        row[concentration_key] = container.content[solution_name]
                    else:
                        row[solution_key] = ''
                        row[concentration_key] = ''
            data.append(row)
        df = pd.DataFrame(data)
        df.to_csv(f'{self.settings["OUTPUT_FOLDER"]}/{filename}.csv', index=False)

        self.logger.info("saved final state containers to a csv file.")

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

    # #TODO pendant drop
    # def _find_needle_info(self, key_word: str):
    #     for labware_name in self.LABWARE.keys():
    #         if key_word in labware_name:
    #             return self.LABWARE[labware_name]

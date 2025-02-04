import requests
import json
import os

from utils.load_save_functions import load_settings
from utils.logger import Logger


class Opentrons_http_api:
    """
    A class to interact with the Opentrons robot via HTTP API.
    Attributes:
    -----------
    ROBOT_IP_ADDRESS : str
        The IP address of the robot.
    LABWARE_DEFINITIONS_FOLDER : str
        The folder where labware definitions are stored.
    HEADERS : dict
        The headers for HTTP requests.
    PROTOCOL_ID : str or None
        The ID of the uploaded protocol.
    RUN_ID : str or None
        The ID of the created run.
    COMMANDS_URL : str or None
        The URL for sending commands to the robot.
    logger : Logger
        Logger for logging information and errors.
    X_OFFSET : int
        The X offset for commands.
    Y_OFFSET : int
        The Y offset for commands.
    Methods:
    --------
    upload_protocol(protocol: str):
        Uploads a protocol to the robot.
    create_run():
        Creates a run using the uploaded protocol.
    load_pipette(name: str, mount: str):
        Loads a pipette for the current run.
    load_labware(labware_name: str, labware_file: str, location: int, custom_labware=False):
        Loads labware for the current run.
    add_labware_definition(labware_definition: str):
        Adds a labware definition to the robot.
    add_all_labware_definitions():
        Adds all labware definitions from the definitions folder.
    home():
        Homes the robot.
    delay(seconds: float, minutes=0, message=None, intent="setup"):
        Delays the execution for a specified time.
    pick_up_tip(pipette_id: str, labware_id: str, well: str, offset: dict = dict(x=0, y=0, z=0), intent="setup"):
        Picks up a tip using the specified pipette.
    drop_tip(pipette_id: str, labware_id="fixedTrash", well="A1", offset: dict = dict(x=0, y=0, z=0), intent="setup"):
        Drops a tip using the specified pipette.
    aspirate(pipette_id: str, labware_id: str, volume: int, well: str, depth=-5, flow_rate=100, offset: dict = dict(x=0, y=0, z=0), intent="setup"):
        Aspirates liquid using the specified pipette.
    dispense(pipette_id: str, labware_id: str, volume: int, well: str, flow_rate: float, depth=-5, offset: dict = dict(x=0, y=0, z=0), intent="setup"):
        Dispenses liquid using the specified pipette.
    blow_out(pipette_id: str, labware_id: str, well: str, depth: float = 0, offset: dict = dict(x=0, y=0, z=0), flow_rate=200, intent="setup"):
        Blows out remaining liquid from the pipette.
    move_to_well(pipette_id: str, labware_id: str, well: str, offset: dict = dict(x=0, y=0, z=0), speed=None, intent="setup"):
        Moves the pipette to a specified well.
    initialise():
        Initialises the API by uploading a protocol, creating a run, and adding all labware definitions.
    """
    def __init__(self):
        settings = load_settings()
        self.ROBOT_IP_ADDRESS = settings["ROBOT_IP"]
        self.LABWARE_DEFINITIONS_FOLDER = "labware\definitions"
        self.HEADERS = {"opentrons-version": "3"}
        self.PROTOCOL_ID = None
        self.RUN_ID = None
        self.COMMANDS_URL = None
        self.logger = Logger(
            name="protocol",
            file_path=f'experiments/{settings["EXPERIMENT_NAME"]}/meta_data',
        )
        self.X_OFFSET = 0
        self.Y_OFFSET = 0

    ####### protocol management #######
    def upload_protocol(self, protocol: str):
        """
        Uploads a protocol file to the robot.
        Args:
            protocol (str): The path to the protocol file to be uploaded.
        Raises:
            requests.exceptions.RequestException: If there is an issue with the HTTP request.
        Logs:
            Info: If the protocol is uploaded successfully or if the protocol already exists.
            Error: If the protocol upload fails.
        Note:
            The method updates the `self.PROTOCOL_ID` with the ID of the uploaded protocol.
        """

        url = f"http://{self.ROBOT_IP_ADDRESS}:31950/protocols"
        files = {"files": (protocol, open(f"{protocol}", "rb"))}

        try:
            response = requests.post(url, headers=self.HEADERS, files=files)
            if response.status_code == 201:
                self.logger.info(
                    f"Protocol uploaded succesfully (ID: {self.PROTOCOL_ID})."
                )
                # print("Response:", response.json())
                self.PROTOCOL_ID = response.json()["data"]["id"]
            elif response.status_code == 200:
                self.logger.info("Protocol already uploaded, using existing protocol.")
                self.PROTOCOL_ID = response.json()["data"]["id"]
            else:
                self.logger.error(f"Failed to upload protocol \n {response.text}")
        finally:
            for key, file_obj in files.items():
                file_obj[1].close()

    def create_run(self):
        """
        Create a new run on the robot.
        This method sends a POST request to the robot's API to create a new run using the specified protocol ID.
        If the request is successful, it extracts the run ID from the response and constructs the commands URL.
        Logs the success or failure of the run creation.
        Raises:
            Exception: If the run creation fails, logs an error message with the response text.
        Attributes updated:
            RUN_ID (str): The ID of the created run.
            COMMANDS_URL (str): The URL for sending commands to the created run.
        """

        url = f"http://{self.ROBOT_IP_ADDRESS}:31950/runs"
        protocol_id_payload = json.dumps({"data": {"protocolId": self.PROTOCOL_ID}})
        response = requests.post(
            url=url, headers=self.HEADERS, data=protocol_id_payload
        )
        try:
            self.RUN_ID = response.json()["data"]["id"]
            self.COMMANDS_URL = (
                f"http://{self.ROBOT_IP_ADDRESS}:31950/runs/{self.RUN_ID}/commands"
            )
            self.logger.info(f"Run created succesfully (ID: {self.RUN_ID}).")
        except:
            self.logger.error(f"Failed to create run! \n {response.text}")

    ####### load functions #######
    def load_pipette(self, name: str, mount: str):
        """
        Load a pipette onto the specified mount.
        This method sends a POST request to the COMMANDS_URL to load a pipette with the given name onto the specified mount.
        It constructs a command dictionary with the necessary parameters, converts it to a JSON payload, and sends it as part of the request.
        If the request is successful, it extracts and returns the pipette ID from the response.
        Args:
            name (str): The name of the pipette to be loaded.
            mount (str): The mount where the pipette should be loaded (e.g., 'left' or 'right').
        Returns:
            str: The ID of the loaded pipette if the request is successful.
        Raises:
            Exception: If the request fails, an exception is raised and an error message is printed.
        """

        command_dict = {
            "data": {
                "commandType": "loadPipette",
                "params": {"pipetteName": name, "mount": mount},
                "intent": "setup",
            }
        }

        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )
        try:
            pipette_id = response.json()["data"]["result"]["pipetteId"]
        except:
            print(f"failed to load pipette {name}: \n{response.text}")
        return pipette_id

    def load_labware(
        self, labware_name: str, labware_file: str, location: int, custom_labware=False
    ):
        """
        Load labware onto the specified location on the robot.
        
        Parameters:
        labware_name (str): The name of the labware to be loaded.
        labware_file (str): The file name of the labware definition.
        location (int): The slot number where the labware will be placed.
        custom_labware (bool): Flag indicating whether the labware is custom or not. Defaults to False.
        
        Returns:
        dict: A dictionary containing information about the loaded labware, including:
            - labware_name (str): The name of the labware.
            - labware_file (str): The file name of the labware definition.
            - location (int): The slot number where the labware is placed.
            - labware_id (str): The ID of the loaded labware.
            - ordering (list): A flattened list of well positions.
            - well_diameter (float): The diameter of the wells.
            - max_volume (float): The maximum volume of the wells.
            - depth (float): The depth of the wells.
        Raises:
        Exception: If the labware fails to load, an exception is raised with the response text.
        """

        if custom_labware == True:
            namespace = "custom_beta"
        else:
            namespace = "opentrons"

        command_dict = {
            "data": {
                "commandType": "loadLabware",
                "params": {
                    "location": {"slotName": str(location)},
                    "loadName": labware_file,
                    "namespace": namespace,
                    "version": 1,
                },
                "intent": "setup",
            }
        }
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )
        try:
            response_result = response.json()["data"]["result"]

            ordering = response_result["definition"]["ordering"]
            flatten_ordering = [
                well for row in ordering for well in row
            ]  # flatten ordering, column wise

            labware_info = {
                "labware_name": labware_name,
                "labware_file": labware_file,
                "location": location,
                "labware_id": response_result["labwareId"],
                "ordering": flatten_ordering,
                "well_diameter": response_result["definition"]["wells"]["A1"][
                    "diameter"
                ],
                "max_volume": response_result["definition"]["wells"]["A1"][
                    "totalLiquidVolume"
                ],
                "depth": response_result["definition"]["wells"]["A1"]["depth"],
            }
        except:
            print(
                f"failed to load labware {labware_file} on slot {location}. \n {response.text}"
            )
        return labware_info

    def add_labware_definition(self, labware_definition: str):
        """
        Adds a labware definition to the robot.
        This method reads a labware definition from a file and sends it to the robot
        to be added to the current run.
        Args:
            labware_definition (str): The filename of the labware definition to be added.
        Raises:
            FileNotFoundError: If the specified labware definition file does not exist.
            requests.exceptions.RequestException: If there is an issue with the HTTP request.
        """

        labware_path = self.LABWARE_DEFINITIONS_FOLDER
        with open(f"{labware_path}\{labware_definition}", "rb") as file:
            command_payload = json.dumps({"data": json.load(file)})
        response = requests.post(
            url=f"http://{self.ROBOT_IP_ADDRESS}:31950/runs/{self.RUN_ID}/labware_definitions",
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    def add_all_labware_definitions(self):
        """
        Adds all custom labware definitions from the specified labware definitions folder.
        This method iterates through all files in the LABWARE_DEFINITIONS_FOLDER directory
        and attempts to add each labware definition using the add_labware_definition method.
        If successful, it logs an informational message indicating that all custom labware
        definitions have been added. If an error occurs during the process, it logs an error
        message.
        Raises:
            OSError: If there is an issue accessing the labware definitions folder or reading
                the files within it.
        """

        labware_path = self.LABWARE_DEFINITIONS_FOLDER
        try:
            for labware_definition in os.listdir(labware_path):
                self.add_labware_definition(labware_definition)
            self.logger.info("All custom labware definitions added.")
        except:
            self.logger.error(f"Failed to add labware definitions.")

    ####### executable functions #######
    def home(self):
        """
        Method to home the robot.
        """

        url = f"http://{self.ROBOT_IP_ADDRESS}:31950/robot/home"
        command_dict = {"target": "robot"}
        command_payload = json.dumps(command_dict)
        response = requests.post(url=url, headers=self.HEADERS, data=command_payload)
        self.logger.info("Robot homed.")

    def delay(self, seconds: float, minutes=0, message=None, intent="setup"):

        """
        Method to delay the robot with a specified time.

        Parameters:
            seconds (float): The number of seconds to delay.
            minutes (int, optional): The number of minutes to delay. Default is 0.
            message (str, optional): An optional message to include with the delay command. Default is None.
            intent (str, optional): The intent of the delay command. Default is "setup".
        
        Returns:
            None
        """
        command_dict = {
            "data": {
                "commandType": "waitForDuration",
                "params": {"seconds": seconds, "minutes": minutes, "msg": message},
                "intent": intent,
            }
        }

        command_payload = json.dumps(command_dict)

        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )
        self.logger.info(f"Delay of {seconds} seconds & {minutes} minutes.")

    def pick_up_tip(
        self,
        pipette_id: str,
        labware_id: str,
        well: str,
        offset: dict = dict(x=0, y=0, z=0),
        intent="setup",
    ):
        """
        Picks up a pipette tip from the specified well in the specified labware.
        
        Parameters:
            pipette_id (str): The ID of the pipette to use.
            labware_id (str): The ID of the labware containing the tip.
            well (str): The well from which to pick up the tip.
            offset (dict, optional): The offset to apply when picking up the tip. Default is dict(x=0, y=0, z=0).
            intent (str, optional): The intent of the command. Default is "setup".
        
        Returns:
            None
        """
        command_dict = {
            "data": {
                "commandType": "pickUpTip",
                "params": {
                    "labwareId": labware_id,
                    "wellName": well,
                    "wellLocation": {
                        "origin": "top",
                        "offset": offset,
                        "waitUntilComplete": True,
                    },
                    "pipetteId": pipette_id,
                },
                "intent": intent,
            }
        }
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    def drop_tip(


        self,
        pipette_id: str,
        labware_id="fixedTrash",
        well="A1",
        offset: dict = dict(x=0, y=0, z=0),
        intent="setup",
    ):
        """
            Method to drop pipette tip.

            Parameters:
                pipette_id (str): The ID of the pipette.
                labware_id (str, optional): The ID of the labware. Defaults to "fixedTrash".
                well (str, optional): The well name. Defaults to "A1".
                offset (dict, optional): The offset for the well location. Defaults to dict(x=0, y=0, z=0).
                intent (str, optional): The intent of the command. Defaults to "setup".
                
            Returns:
                None

        """
        command_dict = {
            "data": {
                "commandType": "dropTip",
                "params": {
                    "labwareId": labware_id,
                    "wellName": well,
                    "wellLocation": {
                        "origin": "top",
                        "offset": offset,
                        "waitUntilComplete": True,
                    },
                    "pipetteId": pipette_id,
                },
                "intent": intent,
            }
        }
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    def aspirate(
        self,
        pipette_id: str,
        labware_id: str,
        volume: int,
        well: str,
        depth=-5,
        flow_rate=100,
        offset: dict = dict(x=0, y=0, z=0),
        intent="setup",
    ):
        """
        Method to aspirate liquid.

        Parameters:
            pipette_id (str): The ID of the pipette.
            labware_id (str): The ID of the labware.
            volume (int): The volume of liquid to aspirate.
            well (str): The well name.
            depth (int, optional): The depth to aspirate from. Defaults to -5.
            flow_rate (int, optional): The flow rate for aspiration. Defaults to 100.
            offset (dict, optional): The offset for the well location. Defaults to dict(x=0, y=0, z=0).
            intent (str, optional): The intent of the command. Defaults to "setup".

        Returns:
            None
        """
        offset_depth = offset.copy()
        offset_depth["z"] = depth + offset["z"]
        command_dict = {
            "data": {
                "commandType": "aspirate",
                "params": {
                    "labwareId": labware_id,
                    "wellName": well,
                    "wellLocation": {
                        "origin": "top",
                        "offset": offset_depth,
                    },
                    "flowRate": flow_rate,
                    "volume": volume,
                    "pipetteId": pipette_id,
                },
                "intent": intent,
            }
        }
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    def dispense(
        self,
        pipette_id: str,
        labware_id: str,
        volume: int,
        well: str,
        flow_rate: float,
        depth=-5,
        offset: dict = dict(x=0, y=0, z=0),
        intent="setup",
    ):
        """
        Method to dispense liquid.

        Parameters:
            pipette_id (str): The ID of the pipette.
            labware_id (str): The ID of the labware.
            volume (int): The volume of liquid to dispense.
            well (str): The well name.
            depth (int, optional): The depth to dispense to. Defaults to -5.
            flow_rate (int, optional): The flow rate for dispensing. Defaults to 100.
            offset (dict, optional): The offset for the well location. Defaults to dict(x=0, y=0, z=0).
            intent (str, optional): The intent of the command. Defaults to "setup".

        Returns:
            None
        """
        offset_depth = offset.copy()
        offset_depth["z"] = depth + offset["z"]
        command_dict = {
            "data": {
                "commandType": "dispense",
                "params": {
                    "labwareId": labware_id,
                    "wellName": well,
                    "wellLocation": {
                        "origin": "top",
                        "offset": offset_depth,
                    },
                    "flowRate": flow_rate,
                    "volume": volume,
                    "pipetteId": pipette_id,
                },
                "intent": intent,
            }
        }
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    def blow_out(
        self,
        pipette_id: str,
        labware_id: str,
        well: str,
        depth: float = 0,
        offset: dict = dict(x=0, y=0, z=0),
        flow_rate=200,
        intent="setup",
    ):
        """
        Method to blow out liquid from the pipette.

        Parameters:
            pipette_id (str): The ID of the pipette.
            labware_id (str): The ID of the labware.
            well (str): The well name.
            depth (float, optional): The depth to blow out at. Defaults to 0.
            offset (dict, optional): The offset for the well location. Defaults to dict(x=0, y=0, z=0).
            flow_rate (int, optional): The flow rate for the blowout. Defaults to 200.
            intent (str, optional): The intent of the command. Defaults to "setup".

        Returns:
            None
        """
        offset["z"] = depth + offset["z"]
        command_dict = {
            "data": {
                "commandType": "blowout",
                "params": {
                    "labwareId": labware_id,
                    "wellName": well,
                    "wellLocation": {
                        "origin": "top",
                        "offset": offset,
                    },
                    "flowRate": flow_rate,
                    "pipetteId": pipette_id,
                },
                "intent": intent,
            }
        }
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    def move_to_well(
        self,
        pipette_id: str,
        labware_id: str,
        well: str,
        offset: dict = dict(x=0, y=0, z=0),
        speed=None,
        intent="setup",
    ):
        """
        Method to move the pipette to a specific well.

        Parameters:
            pipette_id (str): The ID of the pipette.
            labware_id (str): The ID of the labware.
            well (str): The well name.
            offset (dict, optional): The offset for the well location. Defaults to dict(x=0, y=0, z=0).
            speed (int, optional): The speed of the movement. Defaults to None.
            intent (str, optional): The intent of the command. Defaults to "setup".

        Returns:
            None
        """

        command_dict = {
            "data": {
                "commandType": "moveToWell",
                "params": {
                    "labwareId": labware_id,
                    "wellName": well,
                    "wellLocation": {"origin": "top", "offset": offset},
                    "pipetteId": pipette_id,
                },
                "intent": intent,
            }
        }
        if speed is not None:
            command_dict["data"]["params"]["speed"] = speed
        command_payload = json.dumps(command_dict)
        response = requests.post(
            url=self.COMMANDS_URL,
            headers=self.HEADERS,
            data=command_payload,
            params={"waitUntilComplete": True},
        )

    ####### initialise an standard api #######

    def initialise(self):
        """
        Method to initialize the api with a placeholder protocol.
        """
        self.upload_protocol(protocol="src\protocol_placeholder.py")
        self.create_run()
        self.add_all_labware_definitions()


if __name__ == "__main__":
    pass

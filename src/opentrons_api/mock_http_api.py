# Mock HTTP API for testing without a physical robot

## Packages
import json
import os
import uuid

## Custom code
from opentrons_api.logger import Logger


class MockHttpAPI:
    """
    Mock implementation of the HttpAPI class for testing purposes.
    This class simulates the Opentrons HTTP API without requiring a physical robot connection.
    Most methods return None, but load_pipette returns a random ID and load_labware returns
    proper labware information from the custom labware JSON files.
    """

    def __init__(self, settings: dict):
        self.settings = settings
        self.ROBOT_IP_ADDRESS = "127.0.0.1"  # Mock IP
        self.LABWARE_DEFINITIONS_FOLDER = self.settings.get("CUSTOM_LABWARE_FOLDER", "config/custom_labware")
        self.HEADERS = {"opentrons-version": "3"}
        self.PROTOCOL_ID = str(uuid.uuid4())  # Generate mock protocol ID
        self.RUN_ID = str(uuid.uuid4())  # Generate mock run ID
        self.COMMANDS_URL = f"http://{self.ROBOT_IP_ADDRESS}:31950/runs/{self.RUN_ID}/commands"

        # Track loaded items for reference
        self._loaded_pipettes = {}
        self._loaded_labware = {}

        # --- Initialize logger ---
        self.logger = Logger(
            name="protocol",
            file_path=f"{self.settings['OUTPUT_FOLDER']}/{self.settings['EXP_TAG']}/{self.settings['META_DATA_FOLDER']}",
        )

        # --- Mock initialization ---
        self.logger.info("Mock HTTP API initialized successfully (no robot connection).")
        self.logger.info(f"Mock Protocol ID: {self.PROTOCOL_ID}")
        self.logger.info(f"Mock Run ID: {self.RUN_ID}")

    ####### protocol management #######
    def upload_protocol(self, protocol: str):
        """
        Mock method to upload protocol
        """
        self.logger.info(f"[MOCK] Protocol uploaded successfully (ID: {self.PROTOCOL_ID}).")

    def create_run(self):
        """
        Mock method to create a session
        """
        self.logger.info(f"[MOCK] Run created successfully (ID: {self.RUN_ID}).")

    ####### load functions #######
    def load_pipette(self, name: str, mount: str):
        """
        Mock loads pipette for a current run.
        Returns a random UUID as the pipette ID.
        """
        pipette_id = str(uuid.uuid4())
        self._loaded_pipettes[pipette_id] = {"name": name, "mount": mount}
        self.logger.info(f"[MOCK] Loaded pipette '{name}' on mount '{mount}' with ID: {pipette_id}")
        return pipette_id

    def load_labware(
        self, labware_name: str, labware_file: str, location: int, custom_labware=False
    ):
        """
        Mock loads labware for a current run.
        Reads the actual labware definition from the JSON file if custom_labware is True.
        Returns a dictionary with labware information matching the real API response.
        """
        labware_id = str(uuid.uuid4())
        
        # Default values
        ordering = []
        well_diameter = 0
        max_volume = 0
        depth = 0

        if custom_labware:
            # Try to load the actual labware definition
            labware_path = os.path.join(self.LABWARE_DEFINITIONS_FOLDER, f"{labware_file}.json")
            try:
                with open(labware_path, 'r') as f:
                    labware_def = json.load(f)
                    
                    # Extract ordering
                    ordering_2d = labware_def.get("ordering", [])
                    ordering = [well for row in ordering_2d for well in row]  # flatten ordering, column wise
                    
                    # Extract well parameters from A1 (assuming all wells have same dimensions)
                    wells = labware_def.get("wells", {})
                    if "A1" in wells:
                        well_a1 = wells["A1"]
                        well_diameter = well_a1.get("diameter", 0)
                        max_volume = well_a1.get("totalLiquidVolume", 0)
                        depth = well_a1.get("depth", 0)
                        
                self.logger.info(f"[MOCK] Loaded custom labware '{labware_name}' from file: {labware_file}")
            except FileNotFoundError:
                self.logger.warning(f"[MOCK] Labware definition file not found: {labware_path}")
                self.logger.warning(f"[MOCK] Using default values for labware '{labware_name}'")
            except Exception as e:
                self.logger.error(f"[MOCK] Error loading labware definition: {e}")
                self.logger.warning(f"[MOCK] Using default values for labware '{labware_name}'")
        else:
            # For standard Opentrons labware, provide reasonable defaults
            self.logger.info(f"[MOCK] Loaded standard labware '{labware_name}': {labware_file}")
            # Generate a simple ordering for common labware types
            if "96" in labware_file:
                # 96-well plate ordering
                rows = ["A", "B", "C", "D", "E", "F", "G", "H"]
                cols = range(1, 13)
                ordering = [f"{row}{col}" for col in cols for row in rows]
                well_diameter = 6.0
                max_volume = 200
                depth = 10.0
            elif "24" in labware_file:
                # 24-well plate ordering
                rows = ["A", "B", "C", "D"]
                cols = range(1, 7)
                ordering = [f"{row}{col}" for col in cols for row in rows]
                well_diameter = 15.0
                max_volume = 1500
                depth = 20.0

        labware_info = {
            "labware_name": labware_name,
            "labware_file": labware_file,
            "location": location,
            "labware_id": labware_id,
            "ordering": ordering,
            "well_diameter": well_diameter,
            "max_volume": max_volume,
            "depth": depth,
        }
        
        self._loaded_labware[labware_id] = labware_info
        self.logger.info(f"[MOCK] Labware loaded on slot {location} with ID: {labware_id}")
        return labware_info

    def add_labware_definition(self, labware_definition: str):
        """
        Mock method to add a labware definition.
        """
        self.logger.info(f"[MOCK] Added labware definition: {labware_definition}")

    def add_all_labware_definitions(self):
        """
        Mock method to add all labware definitions.
        """
        labware_path = self.LABWARE_DEFINITIONS_FOLDER
        try:
            if os.path.exists(labware_path):
                labware_files = [f for f in os.listdir(labware_path) if f.endswith('.json')]
                for labware_definition in labware_files:
                    self.add_labware_definition(labware_definition)
                self.logger.info(f"[MOCK] All custom labware definitions added ({len(labware_files)} files).")
            else:
                self.logger.warning(f"[MOCK] Labware definitions folder not found: {labware_path}")
        except Exception as e:
            self.logger.error(f"[MOCK] Failed to add labware definitions: {e}")

    ####### executable functions #######
    def home(self):
        """Mock home command"""
        self.logger.info("[MOCK] Robot homed.")

    def delay(self, seconds: float, minutes=0, message=None, intent="setup", log=False):
        """Mock delay command"""
        if log:
            self.logger.info(f"[MOCK] Delay of {seconds} seconds & {minutes} minutes.")

    def pick_up_tip(
        self,
        pipette_id: str,
        labware_id: str,
        well: str,
        offset: dict = dict(x=0, y=0, z=0),
        intent="setup",
    ):
        """Mock pick up tip command"""
        pass  # Silent execution, just like the real robot

    def drop_tip(
        self,
        pipette_id: str,
        labware_id="fixedTrash",
        well="A1",
        offset: dict = dict(x=0, y=0, z=0),
        intent="setup",
    ):
        """Mock drop tip command"""
        pass  # Silent execution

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
        """Mock aspirate command"""
        pass  # Silent execution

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
        """Mock dispense command"""
        pass  # Silent execution

    def blow_out(
        self,
        pipette_id: str,
        labware_id: str,
        well: str,
        depth: float = 0,
        offset: dict = dict(x=0, y=0, z=0),
        flow_rate=50,
        intent="setup",
    ):
        """Mock blow out command"""
        pass  # Silent execution

    def move_to_well(
        self,
        pipette_id: str,
        labware_id: str,
        well: str,
        offset: dict = dict(x=0, y=0, z=0),
        speed=None,
        intent="setup",
    ):
        """Mock move to well command"""
        pass  # Silent execution


if __name__ == "__main__":
    # Example usage
    test_settings = {
        "CUSTOM_LABWARE_FOLDER": "config/custom_labware",
        "OUTPUT_FOLDER": "output",
        "EXP_TAG": "test_experiment"
    }
    
    mock_api = MockHttpAPI(test_settings)
    
    # Test loading a pipette
    pipette_id = mock_api.load_pipette("p300_single_gen2", "left")
    print(f"Loaded pipette with ID: {pipette_id}")
    
    # Test loading labware
    labware_info = mock_api.load_labware(
        "test_plate", 
        "greinerblackwalls_96_wellplate_392ul", 
        1, 
        custom_labware=True
    )
    print(f"Loaded labware with info: {labware_info}")

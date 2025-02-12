import numpy as np
import os

from utils.logger import Logger
from utils.load_save_functions import load_settings

class Container:
    """
    Container object, parent class of different containers (glass vial, well plate, falcon tubes, eppendorfs).
    """
    def __init__(
        self,
        labware_info: dict,
        well: str,
        initial_volume_mL: float = 0,
        solution_name: str = "empty",
        concentration: any = "pure",
        inner_diameter_mm: float = None,
    ):
        """
        Initialize a container with the given parameters.
        Args:
            labware_info (dict): Information about the labware, including location, max volume, labware ID, labware name, depth, and well diameter.
            well (str): The well identifier within the labware.
            initial_volume_mL (float, optional): The initial volume of liquid in the container in milliliters. Defaults to 0.
            solution_name (str, optional): The name of the solution in the container. Defaults to "empty".
            concentration (any, optional): The concentration of the solution. Defaults to "pure".
            inner_diameter_mm (float, optional): The inner diameter of the container in millimeters. Defaults to None.
        Attributes:
            WELL (str): The well identifier.
            LOCATION (str): The location of the labware.
            WELL_ID (str): The unique identifier for the well.
            INITIAL_VOLUME_ML (float): The initial volume of liquid in the container.
            MAX_VOLUME (float): The maximum volume of the container.
            LABWARE_ID (str): The identifier for the labware.
            LABWARE_NAME (str): The name of the labware.
            DEPTH (float): The depth of the container.
            INNER_DIAMETER_MM (float): The inner diameter of the container.
            INITIAL_HEIGHT_MM (float): The initial height of the liquid in the container.
            WELL_DIAMETER (float): The diameter of the well.
            CONTAINER_TYPE (None): The type of the container (currently None).
            volume_mL (float): The current volume of liquid in the container.
            height_mm (float): The current height of the liquid in the container.
            solution_name (str): The name of the solution in the container.
            concentration (any): The concentration of the solution.
            container_logger (Logger): Logger for the container.
            protocol_logger (Logger): Logger for the protocol.
        """
        # Settings
        settings = load_settings()

        # Constant attributes
        self.WELL = well
        self.LOCATION = labware_info["location"]
        self.WELL_ID = f"{self.LOCATION}{self.WELL}"
        self.INITIAL_VOLUME_ML = initial_volume_mL
        self.MAX_VOLUME = labware_info["max_volume"]
        self.LABWARE_ID = labware_info["labware_id"]
        self.LABWARE_NAME = labware_info["labware_name"]
        self.DEPTH = labware_info["depth"]
        self.INNER_DIAMETER_MM = inner_diameter_mm
        self.INITIAL_HEIGHT_MM = self.update_liquid_height(
            volume_mL=self.INITIAL_VOLUME_ML
        )
        self.WELL_DIAMETER = labware_info["well_diameter"]
        self.CONTAINER_TYPE = None

        # Variable attributes
        self.volume_mL = self.INITIAL_VOLUME_ML
        self.height_mm = self.INITIAL_HEIGHT_MM
        self.solution_name = solution_name
        self.concentration = concentration  # TODO this can be extended to mixtures

        # Create logger (container & protocol)
        os.makedirs(f"experiments/{settings['EXPERIMENT_NAME']}/data", exist_ok=True)
        os.makedirs(
            f"experiments/{settings['EXPERIMENT_NAME']}/data/{self.WELL_ID}",
            exist_ok=True,
        )
        self.container_logger = Logger(
            name=self.WELL_ID,
            file_path=f"experiments/{settings['EXPERIMENT_NAME']}/data/{self.WELL_ID}",
        )
        self.protocol_logger = Logger(
            name="protocol",
            file_path=f'experiments/{settings["EXPERIMENT_NAME"]}/meta_data',
        )

    def aspirate(self, volume: float):
        """
        Aspirates a specified volume of liquid from the container.
        Args:
            volume (float): The volume of liquid to aspirate in microliters (uL).
        Returns:
            None
        Raises:
            ValueError: If the aspiration volume is larger than the container volume.
        Logs:
            Error: If the aspiration volume is larger than the container volume.
            Info: When a specified volume is successfully aspirated from the container.
        """

        if self.volume_mL < (volume * 1e-3):
            self.protocol_logger.error(
                "Aspiration volume is larger than container volume!"
            )
            return
        self.volume_mL -= volume * 1e-3
        self.update_liquid_height(volume_mL=self.volume_mL)
        self.container_logger.info(
            f"Container: Aspirated {volume} uL from this container with content {self.solution_name}"
        )

    def dispense(self, volume: float, source: "Container"):
        """
        Dispenses a specified volume of liquid from a source container into the current container.
        Args:
            volume (float): The volume of liquid to dispense in microliters (uL).
            source (Container): The source container from which the liquid is dispensed.
        Returns:
            None
        Raises:
            None
        Logs:
            - Error if the resulting volume exceeds the container's maximum capacity.
            - Info about the dispensing action including source details and solution name.
        Notes:
            - Updates the liquid height in the container after dispensing.
            - Adjusts the concentration and solution name based on the source container's contents.
        """

        if (self.volume_mL * 1e3) + volume > self.MAX_VOLUME:
            self.protocol_logger.error("Overflowing of container!")
            return
        self.volume_mL += volume * 1e-3
        self.update_liquid_height(volume_mL=self.volume_mL)

        if source.concentration != "pure":
            # case source contains solution
            self.concentration = (
                float(source.concentration) * volume * 1e-3 / self.volume_mL
            )
            self.solution_name = source.solution_name
        elif self.concentration != "pure":
            # case container contains solution and source is water
            self.concentration = self.concentration * volume * 1e-3 / self.volume_mL
            self.solution_name = self.solution_name
        else:
            # case container is empty and source is pure
            self.concentration = "pure"
            self.solution_name = source.solution_name

        self.container_logger.info(
            f"Container: Dispensed {volume} uL into this container from source {source.WELL} of {source.LABWARE_NAME} ({source.WELL_ID}) containing {source.solution_name}"
        )

    def update_liquid_height(self, volume_mL):
        raise NotImplementedError("This method should be implemented by subclasses")

    def __str__(self):
        return f"""
        Container object

        Container type = {self.CONTAINER_TYPE}
        Well ID = {self.WELL_ID}
        Solution name: {self.solution_name}
        Concentration: {self.concentration}
        Inner diameter: {self.INNER_DIAMETER_MM} mm
        Well: {self.WELL}
        Location: {self.LOCATION}
        Initial height: {self.INITIAL_HEIGHT_MM:.2f} mm
        Current height: {self.height_mm:.2f} mm
        Current volume: {self.volume_mL * 1e3:.0f} uL
        """


class FalconTube15(Container):
    """
    FalconTube15 class represents a 15 mL Falcon tube container. Child of container parent class.
    """
    def __init__(
        self,
        labware_info: dict,
        well: str,
        initial_volume_mL: float,
        solution_name: str,
        concentration: any,
    ):
        """
        Initialize a container object.
        Args:
            labware_info (dict): Information about the labware.
            well (str): The well identifier.
            initial_volume_mL (float): The initial volume in milliliters.
            solution_name (str): The name of the solution.
            concentration (any): The concentration of the solution.

        Child attributes:
            CONTAINER_TYPE (str): The type of container, set to "Falcon tube 15 mL".
        """

        super().__init__(
            labware_info,
            well,
            initial_volume_mL,
            solution_name,
            concentration,
            inner_diameter_mm=15.25,
        )
        self.CONTAINER_TYPE = "Falcon tube 15 mL"

    def update_liquid_height(self, volume_mL):
        """
        Update the liquid height in the container based on the given volume.
        This method calculates the height of the liquid in the container using the
        provided volume in milliliters (mL). It accounts for a dead volume.

        Args:
            volume_mL (float): The volume of the liquid in milliliters.
        Returns:
            float: The updated height of the liquid in millimeters.
        """

        dead_volume_mL = 1.0
        dispense_bottom_out_mm = 15
        self.height_mm = (
            (volume_mL - dead_volume_mL)
            * 1e3
            / (np.pi * (self.INNER_DIAMETER_MM / 2) ** 2)
        ) + dispense_bottom_out_mm
        return self.height_mm


class FalconTube50(Container):
    """
    FalconTube50 class represents a 15 mL Falcon tube container. Child of container parent class.
    """
    def __init__(
        self,
        labware_info: dict,
        well: str,
        initial_volume_mL: float,
        solution_name: str,
        concentration: any,
    ):
        """
        Initialize a container object.
        Args:
            labware_info (dict): Information about the labware.
            well (str): The well identifier.
            initial_volume_mL (float): The initial volume in milliliters.
            solution_name (str): The name of the solution.
            concentration (any): The concentration of the solution.

        Child attributes:
            CONTAINER_TYPE (str): The type of container, set to "Falcon tube 50 mL".
        """
        super().__init__(
            labware_info,
            well,
            initial_volume_mL,
            solution_name,
            concentration,
            inner_diameter_mm=28,
        )
        self.CONTAINER_TYPE = "Falcon tube 50 mL"

    def update_liquid_height(self, volume_mL):
        """
        Update the liquid height in the container based on the given volume.
        This method calculates the height of the liquid in the container using the
        provided volume in milliliters (mL). It accounts for a dead volume.

        Args:
            volume_mL (float): The volume of the liquid in milliliters.
        Returns:
            float: The updated height of the liquid in millimeters.
        """
        dead_volume_mL = 5
        dispense_bottom_out_mm = 21
        self.height_mm = (
            (volume_mL - dead_volume_mL)
            * 1e3
            / (np.pi * (self.INNER_DIAMETER_MM / 2) ** 2)
        ) + dispense_bottom_out_mm
        return self.height_mm


class GlassVial(Container):
    """
    GlassVial class represents a 15 mL Falcon tube container. Child of container parent class.
    """
    def __init__(
        self,
        labware_info: dict,
        well: str,
        initial_volume_mL: float,
        solution_name: str,
        concentration: any,
    ):
        """
        Initialize a container object.
        Args:
            labware_info (dict): Information about the labware.
            well (str): The well identifier.
            initial_volume_mL (float): The initial volume in milliliters.
            solution_name (str): The name of the solution.
            concentration (any): The concentration of the solution.

        Child attributes:
            CONTAINER_TYPE (str): The type of container, set to "Glass Vial".
        """
        super().__init__(
            labware_info,
            well,
            initial_volume_mL,
            solution_name,
            concentration,
            inner_diameter_mm=18,
        )
        self.CONTAINER_TYPE = "Glass Vial"

    def update_liquid_height(self, volume_mL):
        """
        Update the liquid height in the container based on the given volume.
        This method calculates the height of the liquid in the container using the
        provided volume in milliliters (mL).

        Args:
            volume_mL (float): The volume of the liquid in milliliters.
        Returns:
            float: The updated height of the liquid in millimeters.
        """
        self.height_mm = 1e3 * (volume_mL) / (np.pi * (self.INNER_DIAMETER_MM / 2) ** 2)
        return self.height_mm - 1


class PlateWell(Container):
    """
    FalconTube15 class represents a 15 mL Falcon tube container. Child of container parent class.
    """
    def __init__(
        self,
        labware_info: dict,
        well: str,
        initial_volume_mL: float = 0,
        solution_name: str = "empty",	
        concentration: any = "pure",
    ):
        """
        Initialize a container object.
        
        Args:
            labware_info (dict): Information about the labware.
            well (str): The well identifier.
            initial_volume_mL (float): The initial volume in milliliters.
            solution_name (str): The name of the solution.
            concentration (any): The concentration of the solution.

        Child attributes:
            CONTAINER_TYPE (str): The type of container, set to "Plate Well".
        """
        super().__init__(
            labware_info,
            well,
            initial_volume_mL,
            solution_name,
            concentration,
            inner_diameter_mm=6.96,
        )
        self.CONTAINER_TYPE = "Plate Well"

    def update_liquid_height(self, volume_mL):
        """
        Update the liquid height in the container based on the given volume.
        This method calculates the height of the liquid in the container using the
        provided volume in milliliters (mL).

        Args:
            volume_mL (float): The volume of the liquid in milliliters.
        Returns:
            float: The updated height of the liquid in millimeters.
        """
        # self.height_mm = 1e3 * (volume_mL) / (np.pi * (self.INNER_DIAMETER_MM / 2) ** 2)
        # self.height_mm is set to a constant value of 0.6 mm so it doesnt aspirate air.
        # The main function is to not submerge the tip into the liquid, but this is not a valid concern
        # with 96 wells plates
        self.height_mm = 2
        
        return self.height_mm
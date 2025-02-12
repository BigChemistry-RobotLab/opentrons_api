from utils.logger import Logger
from utils.load_save_functions import load_settings
from src.containers import *
from src.http_communications import Opentrons_http_api

class Pipette:
    """
    A class to represent a pipette used in laboratory automation.
    Attributes
    ----------
    api : Opentrons_http_api
        The HTTP API interface for controlling the pipette.
    MOUNT : str
        The mount position of the pipette (e.g., 'left' or 'right').
    PIPETTE_NAME : str
        The name of the pipette model.
    PIPETTE_ID : str
        The unique identifier for the pipette.
    TIPS_INFO : dict
        Information about the tips used with the pipette.
    TIPS_ID : str
        The labware ID for the tips.
    has_tip : bool
        Indicates whether the pipette currently has a tip attached.
    volume : float
        The current volume of liquid in the pipette.
    current_solution : str
        The name of the current solution in the pipette.
    clean : bool
        Indicates whether the pipette tip is clean.
    protocol_logger : Logger
        Logger for recording protocol events.
    MAX_VOLUME : int
        The maximum volume capacity of the pipette.
    OFFSET : dict
        The offset values for the pipette.
    ORDERING : list
        The order of wells in the tip rack.
    well_index : int
        The current index of the well in the tip rack.
    Methods
    -------
    pick_up_tip(well=None):
        Picks up a tip from the specified well or the next well in the order.
    drop_tip(return_tip=False):
        Drops the current tip into the trash or returns it to the specified well.
    aspirate(volume: float, source: Container, touch_tip=False, mix=None):
        Aspirates a specified volume of liquid from a source container.
    dispense(volume: float, source: Container, destination: Container, touch_tip=False, mix=None, blow_out=False, depth_offset=0, flow_rate=100):
        Dispenses a specified volume of liquid into a destination container.
    transfer(volume: float, source: Container, destination: Container, touch_tip=False, mix=None, blow_out=False):
        Transfers a specified volume of liquid from a source container to a destination container.
    move_to_well(container: Container, offset=None):
        Moves the pipette to a specified well in a container.
    move_to_tip(well: str, offset: dict = dict(x=0, y=0, z=0)):
        Moves the pipette to a specified well in the tip rack.
    touch_tip(container: Container, repeat=1):
        Touches the pipette tip to the sides of a specified container well.
    mixing(container: Container, mix: any):
        Mixes the contents of a specified container well.
    blow_out(container: Container):
        Blows out any remaining liquid in the pipette tip into a specified container well.
    """

    def __init__(
        self,
        http_api: Opentrons_http_api,
        mount: str,
        pipette_name: str,
        pipette_id: str,
        tips_info: dict,
    ):
        settings = load_settings()
        self.api = http_api
        self.MOUNT = mount
        self.PIPETTE_NAME = pipette_name
        self.PIPETTE_ID = pipette_id
        self.TIPS_INFO = tips_info
        self.TIPS_ID = tips_info["labware_id"]
        self.has_tip = False
        self.volume = 0
        self.current_solution = "empty"
        self.clean = True  # boolean to check if tip is clean
        self.protocol_logger = Logger(
            name="protocol",
            file_path=f'experiments/{settings["EXPERIMENT_NAME"]}/meta_data',
        )

        # warning if no tips id is provided
        if self.TIPS_INFO == None:
            self.protocol_logger.warning("No tips information provided for pipette!")

        # set max volume and offset calibration
        if self.PIPETTE_NAME == "p20_single_gen2":
            self.MAX_VOLUME = 20
            self.OFFSET = dict(x=-0.6, y=1.1, z=0.6)  # TODO settings?

        elif self.PIPETTE_NAME == "p1000_single_gen2":
            self.MAX_VOLUME = 1000
            self.OFFSET = dict(x=.1, y=.9, z=0)  # TODO settings?

        else:
            self.protocol_logger.error("Pipette name not recognised!")

        self.ORDERING = tips_info["ordering"]
        self.well_index = 0

    def pick_up_tip(self, well=None):
        """
        Pick up a tip from the specified well or the next available well in the ordering.
        Parameters:
            well (str, optional): The well from which to pick up the tip. If not provided, the next well in the ordering will be used.
        Returns:
            None
        Logs an error if the pipette already has a tip or if the specified well is out of index for the tip rack.
        Logs an info message upon successfully picking up a tip.
        """
        if self.has_tip:
            self.protocol_logger.error(
                f"Could not pick up tip as {self.MOUNT} pipette ({self.PIPETTE_NAME}) already has one!"
            )
            return

        if well == None:
            well = self.ORDERING[self.well_index]

        if well not in self.ORDERING:
            self.protocol_logger.error(f"well {well} out of index for tip rack")

        self.api.pick_up_tip(
            pipette_id=self.PIPETTE_ID,
            labware_id=self.TIPS_ID,
            well=well,
            offset=self.OFFSET,
        )
        self.has_tip = True
        self.well_index += 1
        self.protocol_logger.info(
            f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) picked up tip from well {well} on {self.TIPS_INFO['labware_name']}."
        )

    def drop_tip(self, return_tip=False):
        """
        Drops the pipette tip. If `return_tip` is True, the tip is returned to its original well;
        otherwise, it is dropped into the trash.
        Parameters:
            return_tip (bool): If True, the tip is returned to its original well. Default is False.
        Returns:
            None
        Logs:
            - Error if the pipette does not have a tip to drop.
            - Info when the tip is returned to its original well.
            - Info when the tip is dropped into the trash.
        """

        if not self.has_tip:
            self.protocol_logger.error("Pipette does not have a tip to drop!")
            return

        if return_tip:
            self.api.drop_tip(
                pipette_id=self.PIPETTE_ID,
                labware_id=self.TIPS_ID,
                well=self.ORDERING[self.well_index - 1],
                offset=self.OFFSET,
            )
            self.protocol_logger.info(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) returned tip to well {self.ORDERING[self.well_index - 1]} on {self.TIPS_INFO['labware_name']}."
            )
        else:
            self.api.drop_tip(pipette_id=self.PIPETTE_ID)
            self.protocol_logger.info(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) dropped tip into trash."
            )
        self.has_tip = False
        self.volume = 0

    def aspirate(self, volume: float, source: Container, touch_tip=False, mix=None):
        """
        Aspirates a specified volume of liquid from a source container.
        Parameters:
            volume (float): The volume of liquid to aspirate in microliters.
            source (Container): The source container from which to aspirate the liquid.
            touch_tip (bool, optional): If True, the pipette will touch the tip to the side of the well after aspirating. Default is False.
            mix (tuple, optional): A tuple specifying the mix order and mix parameters. The first element should be one of "before", "after", or "both" to indicate when mixing should occur. The second element should be the number of mix repetitions. Default is None.
        Returns:
            None
        Logs:
            - Error if the pipette does not have a tip.
            - Error if the volume to aspirate exceeds the pipette's capacity.
            - Warning if the pipette tip is not clean.
            - Warning if the mix order is not recognized.
        Updates:
            - The source container's volume.
            - The pipette's current solution and volume.
        """

        # check if pipette has tip
        if not self.has_tip:
            self.protocol_logger.error(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) does not have a tip! Cancelled aspirating step."
            )
            return

        # check if volume exceeds pipette capacity
        if self.volume + volume > self.MAX_VOLUME:
            self.protocol_logger.error(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) does not have enough free volume to aspirate {volume} uL! Cancelled aspirating step."
            )
            return

        if self.clean == False:
            self.protocol_logger.warning(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) is not clean! Aspirating anyway..."
            )
        if mix:
            mix_order = mix[0]
            if mix_order not in ["before", "after", "both"]:
                self.protocol_logger.warning(f"mix_order {mix_order} not recognized.")

        if mix and (mix_order == "before" or mix_order == "both"):
            print("reach 1")
            self.mixing(container=source, mix=mix)

        self.api.aspirate(
            pipette_id=self.PIPETTE_ID,
            labware_id=source.LABWARE_ID,
            well=source.WELL,
            volume=volume,
            depth=source.height_mm - source.DEPTH,
            offset=self.OFFSET,
        )
        if mix and (mix_order == "after" or mix_order == "both"):
            self.mixing(container=source, mix=mix)

        if touch_tip:
            self.touch_tip(container=source)

        # update information:
        source.aspirate(volume)
        if (
            self.current_solution != "empty"
            and self.current_solution != source.solution_name
        ):
            self.clean = False
        self.current_solution = source.solution_name
        self.volume += volume
        self.protocol_logger.info(
            f"Aspirated {volume} uL from {source.solution_name} (well {source.WELL } on {source.LABWARE_NAME}) with {self.MOUNT} pipette ({self.PIPETTE_NAME})"
        )

    def dispense(
        self,
        volume: float,
        source: Container,
        destination: Container,
        touch_tip=False,
        mix=None,
        blow_out=False,
        depth_offset=0,
        flow_rate=100,
    ):
        """
        Dispense a specified volume of liquid from the pipette to a destination container.
        Parameters:
            volume (float): The volume of liquid to dispense in microliters.
            source (Container): The source container from which the liquid is being dispensed.
            destination (Container): The destination container to which the liquid is being dispensed.
            touch_tip (bool, optional): Whether to touch the tip to the side of the well after dispensing. Default is False.
            mix (tuple, optional): A tuple specifying the mix order and mix parameters. Default is None.
            blow_out (bool, optional): Whether to blow out any remaining liquid in the tip after dispensing. Default is False.
            depth_offset (int, optional): The offset to apply to the depth of the dispense. Default is 0.
            flow_rate (int, optional): The flow rate for dispensing. Default is 100.
        Returns:
            None
        Logs:
            - Error if the pipette does not have a tip.
            - Error if the volume to dispense exceeds the pipette's current volume.
            - Warning if the mix order is not recognized.
        Updates:
            - The destination container's volume.
            - The pipette's current volume.
        """

        if not self.has_tip:
            self.protocol_logger.error(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) does not have a tip! Cancelled dispensing step."
            )
            return

        if self.volume - volume < 0:
            self.protocol_logger.error(
                f"{self.MOUNT} pipette ({self.PIPETTE_NAME}) does not have enough volume to dispense {volume} uL! Cancelled dispensing step."
            )
            return

        if mix:
            mix_order = mix[0]
            if mix_order not in ["before", "after", "both"]:
                self.protocol_logger.warning(f"mix_order {mix_order} not recognized.")

        if mix and (mix_order == "before" or mix_order == "both"):
            self.mixing(container=destination, mix=mix)

        self.api.dispense(
            pipette_id=self.PIPETTE_ID,
            labware_id=destination.LABWARE_ID,
            well=destination.WELL,
            volume=volume,
            depth=destination.height_mm - destination.DEPTH + depth_offset,
            offset=self.OFFSET,
            flow_rate=flow_rate,
        )
        if mix and (mix_order == "after" or mix_order == "both"):
            self.mixing(container=destination, mix=mix)
        if blow_out:
            self.blow_out(container=destination)        # TODO Change so it goes slightly up before blowout
        
        if touch_tip:

            self.touch_tip(container=destination)

        # update information
        self.volume -= volume
        destination.dispense(volume=volume, source=source)
        self.protocol_logger.info(
            f"Dispensed {volume} uL into well {destination.WELL_ID} with {self.MOUNT} pipette ({self.PIPETTE_NAME})"
        )

    def transfer(
        self,
        volume: float,
        source: Container,
        destination: Container,
        touch_tip=False,
        mix=None,
        blow_out=False,
    ):
        """
        Transfer a specified volume of liquid from a source container to a destination container.
        Parameters:
            volume (float): The volume of liquid to transfer in microliters (uL).
            source (Container): The source container from which to aspirate the liquid.
            destination (Container): The destination container to which to dispense the liquid.
            touch_tip (bool, optional): Whether to touch the pipette tip to the side of the well after aspirating or dispensing. Defaults to False.
            mix (tuple, optional): A tuple specifying the mix order and mix parameters. The first element should be one of "before", "after", or "both" to indicate when mixing should occur. The second element should be the number of mix repetitions. Default is None.
            blow_out (bool, optional): Whether to blow out any remaining liquid in the pipette tip after dispensing. Defaults to False.
        Returns:
            None
        Logs:
            - Info when the transfer starts.
            - Info when the transfer is complete.
        """

        self.protocol_logger.info(
            f"Transferring {volume} uL from {source.solution_name} (well {source.WELL} on {source.LABWARE_NAME}) to well {destination.WELL} on {destination.LABWARE_NAME} with {self.MOUNT} pipette ({self.PIPETTE_NAME})"
        )
        self.aspirate(volume=volume, source=source, touch_tip=touch_tip, mix=mix)
        self.dispense(
            volume=volume,
            source=source,
            destination=destination,
            touch_tip=touch_tip,
            mix=mix,
            blow_out=blow_out,
        )

    def move_to_well(self, container: Container, offset=None):
        """
        Move the pipette to a specified well in a container with an optional offset.
        Parameters:
        container (Container): The container object that includes the labware ID and well information.
        offset (dict, optional): A dictionary specifying the offset values for the move. If not provided, 
                                the default offset values will be used. The keys should correspond to 
                                the axes (e.g., 'x', 'y', 'z') and the values should be the offset amounts.
        Returns:
            None
        """

        if offset == None:
            offset_move = self.OFFSET.copy()
        else:
            offset_move = self.OFFSET.copy()
            for key in offset:
                offset_move[key] += offset[key]

        self.api.move_to_well(
            pipette_id=self.PIPETTE_ID,
            labware_id=container.LABWARE_ID,
            well=container.WELL,
            offset=offset_move,
        )

    def move_to_tip(self, well: str, offset: dict = dict(x=0, y=0, z=0)):
        """
        Move the pipette to a specified well with an optional offset.
        This method is used to check the offset of the pipettes.
        Args:
            well (str): The well to move the pipette to.
            offset (dict, optional): A dictionary specifying the x, y, and z offsets.
                                    Defaults to dict(x=0, y=0, z=0).
        Returns:
            None
        """
        self.api.move_to_well(
            pipette_id=self.PIPETTE_ID,
            labware_id=self.TIPS_ID,
            well=well,
            offset=offset,
        )

    def touch_tip(self, container: Container, repeat=1):
        """
        Perform a touch tip operation to remove any droplets from the pipette tip by touching the tip to the sides of the container well.
        Parameters:
            container (Container): The container object that includes information about the labware and well.
            repeat (int, optional): The number of times to repeat the touch tip operation. Default is 1.
        Returns:
            None

        Logs: 
            an error if no tip is attached to the pipette.
        """

        if not self.has_tip:
            self.protocol_logger.error("no tip attached to perform touch_tip!")
            return
        depth = (
            0.05 * container.DEPTH
        )  # little depth to ensure the tip touches the wall of the container
        initial_offset = self.OFFSET.copy()
        initial_offset["z"] -= 0.05 * container.DEPTH
        self.api.move_to_well(
            pipette_id=self.PIPETTE_ID,
            labware_id=container.LABWARE_ID,
            well=container.WELL,
            offset=initial_offset,
        )
        radius = container.WELL_DIAMETER / 2            
        radius = radius * 0.9  # safety TODO fix TODO What is this? can this be used to move tip up slightly?
        for n in range(repeat):
            for i in range(4):
                offset = (
                    self.OFFSET.copy()
                )  # Create a copy of the offset to avoid modifying the original
                offset["z"] -= depth
                if i == 0:
                    offset["x"] -= radius
                elif i == 1:
                    offset["x"] += radius
                elif i == 2:
                    offset["y"] -= radius
                elif i == 3:
                    offset["y"] += radius
                self.api.move_to_well(
                    pipette_id=self.PIPETTE_ID,
                    labware_id=container.LABWARE_ID,
                    well=container.WELL,
                    offset=offset,
                    speed=50,
                )
                self.api.move_to_well(
                    pipette_id=self.PIPETTE_ID,
                    labware_id=container.LABWARE_ID,
                    well=container.WELL,
                    offset=initial_offset,
                    speed=50,
                )

        self.protocol_logger.info(f"touched tip, repeated {repeat} times")

    def mixing(self, container: Container, mix: any):
        """
        Perform a mixing operation in the specified container.
        Args:
            container (Container): The container in which the mixing will take place.
            mix (tuple): A tuple containing the mix order, volume to mix, and the number of repetitions.
                - mix_order (str): The order of the mix. used in transfer in method
                - volume_mix (float): The volume to aspirate and dispense for each mix.
                - repeat_mix (int): The number of times to repeat the mixing process.
        Returns:
            None
        Logs:
            Logs the completion of the mixing process with details about the container, mix order, volume, and repetitions.
        """
        
        mix_order, volume_mix, repeat_mix = mix
        for n in range(repeat_mix):
            self.aspirate(volume=volume_mix, source=container)
            self.dispense(volume=volume_mix, source=container, destination=container)
        self.protocol_logger.info(
            f"done with mixing in {container.WELL_ID} with order {mix_order}, with volume {volume_mix}, repeated {repeat_mix} times"
        )

    def blow_out(self, container: Container):
        """
        Perform a blow out operation in the specified container.
        This method uses the API to perform a blow out operation with the pipette
        in the specified container. It logs the operation once completed.
        Args:
            container (Container): The container in which to perform the blow out operation.
        """
        
        self.api.blow_out(
            pipette_id=self.PIPETTE_ID,
            labware_id=container.LABWARE_ID,
            well=container.WELL,
            offset=self.OFFSET,
        )
        self.protocol_logger.info(f"blow out done in container {container.WELL_ID}")

    def __str__(self):
        return f"""
        Pipette object

        Mount: {self.MOUNT}
        Pipette name: {self.PIPETTE_NAME}
        Pipette ID: {self.PIPETTE_ID}
        Tips ID: {self.TIPS_ID} 
        Has tip: {self.has_tip}
        Current volume: {self.volume} uL
        Current solution: {self.current_solution}
        Clean: {self.clean}
        Tip well index: {self.ORDERING[self.well_index]}
        """
from src.opentrons.pipette import Pipette
from src.opentrons.containers import Container
from src.utils.logger import Logger
from src.utils.search_containers import get_plate_ids

class Formulater:
    def __init__(
        self,
        settings: dict,
        left_pipette: Pipette,
        right_pipette: Pipette,
        containers: dict,
    ):
        self.left_pipette = left_pipette
        self.right_pipette = right_pipette
        self.containers = containers
        self.settings = settings
        self.logger = Logger(
            name="protocol",
            file_path=f'{settings["OUTPUT_FOLDER"]}/meta_data',
        )
    
    def fill_plate(self, well_volume: float, well_id_stock: str, plate_location: int, touch_tip = True, blow_out=True, volume_mix = None, mix_repeat = 3, drop_tip = False):

        self.logger.info(f"Start filling plate on location {plate_location} with solution containing {self.containers[well_id_stock].content}.\n")

        # well_ids = get_plate_ids(location=plate_location)
        well_ids = ["3A1", "3A2"] #! for testing

        for well_id in well_ids:
            self._transfer(
                volume=well_volume,
                source=self.containers[well_id_stock],
                destination=self.containers[well_id],
                touch_tip=touch_tip,
                blow_out=blow_out,
                volume_mix=volume_mix,
                mix_repeat=mix_repeat,
                drop_tip=drop_tip
            )
        if self.left_pipette.has_tip:
            self.left_pipette.drop_tip()
        elif self.right_pipette.has_tip:
            self.right_pipette.drop_tip()
        self.logger.info("Done filling plate.\n")

    def _transfer(
        self, volume: float, source: Container, destination: Container, touch_tip = True, blow_out=True, volume_mix = None, mix_repeat = 3, drop_tip = True
    ):
        if volume < self.left_pipette.MAX_VOLUME:
            pipette = self.left_pipette
        elif volume < self.right_pipette.MAX_VOLUME:
            pipette = self.right_pipette
        else:
            self.logger.error(f"Volume {volume} uL is too big for both pipettes.")
            return

        if not pipette.has_tip:
            pipette.pick_up_tip()

        pipette.transfer(
            volume=volume,
            source=source,
            destination=destination,
            blow_out=blow_out,
            touch_tip=touch_tip
        )

        if volume_mix:
            pipette.mixing(container=destination, volume_mix=volume_mix, repeat=mix_repeat)
        if drop_tip:
            pipette.drop_tip()
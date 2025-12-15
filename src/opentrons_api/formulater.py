# 3rd party package
import pandas as pd

# custom package
from opentrons_api.pipette import Pipette
from opentrons_api.containers import Container
from opentrons_api.logger import Logger
from opentrons_api.utils import (
    get_plate_ids,
    get_well_id_compound_concentration,
    get_well_ids_compounds
)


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
        self.file_settings = settings["file_settings"]
        self.logger = Logger(
            name="protocol",
            file_path=f'{self.file_settings["output_folder"]}/{self.file_settings["exp_tag"]}/{self.file_settings["meta_data_folder"]}',
        )

    def fill_plate(
        self,
        well_volume: float,
        well_id_stock: str,
        plate_location: int,
        rows: int = 8,
        cols: int = 12,
        touch_tip: bool = True,
        blow_out: bool = True,
        mix_repeat: int = None,
        drop_tip: bool = False,
    ) -> None:
        """
        Fill a plate with solution from a stock container.

        Args:
            well_volume: Volume to dispense in each well (microliters)
            well_id_stock: Well ID of the source container
            plate_location: Deck position of the destination plate
            rows: Number of rows in plate (default: 8 for 96-well plate)
            cols: Number of columns in plate (default: 12 for 96-well plate)
            touch_tip: Whether to touch tip after aspirate/dispense (default: True)
            blow_out: Whether to blow out after dispense (default: True)
            mix_repeat: Number of times to repeat mixing (default: None)
            drop_tip: Whether to drop tip between transfers (default: False)

        Returns:
            None

        Note:
            Automatically drops tip at end of plate filling if either pipette has a tip.
        """
        self.logger.info(
            f"Start filling plate on location {plate_location} "
            f"with solution containing {self.containers[well_id_stock].content}\n"
        )

        # Get well IDs for the plate
        well_ids = get_plate_ids(location=plate_location, rows=rows, cols=cols)

        # Transfer to each well
        for well_id in well_ids:
            self.complex_transfer(
                volume=well_volume,
                source=self.containers[well_id_stock],
                destination=self.containers[well_id],
                touch_tip_dispense=touch_tip,
                blow_out=blow_out,
                mix_repeat=mix_repeat,
                drop_tip=drop_tip,
            )

        # Drop tip if either pipette has one attached
        self.drop_tips_pipettes()

        self.logger.info("Done filling plate.\n")

    def complex_mixing(
        self,
        container: Container,
        mix_repeats: int = 3,
        mix_fraction: float = 0.5,
        drop_tip: bool = True,
    ) -> None:

        mix_volume = container.volume_mL * 1000 * mix_fraction

        # Determine which pipette has the largest volume
        small_pipette, large_pipette = (
            (self.left_pipette, self.right_pipette)
            if self.left_pipette.MAX_VOLUME < self.right_pipette.MAX_VOLUME
            else (self.right_pipette, self.left_pipette)
        )

        if mix_volume <= small_pipette.MAX_VOLUME:
            pipette = small_pipette
        elif mix_volume <= large_pipette.MAX_VOLUME:
            pipette = large_pipette
        else:
            pipette = large_pipette
            mix_volume = large_pipette.MAX_VOLUME
        if not pipette.has_tip:
            pipette.pick_up_tip()
        pipette.mixing(container=container, volume_mix=mix_volume, repeat=mix_repeats)
        if drop_tip:
            pipette.drop_tip()

    def complex_transfer(
        self,
        volume: float,
        source: Container,
        destination: Container,
        touch_tip_aspirate: bool = True,
        touch_tip_dispense: bool = True,
        dispense_at_top: bool = True,
        blow_out: bool = True,
        mix_repeat: int = None,
        drop_tip: bool = True,
    ) -> None:
        """
        Transfer liquid between containers, distributing volume evenly across multiple transfers if needed and choicing the right pipette.

        Args:
            volume: Total volume to transfer in microliters
            source: Container object to aspirate from
            destination: Container object to dispense into
            touch_tip: Whether to touch tip after aspirate/dispense
            blow_out: Whether to blow out after dispense
            mix_repeat: Number of times to repeat mixing (if None, no mixing)
            drop_tip: Whether to drop tip after transfer
        """
        # Determine which pipette has the largest volume
        small_pipette, large_pipette = (
            (self.left_pipette, self.right_pipette)
            if self.left_pipette.MAX_VOLUME < self.right_pipette.MAX_VOLUME
            else (self.right_pipette, self.left_pipette)
        )

        # Select appropriate pipette based on volume
        if volume == 0:
            return
        elif volume <= small_pipette.MAX_VOLUME:
            pipette = small_pipette
            n_transfers = 1
        elif volume <= large_pipette.MAX_VOLUME:
            pipette = large_pipette
            n_transfers = 1
        else:
            pipette = large_pipette
            n_transfers = int(volume // large_pipette.MAX_VOLUME) + 1

        # Calculate equal volume per transfer
        volume_per_transfer = volume / n_transfers

        # Log transfer details
        self.logger.info(
            f"Complex transfer details:\n"
            f"- Using {pipette.MOUNT} pipette (max volume: {pipette.MAX_VOLUME} µL)\n"
            f"- Total volume: {volume:.1f} µL\n"
            f"- Number of transfers: {n_transfers}\n"
            f"- Volume per transfer: {volume_per_transfer:.1f} µL\n"
            f"- Source: {source.WELL_ID}\n"
            f"- Destination: {destination.WELL_ID}"
        )

        # Pick up tip if needed
        if not pipette.has_tip:
            pipette.pick_up_tip()

        # Perform transfers with equal volumes
        for _ in range(n_transfers):
            pipette.aspirate(
                volume=volume_per_transfer,
                source=source,
                touch_tip=touch_tip_aspirate,
            )
            if dispense_at_top:
                depth_offset = destination.DEPTH - destination.height_mm
            else:
                depth_offset = 0
            pipette.dispense(
                volume=volume_per_transfer,
                destination=destination,
                touch_tip=touch_tip_dispense,
                blow_out=blow_out,
                depth_offset=depth_offset,
            )

        # Optional mixing step
        if mix_repeat:
            self.complex_mixing(container=destination, mix_repeats=mix_repeat, drop_tip=drop_tip)

        # Drop tip if requested
        if drop_tip:
            pipette.drop_tip()

    def drop_tips_pipettes(self):
        if self.left_pipette.has_tip:
            self.left_pipette.drop_tip()

        if self.right_pipette.has_tip:
            self.right_pipette.drop_tip()

    def serial_dilution(
        self,
        row_id: str,
        stock_id: str,
        solvent_id: str,
        well_volume: float = 150,
        n_dil: int = 8,
        dilution_factor: int = 2,
        mix_repeat=5,
        drop_right_tip_only: bool = False,
    ) -> None:
        """
        Perform a serial dilution in a row of wells.

        Args:
            row_id: Row identifier (e.g., '1A' for first row)
            stock_id: Well ID of the stock solution
            solvent_id: Well ID of the solvent/diluent
            well_volume: Final volume in each well (microliters, default: 150)
            n_dil: Number of dilutions to perform (default: 8)
            dilution_factor: Factor by which concentration decreases each step (default: 2)
            mix_repeat: number of repeats in the mix

        Returns:
            None

        Note:
            - The last well will have more volume than other wells
            - First well receives well_volume + volume_stock
            - Subsequent wells receive well_volume of solvent and volume_stock from previous well
        """

        # Calculate volumes
        volume_stock = well_volume / (dilution_factor - 1)
        volume_solvent = well_volume

        if well_volume + volume_stock > self.containers[f"{row_id}1"].MAX_VOLUME:
            self.logger.error(
                "Error in serial dilution. The given well volume + dilution factor combination overflows the well corresponding to the dilutions."
            )
            return

        self.logger.info(
            f"Start of serial dilution of stock solution {stock_id}, containing "
            f"{self.containers[stock_id].content} in row {row_id}, with {n_dil} dilutions.\n"
        )

        # Add solvent to all wells except the first
        for i in range(n_dil - 1):
            self.complex_transfer(
                volume=volume_solvent,
                source=self.containers[solvent_id],
                destination=self.containers[f"{row_id}{i+2}"],
                drop_tip=False,
            )
        if drop_right_tip_only:
            self.right_pipette.drop_tip()
        else:
            self.drop_tips_pipettes()

        # Add stock solution to first well
        self.complex_transfer(
            volume=well_volume + volume_stock,
            source=self.containers[stock_id],
            destination=self.containers[f"{row_id}1"],
            drop_tip=False,
        )

        # Perform serial dilution transfers
        for i in range(1, n_dil):
            self.complex_transfer(
                volume=volume_stock,
                source=self.containers[f"{row_id}{i}"],
                destination=self.containers[f"{row_id}{i+1}"],
                drop_tip=False,
                mix_repeat=mix_repeat,
            )

        if drop_right_tip_only:
            self.right_pipette.drop_tip()
        else:
            self.drop_tips_pipettes()
        self.logger.info("End of serial dilution.\n")

    def formulate_from_csv(
        self,
        stock_info: pd.DataFrame = None,
        formulation_info: pd.DataFrame = None,
        mix_repeats: int = None,
    ):
        if stock_info is None:
            stock_info = pd.read_csv(self.file_settings["stock_info_filepath"])
            stock_info.to_csv(f"{self.file_settings['output_folder']}/{self.file_settings['exp_tag']}/{self.file_settings['meta_data_folder']}/stock_info.csv")
        if formulation_info is None:
            formulation_info = pd.read_csv(self.file_settings["formulation_info_filepath"])
            formulation_info.to_csv(f"{self.file_settings['output_folder']}/{self.file_settings['exp_tag']}/{self.file_settings['meta_data_folder']}/formulation_info.csv")

        stock_ids = [col for col in formulation_info.columns if 'id' not in col.lower()]

        for stock_id in stock_ids:
            if stock_id == "water":
                compound = "water"
                concentration = "pure"
                stock_well_id = get_well_ids_compounds(containers=self.containers, compound="water")[0]

            else:
                compound, concentration = stock_info.loc[
                    stock_info["stock ID"] == stock_id, ["compound", "concentration"]
                ].iloc[0]
                stock_well_id = get_well_id_compound_concentration(
                    containers=self.containers,
                    compound=compound,
                    target_conc=float(concentration),
                )

            self.logger.info(
                f"Solution transfer details:\n"
                f"- Stock ID: {stock_id}\n"
                f"- Well ID: {stock_well_id}\n"
                f"- Compound: {compound}\n"
                f"- Concentration: {concentration} mM\n"
                )
            for idx, row in formulation_info.iterrows():
                target_well_id = row["well_id"]
                stock2target_volume = row[stock_id]
                self.complex_transfer(
                    volume=stock2target_volume,
                    source=self.containers[stock_well_id],
                    destination=self.containers[target_well_id],
                    touch_tip_aspirate=True,
                    touch_tip_dispense=True,
                    dispense_at_top=True,
                    blow_out=True,
                    drop_tip=False,
                )
            self.drop_tips_pipettes()

        # mixing
        if mix_repeats:
            for idx, row in formulation_info.iterrows():
                well_id_mix = row["well_id"]
                self.complex_mixing(
                    container=self.containers[well_id_mix], mix_repeats=mix_repeats
                )

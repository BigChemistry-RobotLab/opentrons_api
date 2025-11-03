## Imports

# Packages
from typing import List, Dict
import pandas as pd

# Custom packages
from opentrons_api.containers import Container


def get_well_ids_compounds(
    containers: Dict[str, Container],
    compound: str,
    type_list: List[str] = [
        "Falcon tube 50 mL",
        "Falcon tube 15 mL",
        "Eppendorf 1.5 mL",
        "Glass Vial",
        "Plate well",
    ],
) -> List[str]:
    """
    Find well IDs containing a specific compound in containers of specified types.

    Args:
        containers: Dictionary of container objects
        compound: Name of compound to search for
        type_list: List of container types to search in

    Returns:
        List of well IDs containing only the specified compound, so no mixture are returned.

    Raises:
        ValueError: If no matching containers are found
    """
    well_ids: List[str] = []
    for container in containers.values():
        if container.CONTAINER_TYPE in type_list:
            compounds = container.content.keys()
            # Check if container has only the specified compound
            if compound in compounds and len(compounds) == 1:
                well_ids.append(container.WELL_ID)

    if not well_ids:
        raise ValueError(
            f"No containers of type {type_list} found containing only '{compound}'"
        )

    return well_ids


def get_plate_ids(location: int, rows: int = 8, cols: int = 12) -> List[str]:
    """
    Generate well IDs for a plate with specified dimensions
    Args:
        location: Deck position number
        rows: Number of rows (default 8 for 96-well plate)
        cols: Number of columns (default 12 for 96-well plate)
    Returns:
        List of well IDs in format {location}{letter}{number}
    """
    letters = [chr(65 + i) for i in range(rows)]  # A=65 in ASCII
    numbers = list(range(1, cols + 1))
    well_ids = []
    for letter in letters:
        for number in numbers:
            well_id = f"{location}{letter}{number}"
            well_ids.append(well_id)
    return well_ids


def get_well_id_compound_concentration(
    containers: Dict[str, Container],
    compound: str,
    target_conc: float,
    type_list: List[str] = [
        "Falcon tube 50 mL",
        "Falcon tube 15 mL",
        "Eppendorf 1.5 mL",
        "Glass Vial",
        "Plate well",
    ],
) -> str:
    """
    Find well ID containing a pure compound with concentration closest to target.

    Args:
        containers: Dictionary of container objects
        compound: Name of compound to search for
        target_conc: Target concentration to match
        type_list: List of container types to search in

    Returns:
        Well ID of container with concentration closest to target
    """

    candidate_well_ids = get_well_ids_compounds(containers, compound, type_list)

    diffs_target_conc = []
    for candidate_well_id in candidate_well_ids:
        conc = float(containers[candidate_well_id].content[compound])
        diffs_target_conc.append(abs(target_conc - conc))

    # Find index of minimum difference
    idx_min = diffs_target_conc.index(min(diffs_target_conc))

    # Return well ID with closest concentration
    return candidate_well_ids[idx_min]

def get_well_ids_from_labware(
    labwares: Dict,
    name: str
) -> List[str]:
    """
    Get well IDs from a specific labware by name.

    Args:
        labwares: Dictionary of labware objects
        name: Name of the labware to search for
    Returns:
        List of well IDs in the specified labware
    """
    well_ids: List[str] = []
    labware = labwares.get(name)
    if labware is None:
        raise ValueError(f"Labware '{name}' not found")
    
    location = labware['location']
    for well in labware['ordering']:
        well_ids.append(f"{location}{well}")
    return well_ids

def stockid2wellid(containers: Dict[str, Container], stock_id: str, stock_info: pd.DataFrame) -> str:
    """
    Map stock IDs to well IDs in the specified labware.

    Args:
        stock_id: Stock ID
    """
    compound, concentration = stock_info.loc[
        stock_info["ID"] == stock_id, ["compound", "concentration"]
    ].iloc[0]
    stock_well_id = get_well_id_compound_concentration(
        containers=containers,
        compound=compound,
        target_conc=float(concentration),
    )
    return stock_well_id

def volume_by_well_id(containers: Dict[str, Container], well_id: str) -> float:
    """
    Get volume in container via well ID.
    Args:
        well_id: Well ID

    Returns:
        Volume in container (float)
    """
    container = containers.get(well_id)
    if container:
        return container.volume_mL * 1000  # Convert to µL
    return 0.0

def compound_concentration_by_well_id(containers: Dict[str, Container], well_id: str, compound: str) -> float:
    """
    Get concentration of a compound in a container via well ID.
    Args:
        well_id: Well ID
        compound: Compound name to get concentration for
    Returns:
        Concentration of compound in container (float), or 0.0 if not found
    """
    container = containers.get(well_id)
    if container:
        conc = container.content.get(compound)
        if conc is not None:
            return float(conc)
    return 0.0
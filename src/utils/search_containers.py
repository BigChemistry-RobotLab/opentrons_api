#TODO
#- logger error? Probably higher up

## Imports

# Packages
from typing import List, Dict

def get_well_ids_compounds(containers: Dict, compound: str, type_list: List[str] = ["Falcon tube 50 mL", "Falcon tube 15 mL", "Eppendorf 1.5 mL"]) -> List[str]:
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
        raise ValueError(f"No containers of type {type_list} found containing only '{compound}'")
    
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

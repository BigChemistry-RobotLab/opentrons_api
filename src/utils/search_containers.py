#TODO
#- logger error? Probably higher up

## Imports

# Packages
from typing import List

def get_well_ids_compounds(containers: dict, compound: str, type_list: list) -> List[str]:
    well_ids: List[str] = []
    for key, container in containers.items():
        print(container)
        if container.CONTAINER_TYPE in type_list:
            compounds = container.content.keys()
            if compound in compounds and len(compounds) == 1:
                well_ids.append(container.WELL_ID)
    return well_ids

def get_plate_ids(location: int):
    letters = ["A", "B", "C", "D", "E", "F", "G", "H"]
    # letters = ["A", "B"]
    numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    well_ids = []
    for letter in letters:
        for number in numbers:
            well_id = f"{location}{letter}{number}"
            well_ids.append(well_id)
    return well_ids

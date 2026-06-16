
"""
Small function for validation.
"""


# Validation functions ---------------------------------------------------------
def is_pdb_id_old(pdb_id: str) -> bool:
    """Verify if 'pdb_id' is a valid old PDB ID (like '1acb')."""

    # Constants
    ALLOWED_FIRST_CHARACTERS = "123456789"
    ALLOWED_FOLLOWING_CHARACTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    # Consider only upper characters
    pdb_id = pdb_id.upper()

    # Conditions
    if len(pdb_id) != 4:
        return False
    if pdb_id[0] not in ALLOWED_FIRST_CHARACTERS:
        return False
    for char in pdb_id[1:]:
        if char not in ALLOWED_FOLLOWING_CHARACTERS:
            return False
    return True

def is_pdb_id_new(pdb_id: str) -> bool:
    """Verify if 'pdb_id' is a valid new PDB ID (like 'pdb_00001acb')."""
    if len(pdb_id) != 12:
        return False
    if pdb_id[:4] != "pdb_":
        return False
    ALLOWED_CHARACTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for char in pdb_id[4:]:
        if char.upper() not in ALLOWED_CHARACTERS:
            return False
    return True

def is_pdb_id(pdb_id: str) -> bool:
    """Verify if 'pdb_id' is a valid PDB ID (like old '1acb' or new 'pdb_00001acb')."""
    return is_pdb_id_old(pdb_id) or is_pdb_id_new(pdb_id)

def is_pdb_biounit_extention(extention: str) -> bool:
    """Verify if 'extention' is a valid PDB BioUnit extention (such as 'pdb1' or 'pdb12')."""
    if len(extention) < 4:
        return False
    if not extention.startswith("pdb"):
        return False
    DIGITS = "0123456789"
    for char in extention[3:]:
        if char not in DIGITS:
            return False
    if extention[3] == "0":
        return False
    return True

def is_pdb_biounit_filename(filename: str) -> bool:
    """Verify if 'filename' is a valid PDB BioUnit filename (such as '6M0J.pdb1' or '1ACB.pdb12' or 'pdb_00001acb.pdb2')."""
    if len(filename.split(".")) != 2:
        return False
    pdb_id, extention = filename.split(".")
    return is_pdb_id(pdb_id) and is_pdb_biounit_extention(extention)


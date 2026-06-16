
"""
Parse functions from an already converted '.pdb' file.
"""

# Imports ----------------------------------------------------------------------
from pathlib import Path


# Main -------------------------------------------------------------------------
def read_chains_mapping(
        pdb_path: Path | str,
        accept_no_mapping: bool=False,
    ) -> dict[str, str]:
    """Parse chains names mapping from a '.pdb' file that was converted from a BioUnit '.pdb1' file using 'pdb1topdb'.

    Args:
        pdb_path (Path | str): input PDB file path (file was converted to '.pdb' from a '.pdb1' by 'pdb1topdb')
        accept_no_mapping (bool = False): if False, raise ERROR if no mapping was found in the file

    Returns:
        chains_mapping (dict[str, str]): parsed chains mapping like {'1A': 'A', '1B': 'B', '2A': 'C', '2B': 'D'}
    """

    # Constants
    MAPPING_PREFIX = "REMARK   0 CHAINS MAPPING: "
    COORD_LINES_PREFIXES = ["MODEL ", "ENDMDL", "ATOM  ", "HETATM", "ANISOU"]

    # Parse lines
    chains_mapping: dict[str, str] = {}
    with open(pdb_path, "r") as fs:
        line = fs.readline()
        while line:
            # Parse a mapping line
            if line.startswith(MAPPING_PREFIX):
                mapping_parts = line[len(MAPPING_PREFIX):].split()
                for part in mapping_parts:
                    old, new = part.split(":")
                    chains_mapping[old] = new
            if line[0:6] in COORD_LINES_PREFIXES:
                break # stop trying after coord-lines have started
            line = fs.readline()

    # Raise error if no mapping info was found
    if not accept_no_mapping and len(chains_mapping) == 0:
        raise ValueError(
            f"No mapping information detected in PDB file.\n"
            f" - path '{pdb_path}'\n"
            f" - mapping line should start with '{MAPPING_PREFIX}'\n"
        )

    return chains_mapping


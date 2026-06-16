
"""
Convertion functions for PDB lines or lines-blocks.
    -> Convertions are classified by line's prefix (like 'ATOM' or 'SEQRES', ...)
"""

# Imports ----------------------------------------------------------------------
from typing import Any
from pdb1topdb.utils import is_pdb_id_old
from pdb1topdb.utils import replace_positions, replace_position_static, replace_position, replace_range_static
from pdb1topdb.biounit_chains_mapping import BioUnitChainsMapping


# For coordlinates-lines -------------------------------------------------------
def convert_atom_line(line: str, mapping: dict[str, str], atom_id: int) -> str:
    """Convert a single coordinate-line (like ATOM or HETATM)."""
    atom_id = atom_id % 100_000 # modulo to limit to 5 digits
    atom_id_str = str(atom_id).rjust(5)
    line = replace_range_static(line, (6, 11), atom_id_str)
    return replace_position(line, 21, mapping)


# For header-lines -------------------------------------------------------------
def convert_header_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert a HEADER block for a biounit PDB file."""
    file_name: str = metadata.get("biounit_filename", "XXXX")
    new_block = [line for line in block]
    if is_pdb_id_old(file_name):
        new_block[0] = replace_range_static(new_block[0], (62, 66), file_name.upper())
    return new_block

def convert_seqres_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Duplicate SEQRES records across chains based on biounit mappings."""
    SEQRES_CHAIN_POSITION = 11

    # Dispatch SEQRES lines by chains
    lines_by_chain: dict[str, list[str]] = {}
    for line in block:
        chain = line[SEQRES_CHAIN_POSITION]
        if chain not in lines_by_chain:
            lines_by_chain[chain] = []
        lines_by_chain[chain].append(line)

    # For each model encoutered, copy and dupilcate SEQRES lines
    new_block: list[str] = []
    mapping: BioUnitChainsMapping = metadata["mapping"]
    for (model_id, chain_id), chain_id_new in mapping.mapping.items():
        chain_lines = lines_by_chain.get(chain_id, [])
        for line in chain_lines:
            new_line = replace_position_static(line, SEQRES_CHAIN_POSITION, chain_id_new)
            new_block.append(new_line)
    return new_block

def convert_helix_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert HELIX records by remapping chain identifiers."""
    CHAIN_POSITIONS = [19, 31]
    return _convert_chains_based_lines(block, metadata, CHAIN_POSITIONS)

def convert_sheet_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert SHEET records by remapping chain identifiers."""
    CHAIN_POSITIONS = [21, 32, 49, 64]
    return _convert_chains_based_lines(block, metadata, CHAIN_POSITIONS)

def convert_link_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert LINK records by remapping chain identifiers."""
    CHAIN_POSITIONS = [21, 51]
    return _convert_chains_based_lines(block, metadata, CHAIN_POSITIONS)

def convert_cispep_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert CISPEP records by remapping chain identifiers."""
    CHAIN_POSITIONS = [15, 29]
    return _convert_chains_based_lines(block, metadata, CHAIN_POSITIONS)

def convert_site_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert SITE records by remapping chain identifiers."""
    CHAIN_POSITIONS = [22, 33, 44, 55]
    return _convert_chains_based_lines(block, metadata, CHAIN_POSITIONS)

def convert_ssbond_block(block: list[str], metadata: dict[str, Any]) -> list[str]:
    """Convert SSBOND records by remapping chain identifiers."""
    CHAIN_POSITIONS = [15, 29]
    return _convert_chains_based_lines(block, metadata, CHAIN_POSITIONS)


# Dependencies -----------------------------------------------------------------
def _convert_chains_based_lines(
        block: list[str],
        metadata: dict[str, Any],
        chain_positions: list[int],
    ) -> list[str]:
    """Convert lines containing information of chain by applying the mapping.
    - For lines with prefix like 'HELIX' or 'SHEET'.
    """
    new_block: list[str] = []
    mapping: BioUnitChainsMapping = metadata["mapping"]
    for model_id in mapping.models:
        model_mapping = {k: v for k, v in mapping.mapping_by_model[model_id].items()}
        model_mapping[" "] = " " # no mapping if chain position in not used
        for line in block:
            chains_in_line = [line[position] for position in chain_positions]
            if any([chain not in model_mapping for chain in chains_in_line]):
                continue # remove lines with chain that are not in the model
            new_line = replace_positions(line, chain_positions, model_mapping)
            new_block.append(new_line)
    return new_block


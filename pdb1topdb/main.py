
"""
Main pdb1topdb function:
 -> Convert protien 3D structure BioUnit file ('.pdb1') to a standard 3D structure file ('.pdb').
"""

# Imports ----------------------------------------------------------------------
from pathlib import Path
from typing import Optional, Any
from collections import Counter
import json
from pdb1topdb.utils import Logger
from pdb1topdb.utils import is_pdb_biounit_extention
from pdb1topdb.biounit_chains_mapping import BioUnitChainsMapping
from pdb1topdb.convert import convert_atom_line
from pdb1topdb.convert import convert_header_block, convert_seqres_block, convert_helix_block, \
                              convert_sheet_block, convert_cispep_block, convert_site_block, \
                              convert_link_block, convert_ssbond_block, generate_master_line


# Main -------------------------------------------------------------------------
def pdb1topdb(
        pdb1_path: Path | str,
        pdb_path: Optional[Path | str]=None,
        chains_alphabet: Optional[str]=None,
        remove_unknown_header_lines: bool=True,
        remove_initial_biounit_file: bool=False,
        add_chains_mapping_to_remarks: bool=True,
        metadata_path: Optional[Path | str]=None,
        verbose: bool=False,
    ) -> tuple[str, dict[str, Any]]:
    """Convert a PDB-BioUnit file ('.pdb1') into a standard PDB file ('.pdb').

    Args:
        pdb1_path (Path | str): input BioUnit file path to convert (must end like '.pdb1' or '.pdb12').
        pdb_path (Path | str = None): output PDB file path (must end with '.pdb'). Set to None to not write any file.
        chains_alphabet (str = None): optional alphabet used to rename chains when building the mapping.
            If None a default mapping is used (26 latin alphabet uppercases + 26 latin alphabet lowercases + 10 digits).
        remove_unknown_header_lines (bool = True): when True, unknown header blocks are discarded
            (otherwise they are kept and a warning is emitted).
        remove_initial_biounit_file (bool = False): delete the input BioUnit '.pdb1' file
        add_chains_mapping_to_remarks (bool = True): when True, injects 'REMARK    0' lines that
            describe the chains mapping into the produced PDB header.
        metadata_path (Path | str = None): if provided, save conversion metadata (JSON) at this location.
        verbose (bool = False): enable verbose logging for the conversion steps.

    Returns:
        A tuple (pdb_string, metadata).
        `pdb_string` is the full text of the generated PDB.
        `metadata` is a dict with info like metadata, chains names mapping and execution warnings.
    """
    
    # Constants
    PDB_LINE_LENGTH = 80
    CHAIN_ID = 21
    MODEL_PREFIX = "MODEL "
    ENDMODEL_PREFIX = "ENDMDL"
    ATOM_PREFIXES = ["ATOM  ", "HETATM", "ANISOU", "TER   "]
    COORD_PREFIX = [MODEL_PREFIX, ENDMODEL_PREFIX] + ATOM_PREFIXES
    MAPPING_PREFIX = "REMARK   0 CHAINS MAPPING: "
    METADATA_LINES = ["HEADER", "TITLE ", "KEYWDS", "EXPDTA", "AUTHOR", "JRNL  "]
    UNCHANGED_HEADER_PREFIXES = [
        "TITLE ", "KEYWDS", "EXPDTA", "AUTHOR", "JRNL  ", # metadata lines
        "REMARK",
        "HETNAM", "HETSYN", "FORMUL", # ligands lines
        "NUMMDL", # NMR-models info line
        "CRYST1",
        "ORIGX1", "ORIGX2", "ORIGX3",
        "SCALE1", "SCALE2", "SCALE3",
        "MTRIX1", "MTRIX2", "MTRIX3",
        "REMARK",
    ]
    SKIP_COORD_PREFIXES = ["MASTER", "END   "]
    CONVERT_HEADER_FUNCTIONS = {
        "HEADER": convert_header_block,
        "SEQRES": convert_seqres_block,
        "HELIX ": convert_helix_block,
        "SHEET ": convert_sheet_block,
        "LINK  ": convert_link_block,
        "CISPEP": convert_cispep_block,
        "SITE  ": convert_site_block,
        "SSBOND": convert_ssbond_block,
    }

    # Init logger
    logger = Logger(verbose)
    logger.log(
        f"Run 'pdb1topdb': Convert PDB-BioUnit to PDB.\n"
        f" * initial BioUnit file : '{pdb1_path}'\n"
        f" * target PDB file      : '{pdb_path}'"
    )

    # Guardians
    if not Path(pdb1_path).is_file():
        raise FileNotFoundError(f"Input 3D structure BioUnit file '{pdb1_path}' does not exist.")
    pdb1_extention = str(pdb1_path).split(".")[-1]
    if not is_pdb_biounit_extention(pdb1_extention):
        raise ValueError(f"Input 3D structure BioUnit file '{pdb1_path}' shoud have a PDB-BioUnit extention (like '.pdb1' or '.pdb12').")
    biounit = int(pdb1_extention.removeprefix("pdb"))
    if pdb_path is not None:
        if not str(pdb_path).endswith(".pdb"):
            raise ValueError(f"Output PDB file path '{pdb_path}' shoud be of extention '.pdb'.")
        
    # Metadata
    metadata = {
        "pdb1_path": str(pdb1_path),
        "pdb_path": str(pdb_path),
        "biounit": biounit,
        "biounit_filename": Path(pdb1_path).name.removesuffix("." + pdb1_extention),
    }
            
    # Read lines and dispatch in blocks
    logger.log("Parse BioUnit file: ...")
    decoy_first_block = ["not_a_line_prefix"] # to start loop logic without making any if branch
    header_blocks: list[list[str]] = [decoy_first_block] # blocks of same-prefix header lines
    models: list[list[str]] = [] # coord-lines splitted by model
    biounit_chains: list[tuple[int, str]] = [] # list of encountered biounit_chains (model_id: int, chain_id: str)
    line_index = 1
    unknown_coord_prefixes: list[str] = []
    with open(pdb1_path, "r") as fs:

        # Read header blocks
        line = fs.readline()
        while line:
            line = line.rjust(PDB_LINE_LENGTH)
            line_prefix = line[0:6]
            if line_prefix in COORD_PREFIX:
                break # end of header
            last_block = header_blocks[-1]
            last_block_line = last_block[0]
            if line_prefix == last_block_line[0:6]:
                last_block.append(line)
            else:
                new_block = [line]
                header_blocks.append(new_block)
            line = fs.readline()
            line_index += 1
        header_blocks = header_blocks[1:] # remove decoy block 'decoy_first_block'

        # Read coord blocks
        current_model = 0
        model_open = False
        while line:
            line = line.rjust(PDB_LINE_LENGTH)
            line_prefix = line[0:6]

            # Case 1: Start Model Line
            if line_prefix == MODEL_PREFIX:
                current_model += 1
                line_model_id = line.removeprefix(MODEL_PREFIX).strip()
                if str(current_model) != line_model_id:
                    raise ValueError(
                        f"Incorrect MODEL line ID (expected to be {current_model}, but current is {line_model_id}).\n"
                        f" - line ({line_index}): '{line.strip()}'."
                    )
                if model_open:
                    raise ValueError(
                        f"Encountered MODEL-line to open a new model but previous model was not yet closed (missing ENDMDL line?).\n"
                        f" - line ({line_index}): '{line.strip()}'."
                    )
                model_open = True
                model_lines: list[str] = []
                models.append(model_lines)

            # Case 2: Close Model Line
            elif line_prefix == ENDMODEL_PREFIX:
                if not model_open:
                    raise ValueError(
                        f"Encountered ENDMDL-line to closed current model but model was not yes opened (missing MODEL line?).\n"
                        f" - line ({line_index}): '{line.strip()}'."
                    )
                model_open = False

            # Case 3: ATOM-like line
            elif line_prefix in ATOM_PREFIXES:
                if not model_open:
                    raise ValueError(
                        f"Encountered coordinates-line, but MODEL was not yes opened (missing MODEL line?).\n"
                        f" - line ({line_index}): '{line.strip()}'."
                    )
                chain = line[CHAIN_ID]
                model_id = (current_model, chain)
                biounit_chains.append(model_id)
                last_model = models[-1]
                last_model.append(line)

            # Case 4: Unknown COORD-line
            elif line_prefix not in SKIP_COORD_PREFIXES:
                unknown_coord_prefixes.append(line_prefix)

            line = fs.readline()
            line_index += 1

    # Construct mapping
    logger.log("Map chain names: ...")
    biounit_chains = list(dict.fromkeys(biounit_chains).keys()) # create non-redundent list
    mapping = BioUnitChainsMapping(biounit_chains, chains_alphabet)
    metadata["n_models"] = len(mapping.models)
    metadata["mapping"] = mapping

    # Convert header lines
    logger.log("Convert header-lines: ...")
    for i1, block in enumerate(header_blocks):
        first_line = block[0]
        block_prefix = first_line[0:6]
        if block_prefix in UNCHANGED_HEADER_PREFIXES:
            continue # block is unchanged
        elif block_prefix in CONVERT_HEADER_FUNCTIONS:
            convert_fuction = CONVERT_HEADER_FUNCTIONS[block_prefix]
            header_blocks[i1] = convert_fuction(block, metadata)
        else:
            if remove_unknown_header_lines:
                logger.warning(
                    f"unknown '{block_prefix}' header-block "
                    f"encoutered ({len(block)} lines): -> block removed"
                )
                header_blocks[i1] = []
            else:
                logger.warning(
                    f"unknown '{block_prefix}' header-block "
                    f"encoutered ({len(block)} lines): -> block kept unchanged (but might require corrections)"
                )
    header_blocks = [block for block in header_blocks if len(header_blocks) > 0] # remove empty blocks

    # Convert coord lines
    logger.log("Convert coordinates-lines: ...")
    atom_id = 0
    for i1, model in enumerate(models):
        model_id = i1 + 1
        model_mapping = mapping.mapping_by_model[model_id] # chain names mapping for this model ID
        logger.log(f" * Model {str(model_id).rjust(3)}: {model_mapping}".replace("'", ""))
        for i2, line in enumerate(model):
            if not line.startswith("ANISOU"): # do not increment for ANISOU lines
                atom_id += 1
            model[i2] = convert_atom_line(line, model_mapping, atom_id) # convert coord-lines line-by-line
    
    # Log WARNING for unknown coord-lines
    if len(unknown_coord_prefixes):
        unknown_counts = Counter(unknown_coord_prefixes)
        for prefix, count in unknown_counts.items():
            logger.warning(
                f"unknown '{prefix}' coordinates-lines encountered ({count}): "
                f"-> lines removed"
            )

    # Add mapping lines
    if add_chains_mapping_to_remarks:
        logger.log("Inject chain names mapping: ...")
        remark_lines = [
            f"REMARK   0 3D STRUCTURE CONVERTED TO PDB BY PYTHON PACKAGE 'pdb1topdb'".ljust(PDB_LINE_LENGTH) + "\n",
            f"REMARK   0 FROM BIOUNIT FILE '{Path(pdb1_path).name}'".ljust(PDB_LINE_LENGTH) + "\n",
            f"REMARK   0 INITIAL BIOUNIT CONTAINED: {current_model} MODELS".ljust(PDB_LINE_LENGTH) + "\n",
        ]
        chains_map_str = [f" {model}{chain}:{new_chain}" for (model, chain), new_chain in mapping.mapping.items()]
        n_map_by_line = 8
        i = 0
        while i < len(chains_map_str):
            line = (MAPPING_PREFIX + "".join(chains_map_str[i:i+n_map_by_line])).ljust(PDB_LINE_LENGTH) + "\n"
            remark_lines.append(line)
            i += n_map_by_line
        is_remark_injected = False
        for ib, block in enumerate(header_blocks):
            block_prefix = block[0][0:6]
            if block_prefix not in METADATA_LINES:
                header_blocks = header_blocks[:ib] + remark_lines + header_blocks[ib:]
                is_remark_injected = True
                break
        if not is_remark_injected:
            header_blocks.append(remark_lines)
            
    # Join lines and add MASTER and END lines
    logger.log("Reconstruct PDB file: ...")
    pdb_lines = [line for block in header_blocks + models for line in block] # flatten all lines
    pdb_lines.append(generate_master_line(pdb_lines))      # add MASTER line
    pdb_lines.append("END".ljust(PDB_LINE_LENGTH) + "\n")  # add END line
    pdb_string = "".join(pdb_lines)

    # Write .pdb file
    if pdb_path is not None:
        logger.log("Save '.pdb' file: ...")
        Path(pdb_path).parent.mkdir(parents=True, exist_ok=True)
        with open(pdb_path, "w") as fs:
            fs.write(pdb_string)

    # Remove initial .pdb1 file if required
    if remove_initial_biounit_file:
        logger.log("Remove initial BioUnit file: ...")
        Path(pdb1_path).unlink(missing_ok=True)

    # Return and save metadata
    metadata["mapping"] = { # convert metadata chains mapping to a json-able format
        str(model) + chain: new_chain
        for (model, chain), new_chain in mapping.mapping.items()
    }
    metadata["warnings"] = logger.warning_list
    if metadata_path is not None:
        logger.log("Save metadata: ...")
        logger.log(f" * metadata file: '{metadata_path}'")
        Path(metadata_path).parent.mkdir(parents=True, exist_ok=True)
        with open(metadata_path, "w") as fs:
            fs.write(json.dumps(metadata, indent=4))
    return pdb_string, metadata


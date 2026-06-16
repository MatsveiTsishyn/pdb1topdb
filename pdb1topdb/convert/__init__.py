
"""
Convertion functions for PDB lines or lines-blocks.
    -> Convertions are classified by line's prefix (like 'ATOM' or 'SEQRES', ...)
    -> Generate PDB lines (like MASTER)
"""

from .convert_functions import convert_atom_line
from .convert_functions import convert_header_block, convert_seqres_block, convert_helix_block, \
                               convert_sheet_block, convert_cispep_block, convert_site_block, \
                               convert_link_block, convert_ssbond_block
from .generate_functions import generate_master_line


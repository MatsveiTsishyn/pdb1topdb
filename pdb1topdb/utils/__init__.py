
"""
Some basic helper functions for:
- string formatting
- validation
"""

from .format import replace_position_static, replace_position, replace_positions_static, replace_positions
from .format import replace_range_static, replace_range
from .validation import is_pdb_id_new, is_pdb_id_old, is_pdb_id, is_pdb_biounit_extention, is_pdb_biounit_filename
from .logger import Logger


"""
Functions to generate new lines in the PDB based on existing lines.
"""

# Main -------------------------------------------------------------------------
def generate_master_line(pdb_lines: list[str]) -> str:
    """Generate a MASTER line that summarizes the 3D structure PDB file.
    
    The MASTER record contains counts of various PDB record types in fixed columns.
    Each count occupies 5 characters, right-aligned.
    """

    # Count lines by record type (first 6 characters, stripped of trailing spaces)
    line_counts: dict[str, int] = {}
    for line in pdb_lines:
        prefix = line[0:6]
        if prefix not in line_counts:
            line_counts[prefix] = 0
        line_counts[prefix] +=1

    # Define all records counts
    record_types = [
        ['REMARK'],
        ['XXXXXX'], # appearantly it is an unused record type ?
        ['HET   '],
        ['HELIX '],
        ['SHEET '],
        ['TURN  '],
        ['SITE  '],
        ["ORIGX1", "ORIGX2", "ORIGX3", "SCALE1", "SCALE2", "SCALE3", "MTRIX1", "MTRIX2", "MTRIX3"],
        ['ATOM  ', 'HETATM'],
        ['TER   '],
        ['CONECT'],
        ['SEQRES'],
    ]
    counts = [
        sum([line_counts.get(rt, 0) for rt in rt_list])
        for rt_list in record_types
    ]
    
    # Build MASTER line with proper formatting
    master_line = "MASTER    "
    for count in counts:
        master_line += f"{count:>5}"
    master_line = master_line.ljust(80)
    master_line += "\n"
    return master_line


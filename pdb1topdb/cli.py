
# Imports ----------------------------------------------------------------------
import argparse
from pathlib import Path
from pdb1topdb import pdb1topdb
from pdb1topdb.utils import is_pdb_biounit_extention


# CLI: dependencies ------------------------------------------------------------
class CustomHelpFormatter(
        argparse.ArgumentDefaultsHelpFormatter,
        argparse.HelpFormatter
    ):

    # Increase max_help_position
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, max_help_position=50)

    # Overwrite help string to automatically write (default: ...) when not None
    def _get_help_string(self, action):
        help_text = action.help

        if action.default is None or isinstance(action.default, bool):
            return help_text

        return super()._get_help_string(action)

    # Only show metavar once 
    def _format_action_invocation(self, action):
        if not action.option_strings:
            return super()._format_action_invocation(action)

        parts = action.option_strings[:]
        if action.nargs != 0:
            parts[-1] += f" {self._format_args(action, action.dest)}"
        return ", ".join(parts)


# Main -------------------------------------------------------------------------
def main():

    # Init arguments parser
    parser = argparse.ArgumentParser(
        description="Convert protein PDB-BioUnit file ('.pdb1') to a standard PDB file ('.pdb').",
        usage="pdb1topdb pdb1_path [-o pdb_path] [options]",
        formatter_class=CustomHelpFormatter,
    )

    # Parse arguments
    parser.add_argument(
        "pdb1_path", type=str,
        help="path to input BioUnit file (.pdb1, .pdb2, ..., .pdb12, ...)",
    )

    parser.add_argument(
        "-o", "--output_path", type=str, default=None, metavar="<str>",
        help="output .pdb file path. If omitted, it is derived from input path (like './1acb.pdb2' -> './1acb_biounit2.pdb').",
    )

    parser.add_argument(
        "-m", "--metadata_path", type=str, default=None, metavar="<str>",
        help="path to write conversion metadata JSON.",
    )

    parser.add_argument(
        "-v", "--verbose", type=int, choices=[0, 1], default=1, metavar="<0|1>",
        help="enable logging.",
    )

    parser.add_argument(
        "-d", "--remove_initial_biounit_file", type=int, choices=[0, 1], default=0, metavar="<0|1>",
        help="delete the input .pdb1 file after conversion.",
    )

    parser.add_argument(
        "--chains_alphabet", type=str, default=None, metavar="<str>",
        help="alternative alphabet to use for renamed chains (default: 'AB...Zab...z01...9').",
    )

    parser.add_argument(
        "--remove_unknown_header_lines", type=int, choices=[0, 1], default=1, metavar="<0|1>",
        help="discard unknown header blocks.",
    )

    parser.add_argument(
        "--add_chains_mapping_to_remarks", type=int, choices=[0, 1], default=1, metavar="<0|1>",
        help="inject REMARK lines describing chains mapping into the PDB header.",
    )

    args = parser.parse_args()

    # Pre-process arguments
    pdb_path = args.output_path
    if pdb_path is None:
        input_path = Path(args.pdb1_path)
        dirname = input_path.parent
        pdb1_extention = input_path.name.split(".")[-1]
        if not is_pdb_biounit_extention(pdb1_extention):
            raise ValueError(f"Input 3D structure BioUnit file '{input_path}' shoud have a PDB-BioUnit extention (like '.pdb1' or '.pdb12').")
        biounit_name = pdb1_extention.removeprefix("pdb")
        pdb_name = input_path.name.removesuffix("." + pdb1_extention)
        pdb_path = dirname / f"{pdb_name}_biounit{biounit_name}.pdb"

    # Run pdb1topdb
    pdb_str, metadata = pdb1topdb(
        pdb1_path=args.pdb1_path,
        pdb_path=pdb_path,
        chains_alphabet=args.chains_alphabet,
        remove_unknown_header_lines=bool(args.remove_unknown_header_lines),
        remove_initial_biounit_file=bool(args.remove_initial_biounit_file),
        add_chains_mapping_to_remarks=bool(args.add_chains_mapping_to_remarks),
        metadata_path=Path(args.metadata_path) if args.metadata_path is not None else None,
        verbose=bool(args.verbose),
    )


# Execution --------------------------------------------------------------------
if __name__ == "__main__":
    main()


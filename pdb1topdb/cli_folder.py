

# Imports ----------------------------------------------------------------------
import argparse
from pathlib import Path
import time
from pdb1topdb import pdb1topdb
from pdb1topdb.utils import is_pdb_biounit_extention, Logger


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
        description="Convert all PDB-BioUnit (like .pdb1 or .pdb12) files in a directory to standard PDB files (.pdb).",
        usage="pdb1topdb-folder pdb1_dir [-o pdb_dir] [options]",
        formatter_class=CustomHelpFormatter,
    )

    # Parse arguments
    parser.add_argument(
        "pdb1_dir", type=str,
        help="directory containing BioUnit files (.pdb1, .pdb2, ..., .pdb12, ...)",
    )

    parser.add_argument(
        "-o", "--output_dir", type=str, default=None, metavar="<str>",
        help="directory to write converted .pdb files. If omitted, input directory is used.",
    )

    parser.add_argument(
        "-f", "--overwrite_existing_files", type=int, choices=[0, 1], default=0, metavar="<0|1>",
        help="overwrite existing output files. If false, skip files whose target .pdb already exists.",
    )

    parser.add_argument(
        "-m", "--metadata_dir", type=str, default=None, metavar="<str>",
        help="directory to write per-file metadata JSON. If omitted, metadata is not written.",
    )

    parser.add_argument(
        "-v", "--verbose", type=int, choices=[0, 1, 2], default=1, metavar="<0|1|2>",
        help="logging lever (0: nothing, 1: progress, 2: progress + execution).",
    )

    parser.add_argument(
        "-d", "--remove_initial_biounit_file", type=int, choices=[0, 1], default=0, metavar="<0|1>",
        help="delete the input .pdb1 file after conversion.",
    )

    parser.add_argument(
        "-s", "--add_biounit_suffix", type=int, choices=[0, 1], default=1, metavar="<0|1>",
        help="add biounit suffix to output PDB filenames (like '1acb_biounit1.pdb'). Alternatively keep BioUnit filename (like '1acb.pdb').",
    )

    parser.add_argument(
        "--biounit_suffix", type=str, default="biounit", metavar="<str>",
        help="suffix string used when adding the 'biounit' suffix in '1acb_biounit1.pdb' (default: 'biounit').",
    )

    parser.add_argument(
        "--chains_alphabet", type=str, default=None, metavar="<str>",
        help="alternative alphabet to use for renamed chains.",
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

    # Init File System
    pdb1_dir = Path(args.pdb1_dir)
    if not pdb1_dir.is_dir():
        raise NotADirectoryError(f"Input directory '{pdb1_dir}' does not exist or is not a directory.")

    output_dir = Path(args.output_dir) if args.output_dir is not None else pdb1_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    metadata_dir = Path(args.metadata_dir) if args.metadata_dir is not None else None
    if metadata_dir is not None:
        metadata_dir.mkdir(parents=True, exist_ok=True)

    # List all BioUnits files
    pdb1_files = [
        path for path in sorted(pdb1_dir.iterdir())
        if path.is_file() and is_pdb_biounit_extention(path.name.split('.')[-1])
    ]
    if len(pdb1_files) == 0:
        print(f"No PDB-BioUnit files found in '{pdb1_dir}'.")
        return

    # Coherance check
    if args.add_biounit_suffix == 0:
        output_names: dict[str, list[str]] = {}
        for path in pdb1_files:
            pdb1_extention = path.name.split('.')[-1]
            base_name = path.name.removesuffix('.' + pdb1_extention)
            output_names.setdefault(base_name, []).append(path.name)

        duplicates = {base: names for base, names in output_names.items() if len(names) > 1}
        if duplicates:
            first_duplicate_name = list(duplicates.keys())[0]
            first_duplicate_files = duplicates[first_duplicate_name]
            raise ValueError(
                f"Cannot disable biounit suffix because multiple BioUnit files would map to the same output name: \n"
                f" * BioUnits with overlapping names: {first_duplicate_files}\n"
                f" * Please keep biounit suffix with '--add_biounit_suffix 1'"
            )

    # Convert
    logger = Logger(bool(args.verbose))
    logger.log("\n" + "="*100)
    logger.log("Run 'pdb1topdb': Convert PDB-BioUnit to PDB on all BioUnit files: ")
    logger.log(f" * input directory    : '{pdb1_dir}'")
    logger.log(f" * output directory   : '{output_dir}'")
    logger.log(f" * num. BioUnit files : {len(pdb1_files)}")
    logger.log("="*100 + "\n")
    n_converted = 0
    n_skipped = 0
    n_failed = 0
    failed_files = []
    T1 = time.time()
    for index, pdb1_path in enumerate(pdb1_files, start=1):

        # Init
        t1 = time.time()
        logger.log(f"\nConvert BioUnit [{index} / {len(pdb1_files)}]: '{pdb1_path.name}'")

        # Solve paths
        pdb1_extention = pdb1_path.name.split('.')[-1]
        biounit_name = pdb1_extention.removeprefix('pdb')
        pdb_name = pdb1_path.name.removesuffix('.' + pdb1_extention)
        if args.add_biounit_suffix:
            output_path = output_dir / f"{pdb_name}_{args.biounit_suffix}{biounit_name}.pdb"
        else:
            output_path = output_dir / f"{pdb_name}.pdb"

        metadata_path = None
        if metadata_dir is not None:
            if args.add_biounit_suffix:
                metadata_path = metadata_dir / f"{pdb_name}_{args.biounit_suffix}{biounit_name}.json"
            else:
                metadata_path = metadata_dir / f"{pdb_name}.json"

        # Skip if target exists and overwrite is disabled
        if output_path.exists() and not bool(args.overwrite_existing_files):
            logger.log(f" -> SKIP existing file: '{output_path.name}'")
            n_skipped += 1
            continue

        # Convert file
        try:
            pdb1topdb(
                pdb1_path=pdb1_path,
                pdb_path=output_path,
                chains_alphabet=args.chains_alphabet,
                remove_unknown_header_lines=bool(args.remove_unknown_header_lines),
                remove_initial_biounit_file=bool(args.remove_initial_biounit_file),
                add_chains_mapping_to_remarks=bool(args.add_chains_mapping_to_remarks),
                metadata_path=str(metadata_path) if metadata_path is not None else None,
                verbose=int(args.verbose) == 2,
            )
            n_converted += 1
            t2 = time.time()
            logger.log(f" -> DONE in {t2-t1:.4f} sec.")
        except Exception as exc:
            n_failed += 1
            failed_files.append(pdb1_path.name)
            logger.log(f" -> FAILED: {exc}")
            continue

    # Log global
    T2 = time.time()
    logger.log("\n" + "="*100)
    logger.log(f"DONE: Processed {len(pdb1_files)} files with 'pdb1topdb'.")
    logger.log(f" * num. converted files : {n_converted} / {len(pdb1_files)}")
    logger.log(f" * num. skipped files   : {n_skipped} / {len(pdb1_files)}")
    logger.log(f" * num. failed files    : {n_failed} / {len(pdb1_files)}")
    logger.log(f" * tot. run-time        : {T2 - T1:.4f} sec.")
    logger.log(f" * avg. run-time        : {(T2 - T1) / len(pdb1_files):.4f} sec.")
    logger.log("="*100 + "\n")
    if n_failed > 0:
        print(f"Failed files: {failed_files}")


# Execution --------------------------------------------------------------------
if __name__ == "__main__":
    main()


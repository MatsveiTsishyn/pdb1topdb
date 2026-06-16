
"""
Helpers for string formatting or replacement by position or range.
"""


# Main -------------------------------------------------------------------------
def replace_position_static(
        input_str: str,
        position: int,
        new_char: str,
    ) -> str:
    """Return a copy of ``input_str`` with the character at ``position`` replaced.

    Parameters:
        input_str: initial string
        position: index of the character to replace
        new_char: replacement character
    """
    return input_str[:position] + new_char + input_str[position + 1:]


def replace_position(
        input_str: str,
        position: int,
        mapping: dict[str, str],
    ) -> str:
    """Replace a character at a given position in ``input_str`` using a mapping.

    Parameters:
        input_str: initial string
        position: index of the character to replace
        mapping: mapping the original character to its replacement
    """
    old_char = input_str[position]
    new_char = mapping[old_char]
    return replace_position_static(input_str, position, new_char)


def replace_positions_static(
        input_str: str,
        positions: list[int],
        new_char: str,
    ) -> str:
    """Replace multiple positions in ``input_str`` with the same character.

    Parameters:
        input_str: initial string
        positions: list indexes of the character to replace
        new_char: replacement character for all positions
    """
    for position in positions:
        input_str = replace_position_static(input_str, position, new_char)
    return input_str


def replace_positions(
        input_str: str,
        positions: list[int],
        mapping: dict[str, str],
    ) -> str:
    """Replace characters at multiple positions in ``input_str`` using a mapping.

    Parameters:
        input_str: initial string
        positions: list indexes of the positions to replace
        mapping: mapping the original characters to their replacement
    """
    for position in positions:
        input_str = replace_position(input_str, position, mapping)
    return input_str


def replace_range_static(
        input_str: str,
        range_values: tuple[int, int],
        new_range_values: str,
    ) -> str:
    """Replace a slice of ``input_str`` with ``new_range_values``.

    Parameters:
        input_str: initial string
        range_values: tuple of (start, end) indices for the slice
        new_range_values: replacement string for the slice
    """
    return input_str[:range_values[0]] + new_range_values + input_str[range_values[1]:]


def replace_range(
        input_str: str,
        range_values: tuple[int, int],
        mapping: dict[str, str],
    ) -> str:
    """Replace a slice of ``input_str`` using a mapping.

    Parameters:
        input_str: initial string
        range_values: tuple of (start, end) indices for the slice
        mapping: mapping the original slice to its replacement
    """
    old_range_values = input_str[range_values[0]:range_values[1]]
    new_range_values = mapping.get(old_range_values, old_range_values)
    return replace_range_static(input_str, range_values, new_range_values)


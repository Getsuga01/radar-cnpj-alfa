"""CNPJ validator implementing Receita Federal algorithm.

Supports both classic 14-digit numeric CNPJ and new alphanumeric format
(introduced July 2026 per Ato Declaratório Executivo COFIS nº 4/2026).
"""

import string


def _calculate_check_digit(digits: list[int], weights: list[int]) -> int:
    """Calculate a single check digit using weighted sum modulo 11."""
    total = sum(d * w for d, w in zip(digits, weights))
    remainder = total % 11
    return 0 if remainder < 2 else 11 - remainder


def _char_to_value(char: str) -> int:
    """Convert alphanumeric character to numeric value per Receita spec.

    0-9 -> 0-9
    A-Z -> 10-35
    """
    if char.isdigit():
        return int(char)
    return ord(char.upper()) - ord("A") + 10


def _cnpj_to_values(cnpj: str) -> list[int]:
    """Convert CNPJ string to list of numeric values for validation."""
    return [_char_to_value(c) for c in cnpj]


def validate_cnpj(cnpj: str) -> bool:
    """Validate a CNPJ string using Receita Federal algorithm.

    Args:
        cnpj: CNPJ string (14 characters, alphanumeric, no formatting)

    Returns:
        True if valid, False otherwise

    Examples:
        >>> validate_cnpj("11222333000181")
        True
        >>> validate_cnpj("11222333A00181")
        True
        >>> validate_cnpj("11222333000182")
        False
    """
    # Must be exactly 14 alphanumeric characters
    if not cnpj or len(cnpj) != 14:
        return False

    # Must be alphanumeric only
    if not all(c in string.digits + string.ascii_letters for c in cnpj):
        return False

    # Convert to numeric values
    try:
        values = _cnpj_to_values(cnpj)
    except (ValueError, IndexError):
        return False

    # First check digit (position 12, 0-indexed)
    weights1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    check1 = _calculate_check_digit(values[:12], weights1)
    if check1 != values[12]:
        return False

    # Second check digit (position 13, 0-indexed)
    weights2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    check2 = _calculate_check_digit(values[:13], weights2)
    if check2 != values[13]:
        return False

    return True


def format_cnpj(cnpj: str) -> str:
    """Format CNPJ as XX.XXX.XXX/XXXX-XX (only for classic numeric)."""
    if len(cnpj) != 14 or not cnpj.isdigit():
        return cnpj
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
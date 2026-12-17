# Test file for basic type annotations

# Should flag - int annotation
cnpj: int = 0

# Should flag - float annotation
cnpj_float: float = 0.0

# Should flag - BigInteger annotation
from sqlalchemy import BigInteger

cnpj_bigint: BigInteger = 0

# Should flag - Numeric annotation
from sqlalchemy import Numeric

cnpj_numeric: Numeric = 0

# Should flag - Decimal annotation
from decimal import Decimal

cnpj_decimal: Decimal = Decimal("0")

# Should NOT flag - string annotation
cnpj_str: str = ""

# Should NOT flag - string with proper type
cnpj_proper: str = "11222333000181"

# Variable assignments - should flag
cnpj_assignment = 11222333000181

# Should NOT flag - string assignment
cnpj_str_assignment = "11222333000181"

# Function parameter - should flag
def process_cnpj(cnpj: int) -> None:
    pass

# Function parameter - should NOT flag
def process_cnpj_str(cnpj: str) -> None:
    pass
# Test file for valid CNPJ strings - should NOT flag any

# String assignments - should NOT flag
cnpj = "11222333000181"
cnpj_cpf = "11222333000181"
doc = "11222333000181"
documento = "11222333000181"

# String annotations - should NOT flag
cnpj_str: str = "11222333000181"
cnpj_optional: str | None = "11222333000181"

# Function parameters with string type - should NOT flag
def process_cnpj(cnpj: str) -> None:
    pass

def validate(cnpj: str) -> bool:
    return True

# Class attributes with string - should NOT flag
class Company:
    cnpj: str = "11222333000181"
    cnpj_cpf: str = "11222333000181"
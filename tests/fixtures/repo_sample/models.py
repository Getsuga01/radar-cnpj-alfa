# Python file with CNPJ issues

from decimal import Decimal

from sqlalchemy import BigInteger, Column, Numeric, String

# Should flag - int annotation
cnpj: int = 0

# Should flag - BigInteger annotation
cnpj_bigint: BigInteger = 0

# Should flag - Numeric annotation
cnpj_numeric: Numeric = 0

# Should flag - Decimal annotation
cnpj_decimal: Decimal = Decimal("0")

# Should NOT flag - string annotation
cnpj_str: str = ""

# Should flag - integer assignment
cnpj_assignment = 11222333000181

# Should NOT flag - string assignment
cnpj_str_assignment = "11222333000181"

# Should flag - SQLAlchemy Column BigInteger
class Empresa(Base):
    __tablename__ = "empresa"
    cnpj = Column(BigInteger, primary_key=True)

# Should flag - SQLAlchemy Column Numeric
class Fornecedor(Base):
    __tablename__ = "fornecedor"
    cnpj = Column(Numeric(14), primary_key=True)

# Should NOT flag - SQLAlchemy Column String
class Cliente(Base):
    __tablename__ = "cliente"
    cnpj = Column(String(18), primary_key=True)
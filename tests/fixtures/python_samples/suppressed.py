# Test file for suppression comments

# Should flag - no suppression
cnpj: int = 0

# Should NOT flag - suppression on same line
cnpj_suppressed: int = 0  # radar-cnpj: ignore

# Should flag - suppression on previous line does not apply
# radar-cnpj: ignore
cnpj_not_suppressed: int = 0

# Should flag - suppression on previous line but different issue
# radar-cnpj: ignore
cnpj_still_flagged: float = 0.0

# Should NOT flag - SQLAlchemy with suppression on same line
from sqlalchemy import BigInteger, Column

cnpj_col = Column(BigInteger)  # radar-cnpj: ignore
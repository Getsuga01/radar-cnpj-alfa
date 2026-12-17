# Test file for SQLAlchemy column detection

from sqlalchemy import DECIMAL, BigInteger, Column, Integer, Numeric, String
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass

# Should flag - Column(BigInteger)
class Model1(Base):
    __tablename__ = "model1"
    cnpj = Column(BigInteger, primary_key=True)

# Should flag - Column(Numeric)
class Model2(Base):
    __tablename__ = "model2"
    cnpj = Column(Numeric(14), primary_key=True)

# Should flag - Column(Numeric(14, 2))
class Model3(Base):
    __tablename__ = "model3"
    cnpj = Column(Numeric(14, 2), primary_key=True)

# Should flag - Column(DECIMAL)
class Model4(Base):
    __tablename__ = "model4"
    cnpj = Column(DECIMAL(14), primary_key=True)

# Should flag - Column(Integer)
class Model5(Base):
    __tablename__ = "model5"
    cnpj_cpf = Column(Integer, primary_key=True)

# Should NOT flag - Column(String)
class Model6(Base):
    __tablename__ = "model6"
    cnpj = Column(String(18), primary_key=True)

# Should NOT flag - non-CNPJ column
class Model7(Base):
    __tablename__ = "model7"
    user_id = Column(BigInteger, primary_key=True)
    name = Column(String(100))
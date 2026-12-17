-- Test file for CREATE TABLE column detection

-- Should flag - BIGINT
CREATE TABLE empresas (
    id SERIAL PRIMARY KEY,
    cnpj BIGINT NOT NULL,
    nome VARCHAR(100)
);

-- Should flag - NUMERIC(14)
CREATE TABLE fornecedores (
    id SERIAL PRIMARY KEY,
    cnpj NUMERIC(14) NOT NULL,
    razao_social VARCHAR(200)
);

-- Should flag - NUMERIC(14, 2)
CREATE TABLE clientes (
    id SERIAL PRIMARY KEY,
    cnpj_cpf NUMERIC(14, 2) NOT NULL,
    nome VARCHAR(100)
);

-- Should flag - INTEGER
CREATE TABLE parceiros (
    id SERIAL PRIMARY KEY,
    cnpj INTEGER NOT NULL,
    nome VARCHAR(100)
);

-- Should NOT flag - VARCHAR
CREATE TABLE usuarios (
    id SERIAL PRIMARY KEY,
    cnpj VARCHAR(18) NOT NULL,
    nome VARCHAR(100)
);

-- Should NOT flag - non-CNPJ column with numeric type
CREATE TABLE produtos (
    id SERIAL PRIMARY KEY,
    quantidade INTEGER NOT NULL,
    preco NUMERIC(10, 2)
);
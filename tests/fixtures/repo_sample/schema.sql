-- SQL file with CNPJ issues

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

-- Should NOT flag - VARCHAR
CREATE TABLE clientes (
    id SERIAL PRIMARY KEY,
    cnpj VARCHAR(18) NOT NULL,
    nome VARCHAR(100)
);
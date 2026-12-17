-- Test file for valid string columns - should NOT flag any

-- VARCHAR - should NOT flag
CREATE TABLE empresas (
    id SERIAL PRIMARY KEY,
    cnpj VARCHAR(18) NOT NULL,
    nome VARCHAR(100)
);

-- CHAR - should NOT flag
CREATE TABLE fornecedores (
    id SERIAL PRIMARY KEY,
    cnpj CHAR(14) NOT NULL,
    razao_social VARCHAR(200)
);

-- TEXT - should NOT flag
CREATE TABLE clientes (
    id SERIAL PRIMARY KEY,
    cnpj_cpf TEXT NOT NULL,
    nome VARCHAR(100)
);

-- VARCHAR with different CNPJ-like names
CREATE TABLE parceiros (
    id SERIAL PRIMARY KEY,
    cpf_cnpj VARCHAR(18),
    documento VARCHAR(18),
    doc VARCHAR(18)
);
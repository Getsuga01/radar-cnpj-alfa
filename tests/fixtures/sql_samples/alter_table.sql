-- Test file for ALTER TABLE ADD COLUMN detection

-- Should flag - ADD COLUMN with BIGINT
ALTER TABLE empresas ADD COLUMN cnpj BIGINT;

-- Should flag - ADD COLUMN with DECIMAL(14, 2)
ALTER TABLE fornecedores ADD COLUMN cnpj_cpf DECIMAL(14, 2);

-- Should NOT flag - ADD COLUMN with VARCHAR
ALTER TABLE clientes ADD COLUMN cnpj VARCHAR(18);
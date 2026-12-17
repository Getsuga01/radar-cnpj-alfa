-- Test file for suppression comments

-- Should flag - no suppression
CREATE TABLE t1 (
    cnpj BIGINT
);

-- Should NOT flag - suppression on same line
CREATE TABLE t2 (
    cnpj BIGINT -- radar-cnpj: ignore
);

-- Should flag - suppression on previous line does not apply
-- radar-cnpj: ignore
CREATE TABLE t3 (
    cnpj BIGINT
);

-- Should NOT flag - suppression on same line for NUMERIC
CREATE TABLE t4 (
    cnpj NUMERIC(14) -- radar-cnpj: ignore
);
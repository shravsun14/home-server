-- This script runs once on first startup to create the bridge databases.
-- All bridges share the same PostgreSQL instance but use separate databases.

\c postgres;

CREATE DATABASE mautrix_wa1
  WITH OWNER = synapse
  ENCODING = 'UTF8'
  LC_COLLATE = 'C'
  LC_CTYPE = 'C'
  TEMPLATE = template0;

CREATE DATABASE mautrix_wa2
  WITH OWNER = synapse
  ENCODING = 'UTF8'
  LC_COLLATE = 'C'
  LC_CTYPE = 'C'
  TEMPLATE = template0;

CREATE DATABASE mautrix_wa3
  WITH OWNER = synapse
  ENCODING = 'UTF8'
  LC_COLLATE = 'C'
  LC_CTYPE = 'C'
  TEMPLATE = template0;

GRANT ALL PRIVILEGES ON DATABASE mautrix_wa1 TO synapse;
GRANT ALL PRIVILEGES ON DATABASE mautrix_wa2 TO synapse;
GRANT ALL PRIVILEGES ON DATABASE mautrix_wa3 TO synapse;

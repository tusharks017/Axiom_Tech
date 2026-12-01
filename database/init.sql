-- PharmaLead AI — initial database bootstrap
-- This file is mounted into the postgres container at startup.

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Placeholder: tables will be created by Alembic migrations in Phase 2.

-- Run as PostgreSQL superuser (e.g. psql -U postgres -f scripts/init-postgres.sql)
CREATE USER ghostworker WITH PASSWORD 'ghostworker';
CREATE DATABASE ghostworker OWNER ghostworker;
GRANT ALL PRIVILEGES ON DATABASE ghostworker TO ghostworker;

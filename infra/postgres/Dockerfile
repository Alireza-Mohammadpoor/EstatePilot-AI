# PostgreSQL 16 with PostGIS (base image) + pgvector (from the PGDG apt repository).
# Use the trixie-based *-3.7 line: the older bullseye tags can no longer run `apt-get update`,
# because bullseye-pgdg was removed from apt.postgresql.org.
FROM postgis/postgis:16-3.7
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-16-pgvector \
    && rm -rf /var/lib/apt/lists/*
COPY init/ /docker-entrypoint-initdb.d/

"""Database configuration: environment variables or private config_local.py."""
import os

# Here are safe defaults. Never publish a real password in this file.
DB = {
    "host": os.getenv("PGHOST", "localhost"),
    "port": os.getenv("PGPORT", "5432"),
    "dbname": os.getenv("PGDATABASE", "snake_game"),
    "user": os.getenv("PGUSER", "postgres"),
    "password": os.getenv("PGPASSWORD", ""),
}
try:
    from config_local import DB as LOCAL_DB
except ModuleNotFoundError as error:
    if error.name != "config_local":
        raise
else:
    DB.update(LOCAL_DB)
DB.update(connect_timeout=3, options="-c statement_timeout=3000 -c lock_timeout=2000")

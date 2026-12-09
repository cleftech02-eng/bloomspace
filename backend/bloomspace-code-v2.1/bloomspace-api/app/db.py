# One database connection per request. FastAPI calls get_db for us.
import psycopg
from psycopg.rows import dict_row
from app.config import settings

def get_db():
    # autocommit: each single query saves immediately.
    # For several queries that must succeed together, use: with db.transaction():
    with psycopg.connect(settings.database_url, row_factory=dict_row, autocommit=True) as conn:
        yield conn

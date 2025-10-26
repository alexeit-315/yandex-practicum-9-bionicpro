import psycopg2
import psycopg2.extras
from app.core.config import settings

class Database:
    def __init__(self):
        self.connection = None
    
    def connect(self):
        if self.connection is None:
            self.connection = psycopg2.connect(
                host=settings.DWH_DB_HOST,
                port=settings.DWH_DB_PORT,
                database=settings.DWH_DB_NAME,
                user=settings.DWH_DB_USER,
                password=settings.DWH_DB_PASSWORD
            )
        return self.connection
    
    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None

# Global database instance
db = Database()

def get_db_connection():
    return db.connect()
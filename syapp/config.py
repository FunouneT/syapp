import os
from dotenv import load_dotenv

load_dotenv("../.env")

db_url: str = os.getenv("DATABASE_URL","",)
secret_key: str = os.getenv("SECRET_KEY", "")

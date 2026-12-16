import os
from dotenv import load_dotenv
from syapp.paths import ENV_FILE

load_dotenv(ENV_FILE)

db_url: str = os.getenv("DATABASE_URL","",)
secret_key: str = os.getenv("SECRET_KEY", "")

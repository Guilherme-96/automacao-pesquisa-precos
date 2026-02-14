import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
INPUT_FILE = DATA_DIR / os.getenv("INPUT_FILE", "buscas.xlsx")
OUTPUT_FILE = DATA_DIR / os.getenv("OUTPUT_FILE", "ofertas.xlsx")

EMAIL_RECIPIENT = os.getenv("EMAIL_RECIPIENT", "")

HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

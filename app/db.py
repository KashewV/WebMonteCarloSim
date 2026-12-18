# this is the "app/db.py" file...
# adapted from: https://github.com/prof-rossetti/flask-sheets-template-2024

"""Connects the models to the Google Sheet that stores saved simulations."""

import os

from dotenv import load_dotenv
from gspread_models.base import BaseModel
from gspread_models.service import SpreadsheetService

load_dotenv()

DEFAULT_FILEPATH = os.path.join(os.path.dirname(__file__), "..", "google-credentials.json")
GOOGLE_CREDENTIALS_FILEPATH = os.getenv("GOOGLE_CREDENTIALS_FILEPATH") or DEFAULT_FILEPATH
GOOGLE_SHEETS_DOCUMENT_ID = os.getenv("GOOGLE_SHEETS_DOCUMENT_ID")

# without credentials the app still runs, with saving switched off:
STORAGE_READY = bool(GOOGLE_SHEETS_DOCUMENT_ID) and os.path.isfile(GOOGLE_CREDENTIALS_FILEPATH)

if STORAGE_READY:
    BaseModel.service = SpreadsheetService(
        credentials_filepath=GOOGLE_CREDENTIALS_FILEPATH,
        document_id=GOOGLE_SHEETS_DOCUMENT_ID,
    )

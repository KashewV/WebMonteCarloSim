# this is the "conftest.py" file...

"""Shared test setup. Tests never use the internet or the real Google Sheet."""

import os

# blank out the real settings before the app loads, so tests can't touch real saved data:
for name in ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_SHEETS_DOCUMENT_ID"]:
    os.environ[name] = ""

import pytest
import requests
from gspread.utils import numericise_all
from gspread_models.base import BaseModel
from gspread_models.date_parser import DateParser

from app.market_data import get_market_inputs
from app.models.saved_simulation import SavedSimulation
from web_app import create_app


@pytest.fixture(autouse=True)
def no_internet(monkeypatch):
    """Fail any test that tries to make a real request, and forget remembered rates."""
    def blocked(*args, **kwargs):
        raise requests.ConnectionError("Tests can't use the internet")

    monkeypatch.setattr(requests, "get", blocked)
    get_market_inputs.cache_clear()


@pytest.fixture
def app():
    app = create_app()
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    """A visitor who isn't logged in."""
    return app.test_client()


class FakeSheet:
    """Stands in for the Google Sheet, keeping rows in memory as text like the real one."""

    def __init__(self, header):
        self.rows = [header]

    def get_all_records(self):
        return [dict(zip(self.rows[0], numericise_all(row))) for row in self.rows[1:]]

    def append_rows(self, rows):
        self.rows += [[str(value) for value in row] for row in rows]

    def delete_rows(self, row_number):
        del self.rows[row_number - 1]


class FakeService(DateParser):
    def __init__(self, sheet):
        self.sheet = sheet

    def get_sheet(self, sheet_name):
        return self.sheet


@pytest.fixture
def sheet(monkeypatch):
    sheet = FakeSheet(["id", *SavedSimulation.COLUMNS, "created_at"])
    monkeypatch.setattr(BaseModel, "service", FakeService(sheet))
    return sheet


@pytest.fixture
def login(app, sheet):
    """Returns a function that gives you a browser logged in as the given email."""
    app.config["ACCOUNTS_ENABLED"] = True

    def login_as(email):
        client = app.test_client()
        with client.session_transaction() as session:
            session["current_user"] = {"email": email, "name": "Test User"}
        return client

    return login_as

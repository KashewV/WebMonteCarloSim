# this is the "app/models/saved_simulation.py" file...

from app.db import STORAGE_READY, BaseModel


class SavedSimulation(BaseModel):
    """One row per saved simulation.

    The model always uses the same random seed, so the inputs are enough to
    show the full results again. The median and VaR are stored for the list page.
    """

    SHEET_NAME = "simulations"

    COLUMNS = ["user_email", "name", "inputs", "median", "var95"]

    @classmethod
    def for_user(cls, user_email):
        """A user's simulations, newest first."""
        return sorted(cls.where(user_email=user_email), key=lambda sim: sim.created_at, reverse=True)

    @classmethod
    def delete(cls, simulation_id, user_email):
        """Delete one simulation, only if it belongs to this user. Returns True if deleted."""
        sheet = cls.get_sheet()
        for row_number, record in enumerate(sheet.get_all_records(), start=2):  # row 1 is the header
            if record["id"] == simulation_id and record["user_email"] == user_email:
                sheet.delete_rows(row_number)
                return True
        return False

    @classmethod
    def create_sheet(cls):
        """Add the "simulations" sheet and its header row, if they aren't there yet."""
        header = ["id", *cls.COLUMNS, "created_at"]
        sheet = cls.service.find_or_create_sheet(cls.SHEET_NAME)
        if sheet.row_values(1) != header:
            if sheet.row_values(1):
                raise ValueError(f'The "{cls.SHEET_NAME}" sheet has different columns. Expected: {header}')
            sheet.resize(rows=max(sheet.row_count, 2), cols=max(sheet.col_count, len(header)))
            sheet.update([header], "A1")


if __name__ == "__main__":
    # set up the Google Sheet (first time only): python -m app.models.saved_simulation
    if STORAGE_READY:
        SavedSimulation.create_sheet()
        print("The simulations sheet is ready.")
    else:
        print("Add google-credentials.json and set GOOGLE_SHEETS_DOCUMENT_ID in .env first.")

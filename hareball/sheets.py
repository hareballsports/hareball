"""Open the Google Sheet, write the Status tab, and create the Overrides tab you edit by hand."""

import json
import os

import gspread

CHUNK_ROWS = 5000  # send big tables in pieces so no single request is too large


def open_sheet(env_name):
    creds = json.loads(os.environ["GOOGLE_CREDENTIALS"])
    client = gspread.service_account_from_dict(creds)
    return client.open_by_key(os.environ[env_name])


def _get_or_create(sheet, title, rows, cols):
    try:
        return sheet.worksheet(title), False
    except gspread.WorksheetNotFound:
        return sheet.add_worksheet(title=title, rows=max(rows, 10), cols=max(cols, 5)), True


def _cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return value


def to_values(header, rows):
    values = [list(header)]
    for r in rows:
        values.append([_cell(r.get(h, "")) for h in header] if isinstance(r, dict) else [_cell(v) for v in r])
    return values


def write_values(sheet, title, values):
    """Replace a whole tab with these values (header first). For data tabs only."""
    ws, _ = _get_or_create(sheet, title, len(values), len(values[0]))
    ws.clear()
    ws.resize(rows=max(len(values), 2), cols=max(len(values[0]), 1))
    for start in range(0, len(values), CHUNK_ROWS):
        ws.update(values=values[start:start + CHUNK_ROWS], range_name=f"A{start + 1}",
                  value_input_option="USER_ENTERED")
    ws.freeze(rows=1)


def ensure_table(sheet, title, header, starter_rows=()):
    """Create a tab you edit by hand, only if it doesn't exist yet. Never overwrites your edits."""
    ws, created = _get_or_create(sheet, title, len(starter_rows) + 1, len(header))
    if created:
        ws.update(values=[list(header)] + [list(r) for r in starter_rows], range_name="A1",
                  value_input_option="USER_ENTERED")
        ws.freeze(rows=1)
    return ws

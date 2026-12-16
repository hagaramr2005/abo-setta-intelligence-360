"""Read-only input adapters. Tabular sources use named retail collections."""

from csv import reader
from datetime import date, datetime, time
from io import BytesIO, StringIO
import sqlite3
from zipfile import ZipFile


TABULAR = {".csv", ".xlsx", ".db", ".sqlite", ".sqlite3"}
MAX_ROWS = 250_000


def records(rows):
    iterator = iter(rows)
    header = next(iterator, ())
    columns = [str(column).strip() if column is not None else "" for column in header]
    if not columns or any(not value for value in columns) or len(set(columns)) != len(columns):
        raise ValueError("A tabular collection requires unique populated field names.")
    output = []
    for row in iterator:
        if len(output) >= MAX_ROWS:
            raise ValueError("A tabular collection exceeds the row limit.")
        if len(row) != len(columns):
            raise ValueError("A tabular record has a different column count from its header.")
        output.append({key: value.isoformat() if isinstance(value, (date, datetime, time)) else
                       value.hex() if isinstance(value, bytes) else value for key, value in zip(columns, row)})
    return output


def read_tabular(path, contents, max_bytes):
    suffix = path.suffix.casefold()
    if suffix == ".csv":
        try:
            return {"stores": {path.stem: records(reader(StringIO(contents.decode("utf-8-sig")), strict=True))}}
        except UnicodeDecodeError as error:
            raise ValueError("CSV collections must use UTF-8.") from error
    if suffix == ".xlsx":
        from openpyxl import load_workbook

        with ZipFile(BytesIO(contents)) as archive:
            if sum(member.file_size for member in archive.infolist()) > max_bytes:
                raise ValueError("The workbook exceeds the expanded input limit.")
        workbook = load_workbook(BytesIO(contents), read_only=True, data_only=False, keep_links=False)
        try:
            return {"stores": {sheet.title: records(sheet.values) for sheet in workbook.worksheets}}
        finally:
            workbook.close()
    database = sqlite3.connect(":memory:")
    try:
        database.deserialize(contents)
        database.execute("PRAGMA trusted_schema=OFF")
        database.execute("PRAGMA query_only=ON")
        tables = database.execute("PRAGMA table_list").fetchall()
        stores = {}
        for schema, name, kind, *_ in tables:
            if schema != "main" or kind != "table" or name.casefold().startswith("sqlite_"):
                continue
            quoted = '"' + name.replace('"', '""') + '"'
            cursor = database.execute(f"SELECT * FROM main.{quoted}")
            from itertools import chain
            stores[name] = records(chain([[col[0] for col in cursor.description]], cursor))
        if not stores:
            raise ValueError("The database contains no supported source tables.")
        return {"stores": stores}
    finally:
        database.close()

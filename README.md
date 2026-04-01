# FastAPI migration for `api/v2/display/list`

This package is a **corrected consolidated archive** that includes:

- the original FastAPI migration scaffold files,
- the added helper/dependency layers,
- the DataTables parser,
- the DB-backed JWT auth loader,
- the SQL helper modules.

## Included structure

- `app/main.py`
- `app/routers/display.py`
- `app/core/constants.py`
- `app/core/config.py`
- `app/core/auth.py`
- `app/core/responses.py`
- `app/db/database.py`
- `app/schemas.py`
- `app/services/display_service.py`
- `app/services/sql_helpers/address.py`
- `app/services/sql_helpers/alarm.py`
- `app/services/sql_helpers/kiosk.py`
- `app/services/sql_helpers/visibility.py`
- `app/utils/datatables.py`
- `app/utils/validators.py`
- plus package `__init__.py` files, `.env.example`, and `requirements.txt`

## Run

```bash
uvicorn app.main:app --reload
```

## Notes

This is a high-fidelity migration scaffold for the PHP endpoint `api/v2/display/list` -> `Gn\DisplayerCtrl::GET_DisplayerList_v2`.
Some helper semantics (especially kiosk roll-up behavior) remain reconstructed from the provided source excerpts and summaries.

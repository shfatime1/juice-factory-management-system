# Juice Factory Management System

A starting point for a Flask-based juice factory management platform.

## Requirements

- Python 3.9 or newer
- pip

## Installation

From the project directory, create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, use `source .venv/bin/activate` instead. Then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the application

From the project directory, with the virtual environment activated, run:

```bash
flask run
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Create the development database

With the dependencies installed, run `python seed.py` from the project root.
This creates `data/factory.db` from the CSV files in `docs/`. The script also
imports the positions, schedule and permissions CSVs into separate tables.
Missing `14_nasazliqlar.csv` and `15_qaliqlar.csv` use the three-row examples
in `data/samples/`; files with those names in `docs/` take precedence. The
expected columns are shown in the example files. These are sample fault types
and opening balances, not verified factory data.

To replace an existing database, run `python seed.py --force`. This deletes
all information stored in that database by replacing it with a fresh import.
An import error leaves the previous database intact. Use `python seed.py
--database PATH` to select a different database file. Generated user passwords
are random and discarded; account activation and login are a later task.
Relationships are not enforced until the source data is reviewed in D5.

## Project materials

The existing presentation, `Meyve_siresi_istehsal_prosesi.pptx`, describes the factory and its production process. The interactive factory layout is in `juice-plant-floor-plan.html`. Both remain in the project root in their original form; the layout can be integrated into the Flask app later. The `docs/` and `data/` directories are reserved for future project documentation and data.

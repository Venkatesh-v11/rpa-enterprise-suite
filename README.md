# Enterprise RPA Suite - Operations Console

A monitoring dashboard for RPA bots. It reads Database\rpa_master.db and writes a
self-contained HTML page with run counts, success rates, and recent activity.

## Requirements
- Python 3.10 or newer
- Microsoft Power Automate Desktop (for the bot flows)

## Run
    python Scripts\export_dashboard.py
    python Tests\test_dashboard.py

## Logging from Power Automate Desktop
Add a "Run DOS command" action at the end of each flow:
    python "C:\RPA_Enterprise_Suite\Scripts\log_event.py" "P_Invoice" "Main" "SUCCESS"

For a failure, pass a status and a message:
    python "C:\RPA_Enterprise_Suite\Scripts\log_event.py" "P_Invoice" "Main" "SYSTEM_ERROR" "Web form timeout"

## Notes
- Use test data only. Do not point the bots at real company or customer systems.
- The dashboard is a snapshot. Run the script again to refresh it.
## Quick start with sample data
The real database and local config are not included in this repo.

    copy Config\config.example.json Config\config.json
    python Scripts\make_sample_db.py
    python Scripts\export_dashboard.py

`make_sample_db.py` refuses to overwrite an existing database.

## Dashboard preview
![Dashboard](Docs/dashboard.png)

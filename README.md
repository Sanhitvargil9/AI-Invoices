# AI-Invoices
Windows PowerShell: open this folder in VS Code. Install Python 3.11/3.12 and Tesseract separately. PostgreSQL is optional for the CSV-backed dashboard.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit .env for your Tesseract path. Put original images in data/raw/images and annotations.csv in data/raw. Existing OCR text can be copied into data/interim/ocr_results using names like batch1-0001.jpg.txt.

```powershell
python -m pytest tests -q
python code/run_pipeline.py --limit 5
python -m streamlit run dashboard/app.py
```
Run with --limit 100 or omit limit for all images. --skip-ocr uses existing text but risk scoring still needs images and Tesseract. Each run replaces generated batch CSVs. Raw files are never modified. For PostgreSQL create an empty ai_invoices database in pgAdmin, edit DATABASE_URL in .env (URL-encode special password characters), then run `python code/load_to_postgres.py` or add `--postgres` to the pipeline. Warehouse contains rule-approved invoices only; dashboard reads CSVs. SQL views provide monthly and vendor KPIs and reconciliation. Use a dedicated database because staging and fact tables are replaced on each load. Notebook runs after pipeline. Financial annotation agreement is deliberately excluded until semantics are verified.

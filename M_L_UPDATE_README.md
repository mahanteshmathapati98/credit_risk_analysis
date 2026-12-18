# Credit Risk Classification — Stage 2 and Stage 3 Update

This ZIP contains **only source files changed for this implementation pass**, plus automated backend tests. It does not include or replace your SQLite database, CSV datasets, saved model files, Python virtual environment, or frontend dependencies.

## Before applying

1. Stop the backend and frontend development servers.
2. Make a backup of your existing `backend/app` and `frontend/src` folders.
3. Extract this ZIP into the root of your existing `M_L` project folder and allow the included files to merge/replace files with the same paths.
4. Do not delete or replace `backend/credit_risk.db`, `backend/datasets/`, or `backend/saved_models/`.

The next backend startup will rename the two existing preloaded dataset records to identify them as synthetic samples. It does not regenerate or remap the existing CSV labels.

## Backend test command (PowerShell)

```powershell
cd .\backend
.\.venv\Scripts\Activate.ps1
python -m pytest -q tests
```

The tests use a temporary SQLite database and temporary file paths. They do not modify your real project database or the original CSV files.

## Run the application

Backend terminal:

```powershell
cd .\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Frontend terminal:

```powershell
cd .\frontend
npm run dev
```

## What changed

### Stage 2 — Dataset management

- Makes preloaded sample seeding repeatable and prevents applying three-class mapping again to a CSV that already contains risk labels.
- Renames the bundled generated records to `German Credit-like Synthetic Sample` and `Home Credit-like Synthetic Sample`.
- Enforces the configured CSV upload size limit while streaming the file.
- Sanitizes uploaded filenames and validates file extension, dataset type, row/column count, and CSV headers.
- Uses atomic CSV replacement with a backup/restore path when cleaning or mapping labels.
- Refreshes class distribution and column metadata after cleaning.
- Never invents a missing target label during feature imputation; rows with missing target labels are removed instead.
- Adds explicit and safe label-mapping behavior. Unknown labels are rejected rather than silently classified as Low Risk.

### Stage 3 — Preprocessing and training validation

- Fits imputers, scaling, and one-hot encoding only from training data.
- Uses SMOTENC before one-hot encoding for mixed numeric/categorical data; uses numeric SMOTE for numeric-only data and random oversampling for categorical-only data.
- Refits preprocessing and resampling separately within each cross-validation training fold.
- Validates target values, feature selection, minimum class counts, and stratified split size before training.
- Excludes known applicant/row identifiers from the frontend's default feature selection and rejects them at the API boundary.
- Corrects feature-importance aggregation to map transformed columns back to their original source columns.
- Keeps compatibility with older serialized preprocessing objects.

### Related project improvements

- Makes synthetic-data disclosure visible in the About page.
- Uses configured CORS origins and hides internal exception text from generic 500 responses.
- Leaves unknown prediction-factor direction as `neutral` rather than inferring it from the predicted class.

## Verification completed here

- Python source compilation succeeded.
- 15 automated backend tests passed.
- FastAPI smoke checks passed for root, health, dataset list, preview, statistics, dashboard, model list/comparison, and prediction history endpoints.
- Random Forest + SMOTENC training and Gradient Boosting + class-weight training both completed on the bundled synthetic sample CSVs.
- A saved-model prediction was run and checked for a valid class and probability distribution.

The ZIP supplied for review did not include `node_modules` or a lockfile, so a production Vite bundle build was not run in this environment. Run your usual frontend dependency installation/build on your machine to verify the complete browser bundle.

**Dataset note:** The bundled files are synthetic, generated samples that resemble credit-data schemas. They are not the original UCI German Credit or Kaggle Home Credit records. Their three risk labels are project-defined derivations.

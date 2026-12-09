# Winter Crash Severity Risk in Pennsylvania

**CMPSC 441 — Fall 2026**

**Group members:** Add group member names before submission.

An undergraduate AI project that compares a majority-class baseline, logistic
regression, and a shallow decision tree to identify **severe injury/fatal
outcomes among reported winter crashes** in Pennsylvania.

## Live demo

The [interactive model demo](https://aditi2100.github.io/pa-winter-crash-prediction/)
runs the trained logistic-regression model in the browser and shows measured
2024 holdout metrics.

To retrain using the latest available DVRPC records, open
**Actions → Train winter crash model → Run workflow**. The workflow trains the
models, republishes result artifacts, and deploys the site.

Presentation files: [browser slideshow](https://aditi2100.github.io/pa-winter-crash-prediction/slides.html),
[PowerPoint](docs/winter-crash-prediction-slides.pptx), and
[PDF](docs/winter-crash-prediction-slides.pdf). Replace the group-member
placeholder on the title and closing slides before presenting.

> **Scope:** The supplied data records crashes, not all road travel or
> non-crash periods. This project therefore estimates severity conditional on
> a reported crash; it does not estimate whether/where a crash will occur.

## Data

Use the [DVRPC Pennsylvania Crash Data 2019–2024 points dataset](https://catalog.dvrpc.org/dataset/pennsylvania-crash-data-2019-2024-points).
Download the crash-level CSV export(s) and place them in `data/raw/`. The public
data originates from PennDOT police crash reports. Check the current dataset
page and [PennDOT crash data dictionary](https://gis.penndot.pa.gov/gishub/crashZip/Crash_Data_Dictionary_2026.pdf)
for file formats, field meanings, and release updates.

The script searches recursively for CSV files containing the
`max_severity_level` field and accepts a small set of common date, weather,
surface, lighting, and location field names. It skips unrelated tables and
reports a clear error if required columns are absent.

## Setup and run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Place the downloaded crash-level CSV files under `data/raw/`, then run:

```bash
python src/winter_crash_model.py --input data/raw --output outputs
```

To download the specified DVRPC 2019–2024 data and train/evaluate in GitHub
Actions, open **Actions → Train winter crash model → Run workflow**. The job
retrieves records from the dataset's ArcGIS feature service, limits them to
2019–2024, runs the same pipeline, and publishes the measured evaluation to
the Pages site.

Outputs include `metrics.json`, `model.joblib`, a browser-portable
`model.json`, `confusion_matrices.png`, and `report.md`. The latest year with
usable winter observations is held out as a
temporal test set; earlier winter years train the models. The script prints
class counts and metrics so the PDF can be updated with measured results.

## Method at a glance

* **Target:** severe outcome (PennDOT maximum severity codes 1 or 2) versus
  other reported crash outcomes.
* **Season:** November–March, an explicit meteorological winter window.
* **Features:** calendar month, county, weather (`weather1`), road condition,
  and illumination when present in the DVRPC export. Optional candidate fields
  are omitted when absent. Severity and outcome-count fields are excluded to
  avoid target leakage.
* **Models:** majority-class baseline, regularized logistic regression, and a
  depth-limited decision tree; one-hot encode categoricals and impute missing
  values within scikit-learn pipelines.
* **Evaluation:** latest-year holdout; report per-class precision, recall,
  F1, balanced accuracy, and confusion matrices. Compare to the baseline and
  discuss class imbalance.

This is a classroom analysis, not a safety-critical operational system. It
does not establish causality and should not be used to direct enforcement or
resource allocation without exposure data, external validation, and community
review.

## Files

* `submission/winter_crash_prediction.pdf` — four-page project report.
* `src/winter_crash_model.py` — end-to-end training and evaluation.
* `src/download_dataset.py` — downloads the requested years from the official feature service.
* `tests/test_winter_crash_model.py` — focused label/season tests.

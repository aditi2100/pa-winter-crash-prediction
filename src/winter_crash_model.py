#!/usr/bin/env python3
"""Train classroom models for severe-outcome risk among winter crashes."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import joblib
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


TARGET = "max_severity_level"
SEVERE_CODES = {"1", "2"}
WINTER_MONTHS = {11, 12, 1, 2, 3}
YEAR_RANGE = (2019, 2024)
ALIASES = {
    "crash_year": ("crash_year", "year"),
    "crash_month": ("crash_month", "month"),
    "crash_day": ("crash_day", "day"),
    "crash_date": ("crash_date", "date"),
    "crash_time": ("crash_time", "crash_hour", "hour"),
    "county": ("county",),
    "weather_condition": ("weather_condition", "weather1", "weather"),
    "road_condition": ("road_condition", "surface_condition"),
    "illumination": ("illumination", "light_condition"),
    "roadway_type": ("roadway_type", "road_type", "functional_class"),
    "intersection_type": ("intersection_type",),
    "speed_limit": ("speed_limit",),
    "latitude": ("latitude", "lat"),
    "longitude": ("longitude", "lon", "long"),
}


def is_winter_month(month: object) -> bool:
    """Return whether a numeric month is in the project's Nov–Mar winter."""
    try:
        return int(float(str(month).strip())) in WINTER_MONTHS
    except (TypeError, ValueError):
        return False


def severe_outcome(value: object) -> int | None:
    """Map PennDOT severity codes to severe (fatal/serious) or other."""
    if pd.isna(value):
        return None
    text = str(value).strip().lower()
    numeric = re.fullmatch(r"0*(\d+)(?:\.0+)?", text)
    if numeric:
        code = numeric.group(1)
        if code in SEVERE_CODES:
            return 1
        if code in {"0", "3", "4"}:
            return 0
        return None
    if "fatal" in text or "serious" in text:
        return 1
    if any(word in text for word in ("property", "minor", "possible injury")):
        return 0
    return None


def _column_map(columns: list[str]) -> dict[str, str]:
    normalized = {str(col).strip().lower(): col for col in columns}
    return {
        canonical: normalized[alias]
        for canonical, aliases in ALIASES.items()
        for alias in aliases
        if alias in normalized
    }


def _load_csvs(input_path: Path) -> pd.DataFrame:
    files = [input_path] if input_path.is_file() else sorted(input_path.rglob("*.csv"))
    if not files:
        raise ValueError(f"No CSV files found under {input_path}")

    frames = []
    for file in files:
        frame = pd.read_csv(file, low_memory=False)
        if TARGET in {str(col).strip().lower() for col in frame.columns}:
            frames.append(frame)
    if not frames:
        raise ValueError(
            f"No CSV has the required '{TARGET}' field. "
            "Use the crash-level CSV export, not the related tables."
        )
    return pd.concat(frames, ignore_index=True, sort=False)


def _build_dates(data: pd.DataFrame, columns: dict[str, str]) -> pd.Series:
    if "crash_date" in columns:
        dates = pd.to_datetime(data[columns["crash_date"]], errors="coerce")
        if dates.notna().any():
            return dates
    required = ("crash_year", "crash_month")
    missing = [name for name in required if name not in columns]
    if missing:
        raise ValueError(
            "Could not parse a crash date; provide crash_date or "
            "both crash_year and crash_month columns."
        )
    parts = {
        "year": pd.to_numeric(data[columns["crash_year"]], errors="coerce"),
        "month": pd.to_numeric(data[columns["crash_month"]], errors="coerce"),
    }
    if "crash_day" in columns:
        parts["day"] = pd.to_numeric(data[columns["crash_day"]], errors="coerce")
    else:
        parts["day"] = 1
    return pd.to_datetime(parts, errors="coerce")


def prepare_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Select winter crashes and construct leakage-conscious features/labels."""
    severity_col = next(
        (col for col in raw.columns if str(col).strip().lower() == TARGET), None
    )
    if severity_col is None:
        raise ValueError(f"Required target field '{TARGET}' was not found.")
    columns = _column_map(list(raw.columns))
    dates = _build_dates(raw, columns)
    y = raw[severity_col].map(severe_outcome)
    winter = (
        dates.dt.month.isin(WINTER_MONTHS)
        & dates.dt.year.between(*YEAR_RANGE)
        & y.notna()
        & dates.notna()
    )
    if not winter.any():
        raise ValueError("No winter records with a usable crash date and severity.")

    features = pd.DataFrame(index=raw.index)
    features["year"] = dates.dt.year
    features["month"] = dates.dt.month
    if "crash_time" in columns:
        time_values = raw[columns["crash_time"]].astype("string").str.strip()
        parsed_time = pd.to_numeric(time_values.str.extract(r"^(\d{1,2})", expand=False),
                                    errors="coerce")
        features["hour"] = parsed_time.where(parsed_time.between(0, 23))

    categorical = (
        "county", "weather_condition", "road_condition", "illumination",
        "roadway_type", "intersection_type",
    )
    for name in categorical:
        if name in columns:
            values = raw[columns[name]].astype("string").replace(
                {"": pd.NA, "99": pd.NA, "Unknown": pd.NA, "UNKNOWN": pd.NA}
            )
            features[name] = values.astype(object).where(values.notna(), np.nan)
    if "speed_limit" in columns:
        features["speed_limit"] = pd.to_numeric(raw[columns["speed_limit"]], errors="coerce")
    features["month_sin"] = np.sin(2 * np.pi * features["month"] / 12)
    features["month_cos"] = np.cos(2 * np.pi * features["month"] / 12)
    features = features.drop(columns=["month"])
    features = features.loc[winter].copy()
    features = features.dropna(axis=1, how="all")
    labels = y.loc[winter].astype(int)
    if features.shape[1] < 2:
        raise ValueError("Insufficient usable predictor columns after feature preparation.")
    if labels.nunique() < 2:
        raise ValueError("Winter data has only one target class; binary evaluation is not possible.")
    return features, labels


def _make_pipeline(estimator: object, numeric: list[str], categorical: list[str]) -> Pipeline:
    transformers = []
    if numeric:
        numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
        if isinstance(estimator, LogisticRegression):
            numeric_steps.append(("scaler", StandardScaler()))
        transformers.append(
            ("numeric", Pipeline(numeric_steps), numeric)
        )
    if categorical:
        transformers.append(
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                categorical,
            )
        )
    return Pipeline(
        [
            ("features", ColumnTransformer(transformers)),
            ("model", estimator),
        ]
    )


def run(input_path: Path, output_path: Path) -> dict[str, object]:
    raw = _load_csvs(input_path)
    X, y = prepare_data(raw)
    years = pd.to_numeric(X["year"], errors="coerce")
    test_year = int(years.max())
    train_mask = years < test_year
    test_mask = years == test_year
    X_train, X_test = X.loc[train_mask].drop(columns="year"), X.loc[test_mask].drop(columns="year")
    y_train, y_test = y.loc[train_mask], y.loc[test_mask]
    if X_train.empty or X_test.empty:
        raise ValueError("Need at least two usable winter years for a latest-year holdout.")
    usable = X_train.columns[X_train.notna().any()]
    X_train, X_test = X_train.loc[:, usable], X_test.loc[:, usable]
    if X_train.shape[1] == 0:
        raise ValueError("No predictor fields have usable values in the training years.")
    if y_train.nunique() < 2:
        raise ValueError("Training years contain only one outcome class.")
    if y_test.nunique() < 2:
        print(
            "Warning: latest-year test split contains one class; macro metrics may be "
            "unstable. Interpret results alongside class counts.",
            file=sys.stderr,
        )

    categorical = X_train.select_dtypes(include=["object", "string", "category"]).columns.tolist()
    numeric = [col for col in X_train.columns if col not in categorical]
    models = {
        "majority_baseline": _make_pipeline(DummyClassifier(strategy="most_frequent"), numeric, categorical),
        "logistic_regression": _make_pipeline(
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=441),
            numeric, categorical,
        ),
        "decision_tree": _make_pipeline(
            DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, class_weight="balanced",
                                   random_state=441),
            numeric, categorical,
        ),
    }
    output_path.mkdir(parents=True, exist_ok=True)
    results: dict[str, object] = {
        "task": "severe outcome among reported winter crashes",
        "winter_months": sorted(WINTER_MONTHS),
        "year_range": list(YEAR_RANGE),
        "test_year": test_year,
        "train_rows": int(len(y_train)),
        "test_rows": int(len(y_test)),
        "train_class_counts": {str(k): int(v) for k, v in y_train.value_counts().sort_index().items()},
        "test_class_counts": {str(k): int(v) for k, v in y_test.value_counts().sort_index().items()},
        "metrics": {},
    }
    figure, axes = plt.subplots(1, len(models), figsize=(12, 3.8))
    for axis, (name, pipeline) in zip(axes, models.items()):
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
        axis.imshow(matrix, cmap="Blues")
        axis.set_title(name.replace("_", " ").title())
        axis.set_xlabel("Predicted")
        axis.set_ylabel("Actual")
        axis.set_xticks([0, 1], ["Other", "Severe"])
        axis.set_yticks([0, 1], ["Other", "Severe"])
        for (row, col), value in np.ndenumerate(matrix):
            axis.text(col, row, str(value), ha="center", va="center")
        results["metrics"][name] = {
            "balanced_accuracy": float(balanced_accuracy_score(y_test, predictions)),
            "precision_severe": float(precision_score(y_test, predictions, pos_label=1, zero_division=0)),
            "recall_severe": float(recall_score(y_test, predictions, pos_label=1, zero_division=0)),
            "f1_severe": float(f1_score(y_test, predictions, pos_label=1, zero_division=0)),
            "classification_report": classification_report(
                y_test, predictions, labels=[0, 1], target_names=["other", "severe"],
                zero_division=0, output_dict=True,
            ),
        }
        if name == "logistic_regression":
            joblib.dump(pipeline, output_path / "model.joblib")
            _export_browser_model(pipeline, output_path / "model.json", test_year)
    figure.tight_layout()
    figure.savefig(output_path / "confusion_matrices.png", dpi=180)
    plt.close(figure)
    (output_path / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    (output_path / "report.md").write_text(_markdown_report(results))
    print(json.dumps(results, indent=2))
    return results


def _markdown_report(results: dict[str, object]) -> str:
    lines = [
        "# Winter crash severity evaluation",
        "",
        f"**Task:** {results['task']}",
        f"**Test year:** {results['test_year']}",
        f"**Training/test rows:** {results['train_rows']} / {results['test_rows']}",
        "",
        "## Test-set class counts",
        "",
        f"`{results['test_class_counts']}` (0 = other; 1 = severe)",
        "",
        "## Metrics",
        "",
        "| Model | Balanced accuracy | Severe precision | Severe recall | Severe F1 |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, metrics in results["metrics"].items():
        lines.append(
            f"| {name} | {metrics['balanced_accuracy']:.3f} | "
            f"{metrics['precision_severe']:.3f} | {metrics['recall_severe']:.3f} | "
            f"{metrics['f1_severe']:.3f} |"
        )
    lines.extend(
        [
            "",
            "See `confusion_matrices.png` for error counts. A temporal holdout "
            "reduces optimistic leakage across years, but it does not establish "
            "causality or crash-occurrence risk.",
            "",
        ]
    )
    return "\n".join(lines)


def _export_browser_model(pipeline: Pipeline, output_file: Path, test_year: int) -> None:
    """Export the fitted logistic pipeline into a small static-site JSON model."""
    preprocessor = pipeline.named_steps["features"]
    transformers = preprocessor.named_transformers_
    numeric_pipe = transformers["numeric"]
    numeric_imputer = numeric_pipe.named_steps["imputer"]
    scaler = numeric_pipe.named_steps.get("scaler")
    categorical_pipe = transformers["categorical"]
    categorical_imputer = categorical_pipe.named_steps["imputer"]
    encoder = categorical_pipe.named_steps["onehot"]
    classifier = pipeline.named_steps["model"]

    numeric_names = list(preprocessor.transformers_[0][2])
    categorical_names = list(preprocessor.transformers_[1][2])
    coefficients = classifier.coef_[0]
    numeric = {}
    offset = 0
    for index, name in enumerate(numeric_names):
        numeric[name] = {
            "median": float(numeric_imputer.statistics_[index]),
            "mean": float(scaler.mean_[index]) if scaler is not None else 0.0,
            "scale": float(scaler.scale_[index]) if scaler is not None else 1.0,
            "coefficient": float(coefficients[offset]),
        }
        offset += 1
    categorical = {}
    for index, name in enumerate(categorical_names):
        categories = [str(value) for value in encoder.categories_[index]]
        weights = {
            category: float(coefficients[offset + category_index])
            for category_index, category in enumerate(categories)
        }
        offset += len(categories)
        categorical[name] = {
            "default": str(categorical_imputer.statistics_[index]),
            "categories": categories,
            "coefficients": weights,
        }
    if offset != len(coefficients):
        raise ValueError("Could not align exported model weights with preprocessing.")
    model_data = {
        "schema_version": 1,
        "model": "balanced logistic regression",
        "target": "severe outcome among reported winter crashes",
        "training_years": [YEAR_RANGE[0], test_year - 1],
        "test_year": test_year,
        "decision_threshold": 0.5,
        "intercept": float(classifier.intercept_[0]),
        "numeric": numeric,
        "categorical": categorical,
    }
    output_file.write_text(json.dumps(model_data, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    run(args.input, args.output)


if __name__ == "__main__":
    main()

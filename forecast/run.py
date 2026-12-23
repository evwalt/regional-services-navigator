"""Forecast active caseload by regional center, and backtest it against two simple baselines."""

import json
from datetime import date
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
LAGS = 12
HORIZON = 6
TEST_ORIGINS = 24


def load_series(path=ROOT.parent / "warehouse" / "out" / "caseload.json"):
    """Return months and one row per center. Active counts are never suppressed, so no value is estimated."""
    rows = [row for row in json.loads(Path(path).read_text()) if row["status"] == "Active"]
    if any(row["suppressed"] for row in rows):
        raise ValueError("an active count is suppressed")
    months = sorted({row["month"] for row in rows})
    centers = sorted({row["regional_center"] for row in rows})
    values = np.full((len(centers), len(months)), np.nan)
    for row in rows:
        values[centers.index(row["regional_center"]), months.index(row["month"])] = row["low"]
    if np.isnan(values).any():
        raise ValueError("a month is missing")
    return months, centers, values


def features(changes, end):
    """The last 12 monthly growth rates known at `end`, and their mean."""
    window = changes[:, end - LAGS:end]
    return np.hstack([window, window.mean(axis=1, keepdims=True)])


def predict(values, horizon=HORIZON):
    """Fit one pooled model on the history given, and return the level `horizon` months after it ends."""
    logs = np.log(values)
    changes = np.diff(logs, axis=1)
    last = changes.shape[1]
    ends = range(LAGS, last - horizon + 1)
    x = np.vstack([features(changes, end) for end in ends])
    y = np.concatenate([logs[:, end + horizon] - logs[:, end] for end in ends])
    model = make_pipeline(StandardScaler(), Ridge(alpha=10.0)).fit(x, y)
    return values[:, -1] * np.exp(model.predict(features(changes, last)))


def backtest(values, horizon=HORIZON, origins=TEST_ORIGINS):
    """Rolling origin: each forecast sees only the months before its origin."""
    actual, guesses = [], {"model": [], "last_value": [], "drift": []}
    count = values.shape[1]
    for target in range(count - origins, count):
        history = values[:, :target - horizon + 1]
        actual.append(values[:, target])
        guesses["model"].append(predict(history, horizon))
        guesses["last_value"].append(history[:, -1])
        guesses["drift"].append(history[:, -1] * (history[:, -1] / history[:, -1 - LAGS]) ** (horizon / LAGS))
    actual = np.array(actual)
    return {name: {"mae": round(float(np.abs(np.array(guess) - actual).mean()), 1),
                   "mape": round(float((np.abs(np.array(guess) - actual) / actual).mean() * 100), 2)}
            for name, guess in guesses.items()}


def add_months(month, count):
    year, number = map(int, month.split("-"))
    total = year * 12 + number - 1 + count
    return f"{total // 12}-{total % 12 + 1:02d}"


def main():
    months, centers, values = load_series()
    result = {"generated": date.today().isoformat(), "target": "Active caseload (status 2)", "horizon_months": HORIZON,
              "backtest_months": [months[-TEST_ORIGINS], months[-1]], "metrics": backtest(values),
              "forecasts": [{"regional_center": center, "month": add_months(months[-1], HORIZON), "predicted": round(float(value))}
                            for center, value in zip(centers, predict(values), strict=True)]}
    (ROOT / "out" / "forecast.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["metrics"]), result["backtest_months"])


if __name__ == "__main__":
    main()

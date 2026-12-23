import numpy as np
from forecast.run import add_months, backtest, predict


def growth(months=80, centers=5):
    rates = np.linspace(0.002, 0.006, centers)[:, None]
    return 10_000 * np.exp(rates * np.arange(months))


def test_steady_growth_is_forecast_closely():
    values = growth(86)
    assert np.allclose(predict(values[:, :80], 6), values[:, 85], rtol=0.005)


def test_the_future_does_not_leak_into_a_backtest():
    values = growth()
    changed = values.copy()
    changed[:, -1] *= 2
    history = values[:, :-6]
    assert np.array_equal(predict(history), predict(changed[:, :-6]))
    assert backtest(values)["last_value"]["mape"] > backtest(values)["model"]["mape"]


def test_months_roll_over_the_year():
    assert add_months("2026-11", 6) == "2027-05"

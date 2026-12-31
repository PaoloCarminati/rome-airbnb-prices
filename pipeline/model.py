"""Step 4 - Models: learn prices from some listings, then test on listings never seen before."""
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor, make_column_selector, make_column_transformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "price"
GROUP = "area_id"  # used to split the data, never to predict
TEXT = ["room_type", "neighbourhood"]


class TypicalPrice:
    """The simple rule to beat: median price of listings with the same room type and guests."""

    def fit(self, X, y):
        data = X.assign(price=y)
        self.prices = data.groupby(["room_type", "guests"], observed=True)["price"].median().rename("estimate")
        self.fallback = y.median()
        return self

    def predict(self, X):
        found = X[["room_type", "guests"]].join(self.prices, on=["room_type", "guests"])["estimate"]
        return found.fillna(self.fallback).to_numpy()


def on_log_price(model):
    """Learn the logarithm of the price, so that errors count in proportion to the price."""
    return TransformedTargetRegressor(model, func=np.log, inverse_func=np.exp)


def linear_model():
    columns = make_column_transformer(
        (OneHotEncoder(handle_unknown="ignore"), TEXT),
        (make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), make_column_selector(dtype_include="number")),
    )
    return on_log_price(make_pipeline(columns, Ridge()))


def tree_model(seed):
    """Many small decision trees, each one correcting the errors of the previous ones."""
    return on_log_price(HistGradientBoostingRegressor(
        loss="absolute_error", categorical_features="from_dtype", max_iter=400,
        learning_rate=0.06, early_stopping=False, random_state=seed))


def get_models(seed):
    return {"Typical price": TypicalPrice(), "Linear model": linear_model(), "Decision trees": tree_model(seed)}


def load_data(con):
    data = con.execute("SELECT * FROM listings").df()
    for name in data.columns:
        data[name] = data[name].astype("category" if name in TEXT else "float64")
    return data.drop(columns=[TARGET, GROUP]), data[TARGET], data[GROUP]


def measure(real, estimate):
    """Errors in euros and in % of the real price."""
    error = np.abs(estimate - real)
    share = error / real
    return {
        "average_error_eur": round(float(error.mean()), 1),
        "median_error_pct": round(float(100 * share.median()), 1),
        "within_20_pct": round(float(100 * (share <= 0.2).mean()), 1),
    }


def split(X, y, groups, config):
    """Listings in the same small area stay together, all in training or all in the test."""
    splitter = GroupShuffleSplit(1, test_size=config["test_share"], random_state=config["random_seed"])
    return next(splitter.split(X, y, groups))


def compare(X, y, groups, seed):
    """Choose the model with 5 rounds on the training data only."""
    rows = []
    for name, model in get_models(seed).items():
        scores = []
        for learn, check in GroupKFold(5).split(X, y, groups):
            model.fit(X.iloc[learn], y.iloc[learn])
            scores.append(measure(y.iloc[check], model.predict(X.iloc[check])))
        rows.append({"model": name, **pd.DataFrame(scores).mean().round(1)})
    return pd.DataFrame(rows)


def importance(model, X, y, seed):
    """How much the error grows, in euros, when one column is shuffled."""
    result = permutation_importance(model, X, y, scoring="neg_mean_absolute_error", n_repeats=5, random_state=seed)
    table = pd.DataFrame({"column": X.columns, "extra_error_eur": result.importances_mean.round(2)})
    return table.sort_values("extra_error_eur", ascending=False, ignore_index=True)

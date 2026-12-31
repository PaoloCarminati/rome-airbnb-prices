"""Run the whole project: download -> prepare -> quality and privacy -> models -> report."""
import logging

import duckdb
import pandas as pd

from pipeline import model, report
from pipeline.prepare import download, prepare
from pipeline.quality import check_contract, enforce
from pipeline.settings import DATABASE, load_yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")


def main():
    config, contract = load_yaml("config.yaml"), load_yaml("data_contract.yaml")
    seed = config["random_seed"]

    logging.info("1/5 Download: %s", "file downloaded" if download(config["source_url"]) else "file already there")

    with duckdb.connect(str(DATABASE)) as con:
        prepare(con, config)
        selection = con.execute("SELECT * FROM selection ORDER BY step").df()
        report.save_table(selection, "selection.csv")
        logging.info("2/5 Prepare: %s listings", f"{selection['listings'].iloc[-1]:,}")

        checks = check_contract(con, contract)
        report.save_table(pd.DataFrame(checks, columns=["check", "problems"]), "quality_report.csv")
        enforce(checks)
        logging.info("3/5 Quality and privacy: %s checks passed", len(checks))
        X, y, groups = model.load_data(con)

    # The test listings are used only once, at the end
    learn, test = model.split(X, y, groups, config)
    comparison = model.compare(X.iloc[learn], y.iloc[learn], groups.iloc[learn], seed)
    report.save_table(comparison, "model_selection.csv")
    best = comparison.sort_values("average_error_eur")["model"].iloc[0]

    real, estimates, results = y.iloc[test], {}, []
    for name, candidate in model.get_models(seed).items():
        candidate.fit(X.iloc[learn], y.iloc[learn])
        estimates[name] = candidate.predict(X.iloc[test])
        results.append({"model": name, **model.measure(real, estimates[name])})
        if name == best:
            chosen = candidate
    results = pd.DataFrame(results)
    logging.info("4/5 Models: the best is '%s'", best)

    bands = report.errors_by(report.price_bands(real), real, estimates[best])
    importance = model.importance(chosen, X.iloc[test], real, seed)
    report.save_table(results, "test_results.csv")
    report.save_table(bands, "error_by_price.csv")
    report.save_table(report.errors_by(X["neighbourhood"].iloc[test], real, estimates[best]), "error_by_neighbourhood.csv")
    report.save_table(importance, "importance.csv")
    report.draw_models(results)
    report.draw_bands(bands)
    report.draw_importance(importance)
    logging.info("5/5 Report: files saved in results/ and images/")


if __name__ == "__main__":
    main()

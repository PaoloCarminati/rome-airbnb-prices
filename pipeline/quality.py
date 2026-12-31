"""Step 3 - Quality and privacy: compare the table with the data contract."""


class ContractError(Exception):
    """The data does not respect the contract."""


def check_contract(con, contract):
    """Return one row per check: (check, number of problems)."""
    table = contract["dataset"]
    actual = {name: kind for name, kind, *_ in con.execute(f"DESCRIBE {table}").fetchall()}
    expected = {name: rule["type"] for name, rule in contract["columns"].items()}
    forbidden = [name for name in actual if any(word in name for word in contract["forbidden_words"])]
    results = [
        ("no personal or identifying columns", len(forbidden)),
        ("columns and types match the contract", len(set(actual.items()) ^ set(expected.items()))),
    ]
    if results[1][1]:
        return results  # the other checks need the right columns

    def count(condition):
        return con.execute(f"SELECT count(*) FROM {table} WHERE {condition}").fetchone()[0]

    rows = count("true")
    results.append(("the table is not empty", int(rows == 0)))
    for name, rule in contract["columns"].items():
        missing = count(f"{name} IS NULL")
        if rule.get("required"):
            results.append((f"{name} is always present", missing))
        else:
            limit = rule["max_missing_pct"]
            results.append((f"{name} is missing in no more than {limit}% of rows",
                            missing if missing > rows * limit / 100 else 0))
        if "minimum" in rule:
            low, high = rule["minimum"], rule["maximum"]
            results.append((f"{name} is between {low} and {high}", count(f"{name} NOT BETWEEN {low} AND {high}")))
    return results


def enforce(results):
    """Stop the pipeline if any check found a problem."""
    broken = [f"{check}: {problems} problems" for check, problems in results if problems]
    if broken:
        raise ContractError("; ".join(broken))

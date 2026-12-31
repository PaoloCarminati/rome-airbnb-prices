"""Steps 1 and 2 - Download the original file and turn it into one clean table."""
import shutil
import urllib.request

from pipeline.settings import RAW_FILE, SQL


def download(url):
    """Download the file only once."""
    if RAW_FILE.exists():
        return False
    RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = RAW_FILE.with_suffix(".tmp")
    with urllib.request.urlopen(url, timeout=120) as response, open(temporary, "wb") as file:
        shutil.copyfileobj(response, file)
    temporary.replace(RAW_FILE)
    return True


def prepare(con, config, file=RAW_FILE):
    values = {name: config[name] for name in ["max_nights", "min_price", "max_price"]}
    values |= {name: str(config[name]) for name in ["first_checkin", "last_checkin"]}
    values["file"] = str(file)
    for statement in con.extract_statements((SQL / "prepare.sql").read_text(encoding="utf-8")):
        con.execute(statement, {name: values[name] for name in statement.named_parameters})

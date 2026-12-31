# Can we predict the price of an Airbnb in Rome?

## Context and questions

Two apartments in Rome with the same number of beds can have very different prices. This project uses about 26,500 Airbnb listings, with price quotes for September and October 2026, and asks:

1. How well can a model estimate the price per night?
2. Which information helps the most?
3. Where does the model get it wrong?

The project also shows how to work on this question **without using any information about the hosts**.

## Key findings

**A model can give a useful first estimate, but not an exact price.** For 60% of the listings it had never seen, the estimate is within 20% of the real price. A simple rule, based only on room type and number of guests, reaches 38%.

- **Typical error:** 16% of the price, against 28% with the simple rule. The average error is 50 euros per night.
- **Location matters most, then size:** the distance from the Trevi Fountain, in the heart of the historic centre, is the most useful information, followed by the number of guests and bedrooms.
- **Expensive listings are underestimated:** between 500 and 1,000 euros, the estimate is typically 32% too low. Below 100 euros it is 22% too high.

**What it means:** the model works best between 100 and 300 euros per night. It can suggest a starting point for a price, but it should not decide alone, especially for luxury homes. Views, style and quality of the interiors are not used by the model.

![Comparison of the three models](images/model_comparison.png)

![Error by price](images/error_by_price.png)

![Most useful information](images/importance.png)

## How it works

```mermaid
flowchart LR
    A[Original file<br>90 columns] --> B[Clean table<br>no host data]
    B --> C{Data contract<br>quality and privacy}
    C -- failed --> D[Pipeline stops]
    C -- passed --> E[Learn from<br>80% of listings]
    E --> F[Test on the<br>other 20%]
    F --> G[Results<br>and charts]
```

| Step | What happens | File |
|---|---|---|
| 1. Download | Downloads the original file, only once | [`prepare.py`](pipeline/prepare.py) |
| 2. Prepare | Keeps the useful columns and the comparable prices | [`prepare.sql`](sql/prepare.sql) |
| 3. Quality and privacy | Compares the table with the data contract | [`quality.py`](pipeline/quality.py) |
| 4. Models | Compares three models and tests them | [`model.py`](pipeline/model.py) |
| 5. Report | Saves tables and charts | [`report.py`](pipeline/report.py) |

## Privacy by design

The original file has 90 columns, including names, photos and profiles of the hosts. They are not needed to answer the questions, so they are left out from the start:

- **Only the columns needed** are loaded, named one by one in the code.
- **Positions are not published:** coordinates are used only to calculate distances from four landmarks. The table with these distances stays on the local computer.
- **An automatic check** stops the pipeline if a column about hosts appears in the table.
- **The original file is not in this repository**, only aggregated results.

The rules are written in [`data_contract.yaml`](data_contract.yaml). In this run, all 40 checks passed: see the [quality report](results/quality_report.csv).

## The three models

| Model | Idea | Average error | Typical error | Within 20% |
|---|---|---|---|---|
| Typical price | Median price for the same room type and guests | 80 € | 28% | 38% |
| Linear model | Each feature adds or removes a percentage | 55 € | 18% | 55% |
| **Decision trees** | Many small trees, each correcting the previous ones | **50 €** | **16%** | **60%** |

The model was chosen using only the training listings. The test listings were kept aside for the final results shown here.

## Decisions

| Topic | Decision | Reason |
|---|---|---|
| Prices compared | Stays of 1-7 nights, September and October 2026 | The quotes cover a whole year, and monthly stays cost much less per night |
| Price limits | From 20 to 1,000 euros per night | A few prices are extreme, up to 37,000 euros |
| Training and test | Listings in the same small area (about 100 m) stay together | Similar apartments in one building would make the test too easy |
| Main measure | Error in % of the price | 30 euros matter more on a 90 euro room than on a 500 euro home |

From 37,451 listings to 26,552: see [every step of the selection](results/selection.csv).

## Limits

- Estimates that are too high for cheap listings and too low for expensive ones are partly a normal effect: models of this kind tend towards average values.
- These are the prices asked on the website, not the prices paid. They may include discounts or fees.
- Each price refers to specific dates. Listings already fully booked have no price, so they are missing.
- The results describe early autumn 2026 and may not hold in other seasons.
- The same host can have listings in different areas, so the test may still be slightly optimistic.
- The importance of each feature shows what helps the model, not what causes the price. Similar information, such as the four distances, shares its importance.

## How to run it

Tested with Python 3.12. On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run_pipeline.py
```

The first run downloads a file of about 22 MB. If the link is no longer available, look for a more recent file on [Inside Airbnb](https://insideairbnb.com/get-the-data/) and update [`config.yaml`](config.yaml): the results will change. To run the tests:

```powershell
.\.venv\Scripts\python -m unittest
```

## Repository structure

```text
├── run_pipeline.py      runs all the steps
├── config.yaml          selection of prices and test settings
├── data_contract.yaml   quality and privacy rules
├── pipeline/            Python code
├── sql/                 preparation of the data
├── tests/               automatic tests on invented data
├── results/             final tables and quality report
└── images/              charts
```

## Data source

[Inside Airbnb](https://insideairbnb.com/), Rome, September 2026, licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The data was selected and aggregated for this project.

## In breve (italiano)

Progetto di machine learning in Python e SQL che stima il prezzo per notte di circa 26.500 alloggi Airbnb a Roma. Nel 60% dei casi la stima è entro il 20% del prezzo reale, contro il 38% di una regola semplice. La posizione conta più di tutto, mentre gli alloggi costosi vengono sottostimati. I dati degli host sono esclusi fin dall'inizio e un controllo automatico lo verifica.

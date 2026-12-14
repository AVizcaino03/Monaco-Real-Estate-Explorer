# Monaco Real Estate Market Explorer

## What the application does

This menu-driven Python application analyzes official Monaco real estate statistics. It loads **six external CSV files containing 186 source observations** and:

- measures Monaco-wide resale-price change from 2014–2024;
- summarizes annual new-sale and resale counts and sales values;
- estimates average known resale area from published surface and coverage data;
- compares price patterns for five apartment types across 2014–2023;
- analyzes district prices and district resale activity;
- calculates the relationship between price and resale volume;
- ranks 2025 districts with a heap-based priority queue;
- estimates property costs and tests a user budget;
- exports calculated results to CSV; and
- creates seven graphical outputs.

## Project organization

```text
Monaco_Final_Project/
├── Monaco_Real_Estate_Explorer.py
├── Monaco_Real_Estate_Project_Report.pdf
├── README.md
├── requirements.txt
├── data/
│   └── six source CSV files
└── visualizations/
    └── seven chart images
```

Keep the folder structure unchanged. The application automatically reads its six CSV files from `data`. Option 11 writes charts to `visualizations`, and option 12 creates an `outputs` folder for the analysis export.

## Required software

- Python 3.10 or newer
- Matplotlib

Install the external library from the VS Code terminal:

```bash
python3 -m pip install -r requirements.txt
```

## Run the program

```bash
python3 Monaco_Real_Estate_Explorer.py
```

Enter a menu option from 1 through 13. Option 11 saves seven charts in `visualizations`, and option 12 saves `outputs/monaco_analysis_export.csv`.

## Data sources and methodology

The data was transcribed from official publications by Monaco's Institut Monégasque de la Statistique et des Études Économiques (IMSEE), using transaction information supplied by Monaco's Direction des Services Fiscaux.

- [IMSEE, Observatoire de l'Immobilier 2023](https://www.imsee.mc/content/download/524169/6001648/file/Observatoire%20de%20l%27immobilier%202023.pdf)
- [IMSEE, Monaco en Chiffres 2024 – Économie](https://www.imsee.mc/content/download/525249/6019194/file/Monaco%20en%20Chiffres%202024%20-%204.%20Economie.pdf)
- [IMSEE, Le marché immobilier en 2024](https://www.imsee.mc/content/download/527036/6047909/file/Infographie_immobilier_2024.pdf)
- IMSEE, *Observatoire de l'Immobilier 2025*, published February 2026

IMSEE introduced a new price-per-square-meter calculation in its 2025 report that includes both sales and resales. Earlier figures describe resales. The program keeps 2025 district estimates separate and does not treat them as a direct continuation of the older series.

The 2024 market-value figures are rounded values from the official infographic. Missing values remain blank rather than being invented. The calculated price-volume correlation describes association only; it does not prove that transaction volume causes prices to change.

## Interpretation limits

The cost tools multiply district averages by a user-provided area. They are educational comparisons, not appraisals or investment advice. A property's building, condition, floor, view, age, and amenities can materially change its price.

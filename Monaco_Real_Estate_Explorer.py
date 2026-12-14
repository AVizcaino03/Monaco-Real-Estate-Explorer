"""
Monaco Real Estate Market Explorer
Author: Alejandro Vizcaino Wadhwani
UID: u1384970

This application analyzes official Monaco real estate statistics published by
IMSEE. The 2025 district estimates are deliberately kept separate because
IMSEE introduced a new price-per-square-meter methodology in that report.
"""

import csv
import heapq
import math
import os
import statistics

import matplotlib.pyplot as plt


SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FOLDER = os.path.join(SCRIPT_FOLDER, "data")
VISUAL_FOLDER = os.path.join(SCRIPT_FOLDER, "visualizations")
OUTPUT_FOLDER = os.path.join(SCRIPT_FOLDER, "outputs")
HISTORICAL_FILE = os.path.join(DATA_FOLDER, "monaco_historical_prices.csv")
DISTRICT_HISTORY_FILE = os.path.join(DATA_FOLDER, "monaco_district_history_2014_2023.csv")
DISTRICT_2025_FILE = os.path.join(DATA_FOLDER, "monaco_district_prices_2025.csv")
TYPE_PRICE_FILE = os.path.join(DATA_FOLDER, "monaco_price_by_apartment_type_2014_2023.csv")
MARKET_ACTIVITY_FILE = os.path.join(DATA_FOLDER, "monaco_market_activity_2014_2024.csv")
DISTRICT_ACTIVITY_FILE = os.path.join(DATA_FOLDER, "monaco_district_activity_2019_2023.csv")


class DistrictPriorityQueue:
    """Heap-based max-priority queue used for the district ranking."""

    def __init__(self):
        self._heap = []

    def add_district(self, district, price_per_sqm):
        heapq.heappush(self._heap, (-price_per_sqm, district))

    def remove_highest_priority(self):
        if not self._heap:
            raise IndexError("Cannot remove from an empty priority queue.")
        negative_price, district = heapq.heappop(self._heap)
        return district, -negative_price

    def is_empty(self):
        return len(self._heap) == 0


class RealEstateAnalyzer:
    """Stores and analyzes all six external real estate datasets."""

    def __init__(self, overall_prices, district_prices, current_prices,
                 type_prices, market_activity, district_activity):
        self.overall_prices = sorted(overall_prices, key=lambda row: row["year"])
        self.district_prices = sorted(
            district_prices, key=lambda row: (row["district"], row["year"])
        )
        self.current_prices = sorted(current_prices, key=lambda row: row["district"])
        self.type_prices = sorted(
            type_prices, key=lambda row: (row["apartment_type"], row["year"])
        )
        self.market_activity = sorted(market_activity, key=lambda row: row["year"])
        self.district_activity = sorted(
            district_activity, key=lambda row: (row["year"], row["district"])
        )

    @staticmethod
    def percentage_change(first, last):
        return ((last / first) - 1) * 100

    @staticmethod
    def compound_growth(first, last, year_span):
        if year_span <= 0:
            return 0.0
        return ((last / first) ** (1 / year_span) - 1) * 100

    @staticmethod
    def correlation(x_values, y_values):
        """Return Pearson correlation without requiring a statistics library add-on."""
        if len(x_values) != len(y_values) or len(x_values) < 2:
            return 0.0
        x_mean = statistics.mean(x_values)
        y_mean = statistics.mean(y_values)
        numerator = sum(
            (x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values)
        )
        x_spread = math.sqrt(sum((x - x_mean) ** 2 for x in x_values))
        y_spread = math.sqrt(sum((y - y_mean) ** 2 for y in y_values))
        if x_spread == 0 or y_spread == 0:
            return 0.0
        return numerator / (x_spread * y_spread)

    def market_statistics(self):
        first = self.overall_prices[0]
        last = self.overall_prices[-1]
        prices = [row["price_per_sqm"] for row in self.overall_prices]
        peak = max(self.overall_prices, key=lambda row: row["price_per_sqm"])
        low = min(self.overall_prices, key=lambda row: row["price_per_sqm"])
        span = last["year"] - first["year"]
        return {
            "first_year": first["year"],
            "last_year": last["year"],
            "first_price": first["price_per_sqm"],
            "last_price": last["price_per_sqm"],
            "total_growth": self.percentage_change(
                first["price_per_sqm"], last["price_per_sqm"]
            ),
            "annual_growth": self.compound_growth(
                first["price_per_sqm"], last["price_per_sqm"], span
            ),
            "average_price": statistics.mean(prices),
            "peak_year": peak["year"],
            "peak_price": peak["price_per_sqm"],
            "low_year": low["year"],
            "low_price": low["price_per_sqm"],
        }

    def yearly_market_changes(self):
        results = []
        for index in range(1, len(self.overall_prices)):
            previous = self.overall_prices[index - 1]
            current = self.overall_prices[index]
            results.append({
                "year": current["year"],
                "price_per_sqm": current["price_per_sqm"],
                "change_percent": self.percentage_change(
                    previous["price_per_sqm"], current["price_per_sqm"]
                ),
            })
        return results

    def activity_summary(self):
        total_new_sales = sum(row["new_sale_count"] for row in self.market_activity)
        total_resales = sum(row["resale_count"] for row in self.market_activity)
        new_value = sum(row["new_sale_value_million_eur"] for row in self.market_activity)
        resale_value = sum(row["resale_value_million_eur"] for row in self.market_activity)
        busiest = max(
            self.market_activity,
            key=lambda row: row["new_sale_count"] + row["resale_count"],
        )
        price_lookup = {row["year"]: row["price_per_sqm"] for row in self.overall_prices}
        shared = [row for row in self.market_activity if row["year"] in price_lookup]
        correlation = self.correlation(
            [row["resale_count"] for row in shared],
            [price_lookup[row["year"]] for row in shared],
        )
        return {
            "total_new_sales": total_new_sales,
            "total_resales": total_resales,
            "new_sale_value_million_eur": new_value,
            "resale_value_million_eur": resale_value,
            "busiest_year": busiest["year"],
            "busiest_transactions": busiest["new_sale_count"] + busiest["resale_count"],
            "price_volume_correlation": correlation,
        }

    def activity_rows_with_size(self):
        results = []
        for row in self.market_activity:
            copied = dict(row)
            percent = row["resale_area_known_percent"]
            area = row["resale_known_area_sqm"]
            if percent is not None and area is not None:
                known_count = round(row["resale_count"] * percent / 100)
                copied["estimated_known_resale_count"] = known_count
                copied["average_known_area_sqm"] = area / known_count if known_count else None
            else:
                copied["estimated_known_resale_count"] = None
                copied["average_known_area_sqm"] = None
            results.append(copied)
        return results

    def district_names(self):
        return sorted({row["district"] for row in self.district_prices})

    def district_records(self, district):
        return [row for row in self.district_prices if row["district"] == district]

    def district_statistics(self, district):
        records = self.district_records(district)
        if not records:
            return None
        prices = [row["price_per_sqm"] for row in records]
        first, last = records[0], records[-1]
        span = last["year"] - first["year"]
        return {
            "district": district,
            "record_count": len(records),
            "first_year": first["year"],
            "last_year": last["year"],
            "first_price": first["price_per_sqm"],
            "last_price": last["price_per_sqm"],
            "average_price": statistics.mean(prices),
            "minimum_price": min(prices),
            "maximum_price": max(prices),
            "total_growth": self.percentage_change(
                first["price_per_sqm"], last["price_per_sqm"]
            ),
            "annual_growth": self.compound_growth(
                first["price_per_sqm"], last["price_per_sqm"], span
            ),
            "volatility": statistics.pstdev(prices),
        }

    def compare_districts(self, first_district, second_district):
        return (
            self.district_statistics(first_district),
            self.district_statistics(second_district),
        )

    def apartment_types(self):
        return sorted({row["apartment_type"] for row in self.type_prices})

    def apartment_type_statistics(self, apartment_type):
        rows = [row for row in self.type_prices if row["apartment_type"] == apartment_type]
        if not rows:
            return None
        prices = [row["price_per_sqm"] for row in rows]
        first, last = rows[0], rows[-1]
        return {
            "apartment_type": apartment_type,
            "first_year": first["year"],
            "last_year": last["year"],
            "first_price": first["price_per_sqm"],
            "last_price": last["price_per_sqm"],
            "total_growth": self.percentage_change(
                first["price_per_sqm"], last["price_per_sqm"]
            ),
            "annual_growth": self.compound_growth(
                first["price_per_sqm"], last["price_per_sqm"],
                last["year"] - first["year"],
            ),
            "average_price": statistics.mean(prices),
            "volatility": statistics.pstdev(prices),
        }

    def ranked_2025_districts(self):
        queue = DistrictPriorityQueue()
        for row in self.current_prices:
            queue.add_district(row["district"], row["price_per_sqm"])
        ranking = []
        while not queue.is_empty():
            district, price = queue.remove_highest_priority()
            ranking.append({"district": district, "price_per_sqm": price})
        return ranking

    def current_price_lookup(self):
        return {row["district"]: row["price_per_sqm"] for row in self.current_prices}

    def budget_options(self, budget, size):
        results = []
        for row in self.current_prices:
            cost = row["price_per_sqm"] * size
            results.append({
                "district": row["district"],
                "estimated_cost": cost,
                "difference": budget - cost,
                "within_budget": cost <= budget,
            })
        return sorted(results, key=lambda row: row["estimated_cost"])

    def district_activity_summary(self, year):
        rows = [row for row in self.district_activity if row["year"] == year]
        return sorted(rows, key=lambda row: row["resale_count"], reverse=True)

    def export_analysis(self, filename):
        with open(filename, "w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=["section", "name", "metric", "value"])
            writer.writeheader()
            for metric, value in self.market_statistics().items():
                writer.writerow({"section": "Overall price", "name": "Monaco", "metric": metric,
                                 "value": round(value, 3) if isinstance(value, float) else value})
            for metric, value in self.activity_summary().items():
                writer.writerow({"section": "Market activity", "name": "Monaco", "metric": metric,
                                 "value": round(value, 3) if isinstance(value, float) else value})
            for district in self.district_names():
                for metric, value in self.district_statistics(district).items():
                    if metric != "district":
                        writer.writerow({"section": "District price", "name": district,
                                         "metric": metric,
                                         "value": round(value, 3) if isinstance(value, float) else value})
            for apartment_type in self.apartment_types():
                for metric, value in self.apartment_type_statistics(apartment_type).items():
                    if metric != "apartment_type":
                        writer.writerow({"section": "Apartment type", "name": apartment_type,
                                         "metric": metric,
                                         "value": round(value, 3) if isinstance(value, float) else value})
            for row in self.ranked_2025_districts():
                writer.writerow({"section": "2025 estimate", "name": row["district"],
                                 "metric": "price_per_sqm", "value": row["price_per_sqm"]})

    def create_visualizations(self):
        os.makedirs(VISUAL_FOLDER, exist_ok=True)
        files = []

        years = [row["year"] for row in self.overall_prices]
        prices = [row["price_per_sqm"] for row in self.overall_prices]
        fig, ax = plt.subplots(figsize=(11, 6.5))
        ax.plot(years, prices, marker="o", linewidth=2.8, color="#ba0c2f")
        ax.fill_between(years, prices, min(prices) - 1500, color="#ba0c2f", alpha=0.08)
        ax.set(title="Monaco Average Resale Price per m² (2014–2024)", xlabel="Year",
               ylabel="Average price per m² (€)")
        ax.grid(alpha=0.25)
        ax.set_xticks(years)
        fig.tight_layout()
        files.append(self._save_chart(fig, "01_monaco_historical_trend.png"))

        ranked = list(reversed(self.ranked_2025_districts()))
        fig, ax = plt.subplots(figsize=(11, 6.5))
        bars = ax.barh([row["district"] for row in ranked],
                       [row["price_per_sqm"] for row in ranked], color="#d4af37")
        ax.set(title="Estimated Monaco Transaction Price by District (2025)",
               xlabel="Estimated price per m² (€)", ylabel="District")
        ax.bar_label(bars, labels=[f"€{row['price_per_sqm']:,.0f}" for row in ranked], padding=4)
        ax.set_xlim(0, max(row["price_per_sqm"] for row in ranked) * 1.18)
        fig.tight_layout()
        files.append(self._save_chart(fig, "02_monaco_district_prices_2025.png"))

        fig, ax = plt.subplots(figsize=(12, 7))
        for district in self.district_names():
            rows = self.district_records(district)
            ax.plot([row["year"] for row in rows], [row["price_per_sqm"] for row in rows],
                    marker="o", linewidth=2, label=district)
        ax.set(title="Historical Resale Price Trends by District (2014–2023)",
               xlabel="Year", ylabel="Average resale price per m² (€)")
        ax.grid(alpha=0.25)
        ax.legend(ncol=2)
        fig.tight_layout()
        files.append(self._save_chart(fig, "03_district_historical_trends.png"))

        district_names = self.district_names()
        district_years = list(range(2014, 2024))
        lookup = {(row["district"], row["year"]): row["price_per_sqm"]
                  for row in self.district_prices}
        matrix = [[lookup.get((district, year), math.nan) for year in district_years]
                  for district in district_names]
        fig, ax = plt.subplots(figsize=(13, 6.8))
        image = ax.imshow(matrix, cmap="YlOrRd", aspect="auto")
        ax.set_xticks(range(len(district_years)), district_years, rotation=45)
        ax.set_yticks(range(len(district_names)), district_names)
        ax.set(title="Monaco District Resale Price Heatmap (2014–2023)", xlabel="Year",
               ylabel="District")
        for row_index, row in enumerate(matrix):
            for column_index, value in enumerate(row):
                if not math.isnan(value):
                    color = "white" if value > 50000 else "black"
                    ax.text(column_index, row_index, f"{value / 1000:.0f}k",
                            ha="center", va="center", color=color, fontsize=8)
        fig.colorbar(image, ax=ax, label="Average resale price per m² (€)")
        fig.tight_layout()
        files.append(self._save_chart(fig, "04_district_price_heatmap.png"))

        fig, ax = plt.subplots(figsize=(12, 7))
        for apartment_type in self.apartment_types():
            rows = [row for row in self.type_prices if row["apartment_type"] == apartment_type]
            ax.plot([row["year"] for row in rows], [row["price_per_sqm"] for row in rows],
                    marker="o", linewidth=2, label=apartment_type)
        ax.set(title="Resale Price per m² by Apartment Type (2014–2023)", xlabel="Year",
               ylabel="Average price per m² (€)")
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()
        files.append(self._save_chart(fig, "05_price_by_apartment_type.png"))

        activity_years = [row["year"] for row in self.market_activity]
        resales = [row["resale_count"] for row in self.market_activity]
        new_sales = [row["new_sale_count"] for row in self.market_activity]
        fig, ax = plt.subplots(figsize=(12, 7))
        ax.bar(activity_years, resales, label="Resales", color="#1f77b4")
        ax.bar(activity_years, new_sales, bottom=resales, label="New sales", color="#ffb000")
        ax.set(title="Monaco Property Transactions: New Sales vs Resales (2014–2024)",
               xlabel="Year", ylabel="Number of transactions")
        ax.set_xticks(activity_years)
        ax.legend()
        ax.grid(axis="y", alpha=0.2)
        fig.tight_layout()
        files.append(self._save_chart(fig, "06_transaction_volume.png"))

        price_lookup = {row["year"]: row["price_per_sqm"] for row in self.overall_prices}
        shared = [row for row in self.market_activity if row["year"] in price_lookup]
        fig, ax = plt.subplots(figsize=(10, 7))
        x_values = [row["resale_count"] for row in shared]
        y_values = [price_lookup[row["year"]] for row in shared]
        ax.scatter(x_values, y_values, s=85, color="#ba0c2f", alpha=0.8)
        for row, x_value, y_value in zip(shared, x_values, y_values):
            ax.annotate(str(row["year"]), (x_value, y_value), xytext=(5, 5),
                        textcoords="offset points", fontsize=8)
        correlation = self.correlation(x_values, y_values)
        ax.set(title=f"Resale Price vs Transaction Volume (correlation r = {correlation:.2f})",
               xlabel="Number of resales", ylabel="Average resale price per m² (€)")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        files.append(self._save_chart(fig, "07_price_volume_relationship.png"))
        return files

    @staticmethod
    def _save_chart(figure, filename):
        path = os.path.join(VISUAL_FOLDER, filename)
        figure.savefig(path, dpi=200)
        plt.close(figure)
        return path


def read_csv(filename, converters, optional_fields=None):
    optional_fields = optional_fields or set()
    records = []
    with open(filename, newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        missing = set(converters) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{os.path.basename(filename)} is missing columns: {sorted(missing)}")
        for line_number, row in enumerate(reader, start=2):
            converted = {}
            try:
                for field, converter in converters.items():
                    value = row[field].strip()
                    if field in optional_fields and value == "":
                        converted[field] = None
                    else:
                        converted[field] = converter(value)
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid value in {os.path.basename(filename)}, line {line_number}."
                ) from error
            records.append(converted)
    if not records:
        raise ValueError(f"{os.path.basename(filename)} contains no data rows.")
    return records


def load_all_data():
    overall_raw = read_csv(
        HISTORICAL_FILE, {"year": int, "average_price_per_sqm_eur": float}
    )
    overall = [
        {"year": row["year"], "price_per_sqm": row["average_price_per_sqm_eur"]}
        for row in overall_raw
    ]
    district_raw = read_csv(
        DISTRICT_HISTORY_FILE,
        {"year": int, "district": str, "average_resale_price_per_sqm_eur": float},
    )
    district = [
        {"year": row["year"], "district": row["district"],
         "price_per_sqm": row["average_resale_price_per_sqm_eur"]}
        for row in district_raw
    ]
    current_raw = read_csv(
        DISTRICT_2025_FILE, {"district": str, "estimated_price_per_sqm_eur": float}
    )
    current = [
        {"district": row["district"],
         "price_per_sqm": row["estimated_price_per_sqm_eur"]}
        for row in current_raw
    ]
    type_prices = read_csv(TYPE_PRICE_FILE,
                           {"year": int, "apartment_type": str, "price_per_sqm": float})
    activity = read_csv(
        MARKET_ACTIVITY_FILE,
        {"year": int, "new_sale_count": int, "resale_count": int,
         "new_sale_value_million_eur": float, "resale_value_million_eur": float,
         "resale_area_known_percent": float, "resale_known_area_sqm": float},
        optional_fields={"resale_area_known_percent", "resale_known_area_sqm"},
    )
    district_activity = read_csv(
        DISTRICT_ACTIVITY_FILE,
        {"year": int, "district": str, "resale_count": int,
         "resale_value_million_eur": float},
    )
    return RealEstateAnalyzer(
        overall, district, current, type_prices, activity, district_activity
    )


def choose_from_list(title, values):
    print(f"\n{title}")
    for number, value in enumerate(values, start=1):
        print(f"{number}. {value}")
    try:
        selection = int(input("Enter selection: "))
        if not 1 <= selection <= len(values):
            raise ValueError
    except ValueError:
        print("Invalid selection.")
        return None
    return values[selection - 1]


def display_dashboard(analyzer):
    stats = analyzer.market_statistics()
    activity = analyzer.activity_summary()
    ranking = analyzer.ranked_2025_districts()
    print("\n" + "=" * 68)
    print("MONACO REAL ESTATE EXECUTIVE DASHBOARD")
    print("=" * 68)
    print(f"Historical resale-price period:          {stats['first_year']}–{stats['last_year']}")
    print(f"Average price in {stats['first_year']}:                 €{stats['first_price']:>12,.0f}/m²")
    print(f"Average price in {stats['last_year']}:                 €{stats['last_price']:>12,.0f}/m²")
    print(f"Total price growth:                       {stats['total_growth']:>12.1f}%")
    print(f"Compound annual growth:                   {stats['annual_growth']:>12.1f}%")
    print(f"Transactions represented (2014–2024):    {activity['total_new_sales'] + activity['total_resales']:>12,}")
    print(f"Total recorded transaction value:         €{(activity['new_sale_value_million_eur'] + activity['resale_value_million_eur']) / 1000:>11,.1f}B")
    print(f"Price-volume correlation:                 {activity['price_volume_correlation']:>12.2f}")
    print(f"Highest 2025 district estimate:           {ranking[0]['district']} (€{ranking[0]['price_per_sqm']:,.0f}/m²)")
    print("-" * 68)
    print("2025 district prices use a new IMSEE methodology and remain separate.")


def display_price_table(analyzer):
    changes = {row["year"]: row["change_percent"] for row in analyzer.yearly_market_changes()}
    print("\nOVERALL MONACO RESALE PRICE HISTORY")
    print("-" * 50)
    print(f"{'Year':<8}{'Average €/m²':>20}{'Annual change':>20}")
    for row in analyzer.overall_prices:
        change = "N/A" if row["year"] not in changes else f"{changes[row['year']]:+.1f}%"
        print(f"{row['year']:<8}€{row['price_per_sqm']:>18,.0f}{change:>20}")


def display_market_activity(analyzer):
    summary = analyzer.activity_summary()
    print("\nMARKET ACTIVITY: NEW SALES AND RESALES")
    print("-" * 86)
    print(f"{'Year':<6}{'New':>8}{'Resales':>10}{'All':>9}{'New value €M':>16}{'Resale value €M':>19}{'Avg known m²':>16}")
    for row in analyzer.activity_rows_with_size():
        total = row["new_sale_count"] + row["resale_count"]
        average_size = "N/A" if row["average_known_area_sqm"] is None else f"{row['average_known_area_sqm']:.1f}"
        print(f"{row['year']:<6}{row['new_sale_count']:>8}{row['resale_count']:>10}{total:>9}"
              f"{row['new_sale_value_million_eur']:>16,.1f}{row['resale_value_million_eur']:>19,.1f}{average_size:>16}")
    print("-" * 86)
    print(f"Busiest year: {summary['busiest_year']} ({summary['busiest_transactions']} transactions)")
    print(f"Price vs resale-volume correlation: {summary['price_volume_correlation']:.2f}")
    print("A negative correlation means prices generally rose while resale volume fell.")
    print("2024 transaction values are rounded as reported in the IMSEE infographic.")


def display_type_analysis(analyzer):
    print("\nAPARTMENT-TYPE PRICE ANALYSIS")
    print("-" * 78)
    print(f"{'Type':<14}{'2014 €/m²':>15}{'2023 €/m²':>15}{'Growth':>12}{'CAGR':>10}{'Volatility':>15}")
    for apartment_type in analyzer.apartment_types():
        stats = analyzer.apartment_type_statistics(apartment_type)
        first_price = f"€{stats['first_price']:,.0f}"
        last_price = f"€{stats['last_price']:,.0f}"
        volatility = f"€{stats['volatility']:,.0f}"
        print(f"{apartment_type:<14}{first_price:>15}{last_price:>15}"
              f"{stats['total_growth']:>11.1f}%{stats['annual_growth']:>9.1f}%{volatility:>15}")


def display_ranking(analyzer):
    print("\n2025 DISTRICT PRICE RANKING — PRIORITY QUEUE")
    print("-" * 58)
    print(f"{'Rank':<7}{'District':<24}{'Estimated €/m²':>20}")
    for rank, row in enumerate(analyzer.ranked_2025_districts(), start=1):
        print(f"{rank:<7}{row['district']:<24}€{row['price_per_sqm']:>18,.0f}")


def analyze_district(analyzer):
    district = choose_from_list("SELECT A DISTRICT", analyzer.district_names())
    if district is None:
        return
    stats = analyzer.district_statistics(district)
    print(f"\n{district.upper()} — HISTORICAL RESALE PRICE ANALYSIS")
    print("-" * 55)
    labels = [
        ("Available observations", stats["record_count"], ""),
        ("First recorded price", stats["first_price"], "€"),
        ("Latest recorded price", stats["last_price"], "€"),
        ("Historical average", stats["average_price"], "€"),
        ("Minimum", stats["minimum_price"], "€"),
        ("Maximum", stats["maximum_price"], "€"),
        ("Volatility (std. dev.)", stats["volatility"], "€"),
    ]
    for label, value, symbol in labels:
        print(f"{label:<28}{symbol}{value:>14,.0f}")
    print(f"{'Total growth':<28}{stats['total_growth']:>14.1f}%")
    print(f"{'Compound annual growth':<28}{stats['annual_growth']:>14.1f}%")


def compare_districts(analyzer):
    first = choose_from_list("SELECT FIRST DISTRICT", analyzer.district_names())
    if first is None:
        return
    second = choose_from_list("SELECT SECOND DISTRICT", analyzer.district_names())
    if second is None or first == second:
        print("Choose two different districts.")
        return
    first_stats, second_stats = analyzer.compare_districts(first, second)
    print("\nDISTRICT PRICE COMPARISON")
    print("-" * 82)
    print(f"{'Metric':<30}{first:>24}{second:>24}")
    for label, key, kind in [
        ("Latest available €/m²", "last_price", "money"),
        ("Historical average €/m²", "average_price", "money"),
        ("Total growth", "total_growth", "percent"),
        ("Annual growth", "annual_growth", "percent"),
        ("Volatility", "volatility", "money"),
    ]:
        if kind == "money":
            first_value = f"€{first_stats[key]:,.0f}"
            second_value = f"€{second_stats[key]:,.0f}"
        else:
            first_value = f"{first_stats[key]:.1f}%"
            second_value = f"{second_stats[key]:.1f}%"
        print(f"{label:<30}{first_value:>24}{second_value:>24}")


def display_district_activity(analyzer):
    year = choose_from_list("SELECT DISTRICT-ACTIVITY YEAR", [2019, 2020, 2021, 2022, 2023])
    if year is None:
        return
    print(f"\nDISTRICT RESALE ACTIVITY — {year}")
    print("-" * 62)
    print(f"{'District':<24}{'Resales':>12}{'Value €M':>16}{'Average €M':>14}")
    for row in analyzer.district_activity_summary(year):
        average = row["resale_value_million_eur"] / row["resale_count"]
        print(f"{row['district']:<24}{row['resale_count']:>12}"
              f"{row['resale_value_million_eur']:>16,.1f}{average:>14,.2f}")


def estimate_property(analyzer):
    prices = analyzer.current_price_lookup()
    district = choose_from_list("SELECT A 2025 DISTRICT", sorted(prices))
    if district is None:
        return
    try:
        size = float(input("Enter property size in square meters: "))
        if size <= 0:
            raise ValueError
    except ValueError:
        print("Enter a positive number.")
        return
    estimate = prices[district] * size
    print(f"\nDistrict: {district}")
    print(f"Size: {size:,.1f} m²")
    print(f"District estimate: €{prices[district]:,.0f}/m²")
    print(f"Approximate market price: €{estimate:,.2f}")
    print("Educational comparison only; not a professional valuation.")


def analyze_budget(analyzer):
    try:
        budget = float(input("Enter total budget in euros: €"))
        size = float(input("Enter desired size in square meters: "))
        if budget <= 0 or size <= 0:
            raise ValueError
    except ValueError:
        print("Budget and size must be positive numbers.")
        return
    print(f"\nOPTIONS FOR {size:,.1f} m² WITH A €{budget:,.0f} BUDGET")
    print("-" * 82)
    print(f"{'District':<24}{'Estimated cost':>20}{'Difference':>22}{'Result':>12}")
    for row in analyzer.budget_options(budget, size):
        result = "WITHIN" if row["within_budget"] else "OVER"
        print(f"{row['district']:<24}€{row['estimated_cost']:>18,.0f}  "
              f"€{row['difference']:>19,.0f}{result:>12}")


def display_menu():
    print("\n" + "=" * 62)
    print("MONACO REAL ESTATE MARKET EXPLORER")
    print("=" * 62)
    options = [
        "View executive market dashboard",
        "View annual historical price table",
        "Analyze market activity and average known size",
        "Analyze price trends by apartment type",
        "Rank 2025 districts using the priority queue",
        "Analyze one district's historical performance",
        "Compare two districts",
        "Analyze district resale activity",
        "Estimate the cost of a property",
        "Analyze a property budget",
        "Generate seven market visualizations",
        "Export calculated analysis to CSV",
        "Exit",
    ]
    for number, option in enumerate(options, start=1):
        print(f"{number}. {option}")


def main():
    try:
        analyzer = load_all_data()
    except (FileNotFoundError, ValueError) as error:
        print(f"Unable to start application: {error}")
        return

    actions = {
        1: display_dashboard,
        2: display_price_table,
        3: display_market_activity,
        4: display_type_analysis,
        5: display_ranking,
        6: analyze_district,
        7: compare_districts,
        8: display_district_activity,
        9: estimate_property,
        10: analyze_budget,
    }
    while True:
        display_menu()
        try:
            option = int(input("Enter option: "))
        except ValueError:
            print("Enter a whole number from 1 through 13.")
            continue
        if option in actions:
            actions[option](analyzer)
        elif option == 11:
            files = analyzer.create_visualizations()
            print("\nSeven visualizations created:")
            for filename in files:
                print(f"- {os.path.basename(filename)}")
        elif option == 12:
            os.makedirs(OUTPUT_FOLDER, exist_ok=True)
            path = os.path.join(OUTPUT_FOLDER, "monaco_analysis_export.csv")
            analyzer.export_analysis(path)
            print(f"\nAnalysis exported to {path}")
        elif option == 13:
            print("Thank you for exploring the Monaco real estate market.")
            break
        else:
            print("Enter a number from 1 through 13.")


if __name__ == "__main__":
    main()

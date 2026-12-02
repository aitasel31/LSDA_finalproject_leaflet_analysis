import re
from io import BytesIO

import boto3
import pandas as pd

BUCKET = "grocery-promo-project"
RAW_KEY = "raw/ksh_category/monthly_category_cpi.html"
CURATED_KEY = "curated/ksh_category/monthly_category_inflation.csv"

MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}


def clean_ksh_table(raw_html):
    table = pd.read_html(
        BytesIO(raw_html),
        match=r"Corresponding period of the previous year",
        header=[0, 1],
        converters={0: str},
    )[0]

    # Keep only the year-over-year CPI section.
    labels = table.iloc[:, 0].astype(str)
    yoy_header = labels.str.contains(
        "Corresponding period of the previous year",
        case=False,
        regex=False,
    )
    yoy_positions = yoy_header.to_numpy().nonzero()[0]

    if len(yoy_positions) != 1:
        raise ValueError("Expected exactly one KSH year-over-year CPI section.")

    start = yoy_positions[0]
    section_positions = labels.str.contains(
        r"=\s*100\b", regex=True
    ).to_numpy().nonzero()[0]
    later_sections = section_positions[section_positions > start]
    end = later_sections[0] if len(later_sections) else len(table)

    rows = table.iloc[start + 1:end]
    codes = rows.iloc[:, 0].astype(str).str.strip()
    categories = rows.iloc[:, 1].astype(str).str.strip()

    # Keep food, non-alcoholic beverages, and alcoholic beverages,
    # including their subcategories.
    coded_rows = codes.str.fullmatch(r"(?:01\.1|01\.2|02\.1)(?:\.[0-9]+)*")
    monthly_frames = []

    for position, (year_label, month_label) in enumerate(table.columns):
        year = str(year_label).strip()
        month = MONTHS.get(str(month_label).strip())

        # Skip the code, description, and weight columns.
        if not re.fullmatch(r"[0-9]{4}", year) or month is None:
            continue

        cpi = pd.to_numeric(
            rows.iloc[:, position].loc[coded_rows],
            errors="coerce",
        )

        monthly_frames.append(
            pd.DataFrame(
                {
                    "reference_month": f"{year}-{month:02d}-01",
                    "ksh_code": codes.loc[coded_rows],
                    "ksh_category": categories.loc[coded_rows],
                    "cpi_index": cpi,
                }
            )
        )

    if not monthly_frames:
        raise ValueError("No year and month columns found in the KSH table.")

    result = pd.concat(monthly_frames, ignore_index=True)
    result = result.dropna(subset=["cpi_index"]).copy()
    result["inflation_yoy_pct"] = (result["cpi_index"] - 100).round(2)

    if result.empty:
        raise ValueError("No valid monthly KSH CPI values found.")

    if result.duplicated(["reference_month", "ksh_code"]).any():
        raise ValueError("Found duplicate CPI values for the same month and code.")

    return result.sort_values(["reference_month", "ksh_code"])


s3 = boto3.client("s3")

response = s3.get_object(Bucket=BUCKET, Key=RAW_KEY)
with response["Body"] as body:
    df_ksh = clean_ksh_table(body.read())

s3.put_object(
    Bucket=BUCKET,
    Key=CURATED_KEY,
    Body=df_ksh.to_csv(index=False).encode("utf-8"),
    ContentType="text/csv",
)

print(f"Saved {len(df_ksh)} rows to s3://{BUCKET}/{CURATED_KEY}")
print(f"KSH categories: {df_ksh['ksh_code'].nunique()}")
print(f"Latest reference month: {df_ksh['reference_month'].max()}")

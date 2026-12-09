from io import BytesIO
import re

import boto3
import pandas as pd


BUCKET = "grocery-promo-project"
INPUT_KEY = "raw/retailer_data/synthetic_weekly_sales.csv"
OUTPUT_KEY = "curated/synthetic_sales/weekly_sales.csv"

category_overrides = {}

# Specific product types take priority over ingredients and flavors.
product_type_rules = [
    (
        "Non-food",
        r"macskaeledel\w*|kutyaeledel\w*|macskaalom|mosogatószer\w*|"
        r"mosogatógép\w*|mosószer\w*|mosógél|öblítő\w*|tisztítószer\w*|"
        r"fertőtlenítő\w*|vízkőoldó|toalettpapír|papírtörlő|törlőkendő|"
        r"pelenka\w*|fogkrém\w*|szappan\w*|sampon\w*|tusfürdő\w*|"
        r"dezodor\w*|szérum\w*|testápoló|arckrém|borotva\w*|porszívó\w*|"
        r"varrógép|pulóver\w*|kardigán\w*|robotgép|forró levegős sütő",
    ),
    (
        "Pantry & prepared foods",
        r"pizza|pizzák|pizzaszósz|pizzatészta|lasagne|lasagna|készétel\w*|"
        r"hamburger|szendvics\w*|tortilla|wrap|levespor|leveskocka|"
        r"paradicsompüré|paradicsomszósz|pesto|mártás\w*|szósz\w*|"
        r"ketchup|mustár|majonéz|lekvár\w*|dzsem\w*|extradzsem|"
        r"mogyorókrém|nutella|földimogyoróvaj",
    ),
    (
        "Alcohol",
        r"alkoholos sör|sör|sörpack|búzasör|lager|bor|rozé|pezsgő\w*|"
        r"prosecco|likőr\w*|keserűlikőr|tejszínlikőr|whisky|whiskey|"
        r"vodka|gin|rum|pálinka|cabernet|unicum|jägermeister",
    ),
    (
        "Beverages",
        r"alkoholmentes sör|zabital|mandulaital|rizsital|szójaital|kókuszital|"
        r"zabtej|mandulatej|szójatej|üdítő\w*|ásványvíz|gyümölcslé|narancslé|"
        r"szörp|limonádé|energiaital|jegestea|jégtea|tea|csipkebogyótea|"
        r"coca-cola|pepsi|fanta",
    ),
    (
        "Dairy",
        r"tejital\w*|kakaóital|kakaós tej|csokis tej|csokoládés tej|"
        r"joghurt\w*|gyümölcsjoghurt\w*|kefir|puding\w*",
    ),
    (
        "Sweets & snacks",
        r"tejcsokoládé\w*|étcsokoládé\w*|fehércsokoládé\w*|"
        r"csokoládé|bonbon\w*|praliné\w*|cukorka\w*|szaloncukor|"
        r"gumicukor|keksz\w*|ostya\w*|nápolyi|torta\w*|sütemény\w*|"
        r"jégkrém\w*|fagylalt\w*|chips|ropi|popcorn|knoppers|toffifee",
    ),
    (
        "Coffee",
        r"kávé|szemeskávé|kávékapszula\w*|kávéital\w*|"
        r"instant kávé|ice coffee|coffee|espresso",
    ),
    (
        "Dairy",
        r"tej|tejek|tejföl|tejszín|túró\w*|sajt\w*|krémsajt\w*|"
        r"camembert|mozzarella|trappista|vaj|író",
    ),
]

# Use these when the name has no stronger product-type match.
fallback_rules = [
    (
        "Meat & fish",
        r"csirke\w*|pulyka\w*|sertés\w*|marha\w*|borjú\w*|kacsa\w*|"
        r"liba\w*|sonka\w*|bacon|szalámi\w*|téliszalámi|\w*kolbász\w*|"
        r"virsli\w*|szalonna|tarja|karaj|lapocka|disznótoros|"
        r"lazac\w*|tonhal\w*|pangasius\w*|pisztráng|tőkehal|"
        r"szardínia|halfilé|garnéla",
    ),
    (
        "Pantry & prepared foods",
        r"rizs|bulgur|kuszkusz|quinoa|zabpehely|gabonapehely|müzli|"
        r"tészta|száraztészta|spagetti|liszt|dara|cukor|só|méz|"
        r"olívaolaj|napraforgó-étolaj|étolaj|ecet|fűszer\w*|"
        r"konzerv\w*|lencse|csicseriborsó|bab|kenyér\w*|"
        r"zsemle\w*|kifli|bagett|tojás\w*|margarin|pisztácia|mogyoró|dió|mandula",
    ),
    (
        "Fruit & vegetables",
        r"alma|körte|banán|eper|szamóca|málna|áfonya|szeder|"
        r"szőlő|meggy|cseresznye|őszibarack|sárgabarack|szilva|"
        r"narancs|mandarin|klementin|citrom|lime|pomelo|grapefruit|"
        r"ananász|mangó|kivi|datolyaszilva|avokádó|burgonya|édesburgonya|"
        r"krumpli|sárgarépa|répa|vöröshagyma|lilahagyma|fokhagyma|"
        r"hagyma|zeller|paradicsom|paprika|uborka|kígyóuborka|cukkini|"
        r"káposzta|kelbimbó|karfiol|brokkoli|saláta|spenót|"
        r"zöldség\w*|leveszöldség|gyümölcs\w*|gomba",
    ),
]

compiled_rules = [
    (category, re.compile(rf"\b(?:{pattern})\b"))
    for category, pattern in product_type_rules + fallback_rules
]


def categorize_product(name):
    if pd.isna(name):
        return "Unclassified"

    name = " ".join(str(name).casefold().split())

    if name in category_overrides:
        return category_overrides[name]

    # Check alcohol-free beer before the general beer rule.
    if re.search(r"\balkoholmentes sör\w*\b", name):
        return "Beverages"

    for category, pattern in compiled_rules:
        if pattern.search(name):
            return category

    return "Unclassified"


s3 = boto3.client("s3")
source = s3.get_object(Bucket=BUCKET, Key=INPUT_KEY)

column_types = {
    "leaflet_week": "string",
    "product_id": "string",
    "product_name": "string",
    "own_promotion_flag": "Int64",
    "units_sold": "Int64",
    "net_sales_huf": "Int64",
    "cost_of_goods_sold_huf": "Int64",
}

sales = pd.read_csv(
    BytesIO(source["Body"].read()),
    encoding="utf-8",
    dtype=column_types,
)

missing_columns = sorted(set(column_types) - set(sales.columns))
if missing_columns:
    raise ValueError(f"Missing sales columns: {', '.join(missing_columns)}")

# Select columns in a fixed order for the Athena table.
sales = sales[list(column_types)].copy()

for column in ["leaflet_week", "product_id", "product_name"]:
    sales[column] = sales[column].str.strip()

valid_rows = (
    sales["leaflet_week"].str.fullmatch(r"\d{4}-W(?:0[1-9]|[1-4]\d|5[0-3])")
    & sales["product_id"].ne("")
    & sales["product_name"].ne("")
    & sales["own_promotion_flag"].isin([0, 1])
    & sales["units_sold"].ge(0)
    & sales["net_sales_huf"].ge(0)
    & sales["cost_of_goods_sold_huf"].ge(0)
)

if sales.empty or not valid_rows.fillna(False).all():
    raise ValueError("The sales CSV is empty or contains invalid rows.")

if sales.duplicated(subset=["leaflet_week", "product_id"]).any():
    raise ValueError("Expected one sales row per product and week.")

sales["food_category"] = sales["product_name"].apply(categorize_product)

product_categories = (
    sales[["product_name", "food_category"]]
    .drop_duplicates()
    .sort_values("product_name")
)
print(product_categories.to_string(index=False))

s3.put_object(
    Bucket=BUCKET,
    Key=OUTPUT_KEY,
    Body=sales.to_csv(index=False).encode("utf-8"),
    ContentType="text/csv",
)

print(f"Saved {len(sales)} sales rows to s3://{BUCKET}/{OUTPUT_KEY}")

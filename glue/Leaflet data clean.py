import re
from datetime import date

import boto3
import pandas as pd
from bs4 import BeautifulSoup

s3 = boto3.client("s3")
bucket = "grocery-promo-project"

retailers = {
    "lidl": ("Lidl", "Lidl"),
    "aldi": ("ALDI", "ALDI"),
    "penny": ("PENNY", "PENNY"),
    "spar": ("SPAR", "SPAR"),
    "interspar": ("SPAR", "INTERSPAR"),
    "tesco-hipermarket": ("Tesco", "Hypermarket"),
    "tesco-szupermarket": ("Tesco", "Supermarket")}

date_pattern = (
    r"(\d{4})\.(\d{1,2})\.(\d{1,2})\.?\s+és\s+"
    r"(?:(\d{4})\.)?(\d{1,2})\.(\d{1,2})\.?\s+között érvényes")
price_pattern = r"(.+?):\s*(\d[\d ]*)\s*Ft(?:\s*/\s*([a-z]+))?"

loyalty_labels = ("lidl plus-szal", "myspar", "penny kártyával", "clubcarddal")
headings = ("h2", "h3", "h4")

rows = []
skipped = []
paginator = s3.get_paginator("list_objects_v2")

# read the leaflet HTML files from S3
for batch in paginator.paginate(Bucket=bucket, Prefix="raw/leaflets/"):
    for item in batch.get("Contents", []):
        key = item["Key"]
        filename = key.rsplit("/", 1)[-1]
        leaflet = re.fullmatch(
            r"([\w-]+)-akcios-ujsag-(\d{4})-(\d{1,2})-het\.html",
            filename)
        if leaflet is None:
            continue

        name, year, week = leaflet.groups()
        if name not in retailers:
            continue

        retailer, store_format = retailers[name]
        obj = s3.get_object(Bucket=bucket, Key=key)
        page = BeautifulSoup(obj["Body"].read(), "html.parser")

        # read the leaflet dates and find the featured offer section.
        text = " ".join(page.get_text(" ", strip=True).split())
        dates = re.search(date_pattern, text, flags=re.I)
        heading = next(
            (tag for tag in page.find_all(headings)
             if "Kiemelt ajánlatok" in tag.get_text()),
            None)

        if dates is None or heading is None:
            skipped.append(key)
            print(f"Skipped {key}: dates or featured-offer heading missing.")
            continue

        start_year, month, day, end_year, end_month, end_day = dates.groups()
        valid_from = date(int(start_year), int(month), int(day))
        if end_year is None:
            end_year = valid_from.year + (int(end_month) < valid_from.month)
        valid_to = date(int(end_year), int(end_month), int(end_day))

        # extract each featured offer into one row
        count_before = len(rows)
        for block in heading.find_next_siblings():
            if block.name in headings:
                break

            for line in block.stripped_strings:
                line = " ".join(line.split())
                offer = re.match(price_pattern, line)
                if offer is None:
                    continue

                product, price, unit = offer.groups()
                condition = line[offer.end():].split("(", 1)[0].lower()
                requires_card = any(label in condition for label in loyalty_labels)

                rows.append({
                    "retailer": retailer,
                    "store_format": store_format,
                    "leaflet_week": f"{year}-W{int(week):02d}",
                    "valid_from": valid_from.isoformat(),
                    "valid_to": valid_to.isoformat(),
                    "product_name_hu": product.strip(),
                    "advertised_price_huf": int(price.replace(" ", "")),
                    "price_basis": unit or "pack_or_item",
                    "offer_type": "loyalty" if requires_card else "unknown",
                    "offer_text": line,
                    "source_url": "https://akciokozpont.hu/" + filename[:-5] + "/"})

        if len(rows) == count_before:
            skipped.append(key)
            print(f"Skipped {key}: no featured offers parsed.")

# save the combined table
if not rows:
    raise ValueError("No featured offers extracted. Check the job logs.")

df_offers = pd.DataFrame(rows).drop_duplicates()

# categories
category_overrides = {}

# specific product types take priority over ingredients and flavors.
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
        r"zabtej|mandulatej|szójatej|üdítő\w*|ásványvíz|gyümölcslé|"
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

# use these when the name has no stronger product-type match.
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
    for category, pattern in product_type_rules + fallback_rules]

def categorize_product(name):
    if pd.isna(name):
        return "Unclassified"

    name = " ".join(str(name).casefold().split())

    if name in category_overrides:
        return category_overrides[name]

    # alcohol-free beer needs an explicit check before the general beer rule.
    if re.search(r"\balkoholmentes sör\w*\b", name):
        return "Beverages"

    for category, pattern in compiled_rules:
        if pattern.search(name):
            return category

    return "Unclassified"

df_offers["food_category"] = df_offers["product_name_hu"].apply(categorize_product)

print(df_offers["food_category"].value_counts())

unclassified = df_offers.loc[
    df_offers["food_category"] == "Unclassified", "product_name_hu"
]
print(unclassified.drop_duplicates().tolist())

s3.put_object(
    Bucket=bucket,
    Key="curated/offers/weekly_featured_offers.csv",
    Body=df_offers.to_csv(index=False).encode("utf-8"),
    ContentType="text/csv",
)

print(f"Saved {len(df_offers)} featured offers. Skipped {len(skipped)} leaflets.")

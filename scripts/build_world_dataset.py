"""
Costruisce data/fastfood_world.csv unendo più dataset di menu fast food.

Ogni fonte ha colonne, nomi e unità di misura diverse: per ognuna c'è una funzione
load_<fonte>() che la trasforma nello SCHEMA COMUNE definito qui sotto.
Alla fine le tabelle vengono messe una sotto l'altra con pd.concat.

Esecuzione (dalla cartella fastfood-notebook):
    .venv/bin/python scripts/build_world_dataset.py
"""

import re
from pathlib import Path

import numpy as np
import pandas as pd
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "fastfood_world.csv"

# Schema comune: tutte le fonti devono avere queste colonne, con queste unità
SCHEMA = [
    "chain", "country", "source", "item", "category",
    "serving_g",                       # peso della porzione in grammi (ml ≈ g per le bevande)
    "calories",                        # kcal per porzione
    "total_fat_g", "sat_fat_g", "trans_fat_g",
    "cholesterol_mg", "sodium_mg",
    "carbs_g", "fiber_g", "sugar_g", "protein_g",
]

ML_PER_FL_OZ = 29.5735

# Paesi da tenere nel dataset finale. Le funzioni per l'India restano nel file
# (load_mcdonalds_india, load_burgerking_india): basta aggiungere "India" qui per riusarle.
COUNTRIES = ["USA"]

# Nomi delle catene uniformati (ogni fonte li scrive a modo suo)
CHAIN_NAMES = {
    "mcdonalds": "McDonald's", "mcdonald’s": "McDonald's",
    "burger king": "Burger King", "kfc": "KFC", "taco bell": "Taco Bell",
    "wendy’s": "Wendy's", "pizza hut": "Pizza Hut", "subway": "Subway",
    "arbys": "Arby's", "sonic": "Sonic", "dairy queen": "Dairy Queen",
    "chick fil-a": "Chick-fil-A",
}

# Per evitare DUPLICATI tra fonti, ogni coppia (catena, paese) viene presa da UNA sola fonte.
# Esempio: il Big Mac americano compare in 3 file diversi; lo teniamo solo da mcdonalds_us.
SOURCE_FOR_US_CHAIN = {
    "McDonald's": "mcdonalds_us",          # fonte ufficiale con il peso delle porzioni
    "Burger King": "multichain_us",
    "KFC": "multichain_us",
    "Taco Bell": "multichain_us",
    "Wendy's": "multichain_us",
    "Pizza Hut": "multichain_us",
    "Subway": "tidytuesday_us",
    "Arby's": "tidytuesday_us",
    "Sonic": "tidytuesday_us",
    "Dairy Queen": "tidytuesday_us",
    "Chick-fil-A": "tidytuesday_us",
}


def to_number(series):
    """Converte testo in numero gestendo i casi sporchi trovati nei file.

    - spazi "invisibili" (\\xa0) o celle vuote -> NaN
    - "<1", "<5" -> metà del limite (0.5, 2.5): sappiamo solo che è sotto la soglia
    - "5.5 g" -> 5.5
    """
    s = series.astype(str).str.replace("\xa0", " ").str.strip()
    s = s.replace({"": np.nan, "nan": np.nan, "NA": np.nan})
    below = s.str.match(r"^<\s*\d+(\.\d+)?$", na=False)
    s = s.str.replace(r"[^\d.\-]", "", regex=True)          # tiene solo cifre, punto e segno
    values = pd.to_numeric(s, errors="coerce")
    values[below] = values[below] / 2
    return values


def serving_to_grams(text):
    """'4.8 oz (136 g)' -> 136, '168 g' -> 168, '150ML' -> 150, '16 fl oz cup' -> 473."""
    if pd.isna(text):
        return np.nan
    t = str(text).lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(g|ml)\b", t)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*fl oz", t)
    if m:
        return round(float(m.group(1)) * ML_PER_FL_OZ, 1)
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", t)          # solo un numero: grammi
    if m:
        return float(m.group(1))
    return np.nan


def clean_item(name):
    """Toglie simboli di marchio e spazi doppi: 'Big Mac®' -> 'Big Mac'."""
    name = re.sub(r"[®™‡†*]", "", str(name))
    return re.sub(r"\s+", " ", name).strip()


def finalize(df, chain, country, source):
    """Aggiunge le colonne mancanti e ordina tutto secondo lo SCHEMA comune."""
    if chain is not None:
        df["chain"] = chain
    df["country"] = country
    df["source"] = source
    for col in SCHEMA:
        if col not in df:
            df[col] = np.nan
    df["item"] = df["item"].map(clean_item)
    return df[SCHEMA]


# ------------------------------------------------------------------ fonti USA

def load_mcdonalds_us():
    raw = pd.read_csv(RAW / "mcdonalds_us.csv")
    df = pd.DataFrame({
        "item": raw["Item"],
        "category": raw["Category"],
        "serving_g": raw["Serving Size"].map(serving_to_grams),
        "calories": raw["Calories"],
        "total_fat_g": raw["Total Fat"],
        "sat_fat_g": raw["Saturated Fat"],
        "trans_fat_g": raw["Trans Fat"],
        "cholesterol_mg": raw["Cholesterol"],
        "sodium_mg": raw["Sodium"],
        "carbs_g": raw["Carbohydrates"],
        "fiber_g": raw["Dietary Fiber"],
        "sugar_g": raw["Sugars"],
        "protein_g": raw["Protein"],
    })
    return finalize(df, "McDonald's", "USA", "mcdonalds_us")


def load_multichain_us():
    raw = pd.read_csv(RAW / "multichain_us_v2.csv")
    raw.columns = [" ".join(str(c).split()) for c in raw.columns]   # toglie gli "a capo" nei nomi
    raw["Item"] = raw["Item"].fillna("").astype(str).str.strip()
    calories = to_number(raw["Calories"])

    # Le bibite sono spezzate su più righe: una riga "Sprite®‡" senza valori,
    # poi righe "16 fl oz", "20 fl oz"... senza nome. Ricomponiamo "Sprite 16 fl oz".
    is_size_only = raw["Item"].str.fullmatch(r"\d+(\.\d+)?\s*fl oz", case=False)
    parent = raw["Item"].where(calories.isna() & ~is_size_only).ffill()
    raw.loc[is_size_only, "Item"] = parent[is_size_only] + " " + raw.loc[is_size_only, "Item"]
    # Qui non c'è una colonna porzione: la ricaviamo dal nome quando c'è scritto "fl oz"
    serving_from_name = raw["Item"].where(raw["Item"].str.contains("fl oz", case=False)).map(serving_to_grams)

    df = pd.DataFrame({
        "chain": raw["Company"].str.strip().str.lower().map(CHAIN_NAMES),
        "item": raw["Item"],
        "serving_g": serving_from_name,
        "calories": calories,
        "total_fat_g": to_number(raw["Total Fat (g)"]),
        "sat_fat_g": to_number(raw["Saturated Fat (g)"]),
        "trans_fat_g": to_number(raw["Trans Fat (g)"]),
        "cholesterol_mg": to_number(raw["Cholesterol (mg)"]),
        "sodium_mg": to_number(raw["Sodium (mg)"]),
        "carbs_g": to_number(raw["Carbs (g)"]),
        "fiber_g": to_number(raw["Fiber (g)"]),
        "sugar_g": to_number(raw["Sugars (g)"]),
        "protein_g": to_number(raw["Protein (g)"]),
    })
    return finalize(df, None, "USA", "multichain_us")


def load_tidytuesday_us():
    raw = pd.read_csv(RAW / "tidytuesday_fastfood_us.csv", index_col=0)
    df = pd.DataFrame({
        "chain": raw["restaurant"].str.strip().str.lower().map(CHAIN_NAMES),
        "item": raw["item"],
        "calories": raw["calories"],
        "total_fat_g": raw["total_fat"],
        "sat_fat_g": raw["sat_fat"],
        "trans_fat_g": raw["trans_fat"],
        "cholesterol_mg": raw["cholesterol"],
        "sodium_mg": raw["sodium"],
        "carbs_g": raw["total_carb"],
        "fiber_g": raw["fiber"],
        "sugar_g": raw["sugar"],
        "protein_g": raw["protein"],
    })
    return finalize(df, None, "USA", "tidytuesday_us")


# ---------------------------------------------------------------- fonti India

def load_mcdonalds_india():
    raw = pd.read_csv(RAW / "mcdonalds_india.csv")
    df = pd.DataFrame({
        "item": raw["Menu Items"],
        "category": raw["Menu Category"],
        "serving_g": raw["Per Serve Size"].map(serving_to_grams),
        "calories": raw["Energy (kCal)"],
        "total_fat_g": raw["Total fat (g)"],
        "sat_fat_g": raw["Sat Fat (g)"],
        "trans_fat_g": raw["Trans fat (g)"],
        "cholesterol_mg": raw["Cholesterols (mg)"],
        "sodium_mg": raw["Sodium (mg)"],
        "carbs_g": raw["Total carbohydrate (g)"],
        "sugar_g": raw["Total Sugars (g)"],
        "protein_g": raw["Protein (g)"],
    })
    return finalize(df, "McDonald's", "India", "mcdonalds_india")


def load_burgerking_india():
    """Legge la tabella dal PDF ufficiale di Burger King India (dati di gennaio 2020).

    Ogni riga del testo è: numero, nome prodotto, porzione, poi 8 valori numerici
    (energia, carboidrati, zuccheri, grassi, grassi saturi, grassi trans, proteine, sodio in mg).
    """
    text = PdfReader(RAW / "burgerking_india_official.pdf").pages[0].extract_text()
    num = r"(\d+(?:\.\d+)?|NA)"
    row_re = re.compile(
        rf"^(\d+)\s+(.+?)\s+(\d+(?:\.\d+)?\s*(?:ML)?)\s+" + r"\s+".join([num] * 8) + r"\s*$",
        flags=re.IGNORECASE,
    )
    rows = [m.groups() for line in text.splitlines() if (m := row_re.match(line.strip()))]
    cols = ["n", "item", "serving", "calories", "carbs_g", "sugar_g", "total_fat_g",
            "sat_fat_g", "trans_fat_g", "protein_g", "sodium_mg"]
    df = pd.DataFrame(rows, columns=cols)
    df["serving_g"] = df["serving"].map(serving_to_grams)
    for col in cols[3:]:
        df[col] = to_number(df[col])
    return finalize(df, "Burger King", "India", "burgerking_india_pdf")


# ---------------------------------------------------------------------- unione

def main():
    us_sources = {
        "mcdonalds_us": load_mcdonalds_us(),
        "multichain_us": load_multichain_us(),
        "tidytuesday_us": load_tidytuesday_us(),
    }
    us_parts = []
    for chain, source in SOURCE_FOR_US_CHAIN.items():
        part = us_sources[source]
        us_parts.append(part[part["chain"] == chain])

    india_parts = [load_mcdonalds_india(), load_burgerking_india()] if "India" in COUNTRIES else []
    world = pd.concat(us_parts + india_parts, ignore_index=True)

    # Righe senza calorie (intestazioni di gruppo, righe vuote) non servono
    n0 = len(world)
    world = world.dropna(subset=["calories"])
    n1 = len(world)
    # Duplicati dentro la stessa fonte: stessa catena, stesso paese, stesso nome (ignorando maiuscole)
    key = world["item"].str.lower()
    world = world[~world.assign(_k=key).duplicated(["chain", "country", "_k"])]
    n2 = len(world)

    # Teniamo solo le catene presenti in TUTTI i Paesi, così i confronti sono alla pari.
    # Se in futuro si aggiunge una fonte (es. KFC India), la catena entra da sola.
    chains_per_country = world.groupby("country")["chain"].apply(set)
    common_chains = set.intersection(*chains_per_country)
    removed_chains = sorted(set(world["chain"]) - common_chains)
    world = world[world["chain"].isin(common_chains)]
    n3 = len(world)

    world = world.reset_index(drop=True)
    world.to_csv(OUT, index=False)

    print(f"Righe totali dopo concat: {n0}")
    print(f"  - senza calorie rimosse: {n0 - n1}")
    print(f"  - duplicati rimossi:     {n1 - n2}")
    print(f"  - catene non presenti in tutti i Paesi rimosse ({n2 - n3} righe): {removed_chains}")
    print(f"Righe finali: {n3}  ->  salvato in {OUT.relative_to(ROOT)}\n")
    print(world.groupby(["country", "chain", "source"]).size().to_string())


if __name__ == "__main__":
    main()

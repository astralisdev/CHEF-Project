"""
Genera world_fastfood_classifier.ipynb partendo da high_calorie_classifier.ipynb.

Le sezioni uguali vengono copiate dal notebook originale; quelle che cambiano
(dataset nuovo, controlli di qualità, domanda "quale catena è la più calorica?")
sono riscritte qui sotto.

Esecuzione (dalla cartella fastfood-notebook):
    .venv/bin/python scripts/make_world_notebook.py
"""

import copy
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "high_calorie_classifier.ipynb"
OUT = ROOT / "world_fastfood_classifier.ipynb"


def md(text):
    return nbformat.v4.new_markdown_cell(text.strip("\n"))


def code(text):
    return nbformat.v4.new_code_cell(text.strip("\n"))


# ----------------------------------------------------------------- celle nuove

INTRO = md(r'''
# 🍔 Fast food americani: quali prodotti sono ipercalorici e quale catena è la più calorica?

Questo progetto riprende `high_calorie_classifier.ipynb` ma con un **dataset più ampio**, costruito unendo più fonti sui fast food degli **Stati Uniti**.

**Domanda 1 (classificazione):** senza conoscere grassi, carboidrati e proteine, possiamo capire se un prodotto ha **almeno 600 kcal** guardando sodio, colesterolo, zuccheri, fibre, la catena e il nome del prodotto?

**Domanda 2 (analisi descrittiva):** quale catena di fast food americana ha **i piatti principali più calorici**? Confrontiamo solo hamburger, panini, wrap, pollo e piatti messicani, perché le fonti includono tipi di prodotto diversi (sezioni 12.1 e 12.3).

- **Dataset:** `data/fastfood_world.csv`, creato dallo script `scripts/build_world_dataset.py` (vedi sezione 2)
- **Modello:** `LogisticRegression` ottimizzata con `GridSearchCV`
- **Target:** `calories` → binarizzata in `is_high_calorie` (1 = almeno 600 kcal, 0 = meno di 600)

| Fonte (in `data/raw/`) | Catene | Note |
|---|---|---|
| `mcdonalds_us.csv` (Kaggle, McDonald's) | McDonald's | ha il peso della porzione |
| `multichain_us_v2.csv` (Kaggle, joebeachcapital) | Burger King, KFC, Taco Bell, Wendy's, Pizza Hut | molto "sporco": `<1`, spazi invisibili, bibite spezzate su più righe |
| `tidytuesday_fastfood_us.csv` (TidyTuesday 2018) | Subway, Arby's, Sonic, Dairy Queen, Chick-fil-A | il dataset del progetto precedente |

⚠️ **Solo USA.** Avevamo provato ad aggiungere India ed Europa, ma per gli altri Paesi non esistono dataset pubblici completi per le stesse catene. Lo script conserva le funzioni per l'India (`COUNTRIES` in cima al file), se in futuro si vuole riprovare.

⚠️ **Attenzione al leakage.** Come nel progetto precedente: *calorie ≈ 9·grassi + 4·carboidrati + 4·proteine*, quindi grassi, carboidrati e proteine non possono essere feature (sezione 6).
''')

LOAD_MD = md(r'''
## 2. Caricamento del dataset
Il dataset unito è già stato creato da `scripts/build_world_dataset.py`. Lo script fa tre cose:
1. **Schema comune.** Ogni fonte ha nomi di colonna diversi (`Energy (kCal)`, `Calories`, `calories`…): vengono tutte rinominate con gli stessi nomi, che contengono l'unità di misura (`sodium_mg`, `protein_g`…).
2. **Unità di misura.** Le porzioni scritte come `"4.8 oz (136 g)"`, `"150ML"` o `"16 fl oz"` diventano un numero in grammi (`serving_g`; per le bevande 1 ml ≈ 1 g).
3. **Niente duplicati tra fonti.** Il Big Mac compare in 3 file diversi: ogni catena viene presa da **una sola** fonte.

Se modifichi lo script, rigeneralo dal terminale di VS Code con:
```
.venv/bin/python scripts/build_world_dataset.py
```
''')

LOAD_CODE = code(r'''
DATA_PATH = "data/fastfood_world.csv"

df = pd.read_csv(DATA_PATH)

print(f"Forma iniziale del DataFrame: {df.shape}  ->  {df.shape[0]} righe, {df.shape[1]} colonne")
print("\nProdotti per Paese, catena e fonte:")
print(df.groupby(["country", "chain", "source"]).size().to_string())
display(df.head())
''')

MISSING_MD = md(r'''
## 3. Analisi dei valori mancanti
Calcoliamo la percentuale di valori mancanti per ogni colonna. Quando si uniscono più fonti, i mancanti **non sono casuali**: dipendono da quale fonte ha la colonna e quale no. Per questo li mostriamo anche **per fonte**.
''')

MISSING_CODE = code(r'''
missing_pct = df.isna().mean() * 100
missing_pct = missing_pct[missing_pct > 0].sort_values(ascending=False)

if missing_pct.empty:
    print("Nessuna colonna contiene valori mancanti.")
else:
    print("Percentuale di valori mancanti per colonna:")
    print(missing_pct.round(2).to_string())

print("\nPercentuale di mancanti per fonte (100 = la fonte non ha proprio quella colonna):")
display((df[missing_pct.index].isna().groupby(df["source"]).mean() * 100).round(0))
''')

TARGET_MD = md(r'''
## 4. Definizione del target e pulizia iniziale
Prima di tutto un **controllo di coerenza**: i dati arrivano da fonti diverse e alcuni valori sono impossibili. Due regole semplici:
- i grassi **saturi** o **trans** non possono superare i grassi **totali** (sono una parte del totale);
- un prodotto con meno di 100 kcal e più di 1000 mg di sodio è sospetto (per esempio un caffè con più sodio di un panino).

I valori che violano le regole diventano `NaN` (mancanti) invece di essere cancellati: il resto della riga è ancora valido.

Poi binarizziamo il target:
- `is_high_calorie = 1` se `calories >= 600`: il prodotto da solo copre quasi un terzo del fabbisogno giornaliero di un adulto, che è di circa 2000 kcal;
- `is_high_calorie = 0` altrimenti.
''')

TARGET_CODE = code(r'''
TARGET_ORIGINAL = "calories"
TARGET = "is_high_calorie"
CALORIE_THRESHOLD = 600

# 1) Righe senza valore nel target originale
df = df.dropna(subset=[TARGET_ORIGINAL])

# 2) Controlli di coerenza
for part in ["sat_fat_g", "trans_fat_g"]:
    bad = df[part] > df["total_fat_g"]
    if bad.any():
        print(f"{part} > total_fat_g in {bad.sum()} prodotti:")
        display(df.loc[bad, ["chain", "country", "item", "total_fat_g", part]])
    df.loc[bad, part] = np.nan

bad_sodium = (df["calories"] < 100) & (df["sodium_mg"] > 1000)
if bad_sodium.any():
    print(f"Sodio sospetto in {bad_sodium.sum()} prodotti:")
    display(df.loc[bad_sodium, ["chain", "country", "item", "calories", "sodium_mg"]])
df.loc[bad_sodium, "sodium_mg"] = np.nan

# 3) Binarizzazione
df[TARGET] = (df[TARGET_ORIGINAL] >= CALORIE_THRESHOLD).astype(int)

# 4) Distribuzione del target
target_counts = df[TARGET].value_counts().sort_index()
target_pct = df[TARGET].value_counts(normalize=True).sort_index() * 100

print("\nDistribuzione del target (valori assoluti):")
print(target_counts.to_string())
print("\nDistribuzione del target (percentuale):")
print(target_pct.round(2).astype(str).add(" %").to_string())
''')

FEATURES_MD = md(r'''
## 5. Creazione di features e preprocessing robusto
1. **Colonne testuali che in realtà contengono numeri.** Con un'espressione regolare cerchiamo colonne di testo con numeri scritti all'italiana (es. `"1.234,56"`) e le convertiamo in `float`. Qui non troverà nulla (la pulizia l'ha già fatta lo script), ma il codice resta riutilizzabile su altri dataset.
2. **Età delle colonne temporali.** Se ci fossero date o anni ne calcoleremmo l'età. Qui non ce ne sono.
3. **Nuove feature dal nome del prodotto.** Il nome `item` ha troppi valori diversi per usarlo così com'è, ma alcune **parole chiave** sono informazioni legittime: le legge anche un cliente sul menu. Creiamo 5 colonne 0/1:
   - `is_big`: il nome contiene "double", "triple", "big", "large", "king"… (porzione grande);
   - `has_bacon`: contiene "bacon";
   - `is_chicken`: contiene "chicken";
   - `is_salad`: contiene "salad";
   - `is_drink`: è una bevanda ("shake", "coffee", "pepsi", "fl oz"…). Le bibite hanno quasi sempre poche calorie, quindi è un'informazione utile al modello.
''')

KEYWORDS_OLD = '''    "is_salad": r"\\bsalad\\b",
}'''
KEYWORDS_NEW = '''    "is_salad": r"\\bsalad\\b",
    "is_drink": r"\\b(?:shake|coffee|tea|latte|cappuccino|americano|mocha|frapp[eé]|smoothie|soda|coke|"
                r"sprite|pepsi|mirinda|fanta|7 up|mountain dew|lemonade|juice|milk|float|fizz|"
                r"root beer|pepper|water|fl oz|ml)\\b",
}'''
SELECTION_MD = md(r'''
## 6. Selezione delle feature e rimozione di leakage / cardinalità
Prima **dimostriamo** il leakage: se applichiamo soltanto la formula *9·grassi + 4·carboidrati + 4·proteine* e la soglia di 600 kcal, quanti prodotti classifichiamo correttamente, senza nessun modello?

Poi eliminiamo:

| Colonna | Motivo |
|---|---|
| `is_high_calorie`, `calories` | Target e colonna da cui deriva (*target leakage*) |
| `total_fat_g`, `carbs_g`, `protein_g` | Sono i "mattoni" con cui si calcolano le calorie: leakage tramite formula |
| `item` | Altissima cardinalità. Le informazioni utili le abbiamo estratte nella sezione 5 |
| `source` | Ripete l'informazione già presente in `chain` (ogni catena ha una sola fonte) |
| Colonne con oltre il 40% di valori mancanti | Imputare quasi metà dei valori con la mediana inventerebbe troppi dati (qui: `serving_g` e `category`) |
| Colonne costanti | Un solo valore per tutte le righe: nessuna informazione (qui: `country`, sempre "USA") |

`chain` è una **feature legittima** e la trasformiamo con il One-Hot Encoding: il cliente sa in quale fast food sta mangiando.

⚠️ `serving_g` sarebbe una feature utilissima (un prodotto più pesante ha più calorie), ma manca in più della metà delle righe: solo la fonte di McDonald's riporta il peso di tutti i prodotti.
''')

SELECTION_CODE = code(r'''
# --- Dimostrazione del leakage ---
formula_kcal = 9 * df["total_fat_g"] + 4 * df["carbs_g"] + 4 * df["protein_g"]
valid = formula_kcal.notna()
formula_accuracy = ((formula_kcal[valid] >= CALORIE_THRESHOLD) == (df.loc[valid, TARGET] == 1)).mean()
print(f"Correlazione formula / calorie reali: {np.corrcoef(formula_kcal[valid], df.loc[valid, TARGET_ORIGINAL])[0, 1]:.3f}")
print(f"Accuracy della sola formula (nessun Machine Learning!): {formula_accuracy:.1%}")
print("-> Tenere queste colonne renderebbe il problema banale: le eliminiamo.\n")

# --- Lista delle colonne da eliminare ---
MAX_MISSING_PCT = 40
cols_to_drop = [
    TARGET, TARGET_ORIGINAL,                    # target e colonna da cui deriva
    "total_fat_g", "carbs_g", "protein_g",      # leakage tramite formula delle calorie
    "item",                                     # altissima cardinalità
    "source",                                   # informazione ripetuta
]
high_missing_cols = missing_pct[missing_pct > MAX_MISSING_PCT].index.tolist()
constant_cols = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]
print(f"Colonne con più del {MAX_MISSING_PCT}% di mancanti: {high_missing_cols}")
print(f"Colonne costanti: {constant_cols}")

cols_to_drop += high_missing_cols + constant_cols
cols_to_drop = [c for c in dict.fromkeys(cols_to_drop) if c in df.columns]   # niente doppioni
print(f"Colonne eliminate: {cols_to_drop}")

y = df[TARGET]
X = df.drop(columns=cols_to_drop)

num_cols = X.select_dtypes(include="number").columns.tolist()
cat_cols = X.select_dtypes(exclude="number").columns.tolist()
print(f"\nColonne numeriche ({len(num_cols)}): {num_cols}")
print(f"Colonne categoriche ({len(cat_cols)}): {cat_cols}")

# Imputazione dei valori nulli
X[num_cols] = X[num_cols].fillna(X[num_cols].median())
X[cat_cols] = X[cat_cols].fillna("Unknown")

# One-Hot Encoding: drop_first=True elimina la prima categoria in ordine alfabetico
# (catena: Arby's), che diventa il "riferimento"
X = pd.get_dummies(X, columns=cat_cols, drop_first=True, dtype=int)

print(f"\nForma finale della matrice delle feature X: {X.shape}")
print(f"Colonne di X: {X.columns.tolist()}")
''')

BOXPLOT_MD = md(r'''
## 10. Boxplot per categoria
Confrontiamo la feature principale tra le **11 catene**: alcune hanno prodotti molto più "salati" o "grassi" di altre? Usiamo `tick_labels` invece del vecchio `labels`, che è deprecato nelle versioni recenti di Matplotlib.
''')

Q2_MD = md(r'''
## 12. Performance mediana per gruppo — Domanda 2: quale fast food ha i cibi più calorici?

### 12.1 Attenzione: un confondente nascosto
Le fonti **non contengono gli stessi tipi di prodotto**. TidyTuesday (Sonic, Arby's, Dairy Queen, Subway, Chick-fil-A) riporta **solo piatti**; le altre fonti riportano **tutto il menu**, comprese bibite e salse da 0-100 kcal. Confrontando le catene così come sono, misureremmo in parte la **fonte** e non la **catena**: è una *variabile confondente*.

**Correzione:** confrontiamo solo i **cibi**, togliendo
- le **bevande** (`is_drink`, creata nella sezione 5);
- i **condimenti** venduti da soli (bustine di salsa, dressing, crostini, marmellata…): non sono un piatto, ma un'aggiunta.

I **dessert** restano: sono cibo che si ordina come prodotto a sé.
''')

Q2_CONFOUND = code(r'''
# Quanti prodotti "non cibo" ha ogni catena? (dipende dalla fonte!)
CONDIMENT_RE = (r"\b(?:packet|dipping sauce|sauce cup|dressing|vinaigrette|croutons|syrup|jam|jelly)\b"
                r"|^(?:ketchup|s’awesome sauce)$")
df_eda["is_condiment"] = (df_eda["item"].str.contains(CONDIMENT_RE, case=False, regex=True)
                          & ~df_eda["item"].str.contains(r"\bsalad\b", case=False)      # "Salad – no dressing" è un piatto
                          & (df_eda["is_drink"] == 0)).astype(int)

confound = df_eda.groupby("chain").agg(
    fonte=("source", "first"),
    prodotti=(TARGET_ORIGINAL, "size"),
    quota_bevande=("is_drink", "mean"),
    quota_condimenti=("is_condiment", "mean"),
    kcal_mediane_tutto=(TARGET_ORIGINAL, "median"),
).sort_values("kcal_mediane_tutto", ascending=False)
display(confound.round(2))

# Teniamo solo i cibi
df_food = df_eda[(df_eda["is_drink"] == 0) & (df_eda["is_condiment"] == 0)]
print(f"Prodotti totali: {len(df_eda)}  ->  solo cibi: {len(df_food)} "
      f"(tolte {int(df_eda['is_drink'].sum())} bevande e {int(df_eda['is_condiment'].sum())} condimenti)")
''')

Q2_MEASURES_MD = md(r'''
### 12.2 Tre misure di "più calorico" (solo cibi)
"Il più calorico" si può misurare in modi diversi, e ognuno risponde a una domanda leggermente diversa:

| Misura | Domanda a cui risponde | Punto debole |
|---|---|---|
| **Calorie mediane per cibo** | "Se ordino un piatto a caso, quante kcal mi aspetto?" | Dipende ancora da *quali* piatti ci sono (es. tanti contorni piccoli) |
| **% di cibi ≥ 600 kcal** | "Quanto è facile ordinare qualcosa di ipercalorico?" | Dipende dalla soglia scelta |
| **Calorie medie per cibo** | "In media, quante kcal ha un piatto del menu?" | Pochi prodotti enormi (menu "famiglia") la alzano molto |

Mettere a confronto **mediana** e **media** è istruttivo: se la media è molto più alta della mediana, la catena ha pochi prodotti "enormi" (es. 8 pezzi di pollo fritto, oltre 3600 kcal) che spostano la media verso l'alto.

Non usiamo le **kcal per 100 g**: il peso della porzione c'è solo per McDonald's, quindi non si potrebbero confrontare le catene.

Le calorie qui le usiamo solo per **esplorare** i dati: nel modello non entrano, perché sono il target.
''')

Q2_TABLE = code(r'''
GROUP_COL = "chain"
summary = df_food.groupby(GROUP_COL).agg(
    cibi=(TARGET_ORIGINAL, "size"),
    kcal_mediane=(TARGET_ORIGINAL, "median"),
    kcal_medie=(TARGET_ORIGINAL, "mean"),
    quota_ipercalorici=(TARGET, "mean"),
).sort_values("kcal_mediane", ascending=False)

display(summary.round({"kcal_mediane": 0, "kcal_medie": 0, "quota_ipercalorici": 2}))

# Come cambia la classifica rispetto a "tutti i prodotti"?
ranking = pd.DataFrame({
    "posizione_tutti_i_prodotti": confound["kcal_mediane_tutto"].rank(ascending=False, method="min").astype(int),
    "posizione_solo_cibi": summary["kcal_mediane"].rank(ascending=False, method="min").astype(int),
}).sort_values("posizione_solo_cibi")
display(ranking)
''')

Q2_CHARTS = code(r'''
fig, axes = plt.subplots(1, 3, figsize=(18, 6), sharey=False)

# 1) Calorie mediane per prodotto
s = summary["kcal_mediane"].sort_values()
axes[0].barh(s.index, s.values, color=[HIGH_COLOR if v >= CALORIE_THRESHOLD else LOW_COLOR for v in s.values])
axes[0].axvline(CALORIE_THRESHOLD, color="black", linestyle="--", label=f"Soglia {CALORIE_THRESHOLD} kcal")
axes[0].set_title("Calorie mediane per cibo")
axes[0].set_xlabel("kcal")
axes[0].legend()

# 2) Quota di prodotti ipercalorici
s = (summary["quota_ipercalorici"] * 100).sort_values()
axes[1].barh(s.index, s.values, color=HIGH_COLOR)
axes[1].set_title(f"% di cibi ≥ {CALORIE_THRESHOLD} kcal")
axes[1].set_xlabel("%")

# 3) Calorie medie per prodotto
s = summary["kcal_medie"].sort_values()
axes[2].barh(s.index, s.values, color="#1f77b4")
axes[2].set_title("Calorie medie per cibo")
axes[2].set_xlabel("kcal")

plt.suptitle("Quale fast food ha i cibi più calorici? Tre misure diverse (bevande e condimenti esclusi)", fontsize=14)
plt.tight_layout()
plt.show()
''')

Q2_MAIN_MD = md(r'''
### 12.3 Solo piatti principali
Togliere bevande e condimenti non basta: le fonti TidyTuesday contengono **quasi solo piatti principali**, mentre le altre includono anche contorni e dessert piccoli (patatine, coni gelato, biscotti…) che abbassano la mediana. È come confrontare l'altezza dei soli titolari di una squadra con quella di tutta la rosa di un'altra.

Per un confronto alla pari teniamo solo i **piatti principali**, riconosciuti dal nome con due liste di parole chiave:
- **un prodotto è un piatto** se contiene una parola come *burger, sandwich, wrap, chicken, taco, burrito…*;
- **ma non lo è** se contiene anche una parola di contorni, dessert, bevande o colazione (*fries, salad, sundae, shake, biscuit…*). Per esempio "Chicken Salad" contiene "chicken" ma è un'insalata.

Tre scelte, da tenere a mente nelle conclusioni:
1. **Pizza Hut è esclusa:** i suoi prodotti sono **una fetta** di pizza, non un piatto intero, quindi non è confrontabile.
2. **La colazione è esclusa:** le fonti TidyTuesday non la contengono, quindi includerla ricreerebbe lo stesso confondente.
3. **Il Footlong di Subway resta:** è grande il doppio del 6", ma è un piatto che si ordina davvero così.

Le parole chiave non sono perfette: qualche prodotto può finire nel gruppo sbagliato. Per questo stampiamo un campione di piatti riconosciuti, da controllare a occhio.
''')

Q2_MAIN = code(r'''
MAIN_DISH_RE = (r"\b(?:burgers?|cheeseburgers?|whopper|big mac|quarter pounder|mcchicken|mcdouble|big king|baconator|"
                r"sandwich|sub|footlong|6\"|wrap|melt|club|sliders?|"
                r"chicken|tenders?|strips?|nuggets?|wings?|"
                r"tacos?|burritos?|quesadilla|chalupa|gordita|crunchwrap|nachos|pizza)\b")
NOT_MAIN_RE = (r"\b(?:fries|tots|onion rings|hash browns?|cole ?slaw|mashed|corn|apple slices|side|"   # contorni
               r"cookie|cone|sundae|pie|parfait|mcflurry|blizzard|"                                   # dessert
               r"salad|soup|sauce|dressing|packet|"                                                   # insalate e salse
               r"breakfast|biscuit|mcmuffin|mcgriddles?|croissan.?wich|egg|pancakes?|oatmeal|bagel)\b") # colazione
EXCLUDED_CHAINS = ["Pizza Hut"]      # prodotti misurati a fetta

is_main = (df_food["item"].str.contains(MAIN_DISH_RE, case=False, regex=True)
           & ~df_food["item"].str.contains(NOT_MAIN_RE, case=False, regex=True)
           & ~df_food["chain"].isin(EXCLUDED_CHAINS))
df_main = df_food[is_main]
print(f"Cibi: {len(df_food)}  ->  piatti principali: {len(df_main)} (Pizza Hut esclusa)\n")

print("Campione di piatti riconosciuti (controllo a occhio):")
print(df_main.sample(10, random_state=RANDOM_STATE)[["chain", "item", TARGET_ORIGINAL]].to_string(index=False))

summary_main = df_main.groupby("chain").agg(
    piatti=(TARGET_ORIGINAL, "size"),
    kcal_mediane=(TARGET_ORIGINAL, "median"),
    kcal_medie=(TARGET_ORIGINAL, "mean"),
    quota_ipercalorici=(TARGET, "mean"),
).sort_values("kcal_mediane", ascending=False)
summary_main["fonte"] = df_main.groupby("chain")["source"].first()
display(summary_main.round({"kcal_mediane": 0, "kcal_medie": 0, "quota_ipercalorici": 2}))

# Grafico: le barre sono colorate per FONTE, per vedere se le fonti sono ancora "separate" in classifica
SOURCE_COLORS = {"tidytuesday_us": "#d62728", "multichain_us": "#1f77b4", "mcdonalds_us": "#ff7f0e"}
s = summary_main.sort_values("kcal_mediane")
plt.figure(figsize=(10, 6))
plt.barh(s.index, s["kcal_mediane"], color=s["fonte"].map(SOURCE_COLORS))
plt.axvline(CALORIE_THRESHOLD, color="black", linestyle="--")
# voci della legenda costruite a mano: un rettangolo colorato per ogni fonte
from matplotlib.patches import Patch
plt.legend(handles=[Patch(color=c, label=n) for n, c in SOURCE_COLORS.items()], title="Fonte")
plt.title("Calorie mediane dei piatti principali (colore = fonte del dato)")
plt.xlabel("kcal")
plt.tight_layout()
plt.show()
''')

Q2_ANSWER = code(r'''
by_median = summary_main["kcal_mediane"].idxmax()
by_share = summary_main["quota_ipercalorici"].idxmax()
by_mean = summary_main["kcal_medie"].idxmax()
food_winner = summary["kcal_mediane"].idxmax()

print("=" * 72)
print("RISPOSTA ALLA DOMANDA 2 (piatti principali, sezione 12.3)")
print("=" * 72)
print(f"- Calorie mediane per piatto:    {by_median} ({summary_main.loc[by_median, 'kcal_mediane']:.0f} kcal)")
print(f"- Quota di piatti ≥ {CALORIE_THRESHOLD} kcal:     {by_share} ({summary_main.loc[by_share, 'quota_ipercalorici']:.0%})")
print(f"- Calorie medie per piatto:      {by_mean} ({summary_main.loc[by_mean, 'kcal_medie']:.0f} kcal)")
if len({by_median, by_share, by_mean}) > 1:
    print("\n-> Le misure NON sono d'accordo: la risposta dipende da cosa intendiamo con 'più calorico'.")
else:
    print("\n-> Tutte e tre le misure indicano la stessa catena.")

if food_winner != by_median:
    print(f"\n-> Con tutti i cibi (12.2) vinceva {food_winner}, con i soli piatti principali vince {by_median}:")
    print("   il risultato dipende da quali prodotti confrontiamo, quindi va letto con cautela.")
else:
    print(f"\n-> {by_median} vince sia con tutti i cibi sia con i soli piatti principali: il risultato è robusto.")
''')

BOXPLOT_CATEGORY_OLD = 'CATEGORY_COL = "restaurant"'
BOXPLOT_CATEGORY_NEW = 'CATEGORY_COL = "chain"'

COEF_MD = md(r'''
## 19. Visualizzazione del modello e spiegabilità (grafico)
La regressione logistica è un **modello lineare**, quindi la spieghiamo con i suoi **coefficienti**. Le feature sono standardizzate, quindi ogni coefficiente indica di quanto cambia $z$ quando la feature aumenta di **una deviazione standard**:
- **positivo** (rosso): la feature spinge verso "ipercalorico";
- **negativo** (verde): spinge verso "non ipercalorico";
- **zero**: la feature è stata scartata dalla penalità L1, se è stata scelta quella.

Le colonne `chain_…` vanno lette **rispetto alla catena di riferimento** eliminata da `drop_first`, cioè Arby's (per esempio `chain_KFC` dice quanto KFC si discosta da Arby's).
''')

CONCLUSION_EXTRA = r'''

print("\n" + "=" * 72)
print("DOMANDA 2 – catena con i piatti più calorici (vedi sezione 12.3)")
print("=" * 72)
print(f"Per calorie mediane: {by_median}; per quota di ipercalorici: {by_share}; per calorie medie: {by_mean}.")
print(f"(Con tutti i cibi, bevande e condimenti esclusi, vinceva {food_winner}.)")
print("Confronto fatto sui soli piatti principali: le fonti includono tipi di prodotto diversi")
print("(TidyTuesday ha quasi solo piatti principali). Pizza Hut è esclusa perché misurata a fetta.")
print("Ricorda: i dati coprono solo gli USA e menu raccolti in anni diversi (circa 2017-2020).")'''


# ------------------------------------------- sezioni aggiunte (richieste prof)

DICT_MD = md(r'''
### 2.1 Descrizione del dataset: campioni, variabili e tipi
Prima di qualsiasi analisi descriviamo il dataset: **quanti campioni** (righe = prodotti) e **quali variabili** (colonne), con il loro **tipo**.

Distinguiamo due "tipi" diversi:
- il **tipo Python/pandas** (`float64`, `object`…), cioè come il dato è salvato in memoria;
- il **tipo statistico**, cioè che cosa rappresenta e quali operazioni hanno senso:
  - **numerica continua**: un numero misurato su una scala (es. `sodium_mg`); ha senso calcolare media, mediana, deviazione standard;
  - **categorica nominale**: un'etichetta senza ordine (es. `chain`); si possono solo contare le frequenze. Per usarla in un modello serve il *One-Hot Encoding* (sezione 6);
  - **binaria**: un caso particolare di categorica con due soli valori, 0/1 (es. il target `is_high_calorie`, creato nella sezione 4);
  - **testo libero**: il nome del prodotto (`item`), quasi diverso per ogni riga.

La colonna **ruolo** anticipa che cosa ne faremo nel modello (le motivazioni sono nella sezione 6).
''')

DICT_CODE = code(r'''
# Per ogni colonna: tipo statistico, unità di misura, ruolo nel modello, descrizione
VARIABLE_INFO = {
    "chain":          ("categorica nominale", "–",    "feature (One-Hot)",           "catena di fast food"),
    "country":        ("categorica nominale", "–",    "eliminata: costante",         "Paese (sempre USA)"),
    "source":         ("categorica nominale", "–",    "eliminata: ripete chain",     "file da cui proviene la riga"),
    "item":           ("testo libero",        "–",    "usata per 5 parole chiave",   "nome del prodotto"),
    "category":       ("categorica nominale", "–",    "eliminata: >40% mancanti",    "categoria del menu"),
    "serving_g":      ("numerica continua",   "g",    "eliminata: >40% mancanti",    "peso della porzione"),
    "calories":       ("numerica continua",   "kcal", "origine del TARGET",          "energia del prodotto"),
    "total_fat_g":    ("numerica continua",   "g",    "eliminata: leakage",          "grassi totali"),
    "sat_fat_g":      ("numerica continua",   "g",    "feature",                     "grassi saturi"),
    "trans_fat_g":    ("numerica continua",   "g",    "feature",                     "grassi trans"),
    "cholesterol_mg": ("numerica continua",   "mg",   "feature",                     "colesterolo"),
    "sodium_mg":      ("numerica continua",   "mg",   "feature",                     "sodio"),
    "carbs_g":        ("numerica continua",   "g",    "eliminata: leakage",          "carboidrati"),
    "fiber_g":        ("numerica continua",   "g",    "feature",                     "fibre"),
    "sugar_g":        ("numerica continua",   "g",    "feature",                     "zuccheri"),
    "protein_g":      ("numerica continua",   "g",    "eliminata: leakage",          "proteine"),
}

variables = pd.DataFrame(VARIABLE_INFO, index=["tipo_statistico", "unità", "ruolo", "descrizione"]).T
variables.insert(0, "tipo_pandas", df.dtypes.astype(str))
variables["non_nulli"] = df.notna().sum()
variables["valori_distinti"] = df.nunique()

print(f"Numero di campioni (prodotti): {df.shape[0]}")
print(f"Numero di variabili (colonne): {df.shape[1]}")
print("\nVariabili per tipo statistico:")
print(variables["tipo_statistico"].value_counts().to_string())
display(variables)

print("Statistiche descrittive delle variabili numeriche (prima della pulizia):")
display(df.describe().T.round(1))
''')

BYCLASS_MD = md(r'''
### 9.1 Ogni variabile rispetto al target
Ora confrontiamo **tutte** le feature nutrizionali con l'outcome: per ognuna disegniamo due **boxplot**, uno per i prodotti sotto i 600 kcal (verde) e uno per quelli ipercalorici (rosso).

**Come si legge un boxplot:** la linea al centro della scatola è la **mediana**; la scatola va dal 1° al 3° quartile (contiene il 50% centrale dei prodotti); i "baffi" arrivano fino ai valori ancora normali. Gli outlier sono nascosti (`showfliers=False`) per non schiacciare il grafico.

**Cosa cerchiamo:** se le due scatole sono **ben separate**, quella variabile da sola distingue già le due classi; se si **sovrappongono**, la variabile da sola aiuta poco.

Per le 5 feature **binarie** (parole chiave nel nome) il boxplot non ha senso, perché valgono solo 0 o 1: confrontiamo invece la **percentuale di prodotti ipercalorici** quando la parola è presente e quando è assente.
''')

BYCLASS_CODE = code(r'''
NUTRIENTS = ["sat_fat_g", "trans_fat_g", "cholesterol_mg", "sodium_mg", "fiber_g", "sugar_g"]

fig, axes = plt.subplots(2, 3, figsize=(16, 9))
for ax, col in zip(axes.flat, NUTRIENTS):
    data = [df_eda.loc[df_eda[TARGET] == k, col].dropna() for k in (0, 1)]
    bp = ax.boxplot(data, tick_labels=class_labels, showfliers=False, patch_artist=True, widths=0.55)
    for patch, color in zip(bp["boxes"], [LOW_COLOR, HIGH_COLOR]):
        patch.set_facecolor(color)
        patch.set_alpha(0.55)
    for median in bp["medians"]:
        median.set_color("black")
    ax.set_title(f"{col}  (mediane: {data[0].median():g} vs {data[1].median():g})")
    ax.set_ylabel(col)
plt.suptitle("Feature nutrizionali rispetto al target (outlier nascosti)", fontsize=15)
plt.tight_layout()
plt.show()

# Tabella riassuntiva: mediana di ogni nutriente nelle due classi
medians_by_class = df_eda.groupby(TARGET)[NUTRIENTS].median().T
medians_by_class.columns = class_labels
medians_by_class["rapporto (≥600 / <600)"] = (medians_by_class[class_labels[1]]
                                              / medians_by_class[class_labels[0]].replace(0, np.nan))
display(medians_by_class.round(2))

# Feature binarie: % di ipercalorici con e senza la parola chiave
FLAGS = ["is_big", "has_bacon", "is_chicken", "is_salad", "is_drink"]
flag_share = pd.DataFrame({
    "parola assente (0)": [df_eda.loc[df_eda[f] == 0, TARGET].mean() * 100 for f in FLAGS],
    "parola presente (1)": [df_eda.loc[df_eda[f] == 1, TARGET].mean() * 100 for f in FLAGS],
}, index=FLAGS)

print("% di prodotti ipercalorici con e senza la parola chiave:")
display(flag_share.round(1))

ax = flag_share.plot.bar(figsize=(11, 5), color=["#9e9e9e", HIGH_COLOR], rot=0)
ax.axhline(df_eda[TARGET].mean() * 100, color="black", linestyle="--", linewidth=1, label="media generale")
for container in ax.containers:
    ax.bar_label(container, fmt="%.0f%%", fontsize=9)
ax.set_title("% di prodotti ipercalorici con e senza la parola chiave nel nome")
ax.set_ylabel("% di prodotti ≥ 600 kcal")
ax.legend()
plt.tight_layout()
plt.show()
''')

BYCLASS_NOTE = md(r'''
**Lettura dei grafici.** Grassi saturi, sodio e colesterolo hanno scatole quasi separate: le mediane dei prodotti ipercalorici sono 4-6 volte più alte. Sono le variabili più informative. Anche le fibre separano abbastanza (mediana 3 g contro 1 g). Gli zuccheri invece separano poco da soli (9 g contro 6 g), perché tanti prodotti molto zuccherati sono "leggeri" (bibite, coni gelato). Tra le parole chiave, `is_big` e `has_bacon` alzano la quota di ipercalorici, mentre `is_drink` la abbassa quasi a zero. Nella sezione 20.1 verifichiamo queste impressioni con dei **test statistici**.
''')

NORM_MD = md(r'''
### 14.1 Serve normalizzare le variabili?
Prima di addestrare il modello controlliamo se le feature hanno **la stessa scala**. Guardiamo minimo, mediana, massimo e deviazione standard delle feature numeriche continue, calcolati **solo sul train set** (il validation e il test devono restare "mai visti").
''')

NORM_CODE = code(r'''
# Separiamo le feature 0/1 (parole chiave e One-Hot delle catene) da quelle continue
binary_cols = [c for c in X_train.columns if set(X_train[c].unique()) <= {0, 1}]
continuous_cols = [c for c in X_train.columns if c not in binary_cols]

scale_table = X_train[continuous_cols].agg(["min", "median", "max", "std"]).T
scale_table["intervallo (max - min)"] = scale_table["max"] - scale_table["min"]
display(scale_table.round(2))

largest, smallest = scale_table["std"].idxmax(), scale_table["std"].idxmin()
ratio = scale_table.loc[largest, "std"] / scale_table.loc[smallest, "std"]
print(f"La deviazione standard di '{largest}' ({scale_table.loc[largest, 'std']:.0f}) è circa {ratio:.0f} volte "
      f"quella di '{smallest}' ({scale_table.loc[smallest, 'std']:.2f}).")
print(f"Feature binarie (0/1): {len(binary_cols)}  |  feature continue: {len(continuous_cols)}")

# Prima e dopo la standardizzazione (scaler di prova, adattato solo sul train)
standardized = pd.DataFrame(StandardScaler().fit_transform(X_train[continuous_cols]), columns=continuous_cols)

fig, axes = plt.subplots(1, 2, figsize=(16, 5.5))
axes[0].boxplot([X_train[c] for c in continuous_cols], tick_labels=continuous_cols, orientation="horizontal", showfliers=False)
axes[0].set_title("Prima: scale originali (mg e g sullo stesso asse)")
axes[0].set_xlabel("valore originale")
axes[1].boxplot([standardized[c] for c in continuous_cols], tick_labels=continuous_cols, orientation="horizontal", showfliers=False)
axes[1].set_title("Dopo StandardScaler: media 0, deviazione standard 1")
axes[1].set_xlabel("valore standardizzato (z-score)")
plt.tight_layout()
plt.show()
''')

NORM_NOTE = md(r'''
**Conclusione: sì, serve normalizzare.** Il sodio si misura in centinaia o migliaia di mg, i grassi trans in decimi di grammo: nel grafico di sinistra quasi tutte le feature sono "schiacciate" contro lo zero. Per la regressione logistica questo è un problema per tre motivi:
1. la **regolarizzazione** (parametro `C`) penalizza la grandezza dei coefficienti: senza scalare, penalizzerebbe di più le feature misurate con numeri piccoli, solo per l'unità di misura;
2. l'**ottimizzazione** (solver `saga`) converge più lentamente se le scale sono molto diverse;
3. i **coefficienti** non sarebbero confrontabili tra loro (1 mg di sodio non "vale" quanto 1 g di grassi).

**Perché `StandardScaler` e non `MinMaxScaler`?** Il Min-Max porta tutto tra 0 e 1 usando minimo e massimo, quindi un solo prodotto enorme (es. un menu famiglia) schiaccerebbe tutti gli altri valori vicino a 0. La standardizzazione usa media e deviazione standard, ed è meno sensibile a pochi valori estremi.

**Nota:** nella sezione 15 standardizziamo anche le colonne 0/1, così **tutti** i coefficienti si leggono allo stesso modo ("effetto di +1 deviazione standard"). Un modello ad albero (es. Random Forest) invece non avrebbe bisogno di normalizzare, perché confronta ogni feature con una soglia, una alla volta.
''')

SIZE_MD = md(r'''
### 18.1 Il dataset è abbastanza grande? Curva di apprendimento e incertezza
1324 prodotti possono sembrare pochi. Per capire se **più dati** migliorerebbero il modello disegniamo una **curva di apprendimento**: addestriamo lo stesso modello (stessi iperparametri) su porzioni crescenti del train+validation e misuriamo la performance con una cross-validation a 5 fold.
- se la curva di validazione **sale ancora** alla fine, più dati aiuterebbero;
- se è **piatta** e vicina a quella di training, il modello ha già imparato quasi tutto quello che può dai dati.

Poi stimiamo l'**incertezza** delle metriche sul test set con il **bootstrap**: ricampioniamo con reinserimento i 265 prodotti del test 1000 volte e guardiamo come variano accuracy, recall e AUC. Ne ricaviamo un **intervallo di confidenza al 95%**.
''')

SIZE_CODE = code(r'''
from sklearn.base import clone
from sklearn.model_selection import learning_curve, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.metrics import recall_score, roc_auc_score

# Pipeline: lo scaler viene ri-adattato dentro ogni fold (niente informazioni dal fold di validazione)
pipe = make_pipeline(StandardScaler(), clone(best_model))   # clone = stesso modello e iperparametri, non addestrato
sizes, train_scores, val_scores = learning_curve(
    pipe, X_temp, y_temp, train_sizes=np.linspace(0.1, 1.0, 8),
    cv=StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE), scoring="roc_auc", n_jobs=-1,
)

plt.figure(figsize=(10, 5.5))
for scores, color, label in [(train_scores, "#1f77b4", "training"), (val_scores, HIGH_COLOR, "validazione (CV 5 fold)")]:
    plt.plot(sizes, scores.mean(axis=1), "o-", color=color, label=label)
    plt.fill_between(sizes, scores.mean(axis=1) - scores.std(axis=1), scores.mean(axis=1) + scores.std(axis=1),
                     color=color, alpha=0.15)
plt.title("Curva di apprendimento (AUC ROC)")
plt.xlabel("Numero di prodotti usati per l'addestramento")
plt.ylabel("AUC ROC")
plt.ylim(0.85, 1.0)
plt.legend()
plt.tight_layout()
plt.show()

curve = pd.DataFrame({"prodotti_train": sizes, "AUC_train": train_scores.mean(axis=1),
                      "AUC_validazione": val_scores.mean(axis=1)}).round(3)
display(curve)
gain = curve["AUC_validazione"].iloc[-1] - curve["AUC_validazione"].iloc[len(curve) // 2]
print(f"Guadagno di AUC nella seconda metà della curva: {gain:+.3f}")

# Bootstrap sul test set: intervallo di confidenza al 95%
rng = np.random.default_rng(RANDOM_STATE)
y_test_arr = y_test.to_numpy()
pred_test = best_model.predict(X_test_s)
proba_test = best_model.predict_proba(X_test_s)[:, 1]
boot = {"accuracy": [], "recall ipercalorici": [], "AUC": []}
for _ in range(1000):
    idx = rng.integers(0, len(y_test_arr), len(y_test_arr))
    if y_test_arr[idx].min() == y_test_arr[idx].max():
        continue   # campione con una sola classe: AUC non calcolabile
    boot["accuracy"].append((pred_test[idx] == y_test_arr[idx]).mean())
    boot["recall ipercalorici"].append(recall_score(y_test_arr[idx], pred_test[idx]))
    boot["AUC"].append(roc_auc_score(y_test_arr[idx], proba_test[idx]))

ci = pd.DataFrame({k: {"stima": np.mean(v), "IC 95% basso": np.percentile(v, 2.5), "IC 95% alto": np.percentile(v, 97.5)}
                   for k, v in boot.items()}).T
display(ci.round(3))
''')

SIZE_NOTE = md(r'''
**Lettura.** Se la curva di validazione è quasi piatta nella seconda metà, aggiungere prodotti dello **stesso tipo** porterebbe un miglioramento piccolo: il limite del modello sta più nelle **informazioni disponibili** (manca il peso della porzione, abbiamo tolto i macronutrienti) che nel numero di righe. L'intervallo di confidenza mostra invece il vero effetto della dimensione: con soli 44 ipercalorici nel test, il **recall** può oscillare di diversi punti, mentre l'AUC è molto più stabile.
''')

STATS_MD = md(r'''
### 20.1 Variabili importanti: verifica con metodi statistici
I coefficienti dipendono dal modello scelto. Per confermare quali variabili contano davvero usiamo due metodi **indipendenti dal modello lineare**.

**1. Test statistici (sui dati, senza modello).**
- Per le variabili **continue** usiamo il test di **Mann-Whitney U**: verifica se i valori di una variabile tendono a essere più alti in una classe che nell'altra. Lo preferiamo al t-test perché **non richiede** che i dati siano distribuiti come una normale (i nostri sono molto asimmetrici: tanti valori bassi e pochi altissimi).
- Per le variabili **categoriche e binarie** usiamo il test del **chi-quadrato** di indipendenza sulla tabella di contingenza (variabile × classe).

Con 1300 prodotti anche differenze piccole risultano "significative" (p-value minuscolo), quindi guardiamo soprattutto la **dimensione dell'effetto**:
- *rank-biserial* `r` (da −1 a +1) per Mann-Whitney: 0 = nessuna differenza, ±1 = classi completamente separate;
- *V di Cramér* (da 0 a 1) per il chi-quadrato.

Applichiamo anche la **correzione di Bonferroni**: facciamo molti test, quindi moltiplichiamo ogni p-value per il numero di test, per non trovare differenze "per caso".

**2. Permutation importance (sul modello, sul test set).** Mescoliamo a caso i valori di una sola feature e misuriamo quanto **peggiora l'AUC**: se il modello peggiora molto, quella feature era importante. Ripetiamo 30 volte per ogni feature.
''')

STATS_CODE = code(r'''
from scipy.stats import mannwhitneyu, chi2_contingency
from sklearn.inspection import permutation_importance

CATEGORICAL = FLAGS + ["chain"]
n_tests = len(NUTRIENTS) + len(CATEGORICAL)

# --- 1a) Mann-Whitney U per le variabili continue ---
rows = []
for col in NUTRIENTS:
    low_vals = df_eda.loc[df_eda[TARGET] == 0, col].dropna()
    high_vals = df_eda.loc[df_eda[TARGET] == 1, col].dropna()
    u_stat, p_value = mannwhitneyu(high_vals, low_vals, alternative="two-sided")
    rows.append({
        "variabile": col,
        "mediana <600": low_vals.median(),
        "mediana ≥600": high_vals.median(),
        "p-value (Bonferroni)": min(p_value * n_tests, 1.0),
        "effetto r (rank-biserial)": 2 * u_stat / (len(low_vals) * len(high_vals)) - 1,
    })
mw_table = pd.DataFrame(rows).set_index("variabile").sort_values("effetto r (rank-biserial)", key=abs, ascending=False)
print("Test di Mann-Whitney U (variabili continue)")
display(mw_table.style.format({"mediana <600": "{:.1f}", "mediana ≥600": "{:.1f}",
                               "p-value (Bonferroni)": "{:.1e}", "effetto r (rank-biserial)": "{:+.2f}"}))

# --- 1b) Chi-quadrato per le variabili categoriche e binarie ---
rows = []
for col in CATEGORICAL:
    table = pd.crosstab(df_eda[col], df_eda[TARGET])
    chi2, p_value, dof, _ = chi2_contingency(table)
    rows.append({
        "variabile": col,
        "gradi di libertà": dof,
        "chi2": chi2,
        "p-value (Bonferroni)": min(p_value * n_tests, 1.0),
        "V di Cramér": np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1))),
    })
chi_table = pd.DataFrame(rows).set_index("variabile").sort_values("V di Cramér", ascending=False)
print("Test del chi-quadrato (variabili categoriche e binarie)")
display(chi_table.style.format({"chi2": "{:.1f}", "p-value (Bonferroni)": "{:.1e}", "V di Cramér": "{:.2f}"}))

# --- 2) Permutation importance sul test set ---
perm = permutation_importance(best_model, X_test_s, y_test, scoring="roc_auc",
                              n_repeats=30, random_state=RANDOM_STATE, n_jobs=-1)
perm_imp = pd.Series(perm.importances_mean, index=X.columns)
perm_std = pd.Series(perm.importances_std, index=X.columns)
top_perm = perm_imp.sort_values(ascending=False).head(12)[::-1]

plt.figure(figsize=(10, 6.5))
plt.barh(top_perm.index, top_perm.values, xerr=perm_std[top_perm.index], color="#1f77b4", capsize=3)
plt.axvline(0, color="black", linewidth=0.8)
plt.title("Permutation importance sul test set (calo di AUC se la feature viene mescolata)")
plt.xlabel("Calo medio di AUC ROC (30 ripetizioni, barra = deviazione standard)")
plt.tight_layout()
plt.show()

# --- Confronto dei tre metodi sulle feature continue e binarie ---
compare = pd.DataFrame({
    "|coefficiente|": coefficients.abs(),
    "permutation importance": perm_imp,
}).loc[NUTRIENTS + FLAGS]
compare["effetto statistico"] = pd.concat([mw_table["effetto r (rank-biserial)"].abs(), chi_table["V di Cramér"]])
compare = compare.sort_values("permutation importance", ascending=False)
display(compare.round(3))
print("Classifica (1 = più importante) secondo ciascun metodo:")
display(compare.rank(ascending=False).astype(int))
''')

STATS_NOTE = md(r'''
**Lettura.** I tre metodi rispondono a domande diverse:
- il **test statistico** guarda una variabile **alla volta**: "da sola, è diversa tra le due classi?";
- il **coefficiente** misura l'effetto di una variabile **a parità delle altre**;
- la **permutation importance** misura quanto il **modello finale** perde se gli togliamo quell'informazione.

Quando concordano, la conclusione è solida: **grassi saturi** e **sodio** sono al 1° e 2° posto con **tutti e tre** i metodi, e le **fibre** sono sempre tra le prime quattro. Le differenze sono istruttive:
- il **colesterolo** ha un effetto statistico forte da solo (r = +0,73, 3° posto), ma nel modello pesa quasi zero: è **correlato** con grassi saturi e sodio, quindi la sua informazione è già presente (*ridondanza*, o collinearità);
- gli **zuccheri** da soli separano poco (r = +0,18), ma nel modello sono il 3°-4° fattore: **a parità** di grassi e sodio, più zuccheri vogliono dire più calorie (dessert e frullati grandi). Una variabile può essere poco utile da sola e utile insieme alle altre;
- tra le categoriche, la **catena** è la più associata al target (V di Cramér 0,33), mentre `is_salad` non è significativa dopo la correzione di Bonferroni.
''')

# ------------------------------------------------------------- composizione

def main():
    src = nbformat.read(SRC, as_version=4)
    old = [copy.deepcopy(c) for c in src.cells]
    for c in old:
        if c.cell_type == "code":
            c.outputs, c.execution_count = [], None

    def patched(i, *pairs):
        cell = old[i]
        for a, b in pairs:
            assert a in cell.source, f"testo non trovato nella cella {i}: {a!r}"
            cell.source = cell.source.replace(a, b)
        return cell

    cells = [
        INTRO,
        old[1], old[2],                                   # 1. import
        LOAD_MD, LOAD_CODE,                               # 2.
        DICT_MD, DICT_CODE,                               # 2.1 (nuova)
        MISSING_MD, MISSING_CODE,                         # 3.
        TARGET_MD, TARGET_CODE,                           # 4.
        FEATURES_MD, patched(10, (KEYWORDS_OLD, KEYWORDS_NEW)),   # 5.
        SELECTION_MD, SELECTION_CODE,                     # 6.
        patched(13, ("circa il 35% di prodotti ipercalorici", "circa il 17% di prodotti ipercalorici")),
        old[14],
        patched(15, ("Le classi sono **un po' sbilanciate**", "Le classi sono **molto sbilanciate**"),
                    ("intorno al 65%", "intorno all'83%")),
        *old[16:19],                                      # 7-9
        BYCLASS_MD, BYCLASS_CODE, BYCLASS_NOTE,           # 9.1 (nuova)
        BOXPLOT_MD, patched(20, (BOXPLOT_CATEGORY_OLD, BOXPLOT_CATEGORY_NEW)),   # 10.
        old[21], old[22],                                 # 11.
        Q2_MD, Q2_CONFOUND, Q2_MEASURES_MD, Q2_TABLE, Q2_CHARTS, Q2_MAIN_MD, Q2_MAIN, Q2_ANSWER,          # 12.
        *old[25:29],                                      # 13-14
        NORM_MD, NORM_CODE, NORM_NOTE,                    # 14.1 (nuova)
        *old[29:37],                                      # 15-18
        SIZE_MD, SIZE_CODE, SIZE_NOTE,                    # 18.1 (nuova)
        COEF_MD, old[38],                                 # 19.
        old[39], old[40],                                 # 20.
        STATS_MD, STATS_CODE, STATS_NOTE,                 # 20.1 (nuova)
        old[41], patched(42, ("df.loc[example_idx, 'restaurant']",
                              "df.loc[example_idx, 'chain']")),  # 21.
        old[43], patched(44, ("di qualche punto percentuale: con un altro random_state potrebbero cambiare.\")",
                              "di qualche punto percentuale: con un altro random_state potrebbero cambiare.\")"
                              + CONCLUSION_EXTRA)),       # 22.
    ]

    nb = nbformat.v4.new_notebook(cells=cells, metadata=src.metadata)
    NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}).execute()
    nbformat.write(nb, OUT)
    print(f"Notebook creato ed eseguito: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

<p align="center">
  <img src="assets/banner.png" alt="C.H.E.F. – Classification of High-Energy Foods" width="100%">
</p>

> **Quali prodotti dei fast food americani sono ipercalorici, e quale catena ha i piatti più calorici?**
> Progetto di Machine Learning per il corso *Principi e Modelli della Percezione*.

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)

| 1324 | 11 | 93,2% | 0,979 |
|:---:|:---:|:---:|:---:|
| prodotti del menu | catene · 3 fonti | accuracy sul test set<br>(baseline 83,4%) | AUC ROC |

---

## Il progetto in breve

Abbiamo unito **tre dataset pubblici** di menu di fast food statunitensi in un unico dataset di 1324 prodotti e ci siamo posti due domande:

1. **Possiamo prevedere se un prodotto è ipercalorico (≥ 600 kcal)** *senza* conoscere grassi totali, carboidrati e proteine?
   → classificazione binaria con **regressione logistica**.
2. **Quale catena ha i piatti più calorici?**
   → confronto descrittivo tra catene, *a parità di tipo di prodotto*.

---

## I dati

| Fonte (`data/raw/`) | Catene | Prodotti | Note |
|---|---|---:|---|
| `mcdonalds_us.csv` (Kaggle) | McDonald's | 260 | l'unica con peso della porzione e categoria |
| `multichain_us_v2.csv` (Kaggle) | Burger King, KFC, Taco Bell, Wendy's, Pizza Hut | 791 | valori "sporchi": `<1`, spazi invisibili, bibite spezzate su più righe |
| `tidytuesday_fastfood_us.csv` (TidyTuesday 2018) | Subway, Arby's, Sonic, Dairy Queen, Chick-fil-A | 273 | quasi solo piatti principali |

Lo script [`scripts/build_world_dataset.py`](scripts/build_world_dataset.py) porta ogni fonte a uno **schema comune**, con le stesse colonne e le stesse unità di misura, e le unisce in [`data/fastfood_world.csv`](data/fastfood_world.csv):

```
chain, country, source, item, category, serving_g, calories,
total_fat_g, sat_fat_g, trans_fat_g, cholesterol_mg, sodium_mg,
carbs_g, fiber_g, sugar_g, protein_g
```

---

## Domanda 1 – Prevedere gli ipercalorici

### ⚠️ Prima trappola: il data leakage

Le calorie si calcolano con la **formula di Atwater**: `kcal ≈ 9·grassi + 4·carboidrati + 4·proteine`.
Con quelle tre colonne la sola formula classifica correttamente il **99,3%** dei prodotti, senza bisogno di alcun modello (correlazione con le calorie reali: 0,993). Per questo le **eliminiamo**: il modello deve riconoscere gli ipercalorici a partire da indizi indiretti.

### Feature

Partiamo da 16 variabili e arriviamo a **21 feature**:

- **nutrienti**: grassi saturi, grassi trans, colesterolo, sodio, fibre, zuccheri;
- **5 indicatori ricavati dal nome** del prodotto con espressioni regolari: `is_big` (*double, triple, big, king, footlong…*), `has_bacon`, `is_chicken`, `is_salad`, `is_drink`;
- **catena**, in one-hot encoding.

<p align="center">
  <img src="Consegna/figure/variabili_target.png" width="85%" alt="Distribuzione delle feature nutrizionali per classe">
</p>

Già da soli, **sodio** (mediana 1500 mg contro 260) e **grassi saturi** (12 g contro 3) separano bene le due classi.

### Pipeline

```
Split 60/20/20 stratificato ─► StandardScaler (fit solo sul train) ─► LogisticRegression ─► GridSearchCV
   794 / 265 / 265                                                    class_weight="balanced"   C ∈ {0.01 … 100}, L1/L2
                                                                      solver="saga"             metrica: F1
```

Il modello migliore usa **C = 1 con penalità L2 (Ridge)**. Viene valutato **una sola volta** sul test set.

### Risultati sul test set (265 prodotti mai visti)

| Metrica | Valore | IC 95% (bootstrap) |
|---|---:|---:|
| Accuracy | **93,2%** | 89,8% – 95,8% |
| Recall ipercalorici | **90,9%** (40 su 44) | 82,0% – 98,0% |
| AUC ROC | **0,979** | 0,962 – 0,991 |
| Baseline (dire sempre "< 600") | 83,4% | – |

<p align="center">
  <img src="Consegna/figure/confusione_test.png" width="48%" alt="Matrice di confusione">
  <img src="Consegna/figure/roc.png" width="40%" alt="Curva ROC">
</p>

La **curva di apprendimento** è quasi piatta: raddoppiando i dati di training l'AUC salirebbe solo di **+0,004**. Il numero di righe non è quindi il limite del modello.

### Cosa conta di più

```
z = −4,03 + 2,46·grassi_saturi + 2,29·sodio + 1,89·zuccheri + 1,53·fibre
          + 0,82·is_chicken − 1,00·Chick-fil-A − 0,69·McDonald's …

P(≥ 600 kcal) = 1 / (1 + e^−z)
```

<p align="center">
  <img src="Consegna/figure/coefficienti.png" width="75%" alt="Coefficienti del modello">
</p>

- **+1 deviazione standard di grassi saturi** (circa 5,5 g) moltiplica gli odds di essere ipercalorico per **11,7**.
- **+1 deviazione standard di sodio** (circa 660 mg) li moltiplica per **9,8**.
- Tre metodi indipendenti mettono **grassi saturi e sodio al 1° e 2° posto**: valore assoluto dei coefficienti, *permutation importance* e test statistici (Mann-Whitney U, chi-quadrato con correzione di Bonferroni).

---

## Domanda 2 – La catena più calorica

### ⚠️ Seconda trappola: il confondente

Confrontare *tutti* i prodotti non è equo: il **53%** delle righe di KFC sono bevande, contro lo **0%** di Subway, Sonic o Arby's. A decidere quali prodotti compaiono è la **fonte** del dato, non la catena. Per questo confrontiamo solo i **364 piatti principali** (burger, sandwich, wrap, pollo, piatti messicani). Pizza Hut è esclusa perché è misurata a fetta.

<p align="center">
  <img src="Consegna/figure/q2_piatti.png" width="80%" alt="Calorie mediane dei piatti principali per catena">
</p>

| Catena | Piatti | Mediana kcal | Media kcal | % ≥ 600 kcal |
|---|---:|---:|---:|---:|
| 🥇 **Subway** | 50 | **735** | **682** | **66%** |
| Sonic | 45 | 640 | 680 | 58% |
| Burger King | 35 | 630 | 634 | 54% |
| Arby's | 34 | 570 | 515 | 47% |
| Dairy Queen | 18 | 525 | 563 | 39% |
| McDonald's | 44 | 475 | 511 | 27% |
| Taco Bell | 49 | 370 | 387 | 10% |
| Wendy's | 25 | 370 | 416 | 20% |
| Chick-fil-A | 25 | 350 | 374 | 12% |
| KFC | 39 | 290 | 305 | 10% |

**Subway** vince su tutte e tre le misure. Considerando invece tutti i cibi (bevande e condimenti esclusi) vinceva **Sonic**: il "vincitore" dipende da cosa si confronta.

---

## Limiti

- **Fonti diverse**: anni dal 2017 al 2020 e una sola fonte per catena, quindi l'effetto "catena" e l'effetto "fonte" non si possono separare.
- **Niente grammi**: solo McDonald's riporta il peso della porzione, quindi non si possono confrontare le calorie per 100 g.
- **Parole chiave**: bevande e piatti principali sono riconosciuti solo dal nome, con espressioni regolari.
- **Solo USA**: i risultati non si estendono ad altri paesi.

---

## Struttura della repository

```
CHEF-Project/
├── world_fastfood_classifier.ipynb   # 📓 notebook principale (dataset unificato, 2 domande)
├── high_calorie_classifier.ipynb     # prima versione, solo dataset TidyTuesday
├── data/
│   ├── fastfood_world.csv            # dataset unificato (1324 prodotti)
│   └── raw/                          # le tre fonti originali
├── scripts/
│   ├── build_world_dataset.py        # unisce le fonti nello schema comune
│   ├── make_world_notebook.py        # genera ed esegue il notebook principale
│   ├── deck/                         # grafici (Python) e presentazione (pptxgenjs)
│   └── report/report.html            # sorgente HTML della relazione
├── Consegna/                         # 📦 materiale consegnato
│   ├── Relazione.pdf
│   ├── Presentazione.pptx
│   ├── Notebook_completo.pdf
│   └── figure/
└── requirements.txt
```

---

## Come riprodurre

```bash
git clone https://github.com/astralisdev/CHEF-Project.git
cd CHEF-Project

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1. (opzionale) ricostruisce data/fastfood_world.csv dalle fonti in data/raw/
python scripts/build_world_dataset.py

# 2. apre il notebook (in alternativa usa VS Code)
pip install jupyterlab
jupyter lab world_fastfood_classifier.ipynb
```

Per rigenerare la presentazione:

```bash
cd scripts/deck
npm install
python v2/make_charts.py   # grafici
node build_deck_v2.js      # .pptx
```

---

## Strumenti

**Python** · pandas · NumPy · scikit-learn · SciPy · matplotlib · seaborn · Jupyter — **Node.js** · pptxgenjs per le slide

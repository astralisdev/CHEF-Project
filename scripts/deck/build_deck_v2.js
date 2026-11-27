// Presentazione rifatta (v2): struttura "a quesiti" con titoli-affermazione,
// grafici a sinistra e numeri chiave a destra.
// Esecuzione (dalla cartella scripts/deck):
//   ~/.venvs/percezione/bin/python v2/make_charts.py   (rigenera i grafici)
//   node build_deck_v2.js
// Tutti i numeri sono copiati dagli output di world_fastfood_classifier.ipynb.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10" x 5.625"
pres.title = "Fast food americani – ipercalorici e catena più calorica";

// --- Palette (uguale a v2/make_charts.py) ---
// Tema "Moderno scuro": grafite + magenta/blu, accento giallo sulle slide scure
const NAVY = "111418";   // grafite: fondo delle slide di apertura, sezione e conclusione (e titoli)
const HOT = "C2185B";    // magenta: ipercalorico (>= 600 kcal) / evidenza
const COOL = "1F77B4";   // blu: non ipercalorico
const ACCENT = "F2B705"; // giallo: accento, usato solo su fondo scuro
const INK = "1A1D21";
const MUTED = "5F6670";
const GREYBG = "EEF0F3"; // riquadri neutri e avvertenze
const TEALBG = "E6EFF8"; // riquadri del glossario (azzurro chiaro)
const LIGHT = "B8BEC8";  // testo secondario su fondo scuro
const DARKCARD = "1E232B"; // riquadri su fondo scuro
const WHITE = "FFFFFF";
const HEAD = "Helvetica Neue"; // senza grazie anche per i titoli (su Windows diventa Arial)
const BODY = "Helvetica Neue";

const OUT_DIR = path.join(__dirname, "..", "..", "Consegna");
const FIG1 = (f) => path.join(__dirname, "..", "..", "consegna", "figure", f); // figure del notebook
const FIG2 = (f) => path.join(__dirname, "v2", "fig", f);                     // grafici v2

// Legge larghezza e altezza di un PNG dall'intestazione (byte 16-23)
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

// Inserisce un'immagine dentro un riquadro mantenendo le proporzioni
function img(slide, file, x, y, maxW, maxH) {
  const { w, h } = pngSize(file);
  let ww = maxW, hh = (maxW * h) / w;
  if (hh > maxH) { hh = maxH; ww = (maxH * w) / h; }
  slide.addImage({ path: file, x: x + (maxW - ww) / 2, y, w: ww, h: hh });
}

function card(slide, x, y, w, h, fill) {
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill || GREYBG }, line: { color: fill || GREYBG } });
}

let pageNum = 0;

// Slide di contenuto: etichetta del quesito + titolo-affermazione + fonte + numero
function contentSlide(section, title, source) {
  const s = pres.addSlide();
  s.background = { color: WHITE };
  pageNum++;
  if (section) {
    const [n, label] = section;
    s.addShape(pres.shapes.OVAL, { x: 0.5, y: 0.28, w: 0.22, h: 0.22, fill: { color: HOT }, line: { color: HOT } });
    s.addText(String(n), { x: 0.5, y: 0.28, w: 0.22, h: 0.22, fontFace: BODY, fontSize: 8, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0 });
    s.addText(label, { x: 0.8, y: 0.26, w: 8, h: 0.26, fontFace: BODY, fontSize: 8.5, bold: true, color: MUTED, charSpacing: 2, valign: "middle", margin: 0 });
  }
  s.addText(title, { x: 0.5, y: 0.55, w: 9.0, h: 0.75, fontFace: HEAD, fontSize: 19, bold: true, color: NAVY, valign: "top", margin: 0 });
  if (source) {
    s.addText("Fonte: " + source, { x: 0.5, y: 5.28, w: 8.3, h: 0.25, fontFace: BODY, fontSize: 7.5, color: MUTED, valign: "middle", margin: 0 });
  }
  s.addText(String(pageNum), { x: 9.0, y: 5.28, w: 0.5, h: 0.25, fontFace: BODY, fontSize: 8, color: MUTED, align: "right", valign: "middle", margin: 0 });
  return s;
}

// Numero grande + spiegazione breve (colonna destra delle slide)
function callout(slide, x, y, w, big, text, color) {
  slide.addText(big, { x, y, w, h: 0.5, fontFace: HEAD, fontSize: 24, bold: true, color: color || HOT, valign: "bottom", margin: 0 });
  slide.addText(text, { x, y: y + 0.52, w, h: 0.62, fontFace: BODY, fontSize: 10.5, color: INK, valign: "top", margin: 0 });
}

// Riquadro grigio di avvertenza
function caveat(slide, x, y, w, h, text) {
  card(slide, x, y, w, h, GREYBG);
  slide.addText(text, { x: x + 0.12, y: y + 0.06, w: w - 0.24, h: h - 0.12, fontFace: BODY, fontSize: 9.5, italic: true, color: MUTED, valign: "middle", margin: 0 });
}

// Slide di sezione scura con numero grande
function divider(n, question, sub) {
  const s = pres.addSlide();
  s.background = { color: NAVY };
  pageNum++;
  s.addText(String(n), { x: 0.6, y: 1.2, w: 2.2, h: 2.6, fontFace: HEAD, fontSize: 150, bold: true, color: ACCENT, valign: "middle", margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: 3.0, y: 1.6, w: 0.6, h: 0.06, fill: { color: ACCENT }, line: { color: ACCENT } });
  s.addText(question, { x: 3.0, y: 1.85, w: 6.4, h: 0.9, fontFace: HEAD, fontSize: 28, bold: true, color: WHITE, valign: "bottom", margin: 0 });
  s.addText(sub, { x: 3.0, y: 2.85, w: 6.2, h: 0.9, fontFace: BODY, fontSize: 14, color: LIGHT, valign: "top", margin: 0 });
  return s;
}

const Q1 = [1, "PREVEDERE GLI IPERCALORICI"];
const Q2 = [2, "LA CATENA PIÙ CALORICA"];
const SRC_NB = "world_fastfood_classifier.ipynb";

// ================= 1. Copertina =================
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  pageNum++;
  s.addText("PRINCIPI E MODELLI DELLA PERCEZIONE · PROGETTO DI MACHINE LEARNING", { x: 0.6, y: 0.45, w: 8.8, h: 0.3, fontFace: BODY, fontSize: 9, bold: true, color: ACCENT, charSpacing: 2, margin: 0 });
  s.addText("Fast food americani", { x: 0.6, y: 1.0, w: 8.8, h: 0.8, fontFace: HEAD, fontSize: 38, bold: true, color: WHITE, margin: 0 });
  s.addText("Quali prodotti sono ipercalorici e quale catena ha i piatti più calorici?", { x: 0.6, y: 1.8, w: 8.0, h: 0.5, fontFace: BODY, fontSize: 16, color: LIGHT, margin: 0 });
  const kpi = [["1324", "prodotti del menu\n11 catene · 3 fonti"], ["93,2%", "accuracy sul test set\n(baseline 83,4%)"], ["0,979", "AUC ROC\nregressione logistica"]];
  kpi.forEach(([v, t], i) => {
    const x = 0.6 + i * 2.6;
    s.addText(v, { x, y: 3.0, w: 2.4, h: 0.7, fontFace: HEAD, fontSize: 32, bold: true, color: WHITE, margin: 0 });
    s.addText(t, { x, y: 3.7, w: 2.4, h: 0.55, fontFace: BODY, fontSize: 10.5, color: LIGHT, margin: 0 });
  });
  // Autori e matricole
  s.addText([
    { text: "Andrea Ripamonti", options: { bold: true, color: WHITE } },
    { text: "  29084A", options: { color: LIGHT } },
    { text: "      ·      ", options: { color: "5F6670" } },
    { text: "Riccardo Giacobbe", options: { bold: true, color: WHITE } },
    { text: "  26071A", options: { color: LIGHT } },
  ], { x: 0.6, y: 4.88, w: 6.0, h: 0.3, fontFace: BODY, fontSize: 11, margin: 0 });
  s.addShape(pres.shapes.LINE, { x: 0.6, y: 4.75, w: 8.8, h: 0, line: { color: "3A4256", width: 0.75 } });
  s.addText("Python · pandas · scikit-learn", { x: 6.4, y: 4.88, w: 3.0, h: 0.3, fontFace: BODY, fontSize: 10, color: LIGHT, align: "right", margin: 0 });
  s.addNotes(
    "Buongiorno. Il progetto analizza i valori nutrizionali di 1324 prodotti di 11 catene di fast food americane, raccolti da tre fonti pubbliche.\n" +
    "Le domande sono due: una di classificazione, cioè prevedere se un prodotto supera le 600 kcal, e una descrittiva, cioè capire quale catena ha i piatti più calorici.\n" +
    "Vi anticipo i numeri principali: la regressione logistica arriva al 93,2% di accuracy sul test set, contro l'83,4% di un modello banale, con un'AUC di 0,979."
  );
}

// ================= 2. Glossario =================
{
  const s = contentSlide(null, "Il progetto in un minuto", null);
  const rows = [
    ["IL PROBLEMA", GREYBG, [
      ["Campione", "una riga = un prodotto del menu (1324 in totale)"],
      ["Feature", "variabile in ingresso al modello: 21 dopo la preparazione"],
      ["Target", "is_high_calorie = 1 se il prodotto ha ≥ 600 kcal"],
      ["Piatto principale", "burger, sandwich, wrap, taco…: 364 piatti"],
      ["Confondente", "variabile che influenza sia il gruppo sia la misura (qui: la fonte)"],
    ]],
    ["TERMINI USATI NEI GRAFICI", TEALBG, [
      ["Data leakage", "una feature contiene già la risposta: il modello \"bara\""],
      ["Odds ratio", "e^coef: di quanto si moltiplicano gli odds per +1 dev. std"],
      ["AUC", "prob. che un ipercalorico riceva un punteggio più alto di uno normale"],
      ["Recall", "ipercalorici trovati / ipercalorici reali"],
      ["IC 95%", "intervallo plausibile per una stima, qui con il bootstrap"],
    ]],
  ];
  rows.forEach(([label, fill, items], r) => {
    const y0 = 1.3 + r * 1.95;
    s.addText(label, { x: 0.5, y: y0, w: 9, h: 0.25, fontFace: BODY, fontSize: 8.5, bold: true, color: MUTED, charSpacing: 2, margin: 0 });
    items.forEach(([head, body], i) => {
      const x = 0.5 + i * 1.82;
      card(s, x, y0 + 0.32, 1.7, 1.45, fill);
      s.addText(head, { x: x + 0.12, y: y0 + 0.42, w: 1.5, h: 0.35, fontFace: HEAD, fontSize: 12.5, bold: true, color: NAVY, margin: 0 });
      s.addText(body, { x: x + 0.12, y: y0 + 0.8, w: 1.48, h: 0.9, fontFace: BODY, fontSize: 9.5, color: INK, valign: "top", margin: 0 });
    });
  });
  s.addNotes(
    "Prima di entrare nei dati, i termini che userò. Un campione è un prodotto del menu; le feature sono le variabili che do al modello; il target è la variabile da prevedere, qui vale 1 se il prodotto ha almeno 600 kcal, circa un terzo del fabbisogno giornaliero.\n" +
    "Nei grafici troverete: data leakage, quando una feature contiene già la risposta; odds ratio, che serve a leggere i coefficienti; AUC e recall per valutare il modello; e gli intervalli di confidenza al 95%, calcolati con il bootstrap.\n" +
    "Il confondente servirà nella domanda 2."
  );
}

// ================= 3. Fonti =================
{
  const s = contentSlide(null, "Tre fonti pubbliche unite in un unico dataset di 1324 prodotti americani",
    "mcdonalds_us e multichain_us (Kaggle), tidytuesday_us (TidyTuesday 2018) · unione con scripts/build_world_dataset.py");
  img(s, FIG2("sources.png"), 0.4, 1.45, 5.0, 2.4);
  const desc = [
    ["mcdonalds_us", "McDonald's: l'unica con peso della porzione e categoria"],
    ["multichain_us", "Burger King, KFC, Taco Bell, Wendy's, Pizza Hut: valori \"sporchi\" (\"<1\"), bevande in fl oz"],
    ["tidytuesday_us", "Subway, Arby's, Sonic, Dairy Queen, Chick-fil-A: quasi solo piatti principali"],
  ];
  desc.forEach(([n, t], i) => {
    s.addText([{ text: n + "  ", options: { bold: true, color: NAVY } }, { text: t, options: { color: INK } }],
      { x: 0.5, y: 3.95 + i * 0.4, w: 5.1, h: 0.38, fontFace: BODY, fontSize: 9.5, valign: "top", margin: 0 });
  });
  callout(s, 6.2, 1.35, 3.3, "1324", "prodotti, ognuno con 16 variabili", NAVY);
  callout(s, 6.2, 2.5, 3.3, "11", "catene, ognuna presa da una sola fonte (niente duplicati)", NAVY);
  caveat(s, 6.2, 3.75, 3.3, 1.35, "Pipeline: schema comune con l'unità nel nome (sodium_mg) · 1 fl oz = 29,57 ml · \"<1\" → 0,5. India ed Europa scartate: dati incompleti.");
  s.addNotes(
    "Nessun dataset pubblico contiene tutte le catene, quindi ho unito tre fonti con uno script Python.\n" +
    "Per farlo ho definito uno schema comune con l'unità di misura nel nome della colonna, ho convertito le bevande da once fluide a millilitri, ho trasformato valori testuali come '<1' in numeri usando metà della soglia, e ho preso ogni catena da una sola fonte per evitare duplicati.\n" +
    "Notate già una differenza: TidyTuesday contiene quasi solo piatti principali, le altre fonti anche bibite e salse. Tornerà nella domanda 2.\n" +
    "Avevo provato ad aggiungere India ed Europa, ma non esistono dati completi e confrontabili per le stesse catene."
  );
}

// ================= 4. Esempio di righe e tipi =================
{
  const s = contentSlide(null, "Ogni riga è un prodotto: 16 variabili di tre tipi statistici diversi", "data/fastfood_world.csv · " + SRC_NB + " (sezione 2.1)");
  const H = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center" } });
  const c = (t, o) => ({ text: String(t), options: Object.assign({ align: "center" }, o || {}) });
  const t1 = (v) => c(v, { bold: true, color: v === 1 ? HOT : COOL });
  const rows = [
    [H("chain"), H("item"), H("kcal"), H("grassi saturi g"), H("sodio mg"), H("zuccheri g"), H("fibre g"), H("target")],
    ["McDonald's", "Big Mac", c(530), c(10), c(960), c(9), c(3), t1(0)],
    ["Burger King", "Whopper Sandwich with Cheese", c(740), c(16), c(1340), c(11), c(2), t1(1)],
    ["McDonald's", "Bacon Clubhouse Crispy Chicken Sandwich", c(750), c(10), c(1720), c(16), c(4), t1(1)],
    ["Subway", "Cheese Pizza", c(680), c(9), c(1070), c(7), c(4), t1(1)],
    ["KFC", "Caesar Side Salad", c(40), c(1), c(90), c(1), c(1), t1(0)],
  ];
  s.addTable(rows, { x: 0.5, y: 1.35, w: 9.0, colW: [1.05, 2.95, 0.6, 1.05, 0.8, 0.85, 0.7, 1.0], fontFace: BODY, fontSize: 9.5, color: INK, border: { type: "solid", pt: 0.5, color: "D9D9D9" }, rowH: 0.3, valign: "middle" });
  const kinds = [
    ["11", "numeriche continue", "calorie, grassi, sodio, zuccheri, fibre… (g, mg, kcal): ha senso la media"],
    ["4", "categoriche nominali", "chain, country, source, category: etichette senza ordine, si contano"],
    ["1", "testo libero", "item: il nome, da cui ricavo 5 indicatori 0/1"],
  ];
  kinds.forEach(([n, head, body], i) => {
    const x = 0.5 + i * 3.05;
    card(s, x, 3.45, 2.9, 1.5);
    s.addText(n, { x: x + 0.15, y: 3.5, w: 0.8, h: 0.65, fontFace: HEAD, fontSize: 30, bold: true, color: HOT, margin: 0 });
    s.addText(head, { x: x + 0.95, y: 3.6, w: 1.85, h: 0.45, fontFace: HEAD, fontSize: 12, bold: true, color: NAVY, valign: "middle", margin: 0 });
    s.addText(body, { x: x + 0.15, y: 4.2, w: 2.6, h: 0.7, fontFace: BODY, fontSize: 9.5, color: INK, valign: "top", margin: 0 });
  });
  s.addNotes(
    "Ecco come sono fatti i dati: cinque righe reali del dataset. Ogni riga è un prodotto; nell'ultima colonna il target, 1 se il prodotto ha almeno 600 kcal. Il Big Mac, con 530, è sotto la soglia; il Whopper con formaggio, a 740, è sopra.\n" +
    "Le 16 variabili sono di tre tipi statistici. 11 sono numeriche continue, cioè misure su cui ha senso fare medie. 4 sono categoriche nominali, etichette senza ordine, per le quali si contano le frequenze. Una è testo libero, il nome del prodotto.\n" +
    "Il tipo statistico è diverso dal tipo informatico: decide quali grafici, quali test e quale codifica usare."
  );
}

// ================= 5. Due quesiti =================
{
  const s = contentSlide(null, "Due quesiti da analizzare", null);
  const qs = [
    ["1", "Possiamo prevedere se un prodotto è ipercalorico?", "Senza grassi totali, carboidrati e proteine, a partire da sodio, grassi saturi, zuccheri, fibre, catena e nome.", "Classificazione binaria · regressione logistica"],
    ["2", "Quale catena ha i piatti più calorici?", "Confronto descrittivo tra le 11 catene, a parità di tipo di prodotto.", "Mediane · % ≥ 600 kcal · solo piatti principali"],
  ];
  qs.forEach(([n, q, d, how], i) => {
    const x = 0.5 + i * 4.6;
    card(s, x, 1.4, 4.4, 3.65);
    s.addText(n, { x: x + 0.3, y: 1.5, w: 1.0, h: 1.0, fontFace: HEAD, fontSize: 54, bold: true, color: HOT, margin: 0 });
    s.addText(q, { x: x + 0.3, y: 2.55, w: 3.8, h: 0.8, fontFace: HEAD, fontSize: 16, bold: true, color: NAVY, valign: "top", margin: 0 });
    s.addText(d, { x: x + 0.3, y: 3.4, w: 3.8, h: 0.9, fontFace: BODY, fontSize: 11.5, color: INK, valign: "top", margin: 0 });
    s.addText(how, { x: x + 0.3, y: 4.45, w: 3.8, h: 0.35, fontFace: BODY, fontSize: 9.5, italic: true, color: MUTED, margin: 0 });
  });
  s.addNotes(
    "Il progetto risponde a due quesiti.\n" +
    "Il primo è un problema di classificazione binaria: prevedere se un prodotto supera le 600 kcal. Notate il vincolo: non uso grassi totali, carboidrati e proteine. Il motivo è il data leakage, che spiego fra poco.\n" +
    "Il secondo è descrittivo: non serve un modello, ma bisogna confrontare le catene in modo equo, e vedremo che è più difficile di quanto sembri."
  );
}

// ================= 6. Sezione 1 =================
{
  const s = divider(1, "Possiamo prevedere se un prodotto è ipercalorico?", "Preparazione delle variabili, leakage, normalizzazione, modello, risultati e variabili importanti.");
  s.addNotes("Partiamo dalla prima domanda. Seguo l'ordine richiesto: prima le variabili e il loro rapporto con il target, poi la normalizzazione, il modello, i risultati e infine le variabili importanti verificate con metodi statistici.");
}

// ================= 7. Destino delle variabili =================
{
  const s = contentSlide(Q1, "Da 16 variabili a 21 feature: elimino quelle inutili o pericolose, codifico le altre", SRC_NB + " (sezioni 2.1, 4, 5, 12)");
  const H = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY } } });
  const red = (t) => ({ text: t, options: { color: HOT, bold: true } });
  const rows = [
    [H("Variabili"), H("Che fine fanno")],
    ["calories", "diventa il target: is_high_calorie = 1 se ≥ 600"],
    ["grassi totali, carboidrati, proteine", red("eliminate: data leakage")],
    ["serving_g, category", "eliminate: 63% e 80% di valori mancanti"],
    ["country, source", "eliminate: costante (USA) / ripete chain"],
    ["6 nutrienti rimasti", "feature continue, standardizzate"],
    ["chain (11 catene)", "One-Hot Encoding, drop_first: 10 colonne 0/1"],
    ["item (nome)", "5 indicatori 0/1 da parole chiave"],
  ];
  s.addTable(rows, { x: 0.5, y: 1.4, w: 5.6, colW: [2.2, 3.4], fontFace: BODY, fontSize: 10, color: INK, border: { type: "solid", pt: 0.5, color: "D9D9D9" }, rowH: 0.42, valign: "middle" });
  callout(s, 6.5, 1.3, 3.0, "21", "feature finali: 6 continue + 10 catene + 5 parole chiave", NAVY);
  callout(s, 6.5, 2.45, 3.0, "Arby's", "catena di riferimento: con drop_first i coefficienti delle catene si leggono rispetto a lei", NAVY);
  caveat(s, 6.5, 3.75, 3.0, 1.3, "I nutrienti hanno ~4% di mancanti, riempiti con la mediana prima dello split: piccolo leakage, effetto trascurabile.");
  s.addNotes(
    "Questa tabella mostra cosa diventa ogni variabile.\n" +
    "Le calorie diventano il target binario. Grassi totali, carboidrati e proteine vengono eliminati per il leakage. Peso della porzione e categoria hanno troppi valori mancanti, 63 e 80%, perché solo la fonte McDonald's li riporta. Paese e fonte non servono: il paese è sempre USA e la fonte ripete la catena.\n" +
    "La catena è categorica nominale, quindi uso il One-Hot Encoding: una colonna 0/1 per catena. Con drop_first ne tolgo una, Arby's, che diventa il riferimento: serve a evitare colonne perfettamente collineari.\n" +
    "Risultato: 21 feature.\n" +
    "Un'onestà metodologica: i pochi valori mancanti dei nutrienti li ho sostituiti con la mediana calcolata su tutto il dataset, prima dello split. È un piccolo leakage; l'effetto è trascurabile, ma andrebbe fatto dentro una Pipeline."
  );
}

// ================= 8. Classi sbilanciate =================
{
  const s = contentSlide(Q1, "Solo il 17% dei prodotti è ipercalorico: un modello che dice sempre \"no\" avrebbe già l'83%", SRC_NB + " (sezione 8)");
  const total = 9.0, w0 = total * 1103 / 1324;
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.55, w: w0, h: 0.9, fill: { color: COOL }, line: { color: COOL } });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5 + w0, y: 1.55, w: total - w0, h: 0.9, fill: { color: HOT }, line: { color: HOT } });
  s.addText("1103 prodotti < 600 kcal (83%)", { x: 0.7, y: 1.55, w: 5, h: 0.9, fontFace: BODY, fontSize: 15, bold: true, color: WHITE, valign: "middle", margin: 0 });
  s.addText("221 (17%)", { x: 0.5 + w0, y: 1.55, w: total - w0, h: 0.9, fontFace: BODY, fontSize: 13, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0 });
  const cols = [
    ["83,4%", "accuracy della baseline sul test: dire sempre \"< 600\". È il numero da battere."],
    ["F1", "metrica usata per scegliere il modello: media armonica di precision e recall della classe rara."],
    ["balanced", "class_weight: un errore su un ipercalorico pesa ~5 volte di più nell'addestramento."],
  ];
  cols.forEach(([b, t], i) => callout(s, 0.5 + i * 3.1, 2.75, 2.8, b, t, i === 0 ? HOT : NAVY));
  caveat(s, 0.5, 4.2, 9.0, 0.8, "Anche lo split 60/20/20 è stratificato: train, validation e test mantengono ciascuno circa il 17% di ipercalorici (794 / 265 / 265 prodotti).");
  s.addNotes(
    "Primo dato da guardare: la distribuzione del target. Solo 221 prodotti su 1324, il 17%, sono ipercalorici. Le classi sono sbilanciate.\n" +
    "Conseguenza: l'accuracy da sola inganna. Un modello che risponde sempre 'no' avrebbe l'83,4% sul test set. Questa è la baseline.\n" +
    "Per questo ho preso tre accorgimenti: split stratificato, così ogni parte ha la stessa proporzione; F1 come metrica per scegliere gli iperparametri; e class_weight balanced, che pesa gli errori sulla classe rara in proporzione inversa alla sua frequenza, circa 1103 diviso 221, cioè 5 volte."
  );
}

// ================= 9. Feature dal nome =================
{
  const s = contentSlide(Q1, "Dal nome ricavo 5 indicatori: \"big\" e \"bacon\" raddoppiano la quota di ipercalorici, le bevande la azzerano", SRC_NB + " (sezioni 5.3 e 9.1)");
  img(s, FIG2("flags.png"), 0.4, 1.4, 5.7, 3.6);
  const kw = [
    ["is_big", "double, triple, big, large, king, footlong, mega, stacker"],
    ["has_bacon / is_chicken / is_salad", "bacon / chicken / salad"],
    ["is_drink", "shake, coffee, tea, latte, frappé, smoothie, soda, coke, juice, milk, water, fl oz…"],
  ];
  kw.forEach(([k, v], i) => {
    s.addText(k, { x: 6.4, y: 1.4 + i * 0.85, w: 3.1, h: 0.28, fontFace: BODY, fontSize: 10.5, bold: true, color: NAVY, margin: 0 });
    s.addText(v, { x: 6.4, y: 1.68 + i * 0.85, w: 3.1, h: 0.55, fontFace: BODY, fontSize: 9.5, color: INK, valign: "top", margin: 0 });
  });
  caveat(s, 6.4, 4.0, 3.1, 1.05, "Regex con \\b (confine di parola): \"king\" trova \"Bacon King\" ma non \"smoking\". Alcuni casi sfuggono.");
  s.addNotes(
    "Il nome del prodotto è testo libero: il modello non lo può usare così com'è. Ne ricavo cinque variabili binarie con espressioni regolari: vale 1 se il nome contiene certe parole.\n" +
    "Il grafico confronta la percentuale di ipercalorici senza la parola, in grigio, e con la parola, a colori. Con 'double', 'big' e simili si passa dal 13 al 36%; con 'bacon' dal 16 al 33%. Tra le bevande scende al 4%, e tra le insalate all'11%.\n" +
    "La linea tratteggiata è la media generale, 16,7%. Questa è feature engineering: trasformo conoscenza del dominio in variabili."
  );
}

// ================= 10. Variabili continue vs target =================
{
  const s = contentSlide(Q1, "Grassi saturi e sodio separano già da soli le due classi; gli zuccheri molto meno", SRC_NB + " (sezione 9.1) · mediane per classe sull'intero dataset");
  img(s, FIG2("medians.png"), 0.4, 1.4, 5.9, 3.65);
  callout(s, 6.6, 1.3, 2.9, "× 5,8", "il sodio mediano: 1500 mg negli ipercalorici contro 260");
  callout(s, 6.6, 2.45, 2.9, "× 4", "i grassi saturi mediani: 12 g contro 3");
  callout(s, 6.6, 3.6, 2.9, "× 1,5", "gli zuccheri soltanto: molti prodotti dolci sono leggeri (bibite, coni)", COOL);
  s.addNotes(
    "Ora le variabili continue rispetto al target. Per ogni nutriente confronto la mediana dei prodotti normali, in blu, con quella degli ipercalorici, in magenta. Uso la mediana perché le distribuzioni sono molto asimmetriche: pochi prodotti enormi alzerebbero la media.\n" +
    "Il sodio passa da 260 a 1500 milligrammi, quasi 6 volte; i grassi saturi da 3 a 12 grammi; il colesterolo da 25 a 90. Gli zuccheri invece separano poco: 6 contro 9 grammi, perché molti prodotti zuccherati, come bibite e coni gelato, sono leggeri.\n" +
    "Nel notebook ci sono anche i boxplot completi. Questa è un'analisi univariata: il modello poi combina le variabili."
  );
}

// ================= 11. Leakage =================
{
  const s = contentSlide(Q1, "Grassi totali, carboidrati e proteine contengono già la risposta: vanno tolti", SRC_NB + " (sezione 6, controllo del leakage)");
  card(s, 0.5, 1.45, 4.3, 3.55, NAVY);
  s.addText("99,3%", { x: 0.5, y: 1.7, w: 4.3, h: 1.2, fontFace: HEAD, fontSize: 60, bold: true, color: ACCENT, align: "center", margin: 0 });
  s.addText("accuracy della sola formula,\nsenza alcun modello", { x: 0.5, y: 2.95, w: 4.3, h: 0.7, fontFace: BODY, fontSize: 14, color: WHITE, align: "center", margin: 0 });
  s.addText("correlazione formula–calorie reali: 0,993", { x: 0.5, y: 3.95, w: 4.3, h: 0.4, fontFace: BODY, fontSize: 11, italic: true, color: LIGHT, align: "center", margin: 0 });
  s.addText("kcal ≈ 9 · grassi + 4 · carboidrati + 4 · proteine", { x: 5.2, y: 1.45, w: 4.3, h: 0.5, fontFace: HEAD, fontSize: 15, bold: true, color: NAVY, margin: 0 });
  s.addText("formula di Atwater", { x: 5.2, y: 1.95, w: 4.3, h: 0.3, fontFace: BODY, fontSize: 10, italic: true, color: MUTED, margin: 0 });
  s.addText([
    { text: "Con queste colonne il modello rifà la formula invece di imparare", options: { bullet: true, breakLine: true } },
    { text: "In un uso reale, chi conosce i macronutrienti conosce già le calorie", options: { bullet: true, breakLine: true } },
    { text: "Le elimino: il problema diventa più difficile ma ha senso", options: { bullet: true } },
  ], { x: 5.2, y: 2.4, w: 4.3, h: 1.6, fontFace: BODY, fontSize: 12, color: INK, paraSpaceAfter: 6, valign: "top", margin: 0 });
  caveat(s, 5.2, 4.2, 4.3, 0.8, "Grassi saturi e trans restano: sono una parte dei grassi totali, ma non permettono di ricostruire la formula.");
  s.addNotes(
    "Questo è il punto metodologico più importante della domanda 1.\n" +
    "Le calorie si calcolano con la formula di Atwater: 9 kcal per grammo di grassi, 4 per carboidrati e proteine. Se lascio queste colonne, il modello non impara nulla: rifà la formula. Infatti la formula da sola, senza Machine Learning, classifica correttamente il 99,3% dei prodotti, e la correlazione con le calorie reali è 0,993.\n" +
    "Questo si chiama target leakage: una feature contiene, di fatto, l'informazione del target. Le elimino.\n" +
    "Tengo invece grassi saturi e trans: sono una parte dei grassi totali, ma da soli non permettono di ricostruire le calorie."
  );
}

// ================= 12. Normalizzazione =================
{
  const s = contentSlide(Q1, "Il sodio varia 1200 volte più dei grassi trans: serve standardizzare", SRC_NB + " (sezione 14.1) · StandardScaler adattato solo sul training set");
  img(s, FIG1("normalizzazione.png"), 0.5, 1.4, 9.0, 2.6);
  const why = [
    ["661 vs 0,54", "deviazione standard di sodio (mg) e grassi trans (g)"],
    ["Regolarizzazione", "penalizza la grandezza dei coefficienti: senza scalare dipenderebbe dall'unità di misura"],
    ["StandardScaler", "z = (x − media) / dev. std; meno sensibile agli outlier del Min-Max"],
  ];
  why.forEach(([b, t], i) => callout(s, 0.5 + i * 3.1, 4.0, 2.8, b, t, i === 0 ? HOT : NAVY));
  s.addNotes(
    "Serve normalizzare? Sì. A sinistra le feature continue nelle scale originali: il sodio arriva a migliaia di milligrammi, i grassi trans sono decimi di grammo. Le deviazioni standard sono 661 e 0,54: circa 1200 volte di differenza.\n" +
    "Per la regressione logistica è un problema per tre motivi: la regolarizzazione penalizza la grandezza dei coefficienti, e senza scalare colpirebbe le feature in modo diverso solo per l'unità di misura; l'ottimizzazione converge peggio; e i coefficienti non sarebbero confrontabili.\n" +
    "Uso StandardScaler: sottrae la media e divide per la deviazione standard. Lo adatto solo sul train, altrimenti userei informazioni del test. A destra il risultato: tutte le feature sulla stessa scala.\n" +
    "Un albero di decisione invece non ne avrebbe bisogno: confronta una feature alla volta con una soglia."
  );
}

// ================= 13. Metodo =================
{
  const s = contentSlide(Q1, "Regressione logistica scelta con GridSearchCV e valutata una sola volta sul test", SRC_NB + " (sezioni 7, 14, 15)");
  const steps = [
    ["Split 60/20/20", "stratificato\n794 / 265 / 265"],
    ["StandardScaler", "fit solo sul train"],
    ["Regressione logistica", "class_weight balanced\nsolver saga"],
    ["GridSearchCV", "C ∈ {0,01; 0,1; 1; 10; 100}\nL1 o L2 · F1 · 3 fold"],
    ["Test set", "usato una sola volta,\nalla fine"],
  ];
  steps.forEach(([h, t], i) => {
    const x = 0.5 + i * 1.86;
    card(s, x, 1.45, 1.62, 1.75, i === 4 ? NAVY : GREYBG);
    s.addText(String(i + 1), { x: x + 0.12, y: 1.5, w: 0.5, h: 0.45, fontFace: HEAD, fontSize: 20, bold: true, color: i === 4 ? ACCENT : HOT, margin: 0 });
    s.addText(h, { x: x + 0.12, y: 1.95, w: 1.4, h: 0.5, fontFace: HEAD, fontSize: 11.5, bold: true, color: i === 4 ? WHITE : NAVY, valign: "top", margin: 0 });
    s.addText(t, { x: x + 0.12, y: 2.45, w: 1.42, h: 0.7, fontFace: BODY, fontSize: 9, color: i === 4 ? LIGHT : INK, valign: "top", margin: 0 });
    if (i < 4) s.addShape(pres.shapes.RIGHT_TRIANGLE, { x: x + 1.66, y: 2.22, w: 0.14, h: 0.2, rotate: 0, fill: { color: HOT }, line: { color: HOT }, flipH: false });
  });
  callout(s, 0.5, 3.45, 2.8, "C = 1, L2", "configurazione vincente: regolarizzazione moderata (Ridge)", NAVY);
  callout(s, 3.6, 3.45, 2.8, "0,815", "F1 medio in cross-validation sul training set", NAVY);
  callout(s, 6.7, 3.45, 2.8, "95,1%", "accuracy sul validation set (recall 98%)", NAVY);
  s.addNotes(
    "Il metodo in cinque passi.\n" +
    "Divido i dati in train, validation e test, 60/20/20, stratificati. Standardizzo, adattando lo scaler solo sul train.\n" +
    "Il modello è una regressione logistica, con class_weight balanced e il solver saga, che supporta sia la penalità L1 sia L2.\n" +
    "GridSearchCV prova 10 combinazioni: 5 valori di C, che è l'inverso della forza di regolarizzazione, per 2 tipi di penalità. Per ognuna fa una cross-validation a 3 fold sul training e misura l'F1. Vince C uguale a 1 con penalità L2, con F1 medio 0,815.\n" +
    "Sul validation set l'accuracy è 95,1%. Il test set lo uso una sola volta, alla fine: è la stima onesta delle prestazioni.\n" +
    "Perché la regressione logistica? È interpretabile: ogni coefficiente dice in che direzione e quanto una variabile sposta la probabilità. Ed è adatta a un target binario."
  );
}

// ================= 14. Equazione =================
{
  const s = contentSlide(Q1, "Il modello è una somma pesata delle feature trasformata in probabilità dalla sigmoide", SRC_NB + " (sezione 19, equazione del modello)");
  card(s, 0.5, 1.4, 4.6, 2.3);
  s.addText([
    { text: "z = −4,03", options: { bold: true, breakLine: true } },
    { text: "    + 2,46 · grassi saturi + 2,29 · sodio", options: { breakLine: true } },
    { text: "    + 1,89 · zuccheri + 1,53 · fibre", options: { breakLine: true } },
    { text: "    + 0,82 · is_chicken − 1,00 · Chick-fil-A …", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "P(≥ 600 kcal) = 1 / (1 + e^−z)", options: { bold: true, color: HOT } },
  ], { x: 0.7, y: 1.5, w: 4.3, h: 2.1, fontFace: "Consolas", fontSize: 11.5, color: INK, valign: "middle", margin: 0 });
  s.addText("Le feature entrano standardizzate (es. sodio: media 641 mg, dev. std 661 mg). Se P ≥ 0,5 il prodotto è classificato ipercalorico.", { x: 0.5, y: 3.85, w: 4.6, h: 0.7, fontFace: BODY, fontSize: 10.5, color: INK, valign: "top", margin: 0 });
  caveat(s, 0.5, 4.55, 4.6, 0.5, "Calcolo a mano e predict_proba danno lo stesso valore: 0,5200.");
  img(s, FIG2("sigmoid.png"), 5.35, 1.4, 4.2, 3.65);
  s.addNotes(
    "Come funziona concretamente la regressione logistica? Calcola una somma pesata delle feature standardizzate, z, e la trasforma in una probabilità tra 0 e 1 con la funzione sigmoide.\n" +
    "Questa è l'equazione vera del nostro modello: intercetta −4,03, poi 2,46 per i grassi saturi, 2,29 per il sodio, e così via. L'intercetta molto negativa riflette che la classe ipercalorica è rara.\n" +
    "Nel notebook l'ho verificata a mano su un prodotto, la Crispy Chicken Farmhouse Salad di Arby's, 430 kcal reali: z vale 0,08 e la probabilità 0,52, identica a quella di predict_proba. Essendo sopra 0,5, il modello la classifica ipercalorica anche se non lo è: un esempio di caso al limite.\n" +
    "La soglia 0,5 è quella di default: abbassandola troverei più ipercalorici ma con più falsi allarmi."
  );
}

// ================= 15. Matrice di confusione =================
{
  const s = contentSlide(Q1, "Sul test set il modello trova 40 ipercalorici su 44, al prezzo di 14 falsi allarmi", SRC_NB + " (sezione 17) · 265 prodotti mai visti in addestramento");
  s.addText("predetto < 600", { x: 1.6, y: 1.4, w: 1.9, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTED, align: "center", margin: 0 });
  s.addText("predetto ≥ 600", { x: 3.6, y: 1.4, w: 1.9, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTED, align: "center", margin: 0 });
  s.addText("reale\n< 600", { x: 0.5, y: 1.75, w: 1.0, h: 1.55, fontFace: BODY, fontSize: 10, color: MUTED, align: "right", valign: "middle", margin: 0 });
  s.addText("reale\n≥ 600", { x: 0.5, y: 3.4, w: 1.0, h: 1.55, fontFace: BODY, fontSize: 10, color: MUTED, align: "right", valign: "middle", margin: 0 });
  const cells = [[207, "veri negativi", 0, 0, COOL], [14, "falsi positivi", 1, 0, "F6D3E0"], [4, "falsi negativi", 0, 1, "F6D3E0"], [40, "veri positivi", 1, 1, HOT]];
  cells.forEach(([n, lab, cx, cy, color]) => {
    const x = 1.6 + cx * 2.0, y = 1.75 + cy * 1.65;
    const dark = color === COOL || color === HOT;
    card(s, x, y, 1.9, 1.55, color);
    s.addText(String(n), { x, y: y + 0.2, w: 1.9, h: 0.75, fontFace: HEAD, fontSize: 32, bold: true, color: dark ? WHITE : INK, align: "center", margin: 0 });
    s.addText(lab, { x, y: y + 0.95, w: 1.9, h: 0.35, fontFace: BODY, fontSize: 10.5, color: dark ? WHITE : INK, align: "center", margin: 0 });
  });
  callout(s, 6.1, 1.3, 3.4, "93,2%", "accuracy: (207 + 40) / 265, contro 83,4% della baseline");
  callout(s, 6.1, 2.35, 3.4, "91%", "recall: 40 ipercalorici trovati su 44", NAVY);
  callout(s, 6.1, 3.4, 3.4, "74%", "precision: 40 veri su 54 segnalati · F1 = 0,82", NAVY);
  caveat(s, 6.1, 4.45, 3.4, 0.6, "Errori al limite: i 14 falsi allarmi sono tutti tra 430 e 590 kcal, quasi tutti molto salati.");
  s.addNotes(
    "Sul test set, che il modello non ha mai visto, la matrice di confusione è questa. Dei 44 ipercalorici ne trova 40: recall 91%. In cambio segnala 14 prodotti che non lo sono: la precision è 74%.\n" +
    "L'accuracy è 93,2%, quasi 10 punti sopra la baseline.\n" +
    "È un compromesso voluto, grazie a class_weight balanced: per un consumatore è peggio non essere avvisato di un panino da 700 kcal che ricevere un avviso su uno da 550.\n" +
    "Gli errori sono sensati. I 14 falsi allarmi stanno tutti tra 430 e 590 kcal, vicini alla soglia, e sono quasi tutti molto salati: per esempio il Mac & Cheese Family di KFC, 540 kcal e 2220 mg di sodio. I 4 sfuggiti sono, per esempio, i 6 Chicken Tenders di Wendy's (650 kcal) e la Cheese Pizza di Subway (680)."
  );
}

// ================= 16. ROC =================
{
  const s = contentSlide(Q1, "AUC 0,979: il modello ordina quasi perfettamente i prodotti per probabilità", SRC_NB + " (sezione 18) · test set");
  img(s, FIG1("roc.png"), 0.5, 1.35, 4.3, 3.75);
  card(s, 5.3, 1.3, 4.2, 0.82, TEALBG);
  s.addText([
    { text: "AUC = Area Under the Curve", options: { bold: true, color: NAVY, breakLine: true } },
    { text: "l'area sotto la curva ROC: vale 0,5 per un modello che tira a caso e 1 per un modello perfetto", options: { color: INK } },
  ], { x: 5.42, y: 1.34, w: 3.96, h: 0.74, fontFace: BODY, fontSize: 10, valign: "middle", margin: 0 });
  callout(s, 5.3, 2.12, 4.2, "0,979", "AUC: preso a caso un ipercalorico e un normale, nel 97,9% dei casi il primo ha probabilità più alta");
  callout(s, 5.3, 3.2, 4.2, "0,5", "AUC della scelta casuale (diagonale tratteggiata)", NAVY);
  caveat(s, 5.3, 4.2, 4.2, 0.95, "La curva mostra tutte le soglie insieme: ogni punto è una coppia (falsi positivi, veri positivi). L'AUC non dipende dalla soglia 0,5 né dallo sbilanciamento delle classi.");
  s.addNotes(
    "La curva ROC mostra il comportamento del modello per tutte le soglie possibili: sull'asse x la frazione di falsi positivi, sull'asse y quella di veri positivi.\n" +
    "AUC significa Area Under the Curve: è l'area sotto la curva ROC, un numero tra 0,5 e 1.\n" +
    "Un modello che tira a caso sta sulla diagonale, AUC 0,5; uno perfetto sale subito in alto a sinistra, AUC 1.\n" +
    "Il nostro ha AUC 0,979. L'interpretazione: se prendo a caso un prodotto ipercalorico e uno normale, nel 97,9% dei casi il modello dà al primo una probabilità più alta.\n" +
    "È una metrica utile qui perché non dipende dalla soglia e non viene gonfiata dallo sbilanciamento delle classi, al contrario dell'accuracy."
  );
}

// ================= 17. Dimensione del dataset =================
{
  const s = contentSlide(Q1, "1324 prodotti bastano: raddoppiando i dati di training l'AUC crescerebbe solo di 0,004", SRC_NB + " (sezione 18.1) · learning_curve, CV a 5 fold sul training+validation");
  img(s, FIG2("learning.png"), 0.4, 1.4, 5.6, 3.6);
  callout(s, 6.3, 1.3, 3.2, "0,951 → 0,985", "AUC di validazione da 84 a 847 prodotti");
  callout(s, 6.3, 2.45, 3.2, "+0,004", "nella seconda metà della curva (da 411 a 847): è quasi piatta", NAVY);
  caveat(s, 6.3, 3.75, 3.2, 1.3, "Training ≈ 0,99 e validazione 0,985 sono vicine: niente overfitting forte. Aiuterebbero variabili nuove (peso della porzione), non più righe.");
  s.addNotes(
    "Una domanda naturale è se 1324 prodotti siano pochi. Per rispondere con dei dati uso una curva di apprendimento: addestro lo stesso modello su porzioni crescenti del training e misuro l'AUC in cross-validation.\n" +
    "Con 84 prodotti l'AUC di validazione è 0,951; con 411 è 0,980; con 847 è 0,985. Nella seconda metà guadagna solo 0,004: la curva è quasi piatta.\n" +
    "Inoltre la curva di training, grigia, e quella di validazione, magenta, sono vicine: il modello non sta memorizzando i dati.\n" +
    "Conclusione: per questo modello le righe bastano. Una regola pratica dice almeno 10 eventi per variabile; qui ne abbiamo circa 6, 133 positivi nel training per 21 feature, ma la regolarizzazione L2 compensa, e la curva lo conferma."
  );
}

// ================= 18. Intervalli di confidenza =================
{
  const s = contentSlide(Q1, "Dove si sente la dimensione è nell'incertezza: la recall sta tra 82% e 98%", SRC_NB + " (sezione 18.1) · bootstrap, 1000 ricampionamenti del test set");
  img(s, FIG2("ci.png"), 0.4, 1.5, 5.6, 2.6);
  callout(s, 6.3, 1.3, 3.2, "44", "ipercalorici nel test: ogni errore sposta la recall di oltre 2 punti");
  callout(s, 6.3, 2.45, 3.2, "> 83,4%", "anche l'estremo basso dell'accuracy (89,8%) supera la baseline", NAVY);
  caveat(s, 0.5, 4.3, 9.0, 0.75, "Bootstrap: estraggo con reinserimento 265 prodotti dal test, ricalcolo la metrica, ripeto 1000 volte; il 2,5° e il 97,5° percentile danno l'intervallo al 95%.");
  s.addNotes(
    "Se le righe bastano per il modello, dove si sente la dimensione? Nella precisione delle stime.\n" +
    "Con il bootstrap ricampiono il test set 1000 volte e ricalcolo ogni metrica: ottengo intervalli di confidenza al 95%. L'accuracy sta tra 89,8 e 95,8%; l'AUC tra 0,962 e 0,991; la recall, la più incerta, tra 82 e 98%. Il motivo è che nel test ci sono solo 44 ipercalorici: ogni errore in più o in meno sposta la recall di più di 2 punti.\n" +
    "La buona notizia: anche l'estremo inferiore dell'accuracy resta sopra la baseline dell'83,4%. Il miglioramento è reale, non fortuna."
  );
}

// ================= 19. Coefficienti =================
{
  const s = contentSlide(Q1, "Grassi saturi e sodio pesano di più: +1 deviazione standard di grassi saturi moltiplica gli odds per 11,7", SRC_NB + " (sezione 19) · coefficienti sulle feature standardizzate");
  img(s, FIG2("coef.png"), 0.4, 1.4, 5.6, 3.65);
  callout(s, 6.3, 1.3, 3.2, "× 11,7", "odds ratio dei grassi saturi: e^2,46, per ~5,5 g in più");
  callout(s, 6.3, 2.45, 3.2, "× 9,8", "odds ratio del sodio: e^2,29, per ~660 mg in più", NAVY);
  callout(s, 6.3, 3.6, 3.2, "× 0,37", "Chick-fil-A rispetto ad Arby's, a parità di nutrienti", COOL);
  s.addNotes(
    "Poiché le feature sono standardizzate, posso confrontare direttamente i coefficienti. In magenta quelli che spingono verso 'ipercalorico', in blu quelli che spingono verso 'normale'.\n" +
    "Il più forte è quello dei grassi saturi, 2,46. Elevando e alla 2,46 ottengo l'odds ratio, 11,7: per ogni deviazione standard in più, circa 5,5 grammi, gli odds di essere ipercalorico si moltiplicano per quasi 12. Per il sodio l'odds ratio è 9,8.\n" +
    "Anche le fibre hanno un coefficiente positivo: probabilmente indicano porzioni più grandi, con più pane o tortilla.\n" +
    "Le catene si leggono rispetto ad Arby's, il riferimento: Chick-fil-A ha odds ratio 0,37, cioè a parità di nutrienti i suoi prodotti superano la soglia meno spesso.\n" +
    "Attenzione: un odds ratio non è una probabilità moltiplicata per 11,7, ma un rapporto tra odds, cioè tra p/(1−p)."
  );
}

// ================= 20. Tre metodi =================
{
  const s = contentSlide(Q1, "Tre metodi indipendenti concordano: grassi saturi e sodio sono le variabili più importanti", SRC_NB + " (sezione 20.1) · Mann-Whitney U, chi-quadrato con Bonferroni, permutation importance (30 ripetizioni)");
  img(s, FIG2("perm.png"), 0.4, 1.4, 4.7, 3.2);
  s.addText("permutation importance: calo di AUC sul test", { x: 0.4, y: 4.6, w: 4.7, h: 0.3, fontFace: BODY, fontSize: 9, italic: true, color: MUTED, align: "center", margin: 0 });
  const H = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, align: "center" } });
  const hi = (t) => ({ text: t, options: { bold: true, color: HOT, align: "center" } });
  const c = (t) => ({ text: t, options: { align: "center" } });
  const rows = [
    [H("Variabile"), H("|coef|"), H("Perm."), H("Test")],
    ["sat_fat_g", hi("1°"), hi("1°"), hi("1°")],
    ["sodium_mg", hi("2°"), hi("2°"), hi("2°")],
    ["fiber_g", c("4°"), c("3°"), c("4°")],
    ["sugar_g", c("3°"), c("4°"), c("8°")],
    ["cholesterol_mg", c("10°"), c("11°"), hi("3°")],
  ];
  s.addTable(rows, { x: 5.4, y: 1.4, w: 4.1, colW: [1.55, 0.85, 0.85, 0.85], fontFace: BODY, fontSize: 10.5, color: INK, border: { type: "solid", pt: 0.5, color: "D9D9D9" }, rowH: 0.32, valign: "middle" });
  s.addText([
    { text: "Test: effetto r di Mann-Whitney (continue), V di Cramér (categoriche)", options: { bullet: true, breakLine: true } },
    { text: "Catena: V = 0,33 · is_salad non significativa (V = 0,03)", options: { bullet: true } },
  ], { x: 5.4, y: 3.4, w: 4.1, h: 0.7, fontFace: BODY, fontSize: 9.5, color: INK, valign: "top", margin: 0 });
  caveat(s, 5.4, 4.15, 4.1, 0.9, "Colesterolo: molto diverso tra le classi (r = 0,73) ma ridondante, già spiegato da grassi saturi e sodio. Lo zucchero fa il contrario.");
  s.addNotes(
    "L'ultima richiesta era identificare le variabili importanti con metodi statistici. I coefficienti da soli non bastano, quindi li confronto con altri due metodi indipendenti.\n" +
    "Primo: test statistici sui dati grezzi, una variabile alla volta. Per le continue uso Mann-Whitney U, che non assume distribuzioni normali; per le categoriche il chi-quadrato. Con molti test applico la correzione di Bonferroni. Siccome con 1300 campioni quasi tutto risulta significativo, ordino per dimensione dell'effetto: r per Mann-Whitney, V di Cramér per il chi-quadrato.\n" +
    "Secondo: la permutation importance, nel grafico. Mescolo a caso i valori di una feature nel test e misuro quanto peggiora l'AUC: se mescolare i grassi saturi fa perdere 0,113, il modello dipendeva molto da loro.\n" +
    "Risultato: grassi saturi e sodio sono primo e secondo con tutti e tre i metodi. Il caso interessante è il colesterolo: terzo nei test ma ultimo per il modello, perché è correlato con grassi saturi e sodio e non aggiunge informazione nuova. Lo zucchero fa il contrario: da solo separa poco, ma a parità di grassi e sodio aiuta."
  );
}

// ================= 21. Sezione 2 =================
{
  const s = divider(2, "Quale catena ha i piatti più calorici?", "Prima di confrontare le catene bisogna confrontare oggetti dello stesso tipo.");
  s.addNotes("Passiamo alla seconda domanda. Qui non serve un modello: il problema è fare un confronto equo tra le catene.");
}

// ================= 22. Confondente =================
{
  const s = contentSlide(Q2, "Confrontare tutti i prodotti non è equo: metà delle righe di KFC e McDonald's sono bevande", SRC_NB + " (sezione 12.1) · % di prodotti con is_drink = 1");
  img(s, FIG2("drinks.png"), 0.4, 1.4, 5.4, 3.65);
  callout(s, 6.1, 1.3, 3.4, "53% vs 0%", "bevande tra i prodotti di KFC e tra quelli di Subway, Sonic, Arby's…");
  callout(s, 6.1, 2.45, 3.4, "Confondente", "la fonte decide sia quale catena osservo sia che tipo di prodotti (e quindi quante calorie) misuro", NAVY);
  caveat(s, 6.1, 3.75, 3.4, 1.3, "Correttivo in due passi: tolgo bevande e condimenti (tutti i cibi), poi tengo solo i piatti principali.");
  s.addNotes(
    "Per la domanda 2 la tentazione è calcolare la media delle calorie per catena su tutti i prodotti. Sarebbe un confronto sbagliato.\n" +
    "Il grafico mostra la quota di bevande: per KFC e McDonald's sono più della metà delle righe; per le catene di TidyTuesday, in ocra, sono zero, perché quella fonte non le contiene.\n" +
    "Una catena con tante bibite light sembrerebbe leggera non per quello che cucina, ma per come è stata raccolta la fonte. È un confondente: la fonte influenza sia quale catena osservo sia quante calorie misuro.\n" +
    "La soluzione è confrontare oggetti dello stesso tipo: prima tolgo bevande e condimenti, poi tengo solo i piatti principali."
  );
}

// ================= 23. Piatti principali =================
{
  const s = contentSlide(Q2, "Tra i piatti principali Subway è la più calorica, ma il vincitore dipende dalla definizione", SRC_NB + " (sezione 12.3) · 364 piatti principali di 10 catene, Pizza Hut esclusa (solo pizze)");
  img(s, FIG2("mains.png"), 0.4, 1.4, 5.6, 3.75);
  callout(s, 6.3, 1.3, 3.2, "735 kcal", "mediana di Subway; media 682 e 66% dei piatti ≥ 600: vince su tutte e tre le misure");
  callout(s, 6.3, 2.45, 3.2, "Sonic 570", "vinceva considerando tutti i cibi: la classifica cambia con la definizione", NAVY);
  caveat(s, 6.3, 3.75, 3.2, 1.3, "Subway elenca molti Footlong (30 cm): confrontiamo piatti, non grammi. In testa ci sono soprattutto catene TidyTuesday: il confondente è ridotto, non eliminato.");
  s.addNotes(
    "Riconosco i piatti principali con espressioni regolari sul nome: burger, sandwich, wrap, chicken, taco, burrito. Escludo contorni, dessert, insalate, salse e colazioni. Pizza Hut è esclusa perché la sua fonte contiene solo pizze.\n" +
    "Restano 364 piatti. Subway vince su tutte e tre le misure: mediana 735 kcal, media 682, e due piatti su tre superano le 600 kcal. Seguono Sonic e Burger King; i più leggeri sono KFC, Chick-fil-A e Taco Bell.\n" +
    "Devo però essere onesto: considerando tutti i cibi vinceva Sonic, con 570. Il vincitore dipende dalla definizione. In più Subway elenca molti Footlong, panini da 30 centimetri: confronto piatti, non grammi, e solo McDonald's ha il peso della porzione.\n" +
    "Notate i colori: in testa ci sono soprattutto catene della fonte TidyTuesday. Il confondente è ridotto, ma non eliminato."
  );
}

// ================= 24. Conclusioni =================
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  pageNum++;
  s.addText("CONCLUSIONI", { x: 0.6, y: 0.45, w: 8.8, h: 0.3, fontFace: BODY, fontSize: 9, bold: true, color: ACCENT, charSpacing: 2, margin: 0 });
  s.addText("Gli ipercalorici si riconoscono anche senza la formula delle calorie; la catena più calorica dipende da cosa si confronta", { x: 0.6, y: 0.85, w: 8.8, h: 1.1, fontFace: HEAD, fontSize: 21, bold: true, color: WHITE, valign: "top", margin: 0 });
  const k = [
    ["93,2%", "accuracy sul test, AUC 0,979, senza grassi totali, carboidrati e proteine"],
    ["2 su 21", "feature decisive: grassi saturi e sodio, prime per tutti e tre i metodi"],
    ["+0,004", "di AUC raddoppiando i dati: il limite non è il numero di righe"],
    ["735 kcal", "mediana dei piatti principali di Subway; ma con tutti i cibi vince Sonic"],
  ];
  k.forEach(([v, t], i) => {
    const x = 0.6 + i * 2.23;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 2.45, w: 2.05, h: 2.35, fill: { color: DARKCARD }, line: { color: DARKCARD } });
    s.addText(v, { x: x + 0.15, y: 2.6, w: 1.8, h: 0.7, fontFace: HEAD, fontSize: 24, bold: true, color: i === 3 ? "F27BA6" : (i === 2 ? "6CB4E8" : ACCENT), margin: 0 });
    s.addText(t, { x: x + 0.15, y: 3.35, w: 1.8, h: 1.35, fontFace: BODY, fontSize: 10.5, color: LIGHT, valign: "top", margin: 0 });
  });
  s.addNotes(
    "Per concludere, quattro numeri.\n" +
    "Domanda 1: sì, anche senza i macronutrienti che contengono la risposta, una regressione logistica riconosce i prodotti ipercalorici con il 93,2% di accuracy e AUC 0,979.\n" +
    "Le variabili decisive sono due su 21, grassi saturi e sodio, confermate da coefficienti, test statistici e permutation importance.\n" +
    "Il dataset è sufficiente: raddoppiando i dati l'AUC crescerebbe di 0,004. Il limite è l'incertezza delle stime sul test.\n" +
    "Domanda 2: tra i piatti principali vince Subway, ma con tutti i cibi vince Sonic. La conclusione più onesta è che Subway, Sonic e Burger King formano il gruppo più calorico.\n" +
    "La lezione metodologica: unire più fonti aumenta i dati ma introduce confondenti; prima di confrontare gruppi bisogna chiedersi se contengono gli stessi tipi di oggetti."
  );
}

// ================= 25. Limiti =================
{
  const s = contentSlide(null, "Limiti dei dati e del metodo", null);
  const lims = [
    ["Fonti diverse", "Anni 2017–2020 e una sola fonte per catena: l'effetto \"catena\" e l'effetto \"fonte\" non si possono separare."],
    ["Niente grammi", "Solo McDonald's ha il peso della porzione: impossibile confrontare le calorie per 100 g."],
    ["Parole chiave", "Bevande e piatti principali sono riconosciuti solo dal nome con regex: qualche prodotto finisce nel gruppo sbagliato."],
    ["Test set piccolo", "44 ipercalorici: recall con IC 95% da 82% a 98%. Solo dati USA: i risultati non si estendono ad altri Paesi."],
  ];
  s.addText("LIMITI", { x: 0.5, y: 1.3, w: 9, h: 0.25, fontFace: BODY, fontSize: 8.5, bold: true, color: HOT, charSpacing: 2, margin: 0 });
  lims.forEach(([h, t], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.65 + Math.floor(i / 2) * 1.85;
    card(s, x, y, 4.4, 1.7);
    s.addText(h, { x: x + 0.25, y: y + 0.18, w: 3.9, h: 0.4, fontFace: HEAD, fontSize: 14, bold: true, color: NAVY, margin: 0 });
    s.addText(t, { x: x + 0.25, y: y + 0.62, w: 3.9, h: 0.8, fontFace: BODY, fontSize: 11, color: INK, valign: "top", margin: 0 });
  });
  s.addNotes(
    "Quattro limiti principali.\n" +
    "Primo: le fonti sono di anni diversi e ogni catena viene da una sola fonte, quindi non posso separare l'effetto della catena da quello della fonte.\n" +
    "Secondo: solo McDonald's riporta il peso della porzione; senza i grammi non posso calcolare le calorie per 100 grammi, che sarebbe il confronto più corretto.\n" +
    "Terzo: riconoscere bevande e piatti dal nome con parole chiave è approssimativo.\n" +
    "Quarto: il test set ha solo 44 ipercalorici, quindi le metriche hanno intervalli ampi; e i risultati valgono solo per gli Stati Uniti.\n" +
    "Possibili sviluppi: aggiungere il peso delle porzioni, confrontare la regressione logistica con un modello non lineare come una Random Forest, e mettere l'imputazione dentro una Pipeline."
  );
}

// ================= 26. Fonti =================
{
  const s = contentSlide(null, "Fonti e strumenti", null);
  const src = [
    ["mcdonalds_us", "Kaggle · menu McDonald's USA con valori nutrizionali, peso della porzione e categoria (260 prodotti)"],
    ["multichain_us", "Kaggle · menu di Burger King, KFC, Taco Bell, Wendy's, Pizza Hut (791 prodotti)"],
    ["tidytuesday_us", "TidyTuesday 2018 · fastfood calories: Subway, Arby's, Sonic, Dairy Queen, Chick-fil-A (273 prodotti)"],
    ["Codice", "build_world_dataset.py (unione delle fonti) · world_fastfood_classifier.ipynb (analisi e modello)"],
    ["Strumenti", "Python · pandas · NumPy · scikit-learn · SciPy · matplotlib · seaborn"],
  ];
  src.forEach(([h, t], i) => {
    const y = 1.45 + i * 0.7;
    s.addText(h, { x: 0.5, y, w: 2.2, h: 0.5, fontFace: BODY, fontSize: 12, bold: true, color: NAVY, valign: "middle", margin: 0 });
    s.addText(t, { x: 2.8, y, w: 6.7, h: 0.5, fontFace: BODY, fontSize: 11, color: INK, valign: "middle", margin: 0 });
    s.addShape(pres.shapes.LINE, { x: 0.5, y: y + 0.6, w: 9.0, h: 0, line: { color: "E0E0E0", width: 0.75 } });
  });
  s.addNotes("Queste sono le fonti dei dati e gli strumenti usati. Grazie per l'attenzione, sono pronto per le domande.");
}

const out = path.join(OUT_DIR, "Presentazione.pptx");
pres.writeFile({ fileName: out }).then((f) => console.log("Creato:", f));

const pptxgen = require("pptxgenjs");
const sizeOf = (f) => { const { execSync } = require("child_process");
  const [w, h] = execSync(`python3 -c "from PIL import Image;print(*Image.open('${f}').size)"`).toString().trim().split(" ").map(Number);
  return { w, h }; };
// applyTheme comes from the pptx skill; set PPTX_SKILL to its folder.
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const THEME = {
  name: "SJCABs connectome",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "222222", lt1: "FFFFFF", dk2: "2B2B33", lt2: "EEF3F2",
    accent1: "21918C", accent2: "440154", accent3: "FDE725", accent4: "3B528B",
    accent5: "5EC962", accent6: "8A8A8A", hlink: "21918C", folHlink: "3B528B",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.title = "Working with connectome data";
pres.author = "Alexander Bates";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.33, H = 7.5, M = 0.6;
const path = require("path");
const IMG = path.join(__dirname, "img") + "/";
const OUT = path.join(__dirname, "..", "..", "slides", "connectome_workshop_intro.pptx");
const CREDIT = "Figure: Bates, Pettit, Jefferis & Wilson, “The fly connectomes” primer";

pres.defineSlideMaster({
  title: "TITLE", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.2, w: W - 2 * M, h: 1.4, fontSize: 48, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.8, w: W - 2 * M, h: 1.2, fontSize: 20, color: "C9D6D4", valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.6, w: W - 2 * M, h: 1.2, fontSize: 44, bold: true, color: C.background1, valign: "middle", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.8, w: W - 2 * M, h: 1.0, fontSize: 20, color: "C9D6D4", valign: "top" }, text: "" } },
  ],
  slideNumber: { x: W - 1.0, y: H - 0.5, w: 0.6, h: 0.3, fontSize: 10, color: "C9D6D4" },
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.35, w: 8, h: 0.4, fontSize: 14, bold: true, color: C.accent1 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.7, w: W - 2 * M, h: 0.9, fontSize: 36, bold: true, color: C.text1, valign: "top", align: "left" }, text: "" } },
  ],
  slideNumber: { x: W - 1.0, y: H - 0.5, w: 0.6, h: 0.3, fontSize: 10, color: "8A8A8A" },
});

// helpers
function fitImage(slide, file, box, name) {
  const { w, h } = sizeOf(IMG + file);
  let iw = box.w, ih = (box.w * h) / w;
  if (ih > box.h) { ih = box.h; iw = (box.h * w) / h; }
  const x = box.x + (box.w - iw) / 2, y = box.y + (box.h - ih) / 2;
  slide.addImage({ path: IMG + file, x, y, w: iw, h: ih, objectName: name, altText: name });
  return { x, y, w: iw, h: ih };
}
function points(slide, items, box) {
  slide.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 10 } })),
    { x: box.x, y: box.y, w: box.w, h: box.h, fontSize: 18, color: C.text1, valign: "top", isTextBox: true, objectName: "points" });
}
function stat(slide, big, label, box) {
  slide.addText([
    { text: big, options: { fontSize: 54, bold: true, color: C.accent2, breakLine: true } },
    { text: label, options: { fontSize: 14, color: C.text1 } },
  ], { x: box.x, y: box.y, w: box.w, h: box.h, valign: "top", margin: 0, isTextBox: true, objectName: "stat" });
}
function credit(slide, text = CREDIT) {
  slide.addText(text, { x: M, y: H - 0.55, w: 10, h: 0.3, fontSize: 10, italic: true, color: "8A8A8A", margin: 0, isTextBox: true, objectName: "credit" });
}
function content(section, kicker, title) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(kicker, { placeholder: "kicker" });
  s.addText(title, { placeholder: "title" });
  return s;
}

// ---------- slides ----------
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Introduction" });
s.addText("working with connectome data", { placeholder: "title" });
s.addText("SJCABs 2027 · Alexander Bates and Sven Dorkenwald", { placeholder: "body" });
s.addNotes("Two hours, one notebook: lead/tutorial.ipynb. Every student picks a group of neurons and carries it through six tasks.");

s = content("Introduction", "today", "one group of neurons, seven questions");
const tasks = [
  ["1", "choose your neurons", "what is in the dataset, and where are my cells?"],
  ["2", "morphology", "what do they look like; where are inputs and outputs?"],
  ["3", "direct connectivity", "who do they talk to, and how strongly?"],
  ["4", "predictions", "what do transmitter and vesicle calls say, and when are they wrong?"],
  ["5", "influence", "what do they reach beyond their partners?"],
  ["6", "another animal", "does the same code work on a worm?"],
  ["7", "find features yourself", "can you train a detector from painted examples?"],
];
tasks.forEach(([n, t, q], i) => {
  const col = i % 2, row = Math.floor(i / 2);
  const x = M + col * 6.1, y = 1.8 + row * 1.25;
  s.addShape(pres.shapes.OVAL, { x, y: y + 0.1, w: 0.7, h: 0.7, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `task${n}-dot` });
  s.addText(n, { x, y: y + 0.1, w: 0.7, h: 0.7, fontSize: 24, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `task${n}-num` });
  s.addText([{ text: t, options: { fontSize: 20, bold: true, color: C.text1, breakLine: true } }, { text: q, options: { fontSize: 15, color: "555555" } }],
    { x: x + 0.9, y, w: 5.0, h: 1.2, valign: "top", margin: 0, isTextBox: true, objectName: `task${n}-text` });
});
s.addNotes("Change SELECTION at the top and every later cell follows. Default: navigation (EPG, PEN, PFL). Answers in tutorial_solutions.ipynb.");

pres.addSection({ title: "Where the data come from" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Where the data come from" });
s.addText("where the data come from", { placeholder: "title" });
s.addText("every number today is the output of a pipeline, errors included", { placeholder: "body" });

s = content("Where the data come from", "provenance", "image, segment, proofread, annotate");
fitImage(s, "primer_pipeline_coverage.png", { x: M, y: 1.75, w: W - 2 * M, h: 3.6 }, "pipeline figure");
points(s, [
  "Thousands of thin sections imaged by electron microscopy (EM)",
  "Neural networks segment cells and detect synapses; people correct (“proofread”) and annotate",
], { x: M, y: 5.5, w: W - 2 * M, h: 1.2 });
credit(s);
s.addNotes("Segmentation merges and splits, missed synapses and false synapses all survive into the tables. Proofreading fixes most of the large errors, not the small ones.");

s = content("Where the data come from", "today's datasets", "two adult female flies");
fitImage(s, "banner.png", { x: 6.6, y: 1.7, w: 6.1, h: 5.0 }, "dataset renderings");
stat(s, "~140,000", "neurons in FAFB / FlyWire (fafb_783): the brain", { x: M, y: 2.0, w: 5.6, h: 1.4 });
stat(s, "~160,000", "neurons in BANC (banc_888): brain and ventral nerve cord, motor system included", { x: M, y: 3.7, w: 5.6, h: 1.6 });
s.addText("The reference tutorial adds the male CNS, MANC and hemibrain.", { x: M, y: 5.6, w: 5.6, h: 0.6, fontSize: 15, color: "555555", margin: 0, isTextBox: true, objectName: "more datasets" });

pres.addSection({ title: "Tasks" });
s = content("Tasks", "task 1 · choose your neurons", "start with the metadata");
fitImage(s, "primer_metadata.png", { x: 5.2, y: 1.7, w: 7.5, h: 5.0 }, "metadata figure");
points(s, [
  "One row per neuron, one column per annotation",
  "super_class → cell_class → cell_sub_class → cell_type",
  "A cell type is the smallest group that looks and connects alike",
  "Presets: navigation, learning, vision, olfaction, neuropeptides, flight, walking",
], { x: M, y: 1.9, w: 4.4, h: 4.6 });
credit(s);

s = content("Tasks", "task 2 · morphology", "fly neurons are not arrows");
fitImage(s, "primer_axon_dendrite.png", { x: M, y: 1.7, w: 3.8, h: 5.0 }, "axon dendrite figure");
fitImage(s, "neurons_compartment.png", { x: 4.6, y: 1.7, w: 4.9, h: 4.3 }, "navigation neurons by compartment");
s.addText([{ text: "axon", options: { color: "EF553B", bold: true } }, { text: " · ", options: { color: "8A8A8A" } }, { text: "dendrite", options: { color: "00A8B5", bold: true } }, { text: "   navigation neurons, BANC", options: { color: "555555" } }],
  { x: 4.8, y: 6.1, w: 4.6, h: 0.35, fontSize: 14, margin: 0, isTextBox: true, objectName: "compartment key" });
stat(s, "28%", "of EPG output synapses lie on its axon (BANC)", { x: 9.8, y: 2.0, w: 3.0, h: 1.6 });
stat(s, "97%", "for PFL2: a textbook neuron", { x: 9.8, y: 3.9, w: 3.0, h: 1.4 });
credit(s, CREDIT + "; right: tutorial_completed.ipynb");
s.addNotes("Skeletons are trees of points. The split comes from where inputs and outputs lie (flow centrality). Students check it by counting synapses per compartment.");

s = content("Tasks", "task 3 · direct connectivity", "normalise by what the target receives");
s.addText([
  { text: "norm = count / post_total", options: { fontSize: 26, bold: true, color: C.accent2, breakLine: true } },
  { text: "20 synapses matter to a neuron with 200 inputs and barely register on one with 20,000.", options: { fontSize: 16, color: C.text1 } },
], { x: M, y: 1.9, w: 4.6, h: 1.9, valign: "top", margin: 0, isTextBox: true, objectName: "norm formula" });
points(s, [
  "Group by cell type: neurons of one type connect alike",
  "Rows send, columns receive",
  "One or two synapses may be segmentation error",
], { x: M, y: 4.1, w: 4.6, h: 2.6 });
fitImage(s, "matrix.png", { x: 5.5, y: 1.7, w: 7.2, h: 5.1 }, "navigation connectivity matrix");

s = content("Tasks", "task 4 · predictions", "a prediction is not a measurement");
stat(s, "4 of 7", "navigation cell types get the same predicted transmitter in BANC and FAFB", { x: M, y: 1.9, w: 5.4, h: 1.8 });
points(s, [
  "Transmitter: each synapse classified from its appearance; neuron takes the majority vote",
  "PFL1–3: acetylcholine in FAFB, tyramine or dopamine in BANC",
  "Dense core vesicles (DCVs) mark neuropeptide and monoamine release",
], { x: M, y: 4.0, w: 5.6, h: 2.8 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.8, y: 1.9, w: 5.9, h: 4.6, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.15, objectName: "question card" });
s.addText([
  { text: "Same species, same sex.", options: { fontSize: 22, bold: true, color: C.text1, breakLine: true } },
  { text: "Where the datasets disagree, at least one prediction is wrong.", options: { fontSize: 20, color: C.text1, breakLine: true } },
  { text: " ", options: { fontSize: 12, breakLine: true } },
  { text: "Check for experimental evidence before building a model on a predicted transmitter.", options: { fontSize: 18, italic: true, color: C.accent1 } },
], { x: 7.2, y: 2.2, w: 5.1, h: 4.0, valign: "top", margin: 0, isTextBox: true, objectName: "question text" });
s.addNotes("The classifier knows only the transmitters it was trained on. Errors track image quality and training balance. Eckstein et al. 2024.");

s = content("Tasks", "task 5 · influence", "how much wiring links A to B");
fitImage(s, "influence_score.png", { x: M, y: 1.7, w: W - 2 * M, h: 2.2 }, "influence model");
points(s, [
  "Each neuron's activity = weighted sum of its inputs (weights = norm); seeds get a constant drive",
  "Solve for the steady state; report log(score) + 24",
  "Linear and unsigned: not a firing-rate prediction",
], { x: M, y: 4.2, w: 6.3, h: 2.6 });
fitImage(s, "senses.png", { x: 7.1, y: 4.0, w: 5.6, h: 2.9 }, "senses reaching navigation neurons");
s.addNotes("Model from Ajabi, Drugowitsch and colleagues, used in the BANC paper. BANC holds both ends: sensory neurons in, motor neurons out.");

s = content("Tasks", "task 5 · influence", "BANC holds both ends of the nervous system");
fitImage(s, "primer_haltere_circuit.png", { x: M, y: 1.7, w: 7.4, h: 4.9 }, "haltere circuit figure");
fitImage(s, "effectors.png", { x: 8.2, y: 1.7, w: 4.5, h: 4.9 }, "effectors reached by navigation neurons");
credit(s, CREDIT + "; right: tutorial_completed.ipynb");

s = content("Tasks", "task 6 · another animal", "same tables, same code");
fitImage(s, "worm.png", { x: 6.0, y: 1.7, w: 6.7, h: 5.1 }, "C. elegans connectivity by class");
stat(s, "302", "neurons in C. elegans (Cook et al. 2019), each individually identified", { x: M, y: 1.9, w: 5.0, h: 1.6 });
points(s, [
  "Load into one metadata table and one edgelist",
  "Sensory → interneuron → motor → muscle, as in the fly",
  "The skills cover the larval fly, Platynereis and MICrONS",
], { x: M, y: 3.9, w: 5.2, h: 2.8 });

s = content("Tasks", "task 7 · find features yourself", "every prediction started as painted examples");
fitImage(s, "dcv_detect.png", { x: 7.4, y: 1.7, w: 5.3, h: 5.1 }, "DCV detection on a held-out cell");
points(s, [
  "8 FAFB cells with every dense core vesicle painted by hand in WEBKNOSSOS",
  "Train a small U-Net on 5 cells for about a minute; test on a cell it has not seen",
  "Score objects: found, missed, invented; precision, recall, F1",
  "Ground truth is a human prediction too",
], { x: M, y: 1.9, w: 6.4, h: 3.6 });
stat(s, "F1 ≈ 0.6", "best threshold, after one minute of training on a CPU", { x: M, y: 5.3, w: 6.4, h: 1.5 });
s.addText("yellow: painted · blue: predicted", { x: 7.4, y: 6.85, w: 5.3, h: 0.3, fontSize: 12, color: "555555", margin: 0, isTextBox: true, objectName: "detect key" });

pres.addSection({ title: "Next" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Next" });
s.addText("for your project", { placeholder: "title" });
s.addText("change DATASET and SELECTION, rerun · reference/ goes deeper in Python and R · skills/ lets an AI assistant run these analyses with you · cite the datasets you use", { placeholder: "body" });

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written");
})();

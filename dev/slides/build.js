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

// Two short groups per slide: the idea, then what to do about it.
function idea(slide, concept, practice, box) {
  const runs = [];
  const group = (label, lines, last) => {
    runs.push({ text: label, options: { fontSize: 13, bold: true, color: C.accent1, breakLine: true, paraSpaceAfter: 4 } });
    lines.forEach((t, i) => runs.push({ text: t, options: { fontSize: 17, color: C.text1, bullet: true, breakLine: !(last && i === lines.length - 1), paraSpaceAfter: 8 } }));
  };
  group("idea", concept, false);
  runs.push({ text: " ", options: { fontSize: 8, breakLine: true } });
  group("in practice", practice, true);
  slide.addText(runs, { x: box.x, y: box.y, w: box.w, h: box.h, valign: "top", margin: 0, isTextBox: true, objectName: "idea and practice" });
}

// ---------- slides ----------
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Introduction" });
s.addText("working with connectome data", { placeholder: "title" });
s.addText("SJCABs 2027 · Alexander Bates and Sven Dorkenwald", { placeholder: "body" });
s.addNotes("Two hours, one notebook (lead/tutorial.ipynb). Pick a group of neurons; carry it through seven tasks.");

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
    { x: x + 0.9, y, w: 5.0, h: 1.1, valign: "top", margin: 0, isTextBox: true, objectName: `task${n}-text` });
});
s.addNotes("Change SELECTION and every later cell follows. Default: navigation (EPG, PEN, PFL). Answers in tutorial_solutions.ipynb.");

s = content("Introduction", "why bother", "a shared reference, not a brain to boot up");
idea(s,
  ["Like a genome: results from many labs land on one map", "Each new constraint narrows what a circuit could be doing"],
  ["Use it to make a hypothesis; test it in the fly", "Synapse count predicts functional strength, roughly"],
  { x: M, y: 1.9, w: 5.8, h: 4.8 });
fitImage(s, "neurons_type.png", { x: 6.7, y: 1.8, w: 6.0, h: 4.8 }, "navigation neurons coloured by type");
s.addNotes("Primer framing: more than an anatomical curiosity, not a brain ready to boot up. The haltere circuit was derived from the connectome plus labels the wet lab had already pinned to it.");

pres.addSection({ title: "Where the data come from" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Where the data come from" });
s.addText("where the data come from", { placeholder: "title" });
s.addText("every number today is the output of a pipeline, errors included", { placeholder: "body" });

s = content("Where the data come from", "provenance", "stain, section, align, segment, proofread, type");
fitImage(s, "primer_pipeline_coverage.png", { x: M, y: 1.7, w: W - 2 * M, h: 3.3 }, "pipeline figure");
idea(s,
  ["FAFB: 7,062 sections at 40 nm, 1.5 years on one microscope", "Proofreading dominates the cost: ~20 edits per neuron"],
  ["Inputs are traced worse than outputs (fine twigs): check completion per dataset"],
  { x: M, y: 5.1, w: W - 2 * M, h: 1.9 });
credit(s);
s.addNotes("Synapses attached to an identified neuron, pre / post: FAFB 94% / 45%, maleCNS 94% / 42%, hemibrain 91% / 37%, MANC 90% / 45%, BANC 74% / 23%.");

s = content("Where the data come from", "today's datasets", "two adult female flies");
fitImage(s, "banner.png", { x: 6.6, y: 1.7, w: 6.1, h: 5.0 }, "dataset renderings");
stat(s, "~140,000", "neurons in the brain: FAFB / FlyWire (fafb_783)", { x: M, y: 1.9, w: 5.6, h: 1.3 });
stat(s, "+ ~20,000", "in the nerve cord: BANC (banc_888) has both, motor system included", { x: M, y: 3.4, w: 5.6, h: 1.5 });
s.addText([
  { text: "in practice", options: { fontSize: 13, bold: true, color: C.accent1, breakLine: true } },
  { text: "Choose a dataset for completion, coverage, stage and sex", options: { fontSize: 17, color: C.text1 } },
], { x: M, y: 5.2, w: 5.6, h: 1.2, valign: "top", margin: 0, isTextBox: true, objectName: "dataset practice" });

pres.addSection({ title: "Tasks" });
s = content("Tasks", "task 1 · choose your neurons", "think in cell types");
fitImage(s, "primer_metadata.png", { x: 6.0, y: 1.7, w: 6.7, h: 5.0 }, "metadata figure");
idea(s,
  ["Cell type: same shape, same partners, found again in the next animal", "~12,000 types; ~160 neurons per type in the optic lobe, ~5 elsewhere"],
  ["Start from the metadata", "Aggregate by type; some questions need single neurons"],
  { x: M, y: 1.9, w: 5.2, h: 4.8 });
credit(s);

s = content("Tasks", "task 2 · morphology", "fly neurons are not arrows");
fitImage(s, "primer_axon_dendrite.png", { x: M, y: 1.7, w: 3.3, h: 4.9 }, "axon dendrite figure");
fitImage(s, "neurons_compartment.png", { x: 4.0, y: 1.7, w: 4.3, h: 4.2 }, "navigation neurons by compartment");
s.addText([{ text: "axon", options: { color: "EF553B", bold: true } }, { text: " · ", options: { color: "8A8A8A" } }, { text: "dendrite", options: { color: "00A8B5", bold: true } }],
  { x: 4.2, y: 6.0, w: 4.0, h: 0.35, fontSize: 14, margin: 0, isTextBox: true, objectName: "compartment key" });
idea(s,
  ["~14% of connections are axo-axonic", "Axonal inputs tune release more than firing"],
  ["Ask where on a neuron a connection lands", "EPG: 28% of outputs on its axon; PFL2: 97%"],
  { x: 8.6, y: 1.9, w: 4.1, h: 4.8 });
credit(s, CREDIT + "; centre: tutorial_completed.ipynb");

s = content("Tasks", "task 3 · direct connectivity", "count synapses, then normalise");
idea(s,
  ["Synapse count roughly predicts strength", "~1% of a target's input can have clear effects"],
  ["norm = count / post_total (breaks on incomplete neurons)", "Threshold with care: weak edges recur least between animals"],
  { x: M, y: 1.9, w: 5.0, h: 4.8 });
fitImage(s, "matrix.png", { x: 5.8, y: 1.7, w: 6.9, h: 5.1 }, "navigation connectivity matrix");
s.addNotes("Haltere example: 23 synapses onto wing motor neuron b1 is 0.9% of its ~5,000 inputs. Type-to-type edges over 10 synapses recur in the other hemisphere and a second brain >90% of the time: 16% of edges, 79% of synapses.");

s = content("Tasks", "task 4 · predictions", "a prediction is not a measurement");
stat(s, "4 of 7", "navigation types get the same predicted transmitter in BANC and FAFB", { x: M, y: 1.9, w: 5.6, h: 1.7 });
idea(s,
  ["EM images also predict transmitter, DCVs, mitochondria", "~18% of fly neurons are glutamatergic: excite or inhibit"],
  ["Assign signs only where evidence allows", "PFL1–3: acetylcholine in FAFB, tyramine or dopamine in BANC"],
  { x: 6.8, y: 1.9, w: 5.9, h: 4.8 });
s.addText("Same species, same sex. Where datasets disagree, one prediction is wrong.", { x: M, y: 4.0, w: 5.6, h: 1.2, fontSize: 18, italic: true, color: C.accent1, margin: 0, isTextBox: true, objectName: "disagreement" });
s.addNotes("~50 neuropeptide genes; which one a neuron uses is hard to tell, but the DCVs that carry them can be detected. Transmitter classifier: Eckstein et al. 2024.");

s = content("Tasks", "task 5 · influence", "how much wiring links A to B");
fitImage(s, "influence_score.png", { x: M, y: 1.7, w: W - 2 * M, h: 2.0 }, "influence model");
idea(s,
  ["Linear model: hold activity at the seeds, read the steady state", "Unsigned: how much, not which direction"],
  ["Fewer than 5 hops separate any two neurons: look beyond partners", "Sensors and effectors are the clearest labels"],
  { x: M, y: 3.9, w: 6.4, h: 3.0 });
fitImage(s, "senses.png", { x: 7.2, y: 3.8, w: 5.5, h: 3.1 }, "senses reaching navigation neurons");
s.addNotes("About half of shortest paths between neuron pairs include a glutamatergic link of unknown sign, which is why signed influence is hard. Shortest-path and max-flow methods suit a chosen source and target.");

s = content("Tasks", "task 5 · influence", "BANC holds both ends");
fitImage(s, "primer_haltere_circuit.png", { x: M, y: 1.7, w: 7.4, h: 4.9 }, "haltere circuit figure");
fitImage(s, "effectors.png", { x: 8.2, y: 1.7, w: 4.5, h: 4.9 }, "effectors reached by navigation neurons");
credit(s, CREDIT + "; right: tutorial_completed.ipynb");
s.addNotes("Haltere afferents reach wing and neck motor neurons in one synapse, and the compass through an ascending neuron. PFL2 and PFL3 supply ~5% of DNa03 and DNb01 input in BANC and the male CNS.");

s = content("Tasks", "task 6 · other animals", "same tables, same code");
fitImage(s, "worm.png", { x: 6.0, y: 1.6, w: 6.7, h: 2.6 }, "C. elegans connectivity by class");
fitImage(s, "platynereis.png", { x: 6.0, y: 4.3, w: 6.7, h: 2.6 }, "Platynereis connectivity by segment");
stat(s, "302 · 1,627", "neurons in C. elegans (Cook et al. 2019) and the Platynereis larva (Verasztó et al. 2025)", { x: M, y: 1.9, w: 5.2, h: 1.5 });
idea(s,
  ["Input shares vary less between animals than raw counts", "A segmented body wires segment by segment"],
  ["One connectome is n = 2: check both hemispheres", "Compare animals by share, not count"],
  { x: M, y: 3.6, w: 5.2, h: 3.3 });
s.addNotes("Haltere afferents make 3x as many synapses onto wing motor neurons in MANC as in BANC, but a similar share of input (1.5% and 1.3%). Platynereis: the three-day larva, whole body, 2,675 skeletons and 26,881 synapses; segments 1 to 3 and the pygidium take most input from themselves, the head feeds every segment. Photoreceptors send almost all output to IN1.");

s = content("Tasks", "task 7 · find features yourself", "every prediction started as painted examples");
fitImage(s, "dcv_detect.png", { x: 7.4, y: 1.7, w: 5.3, h: 5.1 }, "DCV detection on a held-out cell");
idea(s,
  ["DCVs carry neuropeptides; a network can find them", "Ground truth is a human prediction too"],
  ["Paint every DCV in 3 sections of one cell body", "Train, then predict on cell bodies you never painted", "Score objects: found, missed, invented"],
  { x: M, y: 1.9, w: 6.4, h: 3.6 });
stat(s, "46", "cell bodies painted by an expert: yours is the 47th", { x: M, y: 5.4, w: 6.4, h: 1.4 });
s.addNotes("Students paint DCVs inside one FAFB soma (workshoplib/paint.py), train a small U-Net, predict on four unseen somata and score against the expert, inside each soma mask. Then a network trained on 8 expert somata is trained further on those plus the student's painting; training on the new painting alone makes it forget. Published detector: 46 somata + 8 neuropil cutouts per dataset.");
s.addText("yellow: painted · blue: predicted", { x: 7.4, y: 6.85, w: 5.3, h: 0.3, fontSize: 12, color: "555555", margin: 0, isTextBox: true, objectName: "detect key" });

pres.addSection({ title: "Next" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Next" });
s.addText("for your project", { placeholder: "title" });
s.addText("change DATASET and SELECTION, rerun · reference/ goes deeper · skills/ for an AI assistant · check results hold on both sides · cite the datasets", { placeholder: "body" });

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written");
})();

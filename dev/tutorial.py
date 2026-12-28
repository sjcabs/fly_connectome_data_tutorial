# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
# ---

# %% [markdown]
# # Working with connectome data
#
# **SJCABs 2027 · Alexander Bates and Sven Dorkenwald**
#
# A connectome is a synapse-level wiring diagram of a nervous system,
# reconstructed from electron microscope (EM) images. Over two hours you pick
# a group of neurons and follow it through seven common questions:
#
# | | Task | Question |
# |---|---|---|
# | 1 | Choose your neurons | What is in the dataset, and how do I find my cells? |
# | 2 | Morphology | What do they look like, and where are their inputs and outputs? |
# | 3 | Direct connectivity | Who do they talk to, and how strongly? |
# | 4 | Predictions | What can machine learning tell us about them, and when is it wrong? |
# | 5 | Influence | What do they affect beyond their direct partners? |
# | 6 | Another animal | Does the same code work on a worm? |
# | 7 | Find features yourself | Can you paint examples and train a detector on them? |
#
# **How to use this notebook.** Run cells in order (Shift+Enter). Replace the
# `...` in each **Your turn** cell. Answers are in `tutorial_solutions.ipynb`.
# Each task ends with pointers to the reference tutorial (`../reference/`) and
# to an AI skill (`../skills/`). You need neither today.
#
# The functions come from `workshoplib`, a small package in this folder. Each
# is short and commented; open the source to see how it works.

# %%
import importlib.util

import pandas as pd

from workshoplib import load_meta, select_neurons
from workshoplib.select import list_presets
from workshoplib import connectivity, influence, morphology, other_species, plotting, predictions

pd.set_option("display.max_rows", 30)

# Task 7 needs 383 MB of EM images: start that download now, in the background.
if importlib.util.find_spec("torch"):
    from workshoplib.detect import prefetch_ground_truth
    prefetch_ground_truth("fafb_783")

# %% [markdown]
# ## Task 1 · Choose your neurons
#
# ### Where the data came from
#
# Two connectomes of the adult female fruit fly, *Drosophila melanogaster*:
#
# - **FAFB / FlyWire** (`fafb_783`): the brain, about 140,000 neurons.
# - **BANC** (`banc_888`): brain *and* ventral nerve cord (the fly's spinal
#   cord), about 160,000 neurons, motor system included.
#
# Both came from the same pipeline. The nervous system is cut into thousands
# of thin sections and imaged by EM. Neural networks segment the images into
# cells and detect synapses. Hundreds of people then correct ("proofread") the
# segmentation and annotate cell types. Every number below inherits that
# pipeline's errors; task 4 returns to this.
#
# ![EM pipeline and dataset coverage](images/primer_pipeline_coverage.png)
#
# *Figure: Bates, Pettit, Jefferis & Wilson, "The fly connectomes" primer.*
#
# ### The metadata table
#
# Start with the metadata: one row per neuron, one column per annotation.

# %%
DATASET = "banc_888"        # or "fafb_783"

meta = load_meta(DATASET)
print(f"{len(meta):,} rows")
meta[["id", "side", "region", "super_class", "cell_class", "cell_sub_class", "cell_type",
      "neurotransmitter_predicted"]].sample(5, random_state=1)

# %% [markdown]
# Annotations form a hierarchy, coarse to fine:
# `super_class` → `cell_class` → `cell_sub_class` → `cell_type`.
# A cell type is the smallest group of neurons that look and connect alike.
# Most types have one to a few neurons per side.
#
# ![Annotation hierarchy and metadata](images/primer_metadata.png)
#
# *Figure: Bates, Pettit, Jefferis & Wilson, "The fly connectomes" primer.*

# %%
meta["super_class"].value_counts(dropna=False)

# %% [markdown]
# **Your turn.** How many different cell types does the dataset have, and
# which cell type has the most neurons?

# %%
# SOLUTION
print(meta["cell_type"].nunique(), "cell types")
meta["cell_type"].value_counts().head(5)
# END SOLUTION

# %% [markdown]
# ### Pick a selection
#
# Choose the neurons you will follow for the rest of the session. Start from
# a question you care about:

# %%
list_presets()

# %% [markdown]
# `select_neurons` takes a dataset and a preset or your own filter. It checks
# the selection and prints a summary.
#
# A filter is a dictionary of `{column: pattern}`. A neuron is kept when the
# column matches the pattern in full. `|` means "or" and `.*` means "anything":
#
# ```python
# {"cell_type": "LC4|LPLC2"}                       # two cell types
# {"cell_type": "PFL.*"}                           # every type starting with PFL
# {"cell_class": "mushroom_body_output_neuron", "side": "left"}    # both conditions
# ```
#
# On screen we follow `navigation` (EPG, PEN and PFL neurons of the central
# complex). **Change `SELECTION` to follow your own interest.** Every later
# cell uses it.

# %%
SELECTION = "navigation"

sel = select_neurons(DATASET, SELECTION, meta=meta)
sel.summary()

# %% [markdown]
# `sel.meta` is the metadata of your neurons and `sel.ids` their identifiers.
#
# **Your turn.** Are your neurons balanced between the left and right side of
# the brain? Count them per `side`.

# %%
# SOLUTION
sel.meta["side"].value_counts()
# END SOLUTION

# %% [markdown]
# > **Going further.** Reference chapter 01 (data access) covers every
# > metadata column and the other fly datasets (male CNS, MANC, hemibrain).
# > Skills: `connectome-data-access`, `connectome-choose-dataset`,
# > `connectome-select-neurons`.

# %% [markdown]
# ## Task 2 · Morphology
#
# A neuron's shape is stored as a **skeleton**: a tree of points, each with a
# position, radius and parent. Skeletons are small, so hundreds load at once.
# Without a prepared file for your selection, up to 30 are downloaded (about a
# minute the first time).

# %%
nodes = morphology.load_skeleton_nodes(sel)
nodes.head()

# %%
plotting.plot_neurons(sel, nodes, colour_by="cell_type")

# %% [markdown]
# ### Axons and dendrites
#
# Signals enter most neurons at the **dendrites** and leave from the **axon**.
# An algorithm split these skeletons into compartments from where each
# neuron's input and output synapses lie. The `label` column holds the result.
#
# ![Axon and dendrite of DNa16](images/primer_axon_dendrite.png)
#
# *Figure: Bates, Pettit, Jefferis & Wilson, "The fly connectomes" primer.*

# %%
plotting.plot_neurons(sel, nodes, colour_by="compartment")

# %% [markdown]
# **Your turn.** `morphology.compartment_cable(nodes)` gives the cable length
# (in micrometres) of each compartment of each neuron. Join it to the cell
# types in `sel.meta` and find the mean axon and dendrite length per cell
# type. Which type has the longest dendrites?

# %%
cable = morphology.compartment_cable(nodes)
# SOLUTION
cable_by_type = (
    cable.join(sel.meta.set_index("id")["cell_type"])
    .groupby("cell_type")[["axon", "dendrite"]]
    .mean()
    .round(0)
    .sort_values("dendrite", ascending=False)
)
cable_by_type
# END SOLUTION

# %% [markdown]
# ### Can we trust the split?
#
# Count synapses. If the split is right, most outputs fall on the axon and
# most inputs on the dendrite. The full synapse tables are too large to query
# live, so this uses an extract prepared for the presets (none for a custom
# selection; read on).

# %%
synapses = morphology.load_synapses(sel)
if synapses is not None:
    display(morphology.synapse_compartments(sel, synapses))

# %% [markdown]
# Fly neurons are less polarised than textbook neurons. Many have outputs on
# their dendrites and inputs on their axons. A neuron drawn as an arrow hides
# this.
#
# > **Going further.** Reference chapter 02 (morphology) covers meshes, NBLAST
# > and the split algorithm. Skills: `neuroanatomy-plot`,
# > `connectome-axon-dendrite`, `neuroanatomy-nblast`.

# %% [markdown]
# ## Task 3 · Direct connectivity
#
# Connectivity is stored as an **edgelist**: one row per connected pair, with
# its synapse count.

# %%
edges = connectivity.load_edges(sel)
print(f"{len(edges):,} connections into or out of your {len(sel)} neurons")
edges.head()

# %% [markdown]
# ### Why we normalise
#
# `count` is the number of synapses from `pre` to `post`. Raw counts mislead:
# 20 synapses matter to a neuron with 200 inputs and barely register on one
# with 20,000. So we divide by the target's total input (`post_total`). The
# result, `norm`, is the share of the target's input from this partner.
#
# **Your turn.** Compute it yourself and check it against the `norm` column.

# %%
# SOLUTION
my_norm = edges["count"] / edges["post_total"]
print("largest difference from the norm column:", (my_norm - edges["norm"]).abs().max())
# END SOLUTION

# %% [markdown]
# ### Connections within your selection
#
# Neuron-to-neuron matrices are large and noisy. Neurons of one type connect
# alike, so we group by cell type. Rows send (presynaptic); columns receive
# (postsynaptic).

# %%
matrix = connectivity.group_matrix(edges, meta, by="cell_type")
plotting.plot_matrix(matrix, title=f"{sel.name}: share of each type's input")

# %% [markdown]
# The same matrix as a network. Only connections that supply at least
# `minimum` of a type's input are drawn (2% here); try other values. If your
# types barely connect, the strongest links are drawn instead. That is a
# result too.

# %%
plotting.plot_graph(matrix, minimum=0.02, title=sel.name)

# %% [markdown]
# ### Partners outside your selection
#
# Who drives your neurons, and whom do they drive?

# %%
connectivity.top_partners(edges, meta, direction="inputs", how_many=10)

# %% [markdown]
# **Your turn.** List the top output partners. Then change `by` to
# `"super_class"` to see what broad kinds of neuron your selection talks to.

# %%
# SOLUTION
display(connectivity.top_partners(edges, meta, direction="outputs", how_many=10))
connectivity.top_partners(edges, meta, direction="outputs", by="super_class")
# END SOLUTION

# %% [markdown]
# **Discuss with your neighbour.** One or two synapses may be segmentation
# error, not biology. Where would you set a threshold, and how would you show
# your conclusion survives a different one?
#
# > **Going further.** Reference chapter 03 (connectivity) covers thresholds,
# > clustering by connectivity and comparing datasets. Skills:
# > `connectome-connectivity`, `viz-heatmap`, `viz-network`.

# %% [markdown]
# ## Break
#
# Five minutes. Ahead? Change `SELECTION` in task 1 and rerun from the top
# (Run → Run All Cells).

# %% [markdown]
# ## Task 4 · Predictions from the images
#
# EM images hold more than wiring. Neural networks read other features from
# them, delivered as extra columns:
#
# - **Transmitter.** A synapse's appearance predicts its fast transmitter.
#   Each synapse gets a prediction; each neuron takes the majority vote
#   (`neurotransmitter_predicted`) with a confidence (`neurotransmitter_score`).
# - **Dense core vesicles (DCVs).** Large vesicles that carry neuropeptides and
#   monoamines. A detector finds them; `dcv_density` is the share of the cell's
#   volume they fill, and `dcv_rich` flags types above a threshold.

# %%
predicted = predictions.load_predictions(sel)
predicted.head()

# %%
predictions.transmitter_by_type(predicted)

# %% [markdown]
# Neurons of one type should share a transmitter. A type split between two,
# or with a low score, is a warning.
#
# **Your turn.** For each cell type, find the median `neurotransmitter_score`
# and the median `dcv_density`. Which types would you trust least?

# %%
# SOLUTION
predicted.groupby("cell_type")[["neurotransmitter_score", "dcv_density"]].median().round(4).sort_values(
    "neurotransmitter_score"
)
# END SOLUTION

# %% [markdown]
# ### A prediction is not a measurement
#
# The next cell loads your cell types in the *other* dataset and compares
# predicted transmitters. Same species, same sex: the biology should agree.
# Where the datasets disagree, at least one prediction is wrong. Types present
# in one dataset only (nerve cord types, absent from FAFB) are counted apart.
#
# With `navigation`, look at PFL1-3: acetylcholine in FAFB, tyramine or
# dopamine in BANC. The classifier knows only the transmitters it was trained
# on, and its errors track image quality and training balance. Check for
# experimental evidence before building a model on a predicted transmitter.

# %%
other_dataset = "fafb_783" if DATASET == "banc_888" else "banc_888"
other_meta = load_meta(other_dataset)
shared_types = sel.meta["cell_type"].dropna().unique()
other = other_meta[other_meta["cell_type"].isin(shared_types)]

comparison = pd.DataFrame(
    {
        DATASET: sel.meta.groupby("cell_type")["neurotransmitter_predicted"].agg(lambda v: v.mode().iat[0] if v.notna().any() else None),
        other_dataset: other.groupby("cell_type")["neurotransmitter_predicted"].agg(lambda v: v.mode().iat[0] if v.notna().any() else None),
    }
)
# Only cell types that exist, with a prediction, in both datasets can be compared.
in_both = comparison.dropna()
print(f"{len(comparison) - len(in_both)} of {len(comparison)} cell types cannot be compared "
      f"(not in {other_dataset}, or no prediction)")
agree = in_both[DATASET] == in_both[other_dataset]
print(f"{agree.sum()} of {len(in_both)} comparable cell types agree")
in_both[~agree].head(20)

# %% [markdown]
# > **Going further.** Skills: `cell-neurotransmitter` (transmitter
# > predictions and their validation) and `dcv-data` (DCV and mitochondria
# > tables).

# %% [markdown]
# ## Task 5 · Influence
#
# Direct connectivity looks one synapse ahead, but signals travel further.
# **Influence** estimates how strongly activity in a set of "seed" neurons
# reaches every other neuron, over paths of any length.
#
# The model is simple. Each neuron's activity is the weighted sum of its
# inputs (weights = `norm` from task 3); the seeds get a constant drive; we
# solve for the steady state. It ignores sign and is linear. Read it as "how
# much wiring links A to B", not as a firing-rate prediction.
#
# Building the network takes a few seconds; each calculation after that is
# fast.

# %%
network = influence.InfluenceNetwork(DATASET)
print(f"{len(network.ids):,} neurons in the network")

# %%
scores = network.influence(sel.ids)      # your selection is the seed
scores.sort_values(ascending=False).head()

# %% [markdown]
# Raw scores span many orders of magnitude, so we use
# `adjusted influence = log(score) + 24`. A difference of 1 is a factor of
# about 2.7. Which cell types, other than its own, does your selection reach
# most strongly?

# %%
downstream = scores[~scores.index.isin(sel.ids)]
influence.influence_by_group(downstream, meta, by="cell_type").head(15)

# %% [markdown]
# **Your turn.** Summarise the same scores by `super_class`. How strongly does
# your selection reach `motor` and `descending` neurons compared with the rest?

# %%
# SOLUTION
influence.influence_by_group(downstream, meta, by="super_class")
# END SOLUTION

# %% [markdown]
# ### From senses to your neurons, and from your neurons to muscles
#
# BANC includes the nerve cord, so it holds both ends of the nervous system:
# sensory neurons in, motor neurons out. The BANC paper published influence
# from every kind of sensory neuron to every neuron, and from every neuron to
# every kind of effector. BANC only; FAFB skips these cells.
#
# ![Haltere circuit across five datasets](images/primer_haltere_circuit.png)
#
# *Figure: Bates, Pettit, Jefferis & Wilson, "The fly connectomes" primer.*

# %%
if DATASET == "banc_888":
    from_sensors = influence.published_influence(sel, "from_sensors")
    strongest = from_sensors.mean(axis=1).sort_values(ascending=False).head(15).index
    display(plotting.plot_matrix(from_sensors.loc[strongest], colour_label="adjusted influence",
                                 row_label="kind of sensory neuron", column_label="your neurons",
                                 title="Which senses reach your neurons?"))

# %%
if DATASET == "banc_888":
    to_effectors = influence.published_influence(sel, "to_effectors")
    strongest = to_effectors.mean(axis=1).sort_values(ascending=False).head(15).index
    display(plotting.plot_matrix(to_effectors.loc[strongest], colour_label="adjusted influence",
                                 row_label="kind of effector", column_label="your neurons",
                                 title="Which muscles and organs do your neurons reach?"))

# %% [markdown]
# **Discuss.** Does this fit what is known about your neurons? What
# experiment would test the strongest link you did not expect?
#
# > **Going further.** Reference chapter 04 (indirect connectivity) runs
# > influence across whole sensory systems and onto effectors. Skill:
# > `signal-influence-score`.

# %% [markdown]
# ## Task 6 · Another animal
#
# The nematode *C. elegans* had the first connectome (White et al. 1986).
# Here we use the adult hermaphrodite from Cook et al. (2019): 302 neurons,
# each individually identified. It loads into the same two tables, so the
# same functions work.

# %%
worm_meta, worm_edges = other_species.load_celegans()
print(f"{len(worm_meta)} cells, {len(worm_edges):,} connections")
worm_meta["super_class"].value_counts()

# %% [markdown]
# **Your turn.** Command interneuron AVAL drives backward crawling. List its
# ten strongest output partners (`worm_edges` rows with `pre == "AVAL"`,
# sorted by `count`). What kind of cell are they? Use `worm_meta`.

# %%
# SOLUTION
avals = worm_edges[worm_edges["pre"] == "AVAL"].sort_values("count", ascending=False).head(10)
avals.merge(worm_meta, left_on="post", right_on="id")[["post", "count", "norm", "super_class"]]
# END SOLUTION

# %% [markdown]
# The worm's whole nervous system fits in one heatmap, grouped by kind of cell:

# %%
worm_edges["pre_selected"] = True
worm_edges["post_selected"] = True
worm_matrix = connectivity.group_matrix(worm_edges, worm_meta, by="super_class")
plotting.plot_matrix(worm_matrix, title="C. elegans: share of each group's input")

# %% [markdown]
# Sensory neurons feed interneurons, which feed motor neurons and muscle.
# Same layout as the fly, with 500 times fewer neurons.
#
# Now a segmented animal. The three-day-old larva of the marine annelid
# *Platynereis dumerilii* was reconstructed whole, neurons, muscles, glands
# and cilia included (Verasztó et al. 2025): 2,675 skeletons, 26,881
# synapses. It ships with `workshoplib`, so no download.

# %%
pdu_meta, pdu_edges = other_species.load_platynereis()
print(f"{len(pdu_meta):,} skeletons, {pdu_edges['count'].sum():,} synapses")
pdu_meta["super_class"].value_counts()

# %% [markdown]
# **Your turn.** The larva swims towards light, steered by its eyes. Which
# cell types do the photoreceptors (`cell_type == "PRC"`) talk to? Sum
# their output synapses by postsynaptic cell type.

# %%
# SOLUTION
prc = pdu_meta.loc[pdu_meta["cell_type"] == "PRC", "id"]
prc_out = pdu_edges[pdu_edges["pre"].isin(prc)].merge(
    pdu_meta, left_on="post", right_on="id")
prc_out.groupby(["cell_type", "super_class"])["count"].sum().sort_values(ascending=False).head()
# END SOLUTION

# %% [markdown]
# Almost everything goes to one interneuron type, IN1: a short, dedicated
# eye circuit. Now group the whole body by segment. Skeletons without a
# cell body (`fragment`) have no segment, so leave them out.

# %%
segments = ["episphere", "segment_0", "segment_1", "segment_2", "segment_3", "pygidium"]
cells = pdu_meta[pdu_meta["segment"].isin(segments)]
pdu_edges["pre_selected"] = pdu_edges["pre"].isin(cells["id"])
pdu_edges["post_selected"] = pdu_edges["post"].isin(cells["id"])
segment_matrix = connectivity.group_matrix(pdu_edges, cells, by="segment")
segment_matrix = segment_matrix.reindex(index=segments, columns=segments, fill_value=0)
plotting.plot_matrix(segment_matrix, title="Platynereis: share of each segment's input")

# %% [markdown]
# The diagonal is bright: segments 1 to 3 and the tail (pygidium) take most
# of their input from themselves, a little from their neighbours. A
# segmented body gets a segmented nervous system. Two exceptions: the head
# (episphere) feeds every segment, and the small segment_0 is driven by the
# head and segment_1 rather than by itself.
#
# **Discuss.** The fly's ventral nerve cord also has one neuromere per leg
# pair. What would you group BANC's neurons by to ask the same question?
#
# > **Going further.** Skill: `connectome-other-species` (larval fly,
# > mouse visual cortex from MICrONS, and where to get each).

# %% [markdown]
# ## Task 7 · Find features in the images yourself
#
# Every prediction in task 4 came from a network trained on examples that
# people painted by hand. Here you paint the examples, train a network on
# them and run it on cell bodies it has never seen: dense core vesicles
# (DCVs) in FAFB.
#
# The images are 46 FAFB cell bodies (somata) from the DCV deposit on Harvard
# Dataverse, 6 sections each. An expert painted every DCV inside each soma,
# in WEBKNOSSOS. Pixels are 8 nm across; sections are 40 nm thick. The
# images (383 MB) began downloading when you ran the first cell; if that has
# not finished, the next cell waits for it.
#
# This task needs the `detect` environment (`pixi install -e detect`, which
# adds PyTorch). Without it the cells below are skipped.

# %%
if importlib.util.find_spec("torch") and importlib.util.find_spec("zarr"):
    from workshoplib import detect
    from workshoplib.paint import Painter
else:
    detect = None
    print("PyTorch is not installed: run `pixi install -e detect`, then restart the kernel.")

if detect is not None:
    somata = detect.load_ground_truth("fafb_783")   # {name: {"em", "dcv", "cell"}}
    example = somata["dcvsoma2"]
    display(detect.show(example["em"][2], example["dcv"][2], example["cell"][2],
                        names=("expert's DCVs", "soma"), title="One section of one cell body"))

# %% [markdown]
# DCVs are the large dark vesicles, about 80 nm across (10 pixels). Only
# vesicles inside the soma (red outline) were painted, so training and scoring
# look only there.
#
# **Paint.** Below are three sections of another soma, `dcvsoma285`. Paint
# every DCV inside the cyan line: drag to paint, switch to "erase" to fix
# mistakes, ◀ ▶ to change section. Missed DCVs teach the network that DCVs
# are background, so be thorough. About 80 DCVs; ten minutes.

# %%
PAINT_SOMA = "dcvsoma285"
PAINT_SECTIONS = [0, 2, 4]

if detect is not None:
    soma = somata[PAINT_SOMA]
    paint_em, paint_cell = soma["em"][PAINT_SECTIONS], soma["cell"][PAINT_SECTIONS]
    expert_dcv = soma["dcv"][PAINT_SECTIONS]
    painter = Painter(paint_em, region=paint_cell)
    display(painter)

# %% [markdown]
# When you are done, run the next cell. It reads your painting and compares
# it with the expert's. (If you painted nothing, it uses the expert's.)

# %%
if detect is not None:
    my_dcv = painter.labels & paint_cell
    if not my_dcv.any():
        print("Nothing painted: using the expert's painting instead.")
        my_dcv = expert_dcv
    print("Your painting, scored against the expert's:")
    display(detect.score(my_dcv, expert_dcv))
    mine = (paint_em, my_dcv, paint_cell)

# %% [markdown]
# **Train.** A U-Net takes an image and returns a "DCV or not" score for
# every pixel. Train one from scratch on your three sections: 300 steps,
# about two minutes on a CPU, seconds on a GPU.

# %%
if detect is not None:
    yours = detect.unet()
    losses = detect.train(yours, *mine, steps=300)
    losses.rolling(20).mean().plot(xlabel="training step", ylabel="loss (smoothed)", figsize=(6, 3))

# %% [markdown]
# **Predict** on four somata you have not seen, and score against the
# expert. A predicted DCV counts as found if it lies within 4 pixels of a
# painted one. **Precision** is the share of predictions that match;
# **recall** is the share of painted DCVs found; F1 combines the two.

# %%
TEST_SOMATA = ["dcvsoma2", "dcvsoma279", "dcvsoma155", "dcvsoma162"]

if detect is not None:
    probability = detect.predict(yours, example["em"])
    display(detect.show(example["em"][2], example["dcv"][2], (probability[2] > 0.5) & example["cell"][2],
                        names=("expert", "your network"), title="A cell body your network has not seen"))
    display(detect.evaluate(yours, somata, TEST_SOMATA))

# %% [markdown]
# **Add your painting to an expert's.** Three sections is little to learn
# from; the published detector learned from 54 painted cutouts. Train a
# network on eight of the expert's somata, then train it a little more on
# the expert's examples with yours added. (Training on yours alone makes a
# network forget what it learned before.)

# %%
EXPERT_SOMATA = ["dcvsoma338", "dcvsoma346", "dcvsoma307", "dcvsoma341",
                 "dcvsoma303", "dcvsoma99", "dcvsoma363", "dcvsoma216"]

if detect is not None:
    import copy

    expert = detect.sections(somata, EXPERT_SOMATA)
    expert_model = detect.unet()
    detect.train(expert_model, *expert, steps=300)
    tuned = copy.deepcopy(expert_model)
    detect.train(tuned, *detect.combine(expert, mine), steps=100, learning_rate=3e-4)

    models = {"your painting only": yours, "expert's somata": expert_model,
              "expert's, plus yours": tuned}
    display(pd.DataFrame({name: detect.evaluate(m, somata, TEST_SOMATA) for name, m in models.items()}).T)

# %% [markdown]
# **Your turn.** Each network outputs a probability; we called everything
# above 0.5 a DCV. For each network, find the threshold (0.5 to 0.95) with
# the best F1. Does adding your painting still help at the best threshold?

# %%
# SOLUTION
if detect is not None:
    best = {}
    for name, model in models.items():
        scores = pd.DataFrame({t: detect.evaluate(model, somata, TEST_SOMATA, t) for t in [0.5, 0.7, 0.8, 0.9, 0.95]}).T
        best[name] = scores["F1"].astype(float).idxmax(), scores["F1"].max()
    display(pd.DataFrame(best, index=["best threshold", "F1"]).T)
# END SOLUTION

# %% [markdown]
# **Discuss.** Where did you and the expert disagree, and who was right?
# Somata differ: some hold hundreds of DCVs per section, others a handful.
# Is one painted soma enough to teach the network that range? Ground truth is
# a human prediction too, with its own error rate.
#
# > **Going further.** Paint a second soma (change `PAINT_SOMA`) and add it.
# > The published detector was run over both brains; its output is the
# > `dcv_density` column from task 4. Skill: `dcv-data`.

# %% [markdown]
# ## What next
#
# You selected neurons, examined their shape, measured direct and indirect
# connections and tested the predictions attached to them. For your week-two
# project:
#
# - Change `DATASET` and `SELECTION` at the top and rerun.
# - Copy freely from `workshoplib`.
# - The reference tutorial goes deeper on each task, in Python and R.
# - `skills/` holds instructions that let an AI coding assistant run these
#   analyses with you. Check its work as you would your own.
# - Cite the datasets you use: the `connectome-citation` skill has the
#   references.

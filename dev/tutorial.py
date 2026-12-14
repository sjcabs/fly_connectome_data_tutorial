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
# A connectome is a wiring diagram of a nervous system at the level of single
# synapses, reconstructed from electron microscope (EM) images. In the next two
# hours you will pick a group of neurons that interests you and follow it
# through the questions people most often ask of a connectome:
#
# | | Task | Question |
# |---|---|---|
# | 1 | Choose your neurons | What is in the dataset, and how do I find my cells? |
# | 2 | Morphology | What do they look like, and where are their inputs and outputs? |
# | 3 | Direct connectivity | Who do they talk to, and how strongly? |
# | 4 | Predictions | What can machine learning tell us about them, and when is it wrong? |
# | 5 | Influence | What do they affect beyond their direct partners? |
# | 6 | Another animal | Does the same code work on a worm? |
#
# **How to use this notebook.** Run the cells in order (Shift+Enter). Cells
# marked **Your turn** have a `...` for you to replace. If you get stuck, the
# same notebook with answers is `tutorial_solutions.ipynb`. Each task ends with
# a pointer to the longer reference tutorial, which you do not need today.
#
# The functions come from `workshoplib`, a small package in this folder. They
# are short and commented: open the files when you want to see how something
# is done.

# %%
import pandas as pd

from workshoplib import load_meta, select_neurons
from workshoplib.select import list_presets
from workshoplib import connectivity, influence, morphology, other_species, plotting, predictions

pd.set_option("display.max_rows", 30)

# %% [markdown]
# ## Task 1 · Choose your neurons
#
# ### Where the data came from
#
# We use two connectomes of the adult female fruit fly, *Drosophila melanogaster*:
#
# - **FAFB / FlyWire** (`fafb_783`): a whole brain, about 140,000 neurons.
# - **BANC** (`banc_888`): a brain *and* ventral nerve cord (the fly's spinal
#   cord), about 160,000 neurons, so it also contains the motor system.
#
# Both were made the same way: a fly's nervous system was cut into thousands of
# ultra-thin sections and imaged by electron microscopy; a neural network
# segmented the images into cells and detected synapses; hundreds of people
# then corrected ("proofread") the automatic segmentation and named the cell
# types. Every number you see today is the output of that pipeline, so it
# carries the pipeline's errors. We come back to this in task 4.
#
# ### The metadata table
#
# The first table to open in any connectome is the metadata: one row per
# neuron, one column per annotation.

# %%
DATASET = "banc_888"        # or "fafb_783"

meta = load_meta(DATASET)
print(f"{len(meta):,} rows")
meta[["id", "side", "region", "super_class", "cell_class", "cell_sub_class", "cell_type",
      "neurotransmitter_predicted"]].sample(5, random_state=1)

# %% [markdown]
# The annotations form a hierarchy, from coarse to fine:
# `super_class` → `cell_class` → `cell_sub_class` → `cell_type`.
# A cell type is the smallest group of neurons that look and connect alike;
# most types have one to a few neurons per side of the brain.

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
# You now choose the neurons you will study for the rest of the session.
# Start from a question that interests you:

# %%
list_presets()

# %% [markdown]
# `select_neurons` takes a dataset and either a preset name or your own filter.
# It checks that the selection is usable and prints what it found.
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
# We will work through `navigation` on screen. **Change `SELECTION` to follow
# your own interest**: every later cell works on whatever you choose here.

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
# > **Going further.** Reference tutorial 01 (data access) explains every
# > metadata column, the other fly datasets (male CNS, MANC, hemibrain) and how
# > to query the live annotation servers.

# %% [markdown]
# ## Task 2 · Morphology
#
# A neuron's shape is stored as a **skeleton**: a tree of points, each with a
# position, a radius and a parent point. Skeletons are small enough to load
# hundreds at once. (If no prepared file is available for your selection, up
# to 30 skeletons are downloaded, which takes about a minute the first time.)

# %%
nodes = morphology.load_skeleton_nodes(sel)
nodes.head()

# %%
plotting.plot_neurons(sel, nodes, colour_by="cell_type")

# %% [markdown]
# ### Axons and dendrites
#
# Information flows through most neurons in one direction: in through the
# **dendrites**, out through the **axon**. The skeletons here were split into
# these compartments by an algorithm that looks at where each neuron's input
# and output synapses are. The `label` column holds the result.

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
# ### Is the split believable?
#
# A good check is to count synapses. If the split is right, most of a neuron's
# output synapses should sit on its axon and most of its inputs on its
# dendrites. (The full synapse tables are too large to query live, so this
# uses an extract prepared for the presets. If there is none for your
# selection, read on.)

# %%
synapses = morphology.load_synapses(sel)
if synapses is not None:
    display(morphology.synapse_compartments(sel, synapses))

# %% [markdown]
# Fly neurons are less strictly polarised than textbook neurons: many have
# output synapses on their dendrites and inputs on their axons. Keep this in
# mind whenever a figure draws a neuron as a simple arrow.
#
# > **Going further.** Reference tutorial 02 (neuron morphology) covers
# > meshes, NBLAST shape comparison and how the axon-dendrite split is computed.

# %% [markdown]
# ## Task 3 · Direct connectivity
#
# Connectivity is stored as an **edgelist**: one row per connected pair of
# neurons, with the number of synapses between them.

# %%
edges = connectivity.load_edges(sel)
print(f"{len(edges):,} connections into or out of your {len(sel)} neurons")
edges.head()

# %% [markdown]
# ### Why we normalise
#
# `count` is the number of synapses from `pre` to `post`. On its own it is hard
# to interpret: 20 synapses matter a lot to a small neuron with 200 inputs and
# little to a large one with 20,000. So we usually divide by the total input of
# the postsynaptic neuron (`post_total`). The result, `norm`, reads as "the
# share of the target's input that comes from this partner".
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
# Neuron-to-neuron matrices are large and noisy. Because neurons of one cell
# type connect alike, we group by cell type. Rows are the presynaptic (sending)
# types and columns the postsynaptic (receiving) types.

# %%
matrix = connectivity.group_matrix(edges, meta, by="cell_type")
plotting.plot_matrix(matrix, title=f"{sel.name}: share of each type's input")

# %% [markdown]
# The same matrix as a network. Only connections that provide at least
# `minimum` of a type's input are drawn (2% here). Try changing it. If your
# types barely connect to each other, the strongest connections are shown
# instead: that is a finding too.

# %%
plotting.plot_graph(matrix, minimum=0.02, title=sel.name)

# %% [markdown]
# ### Partners outside your selection
#
# Your neurons are part of a larger circuit. Who drives them, and whom do they
# drive?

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
# **Discuss with your neighbour.** A connection of one or two synapses may be a
# segmentation error rather than biology. Where would you set a threshold, and
# how would you check that your conclusion does not depend on it?
#
# > **Going further.** Reference tutorial 03 (connectivity analyses) covers
# > thresholds, clustering neurons by connectivity and comparing datasets.

# %% [markdown]
# ## Break
#
# Five minutes. If you are ahead, change `SELECTION` in task 1 and run the
# notebook again from the top (Run → Run All Cells).

# %% [markdown]
# ## Task 4 · Predictions from the images
#
# EM images hold more than wiring. Neural networks have been trained to read
# other features from them, and their output comes as extra columns:
#
# - **Transmitter.** The look of a synapse predicts which fast-acting
#   transmitter it releases. Predictions are made per synapse, then a neuron
#   takes the majority vote (`neurotransmitter_predicted`) with a confidence
#   (`neurotransmitter_score`).
# - **Dense core vesicles (DCVs).** Large vesicles that carry neuropeptides and
#   monoamines. A detector finds them in the images; `dcv_density` is the share
#   of the cell's volume they take up and `dcv_rich` marks cell types above a
#   threshold.

# %%
predicted = predictions.load_predictions(sel)
predicted.head()

# %%
predictions.transmitter_by_type(predicted)

# %% [markdown]
# Neurons of one cell type should release the same transmitter. A type that is
# split between two, or that has a low score, is a warning.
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
# Run the cell below. It loads the same cell types in the *other* dataset and
# compares the predicted transmitter. The two flies are the same species and
# sex, so the biology should agree. Where the datasets disagree, at least one
# prediction is wrong. (Cell types found in only one dataset, such as the
# nerve cord types that FAFB lacks, are counted separately.)
#
# With the `navigation` preset, look at the PFL neurons. The classifier only
# knows the transmitters it was trained on, and its errors depend on image
# quality and on how well each transmitter was represented in training. Before
# you build a model on a predicted transmitter, look for experimental evidence.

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
# > **Going further.** The reference chapter on predictions covers the
# > transmitter classifier, DCV and mitochondria detection, and how each was
# > validated.

# %% [markdown]
# ## Task 5 · Influence
#
# Direct connectivity looks one synapse ahead. But a signal keeps travelling:
# your neurons' partners have partners of their own. **Influence** estimates how
# strongly activity in a set of "seed" neurons reaches every other neuron
# through all paths of any length.
#
# The model is deliberately simple. Each neuron's activity is the weighted sum
# of the activity of its inputs (weights = `norm` from task 3), and the seed
# neurons are driven with a constant input. We solve for the activity every
# neuron settles at. It ignores whether synapses excite or inhibit, and it is
# linear, so read it as "how much wiring connects A to B", not as a prediction
# of firing rates.
#
# Building the network takes a few seconds; after that each calculation is fast.

# %%
network = influence.InfluenceNetwork(DATASET)
print(f"{len(network.ids):,} neurons in the network")

# %%
scores = network.influence(sel.ids)      # your selection is the seed
scores.sort_values(ascending=False).head()

# %% [markdown]
# Raw scores span many orders of magnitude, so we use
# `adjusted influence = log(score) + 24`. A difference of 1 is a factor of
# about 2.7 in raw influence. Which cell types does your selection reach most
# strongly, apart from itself?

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
# BANC includes the nerve cord, so it has both ends of the nervous system:
# sensory neurons coming in and motor neurons going out. The BANC paper
# published influence from every kind of sensory neuron to every neuron, and
# from every neuron to every kind of effector. (BANC only: this cell is skipped
# for FAFB.)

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
# **Discuss.** Does the picture fit what is known about your neurons? What
# experiment would test the strongest link you did not expect?
#
# > **Going further.** Reference tutorial 04 (indirect connectivity) derives
# > the influence model and compares it with path counting and graph traversal.

# %% [markdown]
# ## Task 6 · Another animal
#
# The nematode *C. elegans* was the first animal with a connectome (White et
# al. 1986); the version here is the adult hermaphrodite from Cook et al.
# (2019). It has 302 neurons, each with its own name. We load it into the same
# two tables you have used all session, so the same functions work.

# %%
worm_meta, worm_edges = other_species.load_celegans()
print(f"{len(worm_meta)} cells, {len(worm_edges):,} connections")
worm_meta["super_class"].value_counts()

# %% [markdown]
# **Your turn.** The command interneuron AVAL drives backward movement. List
# its ten strongest output partners (rows of `worm_edges` where `pre` is
# `"AVAL"`, sorted by `count`). What kind of cell are they? Use `worm_meta`.

# %%
# SOLUTION
avals = worm_edges[worm_edges["pre"] == "AVAL"].sort_values("count", ascending=False).head(10)
avals.merge(worm_meta, left_on="post", right_on="id")[["post", "count", "norm", "super_class"]]
# END SOLUTION

# %% [markdown]
# The worm's whole nervous system fits in one heatmap. Grouped by kind of cell:

# %%
worm_edges["pre_selected"] = True
worm_edges["post_selected"] = True
worm_matrix = connectivity.group_matrix(worm_edges, worm_meta, by="super_class")
plotting.plot_matrix(worm_matrix, title="C. elegans: share of each group's input")

# %% [markdown]
# Signals enter at sensory neurons, pass through interneurons, and leave
# through motor neurons to muscle: the same layout as the fly, with five
# hundred times fewer neurons.
#
# > **Going further.** The reference chapter on other species covers the
# > larval fly, *Platynereis*, *Ciona*, the larval zebrafish and the mouse
# > visual cortex (MICrONS), and where to download each.

# %% [markdown]
# ## What next
#
# You have selected neurons, looked at their shape, measured their direct and
# indirect connections and questioned the predictions attached to them. For
# your project in week two:
#
# - Change `DATASET` and `SELECTION` at the top and run everything again.
# - `workshoplib` is yours to copy from.
# - The reference tutorial goes deeper on every task, in Python and R.
# - The `skills/` folder holds instructions that let an AI coding assistant
#   carry out these analyses with you. Check its work as you would check your own.

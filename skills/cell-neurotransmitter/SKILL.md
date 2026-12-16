---
name: cell-neurotransmitter
description: Predicted fast-acting neurotransmitters per neuron and per cell type, their reliability, and how to use them to sign connections. Use for "what transmitter does X release", transmitter composition of a population or of its inputs, or excitatory versus inhibitory questions.
---

# Neurotransmitter predictions

Each synapse in the fly connectomes carries a transmitter prediction from a neural network that reads its ultrastructure (Eckstein et al. 2024). A neuron's call is the majority over its output synapses. It is a prediction, with an error rate, and it is wrong in a few known places.

## Columns

- `neurotransmitter_predicted`: the neuron's call. Six classes in FAFB and hemibrain (acetylcholine, GABA, glutamate, dopamine, serotonin, octopamine); BANC adds histamine and tyramine.
- `neurotransmitter_score`: share of the neuron's output synapses that agree, 0 to 1. Below about 0.5 the call is weak.

```python
from workshoplib import select_neurons
from workshoplib.predictions import load_predictions, transmitter_by_type

sel = select_neurons("fafb_783", "navigation")
pred = load_predictions(sel)            # transmitter, score and DCV columns per neuron
transmitter_by_type(pred)               # neurons per type and transmitter
```

Transmitter of the **inputs** onto a group (a different question): the presynaptic partners' own calls, weighted by synapse count.

```python
from workshoplib import load_meta
from workshoplib.connectivity import load_edges, annotate_edges
meta = load_meta("fafb_783")
e = annotate_edges(load_edges(sel), meta, columns=("neurotransmitter_predicted",))
inputs = e[e.post_selected]
inputs.groupby("pre_neurotransmitter_predicted")["count"].sum() / inputs["count"].sum()
```

## When to doubt a call

1. **A type split between two transmitters.** Neurons of one type nearly always share one. A split type means at least some calls are wrong.
2. **Hemilineage disagrees.** Neurons born from one hemilineage almost always use one fast transmitter (Lacin et al. 2019; Eckstein et al. 2024). A call against its hemilineage is suspect.
3. **Known systematic errors.** FAFB calls Kenyon cells dopaminergic; they are cholinergic. Monoamines (dopamine, serotonin, octopamine, tyramine) are the least reliable classes.
4. **FIB-SEM data.** Predictions are better in ssTEM datasets (FAFB, BANC) than FIB-SEM ones (hemibrain, maleCNS).
5. **Datasets disagree.** The steering neurons PFL1, PFL2 and PFL3 are predicted cholinergic in FAFB and dopaminergic or tyraminergic in BANC. Check a second dataset before you build on a call.

Ground truth for many types, from the literature, is public: [flyconnectome/drosophila_neurotransmitters](https://github.com/flyconnectome/drosophila_neurotransmitters) (`gt_data.csv`).

## Signing connections

Acetylcholine is usually excitatory in the fly. GABA is usually inhibitory, and glutamate is often inhibitory through the GluCl channel, but receptors decide, and the connectome does not map receptors. Say "predicted inhibitory", never "inhibitory".

Cite Eckstein et al. 2024 for the predictions.

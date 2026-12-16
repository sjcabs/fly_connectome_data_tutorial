---
name: signal-influence-score
description: Indirect connectivity ("influence") from one group of neurons to every other, through paths of any length, with a linear model of the whole connectome. Use for "what does X drive", "which senses reach Y", or any question about effects beyond one synapse.
---

# Influence

Direct connectivity sees one synapse ahead. Most sensory-to-motor paths are four or more synapses long. Influence asks how strongly activity in some seed neurons reaches every other neuron, through all paths at once.

## The model

Treat each neuron's activity as the weighted sum of its inputs, plus a constant drive to the seeds. Weights are input shares (`norm`) for connections of at least 5 synapses. Scale the weight matrix so its largest eigenvalue is 0.99, so activity settles rather than explodes, and solve for the steady state: `r = (I - W)^-1 s`. The settled activity of each neuron is its influence score. Scores span many orders of magnitude, so report **adjusted influence**, `log(score) + 24` (scores below e^-24 count as zero).

This is the method of the ConnectomeInfluenceCalculator used for the BANC paper (Bates et al. 2026).

## Code

Precomputed BANC tables, fastest (sensory sub-classes to every neuron, every neuron to effector sub-classes):

```python
from workshoplib import select_neurons
from workshoplib.influence import published_influence
sel = select_neurons("banc_888", "navigation")
published_influence(sel, "from_sensors")     # rows: kinds of sensory neuron
published_influence(sel, "to_effectors")     # rows: kinds of motor or endocrine output
```

Live, from any seeds, with SciPy (a minute to build, seconds per seed set):

```python
from workshoplib import load_meta
from workshoplib.influence import InfluenceNetwork, influence_by_group
net = InfluenceNetwork("banc_888")                  # build once, reuse
scores = net.influence(sel.ids)                     # raw score for every neuron
influence_by_group(scores, load_meta("banc_888"), by="cell_class").head(20)
```

The published package, with more options (signed weights, silencing neurons): [ConnectomeInfluenceCalculator](https://github.com/DrugowitschLab/ConnectomeInfluenceCalculator), used in reference chapter 04. It takes DataFrames: `InfluenceCalculator(edges, meta_df=meta, count_thresh=5, syn_weight_measure="norm")`.

## Rules

1. **Restrict the network to annotated neurons.** A raw edgelist includes unproofread fragments (maleCNS: about 1.4 million ids against 165,000 neurons). Keep edges whose `pre` and `post` are both in the metadata, then build.
2. **Seed from interpretable ends.** Sensory neurons forward, or effectors backward, have the clearest meaning. Seeding from the middle of the brain is allowed but harder to read.
3. **State the settings beside the result:** synapse threshold, weight (`norm` or `count`), largest eigenvalue, signed or not. Different settings agree on near and far, and disagree on details.
4. **Flat profiles are a warning, not a finding.** At eigenvalue 0.99 the network's leading mode reaches everything, and every seed can look alike. Before reporting that many seeds converge, repeat at 0.5.
5. **Summarise a type by the median over its neurons**, not the sum, unless the question is about the population's total drive.
6. **Influence is not direct output.** A neuron can belong to a "feeding" group by influence while its synapses land mostly on leg premotor neurons. Check direct targets before assigning a role.

## Limits

The model is linear, ignores the sign of synapses by default, and has no time. It ranks which neurons are positioned to affect which; it does not show that they do. Use it to choose experiments.

Go deeper: reference chapter 04 (`reference/python/fly_connectome_04_indirect_connectivity.ipynb`). Cite Bates et al. 2026 and the calculator.

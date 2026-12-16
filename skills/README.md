# Skills for connectome analysis

These are instructions for an AI coding agent, such as [Claude Code](https://claude.com/claude-code). Each folder holds one `SKILL.md`: when to use it, where the data is, code that runs, and the mistakes that give wrong answers without an error. The agent reads a skill when a question needs it.

They are a public, cut-down copy of the skills we use in the lab. Each one matches a task in the lead notebook, and the code calls the notebook's own helpers (`lead/workshoplib`) or plain pandas, so an answer from the agent can be checked against the notebook.

## Use them

Open Claude Code at the top of this repository. The folder `.claude/skills` links here, so the skills load without setup. Python runs in the lead environment:

```bash
pixi install --manifest-path lead/pixi.toml                       # once
pixi run --manifest-path lead/pixi.toml python my_analysis.py     # every script
```

All data comes from public sources and needs no login. The [Virtual Fly Brain connector](https://www.virtualflybrain.org/) is useful for questions about what a cell type is.

The agent is a second pair of hands, not an authority. Every skill says what its analysis cannot tell you; read that part.

## The skills

| Skill | Use it to | Lead task |
|---|---|---|
| [connectome-data-access](connectome-data-access/SKILL.md) | Read metadata, edgelists, skeletons and synapses from the public bucket | 1 |
| [connectome-choose-dataset](connectome-choose-dataset/SKILL.md) | Pick the connectome that can answer the question, and say why | 1 |
| [connectome-select-neurons](connectome-select-neurons/SKILL.md) | Turn a cell-type name or a question into a checked group of neurons | 1 |
| [neuroanatomy-plot](neuroanatomy-plot/SKILL.md) | Draw neurons in 3D, coloured by compartment | 2 |
| [connectome-axon-dendrite](connectome-axon-dendrite/SKILL.md) | Split connections by the axon or dendrite they land on | 2 |
| [connectome-connectivity](connectome-connectivity/SKILL.md) | Who connects to whom, as a share of each target's input | 3 |
| [viz-heatmap](viz-heatmap/SKILL.md) | Clustered connectivity heatmaps | 3 |
| [viz-network](viz-network/SKILL.md) | Network diagrams of a connectivity matrix | 3 |
| [cell-neurotransmitter](cell-neurotransmitter/SKILL.md) | Predicted transmitters, and when not to trust them | 4 |
| [dcv-data](dcv-data/SKILL.md) | Dense core vesicle detections: neuropeptidergic capacity per neuron | 4 |
| [signal-influence-score](signal-influence-score/SKILL.md) | Indirect connectivity through all paths ("influence") | 5 |
| [connectome-other-species](connectome-other-species/SKILL.md) | Run the same analysis on *C. elegans* or another animal | 6 |
| [neuroanatomy-nblast](neuroanatomy-nblast/SKILL.md) | Group or match neurons by shape | reference |
| [neuroanatomy-line-matching](neuroanatomy-line-matching/SKILL.md) | Find genetic driver lines for a connectome neuron | reference |
| [connectome-citation](connectome-citation/SKILL.md) | Cite the datasets and methods an answer used | all |

[`connectome-choose-dataset/datasets.md`](connectome-choose-dataset/datasets.md) lists every dataset, with its coverage, imaging method and citation.

## Provenance

Adapted from the Wilson and Lee labs' agent skills (Harvard Medical School) for SJCABs 2027. The analysis methods are from the papers each skill cites.

# Analysis and Interpretability Papers: Claim Discipline

An analysis paper reports a finding about models, data or training rather than a new method:
what a model represents, which component does what, how a behaviour arises, when an evaluation
misleads. Most of its claims are mechanism claims, so the mechanism axis of the claims licence
(`claim-calibration` in `~/research-project/gates/`) decides most of what it may say. The usual
failure is a sentence that says more than the method behind it can show.

## Put the Scope in Every Claim

Name the model and checkpoint, the layer or component, the data or prompt distribution, and the
intervention: "in Pythia-1.4B, on our 2,000 indirect-object prompts, ablating heads 9.6 and 9.9
removes 80% of the logit difference", not "language models solve this task with two heads".
Claims about other models or distributions need those models and distributions tested.

## What Each Method Supports

### Probing classifiers

- **Supports:** information about property P can be decoded from layer L's activations on data
  D, better than a control.
- **Does not support:** that the model uses P, or represents P as a variable in its computation.
  A flexible probe can learn P itself.
- **Controls to report:** a control task or selectivity measure (Hewitt and Liang, 2019), a
  randomly initialised or shuffled-label baseline, and the probe's capacity.
- **To go further:** remove or alter the decoded direction and show that the behaviour changes as
  predicted (amnesic probing, Elazar et al., 2021), against a random-direction control.

### Attention patterns

- **Supports:** where attention mass goes for these inputs.
- **Does not support:** that the output depends on the attended token (Jain and Wallace, 2019;
  Wiegreffe and Pinter, 2019).
- **To go further:** ablate or patch the head and measure the output.

### Read-outs of intermediate states (logit lens, tuned lens, linear read-outs)

- **Supports:** what a fixed or trained decoder reads from that state.
- **Does not support:** that the model has computed the answer by that layer, or uses that
  read-out.
- **To go further:** intervene at that layer.

### Activation patching, causal tracing, path patching

- **Supports:** replacing component C's activation with its value from a counterfactual run
  changes metric M by a stated fraction of the total effect, on prompt set S, under corruption K.
- **Does not support:** that C stores the knowledge or is where an edit should go (localisation
  did not predict editing success in Hase et al., 2023); that C is the only path, since other
  components can compensate; or that the effect holds outside S.
- **Report:** the corruption (Gaussian noise or resampled counterfactual inputs), the metric
  (logit difference or probability), noising or denoising, the prompt set, and the effect as a
  fraction of the total. Each choice can change the result (Zhang and Nanda, 2024). Patching a
  subspace can create the appearance of a mechanism the unpatched model does not use (Makelov et
  al., 2024); check that the subspace matters in the original model.

### Circuits

- **Supports:** under ablation scheme A, this subgraph recovers fraction F of the behaviour on
  distribution D.
- **Needs:** faithfulness (the circuit alone reproduces the behaviour), completeness (removing
  it from the full model removes the behaviour) and minimality (each part is needed), as in Wang
  et al. (2023). State the ablation (zero, mean or resample), because F depends on it.
- **To go further:** a claim that the model implements a named algorithm needs interventions on
  that algorithm's variables (interchange interventions, causal abstraction; Geiger et al., 2021).

### Sparse autoencoder and transcoder features

- **Supports:** this dictionary, with its width, sparsity, layer and training data stated, has a
  latent whose activations line up with property P, with a stated precision and recall over the
  whole distribution.
- **Does not support:** that the model has a feature for P. The dictionary is one decomposition
  among many, and latents split or absorb one another as the dictionary changes (Chanin et al.,
  2024). A label read off the top-activating examples is a hypothesis.
- **Checks:** activations beyond the top examples (the label's precision and recall); a causal
  test (clamp, ablate or steer the latent and measure the downstream effect); and the
  reconstruction error and the loss increase with the dictionary spliced in, which bound how much
  of the model's computation the features account for (Bricken et al., 2023). A claim that the
  features are useful for a task needs simple baselines such as linear probes on the raw
  activations (Kantamneni et al., 2025).

### Steering vectors

- **Supports:** adding vector v at layer L changes behaviour B by a measured amount, with
  measured side effects.
- **Does not support:** that v is how the model represents the concept.
- **Report:** the dose-response, side effects on unrelated tasks, and a random-vector control.

### Correlations across models, checkpoints or scales

- **Supports:** an association across the models examined.
- **Does not support:** a cause. Data, compute and architecture change together across released
  models; a causal claim needs controlled training runs.

## Mapping to the Licence

A probe, an attention map, a read-out or a feature label on its own leaves the nearest rival
standing ("decodable, or correlated, but not used"). Its mechanism clause grades `M: asserted`
and is deleted, not softened. An intervention that produces the predicted effect, compared
against a control intervention, can grade the mechanism `measured` for the tested model and
distribution, and the sentence stays inside that scope.

## Write-Up Habits

- Report null and negative results; in an analysis paper they are findings.
- Say how components, features, prompts and qualitative examples were selected (all, random or
  hand-picked). If data were used to select them, report results on held-out prompts.
- Release prompts, seeds, hook points, ablation code and dictionary checkpoints.

## Further Reading

Pointers for the author. Verify each record with `bibtex-manager` (in
`~/research-project/literature/`) before citing it in a paper.

- Hewitt and Liang (2019). Designing and Interpreting Probes with Control Tasks. EMNLP-IJCNLP.
- Jain and Wallace (2019). Attention is not Explanation. NAACL.
- Wiegreffe and Pinter (2019). Attention is not not Explanation. EMNLP-IJCNLP.
- Elazar, Ravfogel, Jacovi and Goldberg (2021). Amnesic Probing: Behavioral Explanation with
  Amnesic Counterfactuals. TACL.
- Geiger, Lu, Icard and Potts (2021). Causal Abstractions of Neural Networks. NeurIPS.
- Wang, Variengien, Conmy, Shlegeris and Steinhardt (2023). Interpretability in the Wild: a
  Circuit for Indirect Object Identification in GPT-2 small. ICLR.
- Hase, Bansal, Kim and Ghandeharioun (2023). Does Localization Inform Editing? NeurIPS.
- Bricken et al. (2023). Towards Monosemanticity: Decomposing Language Models With Dictionary
  Learning. Transformer Circuits Thread.
- Zhang and Nanda (2024). Towards Best Practices of Activation Patching in Language Models:
  Metrics and Methods. ICLR.
- Makelov, Lange, Geiger and Nanda (2024). Is This the Subspace You Are Looking for? An
  Interpretability Illusion for Subspace Activation Patching. ICLR.
- Chanin et al. (2024). A is for Absorption: Studying Feature Splitting and Absorption in Sparse
  Autoencoders. arXiv:2409.14507.
- Kantamneni, Engels, Rajamanoharan, Tegmark and Nanda (2025). Are Sparse Autoencoders Useful? A
  Case Study in Sparse Probing. ICML.

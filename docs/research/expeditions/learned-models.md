# Learned interatomic models

Focused deep expedition for bead `exv-8lk.15` (bucket 15). Research only:
no code, no reference experiments, no detailed design. Quarantined VASP and
reference sources were read in a temp workspace; nothing quarantined is
reproduced here. All prose is our own, with source locations.

## 1. Scope and reading record

The expedition covers the machinery a learned interatomic model needs in order
to act as an **external force provider** under the extension-boundary rules:
descriptor mathematics and its derivative algebra (coordinates, cell/strain,
cutoff), neighbor-list change behavior, fitting and sparsification,
uncertainty and its calibration, the acquisition/continuation state such a
session must own, licensing terms for code and trained models, and the
observables a learned model must reproduce to be accepted for a given use.

Read this pass, in order:

- `INERTIA.md` §"Exvasperated: current project direction" — focused-expedition
  mandate; explicit-failure and no-silent-smoothing rules; uncertainty must be
  visible, never averaged away.
- [advanced-methods.md](../reference-campaign/advanced-methods.md) §15 — the
  bucket-15 record: holdings, terms table, and the open questions this
  expedition inherits (derivative derivation, cutoff smoothness, sparsification
  into uncertainty, acquisition/restart semantics).
- First-pass area reports: [ml-fortran.md](../first-pass/ml-fortran.md) and
  [ml-cpp.md](../first-pass/ml-cpp.md) — the quarantined reference ML
  implementation's workflow, uncertainty and acquisition behavior, at depth-one
  scope.
- Delivered expeditions integrated: [forces-stress.md](forces-stress.md)
  (strain/coordinate derivative structure as Pulay-type terms),
  [motion-sampling.md](motion-sampling.md) (the continuation-state table this
  report extends), [execution-compatibility.md](execution-compatibility.md)
  (extension-boundary rules; i-PI protocol case study),
  [xc-spin-orbital.md](xc-spin-orbital.md) (symmetric derivative algebra
  analogy).
- Quarantined reference sources, extracted to a temp workspace (not the repo):
  FLARE at the pinned commit `199273867d…` (Python + C++ trees) and GAP at
  `25e734c83d…` (partial tree: descriptor and fit modules, ASL license text,
  docs; the supporting library modules live in QUIP and are absent here).
  MACE and NequIP archives checked for license and README terms only.
- Paper texts on disk (restored corpus, hash-verified): SOAP (Bartók–Kondor–
  Csányi 2013), GAP (Bartók et al. 2010), FLARE (Vandermause et al. 2020),
  on-the-fly Bayesian learning with melting points (Jinnouchi–Karsai–Kresse),
  NequIP, MACE.
- Newly acquired this pass (§10): the E(3) design-space unification paper and
  two uncertainty-calibration studies.

Not done: reading the complete SOAP-turbo and ACE recursive derivative
algorithms; tracing GAP's prediction-time variance through the absent QUIP
library modules; any execution. These are recorded in §9.

## 2. Descriptor mathematics and derivative algebra

### 2.1 What the invariant families compute

**SOAP / GAP family.** The SOAP paper builds a per-atom neighbor density as a
sum of species-weighted delta functions over neighbors inside a cutoff, with a
real-valued smooth cutoff weight available; the choice is explicitly left open
between binary, smooth, or non-cutoff (Voronoi) membership (soap.txt, eq. 9
discussion, lines ~449–470). Projecting this density on the unit sphere into
spherical harmonics gives coefficients c_lm (eq. 11); rotation acts on each
l-block through the Wigner matrices, so the quadratic form p_l = c_l† c_l is
invariant (eq. 16 derivation, lines 761–794), and it reduces to the Steinhardt
Q_l under uniform weighting. The power-spectrum vector over (l, m, m′, radial
pairs) is the environment fingerprint; the SOAP paper is careful that the
power spectrum is *not complete* for arbitrary functions on the sphere (its
two-functions counterexample, lines 803–813) while being complete enough on
delta-sum densities for practical purposes. The GAP model then places a
Gaussian kernel over such fingerprint vectors, with a per-dimension length
scale, and infers weights by GP regression on total energies and forces
(gap-paper.txt lines 283–290, SI table lines 730–830).

**ACE.** The atomic cluster expansion generalizes this construction to a
complete basis: a single-particle (one-body density) expansion A_nlm =
Σ_j R_nl(r_ij) Y_lm(r̂_ij), then invariants of body order ν built by
contracting ν such objects with generalized Clebsch–Gordan coefficients
(Drautz PRB 99, 014104; verified summary in the Dusson et al. completeness
paper and the design-space paper). The SOAP power spectrum is the ν = 2 slice
and the bispectrum (and SNAP) the ν = 3 slice — the pyscal documentation and
the design-space paper agree on this correspondence. ACE's selling points are
completeness (not overcomplete, after symmetrization), linear-in-parameters
models (hence a natural Bayesian/active-learning frame), and evaluation cost
linear in neighbor count irrespective of ν via recursive evaluation.

**Equivariant message-passing models (NequIP, MACE).** Instead of forming
invariants directly, these carry equivariant feature vectors (irreducible
representations) and combine them across message-passing layers with
Clebsch–Gordan tensor products; the energy is a sum of per-atom readouts, and
forces are obtained as the **negative gradient of the predicted total energy
with respect to positions** — stated explicitly in the NequIP paper (lines
236–250 and 1787), thereby guaranteeing conservativity by construction. MACE
is a tensor-decomposed stack of "Multi-ACE" layers — the design-space paper
(Batatia, Batzner, …, Csányi, Nat. Mach. Intell. 7, 56 (2025); arXiv:2205.06643)
recasts ACE as one layer of a multi-layer architecture and linearized NequIP
as a sparsification of a large polynomial model (BOTnet). Practical
consequence recorded by an independent benchmark (Leimeroth et al., Model.
Simul. Mater. Sci. Eng. 33, 065012 (2025)): each message-passing layer
multiplies the *effective* interaction range, so a small nominal cutoff
hides a larger effective one — this matters for cell-size and
parallelization choices, not just speed.

### 2.2 The derivative algebra

For any descriptor-based model the fitted energy is ε(R, h) = f(q₁…q_N, h)
with per-atom descriptors q_i built from neighbor displacements r_ij =
R_j + h·s_ij − R_i. Three derivative classes matter:

1. **Coordinate derivatives (forces).** The chain rule terminates in
   single-bond derivatives. FLARE's B2 descriptor computes the power-spectrum
   values as symmetric products of single-bond coefficients, and its force
   derivative by the product rule — each B2 derivative entry is a sum of
   (value × single-bond-derivative + derivative × value) over the neighbor
   list (`src/flare_pp/descriptors/b2.cpp`, `compute_b2`, around lines
   208–260 of the file; the derivative arrays are stored per-neighbor and
   per-component). GAP's descriptor code does the same through paired
   cutoff-function derivative terms (`descriptors.F90` around lines 1279–1286
   and 4722–4769: cutoff value and its derivative enter in pairs). Nothing
   here is exotic; it is the same product-rule bookkeeping the forces/stress
   expedition catalogued for Pulay terms, applied to a fitted rather than
   variational energy.
2. **Strain derivatives (stress).** The descriptor depends on the cell twice:
   explicitly through the image positions inside the cutoff sphere, and
   implicitly through image re-selection when the cell deforms. The stress is
   the energy's strain derivative at fixed internal coordinates — for a local
   model the second part vanishes (no basis re-selection), which is exactly
   the plane-wave exception in reverse: a learned model *has* an
   automatically Pulay-free stress if, and only if, the descriptor is rebuilt
   from the deformed cell rather than differentiated at frozen image
   assignments. The quarantined ML implementation forms stress together with
   forces from a single derivative contraction using displacement vectors and
   inverse volume (`ml_ff_ff3.F` 1740–1816, per the first-pass report), and
   FLARE's kernel machinery carries an explicit stress block
   (`normalized_dot_product.cpp` builds energy/force/stress kernel blocks;
   the calculator converts FLARE's Voigt ordering to ASE's explicitly,
   `flare/bffs/sgp/calculator.py` lines ~74–89 — a live example that Voigt
   order is a per-implementation convention that must be converted, never
   assumed).
3. **Normalization coupling.** Both the reference implementation and FLARE
   normalize descriptors, and normalization couples all derivative components:
   the differential of q/|q| is the parallel-component-removing projector
   (I − qqᵀ/|q|²)/|q| applied to dq. VASP's branch (`ml_ff_math.F` 4454–4499)
   does exactly this but *skips the scaling below a small norm threshold*
   while continuing derivative processing — a potential continuity seam at the
   threshold, flagged in the first-pass report and unresolved there. FLARE
   normalizes inside the kernel instead (`normalized_dot_product.cpp` divides
   force-force blocks by the norm product). Either way, derivative
   consistency must be tested *through* normalization, not around it.

**Cutoff smoothness is a force-conservativity precondition.** Every descriptor
contribution carries a cutoff weight; the smoothness class of that weight
determines what is continuous. This is developed in §3.

For the neural families, reverse-mode autodiff through the whole graph
(including the cell, if the graph is built through it) replaces the manual
algebra; the guarantee is conservativity by construction, but the guarantee
covers exactly what the graph contains — a strain derivative exists only if
the cell is a tracked input, and a neighbor-list rebuild is a graph change
that autodiff does not smooth over.

## 3. Cutoff and neighbor-change behavior

### 3.1 The cutoff function's smoothness class

FLARE ships five cutoff functions with values and analytic derivatives
(`src/flare_pp/cutoffs.cpp`, read in full this pass). Classifying each by
what is continuous when a neighbor crosses r_cut:

| Function | Value at r_cut | First derivative | Second derivative | Consequence |
| --- | --- | --- | --- | --- |
| `hard` | jumps 1 → 0 | n/a inside (0 set outside) | — | Energy and force both discontinuous. |
| `quadratic`, (r−r_c)² | → 0 (continuous) | → −2r_c inside, 0 outside: **jumps** | — | Energy continuous; **forces jump** at every crossing. |
| `cos`, ½(1+cos(πr/r_c)) | → 0 | → 0 (continuous) | → π²/(2r_c²) inside, 0 outside: **jumps** | Forces continuous; the **Hessian (force-constant matrix) jumps** — phonons via analytic second derivatives or finite displacements will show it when pairs sit near r_c. |
| `power`, (r_c−r)^p, p>1 | → 0 | → 0 | → 0 only for p>2 | Smoothness class is p-dependent; p = 2 is another force-continuous/Hessian-jumping case. |
| `polynomial` (Klicpera et al. envelope, arXiv:2003.03123 — the paper cited in FLARE's own source comment) | → 0 | → 0 | → 0 (the coefficients c₁, c₂, c₃ make f, f′, f″ all vanish at d = 1; checked algebraically this pass from the published form) | C²: forces and analytic force-constant contributions continuous. |

GAP's descriptors use a cosine cutoff throughout the sampled code
(`descriptors.F90` 1279, 4722–4769; the function itself lives in the absent
QUIP library) — so the GAP family's convention is force-continuous but not
Hessian-continuous. This is a *documented property to declare*, not a defect:
the project's explicit-failure rule requires the smoothness class to be a
declared model parameter, because a user running finite-displacement phonons
on a learned model with a C¹ cutoff will inject cutoff-crossing noise that no
amount of fitting removes. VASP's sampled C++ cutoff branch includes a hard
cutoff whose derivative returns zero even at the jump (`cutoff.cpp` 114–196,
first-pass report) — the implemented convention there hides the
discontinuity in the derivative rather than the value, which is the same
class of declared-choice question.

### 3.2 Neighbor-list changes

What happens when the neighbor set changes mid-trajectory:

- **Deterministic rebuild.** FLARE rebuilds neighbors and descriptors from
  scratch on every prediction (`Structure` constructor calls
  `compute_neighbors` then `compute_descriptors`, `structure.cpp` 29–101).
  With a smooth cutoff, the predicted energy/forces are then a deterministic
  function of (R, h, model state) and *no rebuild discontinuity exists in
  principle* — the "crossing-neighbor force jump" problem is entirely a
  cutoff-smoothness problem, not a list-machinery problem, in this design.
- **The near-coincident exclusion seam.** FLARE excludes pairs at exactly zero
  distance (`dist != 0` guard, `structure.cpp` 77); the quarantined reference
  ML implementation excludes "sufficiently small" squared distances
  (`ml_ff_neighbor.F` 81–184) and its LAMMPS-facing adapter normalizes
  displacement vectors with no positive-distance guard in the sampled branch
  (`InterfaceLAMMPS.cpp` 397–478, first-pass report). An excluded→included
  transition as two atoms approach coincidence is a genuine discontinuity in
  the model — acceptable only as declared failure territory (a collision is
  outside the physical domain), not as silent smoothing.
- **Image completeness for skewed cells.** FLARE computes a per-cell
  "single-sweep" bound (the minimal face altitude, `flare/learners/utils.py`
  `get_max_cutoff`) and scales the number of image sweeps as
  ceil(cutoff/bound) (`structure.cpp` 35–37). This is the right shape of
  mechanism; its correctness for very skew cells still needs a
  discriminating test (§8, T-2).
- **Frozen structures behind a smooth evaluator.** The discontinuity risk
  migrates rather than vanishes when a model is *mapped*: FLARE's MGP
  splines the GP onto a grid per sparse set and rebuilds the map after every
  update (`update_gp` → `build_map`, `otf.py` 713–719); between rebuilds the
  map is a fixed function with spline-grid error on top of GP error. The
  quarantined implementation's spline radial basis similarly introduces
  interpolation error separate from regression error (first-pass ml-cpp §
  "Geometry and descriptor meaning"). Mapped evaluation and direct evaluation
  of the same nominal model are different numerical objects — equivalence
  must be tested, not assumed (the first-pass report leaves the optimized
  ff2 path's equivalence unproved; same class of question).
- **Externally supplied lists.** VASP's LAMMPS adapter consumes host neighbor
  lists and applies its own cutoff on top (`InterfaceLAMMPS.cpp` 397–478):
  two list conventions in one program means the adapter path and the internal
  path can disagree about the neighbor set for identical geometry. For our
  extension boundary this is the general rule: a learned force provider must
  state whether it owns neighbor construction or accepts it, and the two
  modes are different methods with different failure modes.

## 4. Fitting and sparsification

**The GAP machinery.** The original GAP model is a sparse GP regression
(FITC-style pseudo-inputs): a predetermined number of sparse ("pseudo")
configurations is chosen from the training environments, labels are
effectively replaced by linear combinations through the sparse set, and the
SI records the full predictor and variance algebra — including Λ, the
diagonal of the residual covariance C_N − C_NM C_M⁻¹ C_MN (gap-paper.txt SI
table, lines 730–830). The original models used 300 sparse points, chosen
randomly (lines 283–289). The motivation is stated plainly: per-atom
neighborhood data are *heavily correlated* (near-identical environments in
perturbed crystals), so the nominal data matrix is hugely rank-deficient.

**Sparse-point selection is a documented menu with an RNG inside it.** The
pinned GAP fit module registers `sparse_method` with values RANDOM (default),
PIVOT, CLUSTER, UNIFORM, KMEANS, COVARIANCE, NONE, FUZZY, FILE, INDEX_FILE,
CUR_COVARIANCE, CUR_POINTS (`gap_fit_module.F90` 571–573), plus `n_sparse`,
per-config-type counts, a `sparse_jitter` (default 1.0e-10, with the help
text's own warning that if it matters, the sparse basis is already
ill-conditioned — lines 265–266), and a `rnd_seed` (line 335). RANDOM
selection consumes an RNG stream: two fits of the same data with different
seeds select different sparse sets and produce different models. That is
fine — but it means *fit reproducibility requires recording the seed and the
selection method as part of the model's identity*, a data-management fact,
not a numerical one.

**Per-atom vs per-structure energies.** GAP fits an energy model built as a
sum of per-atom local contributions plus per-species reference energies e0
(`e0_method 'isolated'`, line 254); forces are sums of partial derivatives of
neighboring atomic energies (gap-paper.txt 280–282). The decomposition of a
total energy into local parts has a constant-per-atom gauge freedom; the fit
is invariant to it in total energy and forces, but per-atom quantities
(including any per-atom uncertainty interpretation and any "local property")
inherit whatever gauge the reference energies and centering convention fix.
The quarantined reference implementation makes the same split visible:
species-reference subtraction, optional training-mean subtraction, total and
per-atom branches (`ml_ff_ff.F` 7231–7244; default centered, `ml_reader.F`
630, per the first-pass report). Comparisons between implementations that
differ here are comparing different conventions, not different accuracy.

**Noise and regularization are part of the model.** FLARE's sparse GP carries
separate energy/force/stress noise hyperparameters, per-structure relative
noise multipliers, QR-updated factorizations, and an explicit
log-marginal-likelihood decomposition into data fit, complexity penalty,
trace and constant terms (`sparse_gp.h` state block; `sgp/sparse_gp.py`
constructor). The quarantined reference implementation's SVD branches (hard
relative singular-value cutoff vs smooth regularized inverse with a
prior/noise ratio) need not agree numerically (`ml_ff_math.F` 7659–7700,
first-pass report) — another declared-convention seam. A numerical
regularizer has meaning only relative to the target scaling conventions.

**Sensitivity to data distribution.** Both FLARE and the on-the-fly Bayesian
study document the same practical law: the fit is excellent where the data
are dense and quietly wrong elsewhere, and the *selection* of which
environments become sparse points (or training data) changes the model's
competence domain, not just its residuals. FLARE additionally caps
per-species environment counts against model size (`evaluate_training_atoms`,
`learners/utils.py`) — the sparse set is a bounded resource with an
admission policy.

## 5. Uncertainty and its calibration

### 5.1 What each method actually provides

- **GAP/SOAP family (GP posterior).** The FITC posterior variance of §4 —
  variance *conditional on* the sparse approximation, the noise
  hyperparameters and the (fixed or optimized) kernel hyperparameters. It is
  a model-conditional epistemic measure, not a guarantee about the physical
  reference.
- **FLARE.** Three variance types wired through the same calculator:
  `SOR` and `DTC` (two standard sparse-GP approximations, selected by
  constructor argument) and `local` (per-environment, normalized by the
  signal std — unitless, single-descriptor models only). Notably, when a
  variance comes out negative from numerical instability, FLARE **reports a
  negative std** (√|var| with a minus sign) rather than clamping
  (`bffs/sgp/calculator.py` 95–104) — uncertainty computation failure is
  surfaced, not smoothed into "zero risk". This is exactly the shape our
  explicit-failure rules want.
- **The quarantined reference implementation.** Uncertainty outputs can be
  *set to zero* when uncertainty evaluation is disabled — zero there means
  "omitted", never "confident" (first-pass ml-fortran §"Uncertainty and
  acquisition", citing `ml_ff_ff.F` 10970–11058). Its spilling factor is a
  kernel-inverse quadratic-form residual capped at magnitude 1
  (`SpillingFactor.cpp` 68–126), and its summary statistics mix type averages
  with global extrema (129–154). The spilling factor is the same algebra as
  GAP's Λ diagonal (the residual self-covariance after projection onto the
  sparse set) — the connection between the two implementations is exact
  enough to transfer tests.
- **Neural models.** Ensembles (per-seed models), learned variance heads,
  Bayesian heads, distance-in-feature-space heuristics, D-optimality for
  linear (ACE) models. The acquired benchmark table in the flexible-calibration
  preprint (arXiv:2510.00721) catalogues the pairing per architecture: GAP →
  GP posterior; ACE → Bayesian linear / D-optimality; MACE and DP → ensembles;
  MACE-MP-0 → LLPR; MTP → D-optimality; NequIP → Gaussian-mixture posterior.

### 5.2 Calibration: claims vs evidence

The acquired calibration literature is blunt, and consistent across three
independent studies:

1. **GP posterior std is well calibrated *globally* and biased *locally*.**
   Holzenkamp et al. (Mach. Learn.: Sci. Technol. 6, 045019 (2025);
   arXiv:2410.20398): calibration curves over the whole test set look good
   for GPR std, but extended reliability diagrams show systematic bias in
   high-uncertainty bins — the mean error is not zero there and is not
   quantitatively captured by the std. Their conclusion, quoted in substance:
   without further knowledge the GPR std "should not be interpreted as a
   quantitative measure for a potential error range". It remains a good
   *ranking* signal for active learning.
2. **Ensembles underestimate.** Perez, Subramanyam, Maliyov & Swinburne
   (npj Comput. Mater. 11 (2025); arXiv:2502.07104): ensembles are bagging
   predictors that underestimate model error when aleatoric noise is weak —
   the regime of electronic-structure labels — and Bayesian inference
   (hence GP posteriors) *ignores model misspecification* and therefore
   underestimates parameter uncertainty in exactly the way that matters for
   learned potentials. Their POPS machinery propagates misspecification
   uncertainty to simulation observables.
3. **Raw uncertainties need post-hoc calibration; no method dominates.** The
   2026 J. Cheminformatics benchmark finds single-shot aleatoric methods
   competitive in data-rich regimes but overestimating in data-sparse ones;
   the 2023 PCCP recalibration framework (Busk et al.) and the 2026
   evidential-vs-ensemble comparison both show raw uncertainties
   systematically miscalibrated before a calibration step.
4. **The spilling factor can fail precisely when it matters.** The
   Jinnouchi–Karsai–Kresse study (onfly-melting.txt §"…spilling factor",
   lines 855–865) found the spilling factor numerically unstable in simple
   materials (values below 1e-4 from strong overlap among selected reference
   environments), *not meaning* that sampling is unnecessary — the real error
   can be relatively large — and adopted the Bayesian error criterion as the
   operative signal. This is a published, quantified failure demonstration
   for one specific uncertainty proxy, in the very code family our reference
   implementation resembles.

**Design consequence (extension-boundary rule).** The force-provider
interface should carry the uncertainty *as reported by the model* — its type
(GP posterior, ensemble spread, spilling residual, learned head), its units,
and its disabled/absent state distinct from zero — and the *driver* owns any
threshold policy. Nothing in the force-provider may silently clamp, rescale
or average uncertainties; FLARE's negative-std reporting and the reference
implementation's zero-means-omitted convention are the two reference
behaviors bracketing the honest design.

## 6. Acquisition, active learning and continuation state

### 6.1 FLARE's online loop

The OTF driver (`flare/learners/otf.py`, read this pass) runs: predict with
the GP → per-step uncertainty check (`is_std_in_bound`: threshold is
std_tolerance × |force-noise| when relative, |std_tolerance| when absolute;
per-atom max over force components; `add_n` vs `threshold` admission styles;
capped by `max_atoms_added`) → if any atom exceeds and at least
`min_steps_with_model` steps passed since the last DFT call, run DFT, record
prediction-vs-reference errors, add the selected atoms' environments to the
training set *and* to the sparse set (`update_db`, modes `specific` /
`random` / `uncertain` / `all`), QR-update the factorizations, optionally
re-optimize hyperparameters within a DFT-count window (`train_hyps`), rebuild
the MGP map if mapped. Hyperparameter re-optimization including the noise
level makes the *threshold itself drift with the model* — the acquisition
criterion is stateful.

### 6.2 What a learned-model session must own

Extending the motion-sampling continuation table with a learned-force-provider
row. "State" means everything whose omission changes the subsequent
trajectory or the sampled measure:

| State | Why it cannot be dropped | Reference evidence |
| --- | --- | --- |
| Model identity: code, descriptor family, format version, hyperparameters | Predictions are a function of all of these; version gates reject newer formats in both FLARE-style and reference implementations | `IoHandlerML_FF.cpp` 45–76; `ml_ff_iohandle.F` 216–295 |
| Training-set identity: structures, labels, *which atoms' environments became sparse points*, per-label relative noise multipliers | The model is a functional of the training set; identical coordinates do not imply identical acquisition state | `sparse_gp.py` `update_db`; `rel_efs_noise` list |
| Sparse-set identity | Determines the projection defining mean and variance alike | GAP Λ algebra; FLARE `sparse_indices` |
| Optimizer state (BFGS history when mid-optimization; likelihood value) | Restarting the optimizer mid-run changes accepted steps and hence hyperparameters | `optimize_hyperparameters`, `train_gp` |
| RNG state for any stochastic selection (RANDOM sparse picks, random env addition, per-species subsampling) | A lost stream silently re-deals which data enter the model | `add_random_environments`; `subset_of_frame_by_element` uses the global `np.random` stream (unseeded unless the driver seeds it) |
| Threshold and its update history (`std_tolerance`, force-error criteria, forced-update flags) | The acquisition criterion is stateful and rank-distributed in the reference implementation (root draws a sampling interval and broadcasts it, `ml_ff_ff.F` 8251–8256) | first-pass ml-fortran §"Uncertainty and acquisition" |
| Ensemble member states (NN families) | Ensemble spread is the uncertainty; losing members destroys it | §5 catalogue |
| DFT reference calculator state (pseudopotentials, settings actually used) | The labels' provenance defines the model's reference | FLARE pickles the DFT calculator in its checkpoint (`as_dict`, `otf.py` 835–888) |
| Step counters: current step, last-DFT step, DFT count | Gate the acquisition logic (`min_steps_with_model`, `train_hyps` windows) | `otf.py` run loop |

FLARE's checkpoint is the honest reference implementation of this list:
`as_dict` + a model file + an atoms file + a pickled DFT calculator, with
step counters restored explicitly (`from_dict`, `otf.py` 890–934). Two
findings about it are instructive: (a) the source carries a TODO that
reconstruction segfaults unless the C++ kernel objects exist in the current
Python namespace — a live reconstruction hazard in the reference itself;
(b) the most recent pinned commit (`19927386…`, "Avoid replaying PyLAMMPS
trajectory history", #458) fixes a restart bug where backup re-parsed and
re-appended old trajectory history — a published-in-the-diff example of
exactly the continuation-state defect class the motion report catalogues.

**Reset is a declared change of procedure.** The bucket-15 record's line
bears repeating with its mechanism now visible: identical coordinates do not
imply identical acquisition state, because the state above is not a function
of coordinates. A restart that drops the training set or the RNG stream is
not a continuation; it is a *new experiment* whose differences are specifiable
and testable (§8, T-6).

## 7. Licensing terms

Terms verified directly this pass unless noted; the campaign's table
(advanced-methods.md) is confirmed and extended.

| Item | Terms | What I verified | Consequence for us |
| --- | --- | --- | --- |
| GAP code (`libAtoms/GAP` at pinned commit) | Academic Software Licence v1.0 | `LICENSE.md` read in full: GPLv2-derived reciprocal license with a noncommercial restriction (clause 13: academic noncommercial use only; commercial use requires a separate license from Cambridge Enterprise); explicitly *not* open source and GPL-incompatible by its own preamble | Source-available reading reference only. Held inert; no adoption, no code transfer in either direction |
| GAP's descriptor header comments | ASL stated in-file, with required citations (PRL 104, 136403; PRB 87, 184115 for SOAP kernels) | `descriptors.F90` header | Same as above |
| FLARE code | MIT (Harvard 2022) | `LICENSE` in extracted tree | Usable reference; clean |
| NequIP code | MIT (Harvard 2021 + NequIP Developers 2025) | `LICENSE` in extracted tree | Usable reference; clean |
| MACE code | MIT per README and `LICENSE.md` in the pinned archive; the GitHub repository badge currently displays "ASL license" at repo level | `LICENSE.md` (MIT text, "Copyright (c) 2022 ACEsuit/mace") and README §License: "The MACE code is published and distributed under the MIT License. (Note that some of the models linked above come with different licenses)." The badge discrepancy is recorded, not resolved | Code reference clean per its own license file; watch the repo-level badge |
| MACE foundation models | **Mixed per model** (mace-foundations README model table): MACE-MP-0a/0b/0b2/0b3 and MACE-MPA-0 — MIT; MACE-OMAT-0, MACE-MATPES-PBE-0, MACE-MH-0/1, and the organic force fields — ASL | README model table read this pass | Redistributable bundled models must be chosen per model, not per family |
| MPtrj training data | MIT (per Matbench Discovery's model record) | Web record; not a primary verification | Data-provenance note: MACE-MP models are trained on *raw* VASP energies without MP2020 compatibility corrections (mace-foundations caution note) — a documented energy-convention divergence from Materials Project's corrected values |
| Trained-model files in general | Terms ride with each model, not with the training code | MACE README's per-model license column; GAP's ASL covers its example models as works based on the program | Our Apache-2.0 default implies: operators supply their own models; anything we ship in a portable package needs its own clearly-licensed model. An ASL model cannot ride in an Apache-2.0 release |

The GAP-vs-MACE-family contrast for redistribution is now precise: GAP's
ASL makes its *code and derivative works* academic-noncommercial, while the
MACE family separates MIT code from per-model terms, with several flagship
models under ASL anyway. "Trained-model redistribution terms" are
per-artifact facts; no family-level answer exists.

## 8. Proposed discriminating tests

Teeth-style: each names the red demonstration first. None has been
implemented; these are the test designs the re-grounding supports.

- **T-1 Cutoff-continuity ladder.** For each candidate cutoff function, take
  a small periodic cell, scan one atom's separation through r_cut in fine
  steps, and check: energy continuity (always), force continuity (fails for
  hard and quadratic — red demo: force jump of the single contribution's
  magnitude), and force-constant continuity (fails for cosine and power p=2
  — red demo: FD Hessian discontinuity when a pair crosses). Green =
  declared smoothness class matches observed continuity. Catches: wrong
  cutoff implementation, undeclared smoothness class, descriptor derivative
  missing the cutoff-derivative term.
- **T-2 Strain-derivative (learned Pulay) consistency.** Analytic stress from
  the model's strain derivative vs central FD of energy under cell
  deformation, *including* deformations that re-select images (skew cell
  start). Red demo: omitting the image re-selection term in a hand-written
  stress path produces an FD-vs-analytic offset that is constant along a
  trajectory — the same signature the forces/stress expedition uses for a
  wrong Pulay term. Also covers FLARE-style multi-sweep image completeness on
  a strongly skewed cell.
- **T-3 Descriptor–force conservativity.** Forces from the analytic
  chain-rule path vs reverse-mode (or FD) gradients of the same fitted
  energy. Red demo: a kernel or normalization derivative that drops the
  projector term (the I − qqᵀ/|q|² factor) yields forces that fail the curl
  test. Green = path-independent conservative forces, through normalization
  and per-species weighting.
- **T-4 Neighbor-crossing trajectory jump.** Run a short MD with the hard
  cutoff and with the polynomial envelope on the same initial condition; the
  hard-cutoff trajectory's energy Ledger shows cutoff-crossing impulses
  (red), the smooth one conserves (green). This is the observable the
  explicit-failure rules care about: no silent smoothing either way.
- **T-5 Uncertainty calibration failure demonstration.** With a held-out set
  built to have heteroscedastic bias (e.g., configurations increasingly far
  from training support): (a) show the GP-std *rank-correlates* with error
  but its high-σ bins carry nonzero mean error (reproducing Holzenkamp's
  local-bias finding); (b) show a driver policy that treats σ as a
  quantitative error bound (accept if σ < ε) misses real errors (red); (c)
  show ensemble spread underestimation in the weak-noise regime (red); (d)
  show the negative-variance convention surfaces instability instead of
  hiding it (green, if implemented). The acceptance claim attached to
  uncertainty is then "ranking + flagged-instability", not "calibrated
  interval", unless a post-hoc calibration layer with its own validation is
  added.
- **T-6 Restart equivalence of the training session.** Checkpoint an online
  (acquisition-on) run at a DFT call boundary; restore; require identical
  trajectory *and identical acquisition decisions* for N steps. Red demos:
  dropping the RNG stream changes which environments enter the sparse set;
  dropping per-label noise multipliers changes the refit; dropping
  `last_dft_step` changes the next DFT call. Green only when every
  continuation-table row of §6 survives.
- **T-7 Sparsification reproducibility.** Same data, same seed, same
  `sparse_method` → byte-identical model (green); different seed → different
  sparse set and different model (documented, not an error). Catches: hidden
  global RNG consumption breaking the recorded-seed contract.
- **T-8 Absent-vs-zero uncertainty semantics.** A force-provider result with
  uncertainty disabled must be distinguishable from a confident zero; a
  consumer that treats 0.0 as confidence fails the test (red demo at the
  interface level).
- **T-9 Mapped-vs-direct equivalence.** Same model, evaluated through the
  spline map and through the direct kernel path: energy/force agreement to
  the map's declared grid tolerance (red demo: a stale map after a training
  update diverges — the bug class FLARE's `build_map` call exists to
  prevent).

## 9. Open questions with return triggers

1. **GAP prediction-path variance details.** The pinned GAP tree is partial
   (no QUIP library modules), so the runtime variance evaluation and the
   per-atom "local property" machinery could only be seen at their
   registration points. *Trigger:* any need to consume GAP-format models or
   to parity-check the quarantined ML implementation's spilling factor
   against GAP's Λ algebra.
2. **SOAP-turbo and ACE recursive derivative algorithms.** Only structural
   summaries were read (`soap_turbo_angular.f90`, PACE papers' algorithm
   sketches). *Trigger:* implementation tranche for descriptor kernels; the
   recursive-evaluator derivative order (and its memory layout) becomes a
   concrete design question then.
3. **Quarantined reference implementation's species handling in the reduced
   descriptor.** The first-pass explicitly left open whether the reduced
   angular route discards species information; this expedition did not
   reopen it. *Trigger:* VASP parity work on the ML paths.
4. **Hyperparameter re-optimization stability under online growth.** FLARE
   bounds BFGS iterations and windows the re-optimization by DFT count, but
   the literature read does not characterize when online re-optimization
   destabilizes the noise level (and hence the acquisition threshold).
   *Trigger:* any bounded experiment with acquisition-on trajectories.
5. **Message-passing models under cell change mid-layer.** The graph rebuild
   under a deforming cell (effective cutoff, image re-selection across
   layers) was reasoned about, not traced in source. *Trigger:* design of
   the stress path for neural force providers, or NPT composition work.
6. **Legal reach of ASL onto trained model files.** Whether a trained GAP
   model file is a "work based on the Program" is a legal question the ASL
   text does not settle for us; the MACE family's per-model labeling
   suggests the practical norm is to label models individually. *Trigger:*
   any decision to ship or mirror third-party trained models.
7. **Foundation-model energy-convention provenance.** MACE-MP models
   consuming raw MPTrj VASP energies (uncorrected) is one documented
   instance; the general question — what electronic-structure conventions a
   shipped model silently carries — belongs with the atomic-data/PAW
   expedition's dataset-consumer contract. *Trigger:* any
   foundation-model-based workflow entering our defaults.

## 10. Acquisition record

New this pass (all saved under `papers/exvasperated/advanced-methods/`;
SHA-256 and bytes recorded; arXiv preprints of published open-access
articles):

| File | Source URL | Provenance | SHA-256 | Bytes | License |
| --- | --- | --- | --- | --- | --- |
| `design-space-e3.pdf` | `https://arxiv.org/pdf/2205.06643` | Batatia, Batzner, Kovács, Musaelian, Simm, Drautz, Ortner, Kozinsky, Csányi, "The design space of E(3)-equivariant atom-centred interatomic potentials"; preprint of Nat. Mach. Intell. 7, 56 (2025). Verified by first-page title extraction. | `50dd938e81dd300ec706d682209dc45227c7aff5483108468422df5355b85569` | 3,821,779 | arXiv preprint; version of record CC-licensed at nature.com |
| `gpr-uncertainty-eval-2410.20398.pdf` | `https://arxiv.org/pdf/2410.20398v2` | Holzenkamp, Lyu, Kleinekathöfer, Zaspel, "Evaluation of uncertainty estimations for Gaussian process regression based machine learning interatomic potentials"; preprint (v2) of Mach. Learn.: Sci. Technol. 6, 045019 (2025), open access CC-BY. Verified by first-page title extraction. | `1bd165f7e4495b2892a5537fe6d75a5186ee8cdc8caaef2230c043b1f8684bdf` | 17,126,072 | arXiv license; VoR CC-BY 4.0 |
| `uq-misspecification-2502.07104.pdf` | `https://arxiv.org/pdf/2502.07104` | Perez, Subramanyam, Maliyov, Swinburne, "Uncertainty Quantification for Misspecified Machine Learned Interatomic Potentials"; preprint (v2) of npj Comput. Mater. 11 (2025). Verified by first-page title extraction. | `2984365dcf44706e4ba132d75db1f91eb6976e571983d8347b7654ddf0123b9f` | 1,657,514 | arXiv preprint; VoR open access |

One acquisition error was made and corrected: an initial guess of arXiv ID
`2507.12062` for the calibration paper downloaded an unrelated computer-vision
paper; the file was verified by title extraction, found wrong, and deleted
before recording. The correct IDs above were then confirmed by search before
download.

Web records (not downloaded; quoted from page content this pass):

- MACE repository and `mace-foundations` README (per-model license table;
  v1.0 rewrite notice: checkpoints will migrate through an explicit
  converter rather than loading directly — a future model-file
  compatibility fact). URLs: `github.com/ACEsuit/mace`,
  `github.com/ACEsuit/mace-foundations`.
- MACE foundation paper JCP 163, 184110 (2025) page (model-version naming
  MACE-MP-0a…0b3; radial cutoff and envelope description).
- NequIP framework overhaul paper, Digital Discovery 5, 1558 (2026),
  CC-BY (AOT-Inductor inference export replacing TorchScript; distributed
  training) — recorded as the NequIP family's current "updated version".
- Drautz ACE erratum PRB 100, 249901 (2019) exists; full text paywalled
  (APS credential page) — blocked, not bypassed; the ACE base paper's
  content was used only through secondary verified sources this pass.
- Leimeroth et al., Model. Simul. Mater. Sci. Eng. 33, 065012 (2025)
  (effective-cutoff observation for message-passing models; user-perspective
  benchmark).
- Flexible-uncertainty-calibration preprint arXiv:2510.00721 (per-architecture
  UQ-method catalogue table).
- J. Cheminformatics 18 (2026) UQ benchmark (single-shot vs ensemble
  tradeoffs); PCCP 25, 25828 (2023) recalibration framework; Busk et al.
  ensemble calibration; 2026 evidential-vs-ensemble comparisons (all quoted
  from abstracts/HTML this pass).

## 11. Honest limits

- No code was run; every numerical claim is from sources read, plus the one
  algebraic check (polynomial-cutoff smoothness) done by hand on the
  published coefficient form.
- The GAP tree is partial; statements about GAP's runtime prediction and
  variance paths are limited to what the partial tree and the paper's SI
  record, and say so where they do.
- The quarantined VASP ML implementation is known to me only through the
  first-pass depth-one reports; this expedition did not independently
  re-open its source beyond the file/line references those reports supply,
  and inherits their scope limits.
- The calibration literature is fast-moving (several 2026 papers); the
  three-study consistency claimed in §5 rests on what was read, not a
  systematic review.
- The continuation-state table (§6.2) is a synthesis of FLARE practice and
  the reference implementation's recorded behavior; no restart-equivalence
  experiment has been executed by this project.
- Licensing conclusions in §7 are engineering-grade readings of license
  texts and repository statements, not legal advice.

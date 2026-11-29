# Deep expedition: screening, correlation and excitations

Bead `exv-8lk.13`, VASP bucket 13 (cRPA target spaces, frequency
integration/continuation, quasiparticle roots and residues, MP2/RPA grids and
energies, BSE formulations). 2026-11-29. This is the focused scientific
re-grounding for the screening/correlation/excitations subsystem before its
detailed design. Research only: no code was written, no reference experiment
was run, no reference code was built or executed, and no tracked file other
than this report was modified. Quarantined implementation trees were extracted
only into a temporary workspace outside the repository; acquired PDFs went to
git-ignored `papers/`. Findings are in my own words with source locations.
Statements are tagged **[FH]** first-hand (read this pass) or **[SH]**
second-hand (established through a project report or quoted from a source's
own validation).

## 1. Scope and reading record

Background read in order: `INERTIA.md` (scientific-routines and
quarantine sections, teeth-test doctrine), `docs/research/reference-campaign/
advanced-methods.md` (bucket-13 sections: the holdings, the recorded open
questions, the declared reading boundaries), `docs/research/first-pass/
many-body.md` (the 42-file, 157k-line `many_body` partition first pass this
expedition deepens). Delivered expeditions that own adjacent territory,
integrated not duplicated:

- `expeditions/forces-stress.md` §7 — correlated forces as a separate
  delivery class. The keystone `δE_RPA/δG = Σ_GW` (Ramberger–Schäfer–Kresse
  PRL 118, 106403 Eqs. 16–18), the nonvariational difficulty, and the
  separate validation pattern (FD at correlated level, MD drift, phonons)
  are mapped there. This report treats only the *energy/grid* side the
  derivatives consume; the force assembly stays theirs. RPA/MP2 **stress**
  remains open on both reports.
- `expeditions/response-spectroscopy.md` — the DFPT response chain. The
  screening chain here is the *correlation-side* response construction
  (transition sums, dielectric matrix inversion), not the perturbative
  linear-response solve; the two meet at the dielectric-matrix head/wing
  conventions and the optical sum rules, cross-referenced below.
- `expeditions/numerical-primitives.md` — quadrature and reproducibility
  primitives. The frequency-grid machinery of this expedition is an instance
  of its transformed-coordinate-quadrature story (its §2.6): the minimax
  grids are the same "map so the integrand is analytic and decaying, then
  fit with N nodes" mechanism, applied to families of Matsubara functions
  with conservation anchors. The primitive-level ownership (node-generation
  quality, ε-isometry as an approximation-property statement, weight
  conventions) is coordinated in §6.4; this report owns the
  many-body-specific function families and their failure modes.
- `expeditions/geometry-symmetry.md` — k-machinery and irreducible meshes;
  the dense-k requirements of the BSE double-grid route (§7.3) consume it.

Papers read first-hand this pass (held from the campaign unless noted):

- **crpa04** — Aryasetiawan, Imada, Georges, Kotliar, Biermann, Lichtenstein,
  "Frequency-dependent local interactions..." (arXiv:cond-mat/0401620, PRB
  70, 195104), read in full. [FH]
- **minimax19** — Kaltak & Kresse, "Minimax Isometry Method..." 
  (arXiv:1909.01740, PRB 101, 205145), read: formalism §§II–III (Matsubara
  functions, isometry theorem, bosonic grids), §IV (fermionic grids),
  §VII (grid-convergence results), conclusion. [FH]
- **gw-continuation** — Duchemin & Blase, "Robust analytic continuation
  approach to many-body GW calculations" (arXiv:1912.06459), read: §§1–2 in
  full (formalism, contour deformation, quadrature, W-continuation), the
  GW100 convergence and pathological-spectrum sections, the core-level
  section, conclusion. [FH]
- **gw100** — van Setten et al., "GW100" (JCTC 2015), read at the
  implementation-comparison level: the four-step implementation taxonomy
  (basis/empty states, core, frequency treatment, QP-equation solver), the
  multiple-solutions sections 4.1.1/5.1, the Padé/two-pole/plasmon-pole
  comparison 5.2 and its Table 6. [FH]
- **mp2-solids** — Schäfer, Ramberger, Kresse (arXiv:1611.06797), read:
  denominator Laplace transform, LT-MP2 plane-wave algorithm and pseudocode,
  cutoff extrapolation, scaling tables. [FH]
- **bse00** — Rohlfing & Louie, PRB 62, 4927 (2000), read: the e–h expansion
  and Tamm–Dancoff equations, kernel derivation (its Eqs. 17–22), spectrum
  assembly and the local-field statement, velocity-matrix-element
  treatment. [FH]
- **berkeleygw-paper** — Deslippe et al., CPC 2012 (arXiv:1111.4429), read:
  the `epsilon` static and full-frequency machinery, Coulomb asymmetry
  convention, q→0 head/wing handling, GPP self-energy formulas and f-sum
  anchor, Coulomb truncation notes, and the BSE sections (kernel
  decomposition, Haydock/Krylov/diagonalization routes, velocity operator,
  f-sum output). [FH]
- **yambo-paper** — Sangalli et al., J. Phys.: Condens. Matter 31, 124001
  (2019), read: the self-energy frequency strategies (plasmon-pole
  Godby–Needs vs real-axis integration), the BSE solver sections (double
  grid, inversion solver, Haydock, Krylov/SLEPc eigenpairs). [FH]

Acquired this pass and read (provenance in §11): **exp13-1103.5593**
(Şaşıoğlu–Friedrich–Blügel cRPA), **exp13-1607.02859** (Liu–Kaltak–Klimeš–
Kresse cubic-scaling GW), **exp13-1404.3101** (Klimeš–Kaltak–Kresse predictive
GW/PAW), **exp13-1808.07686** (Grumet et al. fully self-consistent GW),
**exp13-2508.15368** (Kaltak et al. spectral cRPA). [FH]

Quarantined reference trees extracted to
`/private/var/folders/.../T/opencode/exv-8lk-13/` and read structurally (no
builds, no runs):

- **BerkeleyGW 4.0** — `BSE/kernel.f90` (header: direct part decomposed into
  head/wing/body), `BSE/intkernel.f90` (head/wing read and interpolation,
  wing definition under truncation, the `zero_q0_element` caveat with its
  PRB 93, 235435 pointer), `BSE/diagonalize.f90` (TDA Hermitian solvers vs
  non-TDA left/right-eigenvector solvers), `BSE/absp_lanczos.f90` (spectrum
  route; the coupled case requires both `hbse_a` and `hbse_b` blocks),
  `BSE/full_solver/` membership. [FH]
- **PySCF** — `pyscf/gw/gw_ac.py` (scaled-Legendre imaginary grid, Padé and
  two-pole continuation, linearized vs Newton QP roots with a Z-range
  guard), `pyscf/gw/utils/ac_grid.py` (AC interface contract),
  `pyscf/gw/gw_exact.py` (exact frequency integration), `pyscf/gw/bse.py`
  (TDA/coupled A±B dense and Davidson solvers). [FH]
- **Yambo** — `src/bse/` membership: `K_inversion_*` (spectrum by
  inversion), `K_Haydock*`, `K_diago_*` (dense/iterative eigenpairs,
  left/right residuals). [FH]

Quarantined VASP source, bounded second pass beyond the first pass's sampled
ranges (reading only, no extraction needed — the tree is already quarantined
in place):

- `src/crpa.F` — the setup/dispatch structure: disentangled (Miyake) vs
  projected correlated-wavefunction routes, the "numerically more stable"
  projected variant selection, window-function multiplication into the
  correlated projector, `LSUBTRACT_CHIC` switch. [FH]
- `src/pade_fit.F` — `GET_ZEROS_BRENT_FRAC`: the full root-census policy
  (expanding bracket search, Brent per bracket, nearest-to-linearized
  selection, −1000 sentinel, central-difference Z with step 0.1). [FH]
- `src/minimax.F` — module header (grid construction contract, quadrature
  accuracy constants, varpro iteration limits) and
  `CHECK_IMAG_GRID_QUALITY` in full: an actual electron-number conservation
  check of the F-grid with a 0.01 alert threshold. [FH]
- `src/chi.F` — `XI_TO_EPS` (head/wing scaling and the 1+· conversion,
  3870–3925) and `XI_INVERT` (direction-specific Gamma inversions,
  4356–4437), confirming the first pass's head-clearing concern
  (§8.2 below). [FH]
- `src/bse_driver.F` — the coupled-route body (1390–1480): A±B storage,
  (A−B)^{1/2}(A+B)(A−B)^{1/2} double diagonalization, square-root
  eigenvalue recovery, the plasmon correlation-energy formula, the NaN
  check on diag(A). [FH]

## 2. Established mathematics with sources

### 2.1 The GW self-energy and its frequency problem

The correlation self-energy is `Σ_C(E) = (i/2π) ∫ dω G(E+ω) W̄(ω)` with
`W̄ = W − v` (gw-continuation Eqs. 1, 4) [FH]. Exact evaluation needs the
spectral (pole) representation of `W̄` — formally an O(N⁶) diagonalization of
the susceptibility (its §1, citing the known result) — which is why every
practical route approximates the frequency structure somewhere. The exact
pole structure is worth writing down because every family below is a claim
about it: with `W̄(ω) = Σ_λ w_λ/(ω−Ω_λ+iη) − w_λ/(ω+Ω_λ−iη)` and
`G(ω) = Σ_n φφ*/(ω−ε_n±iη)`, the self-energy has poles at
`{ε_i − Ω_λ} ∪ {ε_a + Ω_λ}` — a dense real-axis forest with up to
`2·N_occ·N_unocc·N_states` poles (gw-continuation Eq. 6 and following
comment; TURBOMOLE's FA route exploits knowing them exactly because they are
inherited from `G₀`'s known poles, gw100 §3.1.1) [FH].

The QP equation is `E = ε_n^KS + Re[⟨n|Σ(E) − V_xc|n⟩]` with spectral weight
`Z = [1 − ∂Re Σ/∂ω]^{-1}` (gw100 Eq. 32 context; exp13-1607.02859 Eqs.
75–77) [FH]. Three solver families appear across the sources: **linearized**
(one Newton step from the KS energy, evaluating Σ and its derivative at the
KS eigenvalue), **iterated nonlinear** (Newton/simple iteration to a root of
the full equation), and **root census** (enumerate all real-axis solutions).
What each claims and what it costs is §5.

### 2.2 The screening chain and its approximation families

The chain is `χ₀` (transition sum) → `ε = 1 − vχ₀` → `W = ε⁻¹v` → the
frequency treatment. Concretely in BerkeleyGW's `epsilon`:
`χ_{GG'}(q;0) = Σ_{n,n',k} M M*/(E_{nk+q} − E_{n'k})` (paper Eq. 7), with the
explicit statement that the dielectric cutoff and the empty-state count are
**one** convergence parameter, not two — the code reports partial-sum
convergence in `chi_converge.dat` with an extrapolation option [FH].
Dielectric assembly is `ε_{GG'} = δ_{GG'} − v(q+G)χ_{GG'}` and screening is
`W_{GG'} = ε⁻¹_{GG'} v(q+G')` [FH, paper Eqs. 9–12].

**Coulomb convention divergence (a reconstruction hazard, §8.1).**
BerkeleyGW uses the *asymmetric* form `v(q+G) = 4π/|q+G|²` applied on one
side, and states explicitly that `ε` and `χ` are then asymmetric in `G,G'`,
resolved by the `W = ε⁻¹ v` ordering (paper after Eq. 11) [FH]. Yambo uses
the *symmetric* form `4π/|q+G||q+G'|` (its Eq. 10) [FH]. The two
representations differ by similarity transforms of `ε`; matrix elements of
`W` agree, but any code comparison at the level of `ε` or `χ` matrices must
convert first.

**The head and wings.** As q→0, the head `ε⁻¹_{00}` diverges as q⁻² and the
wings as q⁻¹; this is where the long-wavelength limit needs analytic
treatment rather than sampling:

- BerkeleyGW: for insulators, a two-k-grid treatment with the correct
  q²/q² limiting ratio; for **metals**, intra-band transitions make
  `ε₀₀ ∝ C′/q²` with `C′` sensitive to the DOS at the Fermi level, so the
  fine grid must have the *same spacing* as the q₀ direction and fewer
  conduction bands suffice (paper §4.2 end) [FH]. One q₀ is used; for
  anisotropic materials the average over directions should be taken via a
  vector along (111) in the principal-axes frame, and neglecting the
  anisotropy "can give significant errors in sigma" (paper, citing its
  ref. 33) [FH].
- VASP: at Gamma the inversion is done **per direction** — direction-specific
  matrices built, inverted with checked `ZGETRF/ZGETRI` status, averaged,
  and the head/wing extracted from the inverted matrix
  (`XI_INVERT`, chi.F 4356–4437) [FH]. The conversion routine
  `XI_TO_EPS` (chi.F 3870–3925) scales head by `v`, wings by `√v`, adds the
  identity into the 3×3 diagonal head, and factors `√v` into body rows and
  columns [FH]. The first pass's concern about the off-diagonal head
  clearing in this region is confirmed and pinned in §8.2.

**The frequency-treatment families**, each with its claim and failure mode:

1. **Exact spectral representation (FA).** All poles of `W₀` are known
   (inherited from `G₀`); the ω-integral is analytic. Cost: the response
   eigenproblem, O(N⁶) formally. Ground truth for molecules in gw100
   [FH, gw100 §3.1.1].
2. **Generalized plasmon pole (GPP).** BerkeleyGW's model assigns each
   (GG′, q) element a single effective pole with amplitude and phase
   determined from the *static* `ε⁻¹(q;0)` via an **f-sum-rule anchor per
   GG′ pair** (paper Eqs. 21–25; "the analytical approximation is done
   using the f-sum rule for each GG′ pair") [FH]. Failure mode: too few or
   too-broadened poles; the model shifts Σ's poles away from QP energies,
   giving a slowly varying self-energy with a *unique* QP solution and a
   systematic bias — gw100 Table 6: MD +0.44 eV, MAD 0.69 eV against
   extrapolated LUMO values, reduced to +0.07/0.07 when the "bound" GPP
   variant is used [FH]. The paper's own diagnosis: fine for most systems,
   fails when true poles sit near QP energies (§5.1–5.2) [FH].
3. **Godby–Needs plasmon pole (Yambo).** Model parameters chosen so
   `ε⁻¹_{GG'}(q,ω)` is reproduced at ω=0 *and* at one imaginary frequency
   `iω_p` (input default 1 Ha); "quasi-particle energy levels calculated
   within this approximation have been shown to agree to a large extent with
   numerical integration methods" for semiconductors and metal-oxides, but
   "the assumption made for the PPA breaks down ... when dealing with
   metals or interfaces" and the integral must then be done numerically on
   the real axis (yambo-paper, §on self-energy strategies) [FH].
4. **Full-frequency numerical (real axis).** BerkeleyGW computes advanced/
   retarded `ε(q;E)` on a real-frequency grid with spacing that grows by an
   increment above a low-frequency cutoff (paper Eq. 16 and the grid
   description); a few hundred meV spacing and a cutoff at twice the
   dielectric cutoff suffice for band gaps of typical semiconductors, with
   ZnO-class exceptions needing much more [FH]. Cost: linear in the number
   of frequencies beyond ~10–50 (the N⁴ pair sum is amortized) [FH].
5. **Contour deformation (CD).** The real-axis integral is deformed to the
   imaginary axis plus explicit residues of `W̄` at the G-poles that enter
   the first/third quadrant (gw-continuation Eq. 7) [FH]. Exact when
   converged; the bottleneck is the residues: their number grows linearly
   with system size and with how far the target state lies from the gap,
   pushing the total to O(N⁵) (its §2.2) [FH].
6. **Analytic continuation of W.** Evaluate `W̄` on the imaginary axis
   (needed anyway for CD), fit a continued fraction `s(z)` in `z²` (the
   parity-respecting form), and evaluate the residues at any complex
   point — restoring O(N⁴) (gw-continuation §2.4) [FH]. Claims: meV
   accuracy for frontier orbitals of the whole GW100 with `nω = 14`
   imaginary points; the previously pathological MgO, BN, O₃, BeO resolved;
   away from the gap, imaginary-axis-only continuation degrades to ~eV
   errors, and a coarse (Δω ≈ 1 eV) grid of **off-axis** reference points
   parallel to the real axis at height η ≈ 1.5Δω restores <10 meV over a
   much larger range (its conclusion) [FH]. Two stability devices are
   reported: ordering reference-point inclusion by minimal remaining
   mean-square error, and admitting a point only if it changes the
   continuation by more than 10⁻⁸ of the ω=0 value [FH].
7. **Analytic continuation of Σ.** The older route: build `Σ(iω)` and
   continue. The failure is structural — Σ has the dense real-axis pole
   forest of §2.1, so continued-fraction fits of Σ need large numbers of
   points and still fail pathological cases (gw100 documents the two-pole
   variant's 0.2 eV class errors and its systematic bias; gw-continuation's
   introduction collects the documented failures, "even with more than a
   hundred approximants") [FH]. The comparative claim, which is the
   scientifically useful content: **continuing W is robust where
   continuing Σ is not, because W is far less structured** — the same
   imaginary-axis data support both, so the choice is representable as a
   declared option, not a hidden fork [FH].

**Sum-rule anchors across the chain.** Four distinct anchors appear, and
they anchor different things: (a) the per-GG′ f-sum rule inside the GPP
construction (fixes each model pole's spectral weight) [FH, berkeleygw-paper
after Eq. 25]; (b) the optical f-sum rule `∫ ε₂(ω)ω dω = −πω_p²/2` printed
as a percentage by the BSE absorption step and converged over valence *and*
conduction band counts (paper Eq. 43 and surrounding text) — the ε₁
consistency via Kramers–Kronig is the stricter twin, since it integrates all
frequencies (coordinated with response-spectroscopy §5.2) [FH]; (c) the
minimax weight sum rule `Σ_k σ_k → 1`, which guarantees particle
conservation as N grows including states at ε ≈ µ (minimax19 §III.A) [FH];
(d) the F-quadrature particle-number check — minimax19 demonstrates
exponential convergence of `|N_e − N_e⁰|` (its Fig. 11), and the reference
implementation *executes* a version of it: `CHECK_IMAG_GRID_QUALITY`
integrates the exact `1/(iω−ε)` Green's function over the actual grid and
alerts when the recovered electron count misses `NELECT` by more than 0.01
(minimax.F 5631–5676) [FH]. That check is a real precedent for our own grid
teeth (§9.2).

### 2.3 The screening sum rule and the restricted inverse

Two distinct inversion meanings sit in the chain and the first pass's
observation binds them to this expedition: the ordinary dielectric inversion
versus a **Hermitian response inverse that discards eigenvalues below an
absolute threshold** (`chi_base.F` 2850–2895, first pass) [SH]. The
thresholded inverse is a regularization, not a different physics; a
screening result assembled through it is a different object from one
assembled through the full inverse, and the distinction must survive into
any stored `W`. Relatedly, the RPA trace assembly skips eigenvalues that
make `1 − λ` too small and reports the omission (`acfdt.F` 467–526, first
pass; same omission class in `esf.F` 698–722) [SH] — a finite printed
correlation energy therefore does not establish an admissible dielectric
spectrum. Both are teeth targets (§9.2, §9.6).

## 3. cRPA target spaces

### 3.1 The partition identity and what it fixes

The cRPA construction rests on one algebraic identity. Split the total
polarization `P = P_d + P_r` (d: transitions inside the target subspace;
r: the rest). Then

`W = [1 − vP]⁻¹v = [1 − W_r P_d]⁻¹ W_r`, with `W_r = [1 − v P_r]⁻¹ v`

(crpa04 Eq. 3–4) [FH]. The effective interaction in the target space is
`U(ω)` = matrix elements of `W_r` in the localized basis (Eq. 5, 7); the
fully screened interaction is recovered by re-screening `U` with the
target-space polarization, `W = [1 − U P_d]⁻¹ U` (its §III.A) [FH]. The
identity is what makes the *choice of subspace* part of the method: the
model's `U` is defined relative to which transitions were excluded from the
screening, and the same paper shows the composition is checked by comparing
self-energies — the effective-model GW self-energy (driven by `W` through
`G_d`) matches the full solid's GW self-energy over the whole displayed
range, while the *naive static* model (`U = W_r(0)`, bare `G_d`) does not
even at low energy [FH, Figs. 2–4].

### 3.2 Why static U fails, and what the fix claims

The failure mechanism is frequency-selective [FH, crpa04 §III.A]: Im Σ of
the model is low-energy-dominated (bands within `[0,|ω|]` contribute, its
Eq. 13) and is reproduced well by the static model; Re Σ is a
principal-value integral over *all* frequencies (its Eq. 14), so an
interaction that is wrong at high frequency corrupts Re Σ everywhere — the
model's Z is much closer to 1 than the true one because it already contains
plasmon renormalization, and the model generates a spurious satellite at
~U scale (its "puzzle of the satellite": the static model's own plasmon sits
at O(U) instead of the real ~25–30 eV plasmon; DMFT would preserve that
feature as a lower Hubbard band, and the paper flags its experimental
attribution in Ni as open) [FH]. The proposed remedy is a **modified bare
propagator** for the model: solve the matching condition
`Ĝ_d⁻¹ ≃ [1−UP_d]⁻¹G_d⁻¹ − G_d(W − W_d)` in the low-energy window
(Eqs. 18–20), whose first correction is an explicit high-frequency
polarization integral (Eq. 21) with a partial-residue coefficient α_{kn}
that repairs the model's Z [FH]. This is a precise, testable statement:
*the effective model's propagator is not the DFT band structure* — it
carries a computable double-counting repair [FH].

### 3.3 The target-space definition problem

The 2004 partition assumed the d-transitions are identifiable. With
entangled bands they are not, and the definition of `P_d` becomes the
dominant method choice. The literature the acquisitions establish:

- **Window/band-index definitions depend strongly on the chosen window**
  (Şaşıoğlu et al.'s own summary of the original proposal: "the results
  depended strongly on the chosen window or band indices",
  exp13-1103.5593) [FH].
- **Disentanglement (w-cRPA):** build `P_d` from MLWF projection
  probabilities `p·p` per transition — parameter-free, method-independent in
  the stated sense, but it keeps only diagonal leverage, so *off-diagonal*
  correlated-projector screening is left in the residual screening and the
  resulting U is often too weak to drive known phase transitions
  (exp13-2508.15368 §on w-cRPA) [FH].
- **Projector regularization (p-cRPA):** keep off-diagonals by damping
  nearly-linearly-dependent correlated states via the projector's
  eigenvalues. This **sacrifices electron conservation** (`P² ≠ P`) and,
  worse, the disentanglement rotation can violate the positivity condition
  `|Ō_nm|² ≤ |O_nm|²` at band crossings, producing **negative-definite
  χ^c and negative cRPA interactions at zero frequency** for filled d
  shells (exp13-2508.15368, its Eqs. 17–21) [FH].
- **Spectral (s-cRPA):** select, per k-point, exactly N target states by
  leverage score (a CUR-style selection) — no linear combinations, so the
  residual polarizability stays positive definite and electron-conserving;
  reported to give the largest U of the variants, with the ordering
  s-cRPA > p-cRPA variants > w-cRPA on the tested systems (its Fig. 2
  discussion) [FH].
- **The q→0 limit inside cRPA** needs the same head/wing machinery as
  §2.2, made harder: the fully screened long-wave term comes from k·p
  (its Eqs. 15–16), and cRPA must *subtract* the projected transitions
  `Ō = P·O·P` from it (Eq. 17) — with the note that the k·p route's
  transition thresholding "is a robust approach for the fully screened
  interaction, but can be problematic when extending the long-wave limit
  to cRPA" (exp13-2508.15368) [FH]. This ties the cRPA head/wing treatment
  to the same primitive as the screening chain.

### 3.4 The VASP-side realization

`crpa.F` exposes exactly this variant landscape as declared modes [FH]:
the correlated wavefunction is built either by **disentanglement**
("Miyake's disentanglement approach", `DISENTANGLE`) or by **projection**
(`SEPARATE_STATES` under `old_version`, with `SEPARATE_CORRELATED_STATES`
selected as the "numerically more stable version" otherwise);
`BASIS_FROM_INCAR` accepts orthogonalized LOCPROJ functions or Wannier
functions; a window function multiplies the correlated projector
(`DETERMINE_CORRELATED_PROJECTOR`); and `LSUBTRACT_CHIC` selects whether
the correlated polarizability is subtracted from the full one
(crpa.F header, setup 483–625) [FH]. The constrained-screening weights come
from diagonal entries of the correlated projector with threshold-selected
band bounds, and the existing trace diagnostic checks only near-zero, not
equality with the intended target rank (`DETERMINE_CRPA_WEIGHTS`
1493–1586, first pass) [SH]. The first pass's rank observation is exactly
the s-cRPA paper's conservation concern in code form — the projector
diagonal is a *leverage score* (their App. B proves `l_n = P_nn`), so a
trace near zero says the weights are small, not that the subspace has the
rank and electron content intended [FH/SH].

### 3.5 Composition with model Hamiltonians (coordination)

The 2004 paper's beyond-GW split (its Eq. 22): replace the model's GW
self-energy by a DMFT or exact-diagonalization self-energy, keep
`G_d(W − W_d)` (the high-frequency repair) and `G_r W` (the rest-space
contribution) as explicit GW terms, and subtract `v_xc` — a
double-counting-free correction expression that the paper presents as the
reason the scheme avoids LDA+U/LDA+DMFT double-counting problems [FH].
The impurity/lattice distinction (redefine `P_d` as on-site polarization to
get the impurity U; Ni result: difference "rather small") is in the same
paper [FH]. The **deep DMFT embedding side — bath construction, impurity
solvers, self-consistency** — belongs with the localized expedition's
embedding story (its Knizia–Chan/DMET content), and is not re-derived here;
what this expedition owns is the *interaction construction* feeding it and
the `U(ω)` frequency treatment. A GW+DMFT SrVO₃ comparison implementing
precisely this split (arXiv:1211.1324) was located during the author search
(§11) and is the natural acquisition when that work starts.

## 4. Quasiparticle structure

### 4.1 Multiple roots, and what a single number hides

gw100's central solver finding: for ozone, boron nitride, beryllium oxide
and magnesium oxide, the QP equation for the HOMO has **three to five
solutions with comparable energies**; which one a code reports depends on
its solver — TURBOMOLE's is built to return the largest-Z solution, FHI-aims
uses simple iteration that "sometimes yields a different solution",
BerkeleyGW linearizes (GPP) or finds the crossing graphically (FF) [FH,
gw100 §5.1]. The paper's headline statement: different G0W0
implementations "may give different answers for multiple-solution cases
even though the underlying self-energies may be very similar" [FH]. Two
mechanisms are distinguished: a large but *smooth* ∂Σ/∂ω (CuCN case) makes
the root unique but hypersensitive to small self-energy differences between
implementations; a pole *between* KS and QP energies (MgO case) makes the
first Newton step land on the other side of the pole [FH]. Even away from
pathology, the two-pole analytic continuation is accurate only where the
self-energy is flat: errors within 0.2 eV for `−0.5 < Σ′ < 0`, systematic
underestimation beyond (gw100 §5.2) [FH].

### 4.2 Linearized vs nonlinear, and the reference policies

- **Linearized** (one step, Σ and slope at the KS energy): the default for
  solids in the cubic-scaling implementation, with the explicit claim that
  solving the full root equation "does not make a sizeable difference in
  the QP energies" for solids (exp13-1607.02859, after Eq. 77) [FH].
- **Linearized with a guard:** PySCF's `qpe_linearized` mode sets
  `Z = 1` (falling back to the unperturbed eigenvalue) whenever the
  linearized Z leaves a declared window `[0.5, 1.5]` (`gw_ac.py`
  768–769, 116–123) [FH]. A defensible numerical control — and exactly the
  class of *silent substitution* the project's declared-physics rule
  constrains: the fallback changes the answer and must be declared in the
  result, not only in a log (§8.5).
- **Nonlinear with root census:** VASP's `GET_ZEROS_BRENT_FRAC` expands a
  bracket search (interval doubling from ±2 to ±6 around the linearized
  estimate), finds all sign-change brackets, Brent-solves each, selects the
  root **nearest the linearized estimate**, computes Z by central
  difference (step 0.1) on the continued self-energy, and returns the
  sentinel (−1000,−1000) when no bracket is found, with a warning naming
  NOMEGA increase as the remedy (pade_fit.F 1694–1780) [FH]. This is a
  concrete census-plus-selection policy; its observable content — all roots
  and residues exist but only one is kept, and the failure sentinel must be
  propagated or refused — is a teeth target (§9.4).

### 4.3 Residues, lifetimes and where "the QP energy" stops being the answer

Far from the gap, the spectral function becomes a dense pole forest with
small-Z structures; Duchemin–Blase's nitrobenzonitrile case shows two peaks
of comparable weight (Z ≈ 0.3 each) where an AC-of-Σ route picks the wrong
one and a coarse W-continuation averages both into a Lorentzian with
**Z > 1** — offered as a *failure indicator*, and the authors' conclusion
is that "such an observation questions the concept of quasiparticle rather
than the quality of the AC scheme"; their recommendation for deep states is
to analyze the full spectral function on a small imaginary offset
(Im ω = 100 meV), with low Z as the trigger (gw-continuation §5 and Fig. 8
discussion) [FH]. The same paper extracts inverse lifetimes `Γ_QP` from
one-pole fits and observes growth away from mid-gap without cleanly
following the Fermi-liquid quadratic law [FH]. Two pole counts matter
differently: the number of *solutions* of the QP equation (finite, §4.1)
and the number of *poles* of Σ (grows with basis size — the paper states
the deep-state pole forest is partly a finite-KS-basis artifact that
merges into broad structures at finite Im ω) [FH].

### 4.4 Self-consistency classes and the vertex landscape (survey depth)

The calculation classes that must stay distinguishable are: one-shot
G0W0, eigenvalue-self-consistent (evGW), gap-self-consistent (eg-GW, used
against CCSD(T) in gw-continuation's acceptor set), QP-self-consistent,
and fully self-consistent scGW — the last requiring the Dyson solve on
grids (minimax19's GM/F-quadrature machinery, §6.3) and, in the PAW
implementation, head corrections for k-convergence and finite-basis
corrections (exp13-1808.07686 abstract/structure) [FH]. Vertex corrections
beyond GW were **not** re-grounded here: the Hedin vertex chain, ladder/
T-matrix corrections and their relation to the BSE kernel are held at
survey depth. The located but unread VASP-side bodies are
`local_field.F` (vertex/kernel construction, first pass map only) and the
local density-dependent model self-energy `gw_model.F` (476–513: density
magnitude floored before evaluation — an approximation distinct from a
calculated frequency-dependent W, first pass) [SH]. The response
expedition's long-range e-ph vertex (Verdi–Giustino, built on Z* and ε∞)
is the one first-hand vertex-family item in the corpus and lives with
electron–phonon work [SH, response-spectroscopy §2].

## 5. MP2/RPA grids and energies

### 5.1 Conventional vs Laplace MP2

Conventional plane-wave MP2 is quintic in k-points with the virtual sums
coupled through the denominator
`1/(ε_i + ε_j − ε_a − ε_b)` (mp2-solids §II). The Laplace transform
(eq. 21 of the paper)

`1/(ε_i + ε_j − ε_a − ε_b) = −∫₀^∞ dτ e^{(ε_i+ε_j−ε_a−ε_b)τ}`

with `ε_i,ε_j < ε_F < ε_a,ε_b` guaranteeing positivity of both denominator
and exponent, decouples the band sums so the virtual summation becomes an
advanceable overlap-density contraction — quartic in system size, with the
τ-integration replacing one nested sum [FH]. The price is an extra
integration; because the integrand decays exponentially in τ, a **small
fixed number of quadrature points** suffices, "largely independent of the
system size" (paper after Eq. 21 and §III.B) [FH]. The remaining basis
error is handled by an internal extrapolation: energy linear in
`E_cut^{−3/2}` fitted to the intercept (first pass: `lt_mp2.F` 1545–1573
implementing the fit; the paper's own caution that "the reliability of this
extrapolation depends on the user" choices, and that it is an asymptotic
model) [FH/SH]. The stochastic companion (`rnd_orb_mp2.F`: quadrature
error bars added in quadrature for direct and exchange separately;
sampling law and covariance unestablished, first pass) remains open [SH].

### 5.2 RPA energies and the Matsubara-compression picture

The RPA grand potential is the trace-log Matsubara sum
`Ω = (1/2β) Σ_n Tr{ln[1 − χ̃(iν_n)V] − χ̃(iν_n)V}` (minimax19 Eq. 11);
second order in this expansion is exactly the direct-MP2 term (Eq. 12), so
**RPA and direct MP2 share the bosonic grid machinery** — the RPA is an
approximate bosonization and only bosonic frequencies enter its energy
[FH]. The self-consistent-GW grand potential (Galitskii–Migdal form, its
Eqs. 13–16) is qualitatively harder: Dyson mixes dressed fermionic
quantities with a bosonic W, needing both even and odd fermionic basis
functions on *one* frequency grid — attempting either symmetry alone gives
slow total-energy convergence (its appendix B discussion, §IV) [FH]. The
paper's resolution is the F-quadrature: an **L¹-norm** minimax fit
(Eq. 48) that dominates the L² solution's span, chosen as "the best
compromise" after the failed alternatives, at ~1 µeV with ≥16 points
[FH]. Its conservation property is the electron-number check of §2.2(d)
[FH].

The isometry content (what makes the grids work, and the primitive
connection): basis functions `⟨τ|x⟩`, `⟨ω|x⟩` for the even/odd
finite-temperature families (its Table I) satisfy exact isometry only in
the infinite limit; finite N gives an **ε-isometry**
`max_x |⟨x|P − P̃|x⟩| ≤ ε` with minimax-optimal projectors (Eqs. 27–36),
converging exponentially — the Braess–Hackbusch rate
`ε(N) ≈ 6.7 log(2+N) e^{−π√(2N)}` — versus the Matsubara grid's
`ε(N) ∝ N⁻¹` [FH]. Grids scale with β; at β→∞ the finite-T bosonic and
fermionic grids merge into the zero-temperature one [FH]. One shared time
grid serves as the glue between bosonic and fermionic frequency grids
(χ(τ) = −G(−τ)G(+τ)), at a stated slight precision compromise [FH].

**The metal failure mode is a positive finding for us:** the
zero-temperature grid is "aware" of the band gap and *converges to a wrong
limit* on systems with partial occupancies (its Fig. 7 dashed lines
flatten), while the finite-temperature IA1 quadrature is valid for all
systems including metals; the recommendation is finite-T machinery for
small-or-zero-gap systems [FH]. This is exactly the "grid must match the
declared occupation model" coupling — the frequency grid is not independent
of the smearing/ensemble declaration of the stationary-electronic
expedition's handshake [SH].

### 5.3 RPA energy assembly and its error controls (VASP side)

The first pass's assembly facts, now placed: the RPA trace is computed from
response eigenvalues through a logarithm plus a linear correction, with a
second-order (rPT2-class) or linear contribution accumulated alongside
(`acfdt.F` 467–526), and eigenvalues that make `1 − λ` too small are
reported and skipped [SH]. The `rpax.F` entry is conditionally empty in the
sampled build branch (Gamma-real builds or missing MPI/ScaLAPACK), so the
alternative correlated solver was not located in the readable build [SH].
Direct-RPA/DVR-style variants stay survey depth here for the same reason:
the held corpus establishes the ACFDT trace-log route and its grid
machinery, not the variant landscape of renormalized/direct RPA. The
bse_driver.F body (§7.2) contains a *plasmon formula* for the correlation
energy via BSE eigenvalues — the ring-diagram/bosonization dual of the
trace-log route — which is a genuine second assembly path and a natural
cross-check (§9.6) [FH].

### 5.4 The derivative side (owned elsewhere)

The force keystone `δE_RPA/δG = Σ_GW`, the `ρ⁽¹⁾, γ⁽¹⁾` contraction form,
the nonvariational difficulty and the separate validation pattern are the
forces-stress expedition's §7 [SH]. What this expedition adds to it: the
frequency integrals those forces need are the same grids of this section —
so a correlated-force implementation inherits *two* error controls per
force (electronic convergence and grid convergence), and the MD-drift
validation is precisely the observable that mixes them.

## 6. Frequency integration and continuation as a primitives question (coordination)

numerical-primitives.md owns the generic machinery: transformed-coordinate
quadrature with exponential convergence for analytic integrands, node
generation by symmetric-tridiagonal eigenproblems, weight conventions as
declared data, reproducibility of reductions [SH]. This expedition's grids
are instances with three specific additions that belong here, not there:

1. **Function families, not single integrands.** The minimax construction
   fits whole families (all `x ∈ [0, x_max]`, both parities, bosonic vs
   fermionic, finite β) — the right primitive statement is "quadrature
   exact to ε for a family", which is the ε-isometry, not a scalar error
   bound [FH].
2. **Conservation anchors.** The weight sum rule and the electron-number
   check (§2.2(d)) are the teeth-bearing analog of the primitives report's
   "sum-rule as oracle" pattern: they catch a wrong grid *as a number*,
   without needing a reference implementation [FH].
3. **Continuation is a separate primitive from integration.** Integration
   (imaginary-axis quadrature) and continuation (fit to the complex
   plane) have different error mechanisms — integration error is smooth and
   improvable with N; continuation error explodes near the real-axis pole
   structure and is cured by changing *where* you sample (off-axis
   reference points), not by more imaginary-axis points
   (gw-continuation §2.4, Table 1 vs Fig. 8) [FH]. Any design that exposes
   one knob "frequency accuracy" for both has mis-modeled the error.

## 7. BSE formulation comparison

### 7.1 The Hamiltonian and the Tamm–Dancoff choice

The e–h Hamiltonian in the transition basis, `K = K^x + K^d` from the
functional derivative of `Σ` (bse00 Eqs. 16–19): the expansion with only
valence→conduction transitions is the Tamm–Dancoff approximation (its
explicit statement after Eq. 16); the full (coupled) problem includes the
antiresonant block, making the matrix non-Hermitian [FH]. The direct term's
screening is **static** in these references — `W(ω=0)` — with its frequency
integration inside `K^d` handled by the same plasmon-pole model as the GW
step (bse00 Eq. 22 and its text) [FH]; the assumption `∂W/∂G₁ ≈ 0` is
stated when deriving the kernel (bse00 after Eq. 17) [FH]. What coupling
changes physically: the Yambo authors' position is that full non-Hermitian
treatment "turns out to be important" in identified cases (their refs. 86–89 cited at that point) [FH]; numerically it forces
left+right eigenvector machinery instead of Hermitian diagonalization
(BerkeleyGW `diagonalize.f90`: `x_l = [x_r⁻¹]^H`, reducing to `x_l = x_r`
in TDA) [FH].

### 7.2 Solver routes and what each claims

Four routes exist across the references, and they answer different
questions:

- **Dense diagonalization** of the TDA Hamiltonian or of the coupled
  problem — full eigenpairs; N⁶ scaling dominates the N⁵ kernel
  construction and saturates at O(1000) CPUs even under ScaLAPACK
  (berkeleygw-paper §4.4) [FH]. VASP's coupled route transforms to a
  Hermitian problem: diagonalize `A−B`, form
  `(A−B)^{1/2}(A+B)(A−B)^{1/2}`, diagonalize again, square-root the
  eigenvalues, left-multiply by `(A−B)^{1/2}` for eigenvectors
  (`bse_driver.F` 1440–1475) — which assumes `A−B` is positive definite
  (the square root), a stability property the first pass flagged as
  unverified [FH/SH]. The same body carries a **plasmon correlation
  energy** `½(ΣR − Tr A)` from the eigenvalues when the ladder correction
  is off and α=1 — the BSE route to the RPA-class energy (§5.3) [FH].
- **Haydock recursion** — spectrum only, from matrix-vector products plus
  a continued fraction with broadening; its convergence measure is RMS
  change of the imaginary spectrum across recurrence lengths, *not* an
  eigenpair residual (first pass: `bse_lanczos.F` 627–691), and exact
  Krylov breakdown and zero-initial-oscillator-strength cases are open
  there [FH/SH].
- **Krylov eigenpairs** — Yambo's SLEPc interface (ritz for lowest
  eigenpairs, harmonic for eigenpairs near a target energy) and
  PySCF's Davidson (`bse.py`: A±B products with TDA reducing B to zero)
  answer "the lowest few excitons with eigenvectors", which the spectrum
  routes cannot deliver (exciton wavefunctions,PlotXct-class analysis)
  [FH].
- **Inversion (Yambo `BSSmod='i'`)** — solve the response at each ω by
  inverting `(ω − L₀ − K)` rather than diagonalizing; combined with the
  **double grid**: L₀ evaluated on a dense k-grid (thousands of points)
  folded into coarse-grid matrix elements, preserving BZ symmetries that
  shifted-grid tricks break (yambo-paper §V.A.1) [FH].

Formulation-equivalence content with teeth potential: an
**exchange-only kernel reproduces the RPA-with-local-fields spectrum**
(berkeleygw-paper, in the absorption section: "the resulting spectrum
should be the same as the one obtained within RPA with local field effects
included", citing its ref. 40) [FH]; and triplet spectra are obtained by
zeroing the exchange term, with the triplet oscillator strengths correctly
zero and the code optionally printing singlet-proxy strengths [FH].

### 7.3 Spectrum construction vs eigenpair route

The two routes differ in convergence question: the spectrum route's
accuracy is in the *broadened response* (convergence in recurrence length,
broadening consistency, k-sampling), the eigenpair route's in *residuals*
of selected states. BerkeleyGW's f-sum-rule percentage output (Eq. 43,
converged over valence and conduction counts) is the shared oracle, with
the Kramers–Kronig caveat that ε₁ needs the high-energy tail the window
spectrum does not show (its text after Eq. 43) [FH]. Transition
matrix elements bring their own approximations: the velocity operator via
the q→0 finite-difference commutator route (needs valence bands on a
shifted fine grid) versus the momentum-operator shortcut (no extra grid,
"inexact oscillator strengths due to neglect of commutators between r and
the non-local part of the Hamiltonian") — with the explicit statement that
approximating the *QP or excitonic* velocity by the momentum operator is
worse, because those Hamiltonians add nonlocality beyond the mean-field's
(berkeleygw-paper Eqs. 45–47 and text) [FH]. Rohlfing–Louie's companion
statement: the QP renormalization of the transition matrix element
(its Eq. 30) leaves ε₂ weights invariant under a rigid QP shift because
of the ω² division — a checkable invariance [FH].

### 7.4 Local-field effects and the dielectric-tensor endgame

The macroscopic dielectric function from the BSE spectrum *already
includes* local-field effects through the kernel's exchange term (Del Sole
line, quoted as established in bse00's spectrum section: the full
`ε_{G,G'}` matrix and its head-of-inverse "needs not be computed" in that
route) [FH]. The head/wing machinery of §2.2 is therefore consumed twice in
an exciton workflow: once inside screening `W`, and — in the
independent-particle or RPA-comparison route — again in the macroscopic
tensor assembly; the two appearances are distinct constructions and a
comparison that silently matches one to the other is invalid. The
kernel-side head/wing/body split is explicit in the reference
implementation (`kernel.f90` header: "the direct part is decomposed in
head, wing, body"), with the wing *redefined* under Coulomb truncation as a
smooth function times `|q|·V_trunc(G=0)·ε⁻¹_{00}` because the wings pick up
an `ε⁻¹_{00}` factor during inversion (`intkernel.f90` 871–880) [FH]. The
q=0 direct-matrix element has a documented physics/continuum trade-off,
recorded in the code itself: zeroing `W(q=0)` "get[s] the continuum right,
but the first exciton is typically wrong" (intkernel.f90, citing PRB 93,
235435 Fig. 7) [FH] — a concrete, citable instance of the
declared-convention class where two defensible choices give observably
different spectra.

## 8. Implementation and reconstruction hazards

1. **Coulomb convention mismatch.** Asymmetric (BerkeleyGW) vs symmetric
   (Yambo) `v`, with `W = ε⁻¹v` ordering only in the former; cross-code
   comparison at `ε`/`χ` level needs conversion, and our own format must
   pin one convention with its inverse relation stated (§2.2) [FH].
2. **Head-clearing omission (VASP, confirmed).** In `XI_INVERT`'s Gamma
   branch, the six assignments intended to clear off-diagonal head entries
   repeat `(3,2)` and omit `(2,3)` (chi.F 4417–4418) [FH]. Whether the
   slot is re-initialized per ω or carries stale values through the ω loop
   is unresolved; the anisotropic-`ε⁻¹` consumers are the affected class
   (first pass recorded the same concern) [FH/SH].
3. **Restricted inverses and skipped trace terms.** The thresholded
   Hermitian inverse of the response and the eigenvalue-discard in the RPA
   trace-log are regularizations with *different* meanings from the
   unregularized objects; results assembled through them are not the same
   quantity and the distinction must survive storage and restart
   (§2.3) [FH/SH].
4. **Mixed precision and cache identity in the W chain.** Higher-precision
   input accumulated into lower-precision complex arrays (`screened_2e.F`
   382–434), and the on-demand W cache validating reciprocal coordinates,
   sizes, grid scaling and symmetry phases before reuse (`wpot.F`
   311–443): restart compatibility is a property of the full descriptor
   set, not matrix dimensions (first pass, unchanged) [SH].
5. **Silent QP fallbacks.** PySCF's out-of-range Z → `Z = 1` substitution
   (§4.2) and VASP's (−1000,−1000) sentinel from `GET_ZEROS_BRENT_FRAC`
   are both legitimate controls whose *propagation* is the hazard: a
   downstream average over "QP energies" that includes a sentinel or a
   substituted root is wrong by construction. Results must carry
   root/residue provenance (§9.4) [FH].
6. **Continuation fragility is data-dependent.** Imaginary-axis-only
   continuation is meV-good near the gap and eV-bad far from it; off-axis
   reference points are the cure but only near the sampling region — the
   fitted form "cannot be assumed accurate at much higher energy along the
   real axis" (gw-continuation §2.4) [FH]. Thiele's recursive form is
   "fairly stable" while naive Padé coefficient computation "usually
   yields numerical instabilities" (exp13-1607.02859 §II.E.1) [FH]; and
   the continuation smooths plasmon structure in spectral functions at
   high energy (its §IV) [FH].
7. **cRPA positivity and conservation.** The disentanglement rotation can
   violate `|Ō|² ≤ |O|²` → negative-definite χ^c → negative U for filled
   shells (p-cRPA); the conservation-preserving diagonal variant
   under-screens (w-cRPA). Any target-space definition must declare which
   of positivity, conservation and off-diagonal screening it sacrifices —
   the s-cRPA paper's trilemma framing (§3.3) [FH]. The VASP trace
   diagnostic (near-zero only) cannot see rank or electron-content errors
   (§3.4) [FH/SH].
8. **PAW-specific GW incompleteness.** GW QP energies converge to *wrong
   values* in PAW when the partial-wave basis inside the spheres
   mis-describes overlaps with high-energy plane-wave-like states; the
   demonstrated remedy is norm-conserving partial waves for the high-energy
   sector, plus explicit extrapolation procedures for basis and k
   (exp13-1404.3101, abstract and structure) [FH]. VASP's own GW datasets
   with "additional projectors above the vacuum level" are the reported
   practical answer in the low-scaling implementation (exp13-1607.02859
   §III) [FH]. This joins the PAW expedition's dataset-consumption
   contract: *which* dataset a GW calculation consumed is part of the
   observable's identity [SH].
9. **Grid must match occupation physics.** Zero-temperature grids
   converge to a wrong limit on partially occupied systems (§5.2) — the
   frequency grid is jointly declared with the smearing/ensemble, and the
   electron-number check is the executable witness [FH].
10. **Coupled-BSE square-root domain.** The `(A−B)^{1/2}` transform
    presumes positive definiteness of `A−B`; the diag(A) NaN check in the
    same body shows the authors' own concern about invalid inputs
    reaching the transform (§7.2) [FH]. A replacement must either prove
    the domain for its kernel variants or detect and report non-Hermitian
    pathologies (complex eigenvalues in the "Hermitian" route).
11. **Matsubara/minimax coefficient tables are data.** The 46,260 lines of
    `minimax_*` initialization in VASP are fitted tables with recorded fit
    errors — provenance-tracked data with a declared fit interval, not
    physics; regenerating vs consuming them is a distinct path whose
    agreement must be checked at the declared ε (first pass + §2.2)
    [FH/SH].
12. **Spectrum-route convergence is not eigenpair convergence.** The
    Haydock RMS-spectrum measure stops on spectral stability, which can
    hide unresolved eigenpairs and cannot deliver eigenvectors; conversely
    eigenpair residuals say nothing about the broadened spectrum far from
    the computed states (§7.3) [FH/SH].

## 9. Proposed discriminating tests (with red demonstrations)

Executable checks for the eventual implementation; none needs VASP; each
names the error class and a concrete red demonstration. Sibling-owned tests
are referenced, not duplicated.

1. **Screening-family ladder on an exactly solvable model.** Two-band
   (plus a plasmon mode) insulator with known spectral `W`: compute QP
   shifts by (a) exact spectral representation, (b) GPP anchored per GG′,
   (c) contour deformation, (d) W-continuation, (e) Σ-continuation, all
   from the same imaginary-axis data. Assert (b) reproduces (a) where the
   pole is far, and *detectably* deviates where poles are near;
   assert (d) beats (e) on the pathological two-peak spectral function
   (synthesize the nitrobenzonitrile case: two comparable-Z peaks; the
   failed fit's Z > 1 is the red flag). Red: an implementation whose
   Σ-continuation matches (a) on the pathological case would mean the
   test's model is wrong, not the method — recalibrate before trusting.
   Catches: §2.2 families; §4.3; §8.6.
2. **Grid conservation teeth.** Replicate the `CHECK_IMAG_GRID_QUALITY`
   design: integrate the analytic `1/(iω−ε)` family over candidate grids
   and assert recovered electron count within tolerance; then demonstrate
   red with (i) a deliberately truncated Matsubara grid (linear
   convergence → visible violation) and (ii) a zero-temperature-style
   gap-aware grid fed a gapless spectrum (wrong-limit failure mode of
   §5.2, detectable as a *converged but wrong* N). Catches: §8.9; the
   minimax weight sum rule; the metal failure class.
3. **cRPA window/variant dependence demonstration.** A fixed correlated
   model (SrVO₃-like t₂g or a transition-metal d-shell surrogate):
   compute U(ω) under (i) window definition, (ii) diagonal-probability
   (w) definition, (iii) projector-regularized (p) definition, (iv)
   spectral (s) selection; assert all are reported and their ordering is
   that of the literature (s largest); assert the residual χ^c is
   positive semidefinite wherever the variant claims positivity —
   red: a negative zero-frequency U emerging silently from a rotated
   projector (the p-cRPA filled-shell failure). Also assert the
   correlated-projector trace equals the target electron content, not
   merely ≈ 0. Catches: §3.3–3.4; §8.7; the rank diagnostic gap.
4. **QP root census.** Synthetic self-energy with a known three-root
   structure (pole between KS and QP): the solver must enumerate all
   roots with residues, and every reported QP energy must carry its root
   identity and Z. Red: a Newton-only solver reporting the first
   convergence silently (the MgO first-step pole-crossing); a sentinel
   (−1000) leaking into an average. Also pin the fallback policy
   (out-of-range Z → Z=1) as a *declared* result field, with red =
   silent substitution. Catches: §4.1–4.2; §8.5.
5. **Static-model cRPA failure reproduction.** On the crpa04 logic
   itself: build the naive static model (`U = W_r(0)`, bare `G_d`) and
   the repaired-propagator model (Eq. 20–21) for a Ni-like two-band
   surrogate; assert the static model's low-energy Z and spectral
   function deviate in the documented direction (Z pulled toward 1;
   spurious O(U)-scale satellite) and the repair removes it. Red: a
   "downfolding" that claims consistency while using the bare
   propagator. Catches: §3.2; the double-counting repair.
6. **RPA-energy dual assembly.** For a small system, assemble the RPA
   correlation energy twice: trace-log over the imaginary-frequency grid
   and the plasmon formula ½(ΣR − Tr A) from the BSE eigenvalue route
   (§7.2). Assert agreement within the joint grid/band tolerance.
   Red: an implementation whose two routes disagree beyond tolerance —
   locating the error in the grid, the eigenvalue set, or the
   eigenvalue-discard logic (which must be reported, per §8.3).
   Catches: §2.3; §5.3; §7.2.
7. **MP2/RPA grid convergence ladder.** Laplace-τ quadrature vs minimax
   IA1/F grids on the same direct-MP2/RPA energy: exponential vs linear
   convergence must be visible (log-scale slope), with the τ-count
   system-size independence asserted. Red: a grid count that must grow
   with system size to hold tolerance (indicates the wrong quadrature
   family), or a basis extrapolation intercept applied outside its
   `E_cut^{−3/2}` validity. Catches: §5.1–5.2; §8.11.
8. **BSE formulation equivalence battery.** (i) Exchange-only kernel
   spectrum == RPA-with-local-field spectrum (matched broadening);
   (ii) TDA vs coupled on a spinless model (small, quantifiable
   difference) vs a SOC-split case (documented larger difference);
   (iii) Haydock spectrum vs dense-diagonalization spectrum under
   matched broadening; (iv) Krylov eigenpairs vs dense eigenpairs for
   the lowest states; (v) `W(q=0)`-zeroed vs head-averaged direct term —
   assert the first-exciton/continuum trade-off is *reported*, not
   hidden. Red: any pair compared without matched broadening or with the
   spectrum-route stopping measure treated as an eigenpair bound.
   Catches: §7.2–7.4; §8.10, §8.12.
9. **Velocity-matrix-element consistency.** Optical weights via the
   q→0 commutator route vs the momentum-operator shortcut; assert the
   published direction of the discrepancy (shortcut inexact with
   nonlocal potentials) and that a rigid QP shift leaves ε₂ weights
   invariant (the Eq. 30 renormalization). Red: an implementation whose
   weights move under a rigid shift (the renormalization term dropped).
   Catches: §7.3.
10. **PAW-GW dataset adequacy.** Same material, standard vs
    norm-conserving-partial-wave datasets: QP limits must agree only
    with the adequate dataset (or after the declared extrapolation);
    red: a dataset-incompleteness error that a basis-extrapolation
    procedure silently absorbs into a shifted intercept.
    Catches: §8.8; coordinates with the PAW expedition's contract table.

## 10. Open questions, with return triggers

1. **Aulbur–Jönsson–Wilkins RMP 72, 2260 (2000) — blocked.** No open
   copy located this pass (arXiv author search returned only an
   unrelated PRL; the RMP is subscription content). The GW-in-solids
   survey baseline therefore stays second-hand. Trigger: GW design
   tranche; the campaign's GW100 + the acquired Kresse-group papers may
   suffice for design even without it.
2. **Onida–Reining–Rubio RMP 74, 601 (2002) — blocked** (no arXiv record
   located by title search). The BSE formalism here is grounded through
   Rohlfing–Louie + the two code papers; the Strinati-line derivation
   (structure of the full kernel, coupling-block derivations) remains
   primary-text-weak. Trigger: BSE kernel design.
3. **Kaltak–Klimeš–Kresse JCTC 2014 (the original low-scaling RPA/GW
   paper) — not located on arXiv**; the methodology is covered by the
   acquired exp13-1607.02859 and minimax19, which cite and supersede it.
   Trigger: only if the 2014 presentation of the imaginary-time product
   algorithm is needed.
4. **Dynamic kernels for BSE** (beyond static `W(0)` screening of `K^d`)
   were not in the held corpus at derivation depth. Trigger: BSE design;
   coordinate with the response expedition's local-field questions.
5. **Vertex corrections** beyond GW (Hedin chain, T-matrix/ladder,
   self-consistency interplay): survey depth only (§4.4); `local_field.F`
   and `gw_model.F` bodies unread. Trigger: any beyond-GW self-energy
   work; the local-field module design.
6. **Stochastic MP2/RPA** (`rnd_orb_mp2.F` sampling law, covariance,
   independence): open since the first pass; the deterministic grids here
   are the comparison baseline. Trigger: large-system correlation work.
7. **RPA/MP2 stress**: open on the forces-stress side (its §10.3); this
   expedition adds that the strain derivative will consume the same
   frequency grids (§5.4). Trigger: correlated elastic-constant work.
8. **VASP bucket-13 body-level deep pass** — the same pattern both
   sibling expeditions recorded: the first pass's sampled ranges plus
   this pass's targeted bodies still leave most kernel bodies
   (`chi.F` local-field/driver bodies, `bse.F`/`bse_driver.F` accelerated
   kernels, `acfdt_GG.F` trace-log internals, `greens_real_space.F`
   products, the minimax fitting machinery `minimax_varpro.F`) unread at
   body level. Trigger: when designing our screening/GW/BSE kernels
   (source-side verification of this report's reconstruction hazards).
9. **The head(2,3) clearing concern** (§8.2) is unresolved; resolving it
   needs the calling-condition trace through the ω loop and the Gamma
   consumers. Trigger: anisotropic screening implementation or the
   source-side pass (§10.8).
10. **GW+DMFT embedding**: the interaction-construction side is owned
    here (§3.5); the bath/solver side belongs to the localized
    expedition. arXiv:1211.1324 identified, not acquired. Trigger:
    coordinated acquisition when the embedding work starts.
11. **GW100 author-repo license** gap carried from the campaign
    (no top-level license identified): using its structures as test
    inputs needs that record resolved first. Trigger: GW100-class
    benchmark tranche.

## 11. Acquisition record

**Acquired this pass**, placed in `papers/exvasperated/advanced-methods/`
(git-ignored, alongside the campaign's records; hashes computed locally):

| Item | Source | SHA-256 | Bytes | Terms |
| --- | --- | --- | --- | --- |
| Şaşıoğlu, Friedrich, Blügel, "Effective Coulomb interaction in transition metals from constrained RPA" (PRB 83, 121101(R)) | `https://arxiv.org/pdf/1103.5593` | `efe10e10326f13b6c6e354d91c4aea51697a84b8bbeed656d729d9d2fb8fb5d8` | 210,227 | arXiv nonexclusive deposit; APS copyright |
| Liu, Kaltak, Klimeš, Kresse, "Cubic scaling GW: towards fast quasiparticle calculations" (PRB 94, 165109) | `https://arxiv.org/pdf/1607.02859` | `74463a1d64b66568bb9550b1db367f9d9b54762722eaa47dcf0cafb90522c75f` | 905,223 | arXiv nonexclusive deposit; APS copyright |
| Klimeš, Kaltak, Kresse, "Predictive GW calculations using plane waves and pseudopotentials" (PRB 90, 075125) | `https://arxiv.org/pdf/1404.3101` | `e7c32697a8c39dceb0e2c90c5201f935bec3b4823ae0bcfe7b39f5c60db3bd8f` | 300,176 | arXiv nonexclusive deposit; APS copyright |
| Grumet, Liu, Kaltak, Klimeš, Kresse, "Beyond the quasiparticle approximation: fully self-consistent GW" (PRB 98, 155143) | `https://arxiv.org/pdf/1808.07686` | `0ab1b879672be3d5a9412b09465ed2100faecc13b5d8001ba1f9e868675b78ed` | 571,591 | arXiv nonexclusive deposit; APS copyright |
| Kaltak, Hampel, Schlipf, Reddy, Kim, Kresse, "Constrained Random Phase Approximation: the spectral method" (PRB 112, 245102) | `https://arxiv.org/pdf/2508.15368` | `7c9cfb2a886a41fd0568fa0d25b408f0febab487fb8bd5bd4f499958475c851a` | 655,929 | arXiv nonexclusive deposit; APS copyright |

All five verified as readable PDFs (page counts 5/13/15/10/12). Text
extractions (`exp13-*.txt`) sit beside them for reading.

**Attempted and blocked this pass (recorded, not bypassed):**

- Aulbur–Jönsson–Wilkins, RMP 72, 2260 (2000) — no open copy found;
  arXiv author search returned no GW review deposit.
- Onida–Reining–Rubio, RMP 74, 601 (2002) — no arXiv record found via
  title search; RMP subscription content.
- Kaltak–Klimeš–Kresse, JCTC 10, 2498 (2014) — not located on arXiv;
  ACS-hosted.
- A general web search of open-copy landing pages returned no results in
  this environment (two queries, zero hits); the arXiv export API was
  used for all successful acquisitions above.

## 12. Honest limits of this pass

- **No numerical experiment ran.** Every "published number" quoted (GW100
  deviation tables, GPP biases, minimax convergence rates and error
  floors, cRPA U orderings) is taken from the sources' own validations,
  not reproduced. The test list in §9 is a set of red-demonstration
  *designs*, not executed checks.
- **VASP bucket-13 source reading remains partial.** This pass confirms
  and pins specific bodies (root census, grid quality check, cRPA mode
  dispatch, coupled-BSE transform, head inversion) but most kernel
  internals listed in §10.8 are unread at body level; the first pass's
  sampled ranges stand as recorded. The head(2,3) item is a pinned
  concern, not an established defect.
- **Reference-code reading was structural.** BerkeleyGW's kernel/absorption
  internals were read at header/key-fragment level (enough to pin the
  head/wing/body split, the coupled solver split and the q₀ conventions),
  PySCF's GW modules at interface/policy level, Yambo's BSE tree at file
  membership level. No solver was audited for correctness; none was
  built or run.
- **BSE formalism is code-paper depth, not Strinati depth.** The kernel
  derivations rest on Rohlfing–Louie's stated assumptions
  (`∂W/∂G₁ ≈ 0`, static screening) and the two code papers; the full
  formal review (blocked, §10.2) was not read.
- **Vertex corrections, direct-RPA/DVR variants, and stochastic
  correlation are survey depth** (§4.4, §5.3, §10.5–10.6); the held
  corpus establishes the main-line ACFDT/Laplace/minimax machinery only.
- **cRPA-DMFT composition** is owned jointly with the localized
  expedition; this report deliberately stops at the interaction
  construction and the double-counting repair (§3.5).
- **The report records, and does not resolve, two prior-pass concerns**
  (head(2,3); `rpax.F` conditional emptiness); both need the source-side
  deep pass with calling-condition traces.

A useful partial pass: the screening chain and its approximation families
are re-grounded with their failure modes, the cRPA target-space problem is
established through the variant literature and the VASP mode structure, the
QP root/residue story is pinned against both the GW100 evidence and the
reference root-selection policies, the grid machinery is coordinated with
the primitives report while its many-body-specific physics is owned here,
and the BSE formulation comparisons are mapped to testable equivalences.
The open questions carry explicit return triggers.

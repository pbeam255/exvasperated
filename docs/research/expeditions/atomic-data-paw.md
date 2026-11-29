# Deep expedition: atomic physics, data and PAW

Bead `exv-8lk.3`, VASP bucket 3. 2026-11-29. This is the focused scientific
re-grounding for the PAW/atomic-data subsystem before its detailed design. It
is a research pass: no code was written, no reference code or experiment was
run, and no tracked file other than this report was modified. Findings are in
my own words; source locations are given instead of quotations.

## 1. Scope and reading record

Background read in order: `INERTIA.md` (project direction, scientific-routines
and quarantine rules), `docs/research/reference-campaign/ground-state.md`
(bucket-3 section and recorded open questions), `docs/research/first-pass/paw.md`
(the VASP source first pass this expedition deepens).

Papers deep-read (text extracts in `papers/exvasperated/ground-state/`):

- **paw-formalism** — Torrent, Holzwarth, Jollet et al., CPC 181, 1862 (2010):
  the Blöchl-vs-Kresse PAW XC-formulation comparison ("Paper 1").
- **paw-correction** — Holzwarth, CPC 243, 25 (2019): negative compensation
  charge and the Kresse XC form ("the 2019 correction").
- **paw-review** — Blöchl, Först, Schimpl review (arXiv:cond-mat/0201015):
  transformation operator, one-center expansions, approximations list.
- **gpaw-paw** — Mortensen, Hansen, Jacobsen (arXiv:cond-mat/0411218): grid PAW,
  overlap operator, double-grid technique, convergence behavior.
- **jth** — Jollet, Torrent, Holzwarth CPC 185, 1246 (2014, arXiv:1309.7274):
  dataset generation schemes, Δ/Δ1 validation, ghost states, hardness.
- **jth-v2-validation** — Jollet, Torrent, Holzwarth (JTH v2.0 report): radial
  grid re-convergence, overlap-positivity and density-positivity dataset fixes.

Skimmed with specific questions only: `ace.txt` (not needed here), the ABINIT
`paw2.md` tutorial extract and `m_pawtab.F90` datatype extract in
`quarantine/references/ground-state/abinit/`. The quarantined GPAW/DFTK/QE
directories hold only sparse documentation excerpts, not full source trees, so
no deeper independent implementation reading was possible this pass (see open
questions). Blöchl 1994 was newly acquired (below) but **not yet deep-read**;
the re-derivation in §2 was done from the Blöchl review and the GPAW paper and
cross-checked against paw-formalism's equations.

Datasets inspected (structural statistics only, no contents reproduced):

- `quarantine/potpaw_PBE.64/` (346 species directories) and
  `quarantine/potpaw_LDA.64/` (300 directories): VASP POTCAR samples, including
  `H`, `Fe`. Variants observed: plain, `_GW`, `_pv`, `_sv`, `_d`, `_h`, `_s`,
  and combinations — the augmentation/l-channel content is part of the dataset
  identity, not a suffix nicety.
- `quarantine/references/ground-state/jth-data/H.GGA_PBE-JTH.xml`: PAW-XML
  sample (public spec: esl.cecam.org "Paw-xml"), with the ATOMPAW 4.2.0.4
  generator input embedded as a trailing comment.

## 2. Established mathematics (re-derived, then checked against sources)

Throughout: site `a`, channels `i=(n,l,m,…)`, all-electron partial wave `φ_i`,
smooth partial wave `φ̃_i`, projector `p̃_i`, augmentation radius `rc_a`.

### 2.1 Transformation operator

PAW constructs `T = 1 + Σ_a T_a`, with per-site

    T_a = Σ_{i∈a} (|φ_i⟩ − |φ̃_i⟩)⟨p̃_i| .

Re-derivation: we want `T` to act as identity outside each sphere and to
restore the nodal structure inside. If the auxiliary function can be expanded
locally, `|ψ̃⟩ = Σ_i |φ̃_i⟩⟨p̃_i|ψ̃⟩` inside the sphere — which holds for every
`ψ̃` expandable in the `φ̃` basis exactly when the projectors are dual,
`⟨p̃_i|φ̃_j⟩ = δ_ij` — then `T_a|ψ̃⟩ = Σ_i (|φ_i⟩−|φ̃_i⟩)⟨p̃_i|ψ̃⟩` adds precisely
the missing difference, and `T_a φ̃_i = φ_i`. Because `φ_i = φ̃_i` outside the
sphere, `T = 1` there. This matches paw-review §3 (its Eqs. 8–18) and the
GPAW paper's Eqs. 1–3. Two structural facts matter downstream:

1. **Neither the partial waves nor the projectors are orthonormal among
   themselves**; only the cross-duality is required (paw-review, Eq. 13 note).
2. **Truncated partial-wave expansions do not break correctness** — the
   plane-wave part of `ψ̃` then contributes inside the sphere too, which is why
   PAW converges fast in the number of partial waves (paw-review §3, around
   its Eq. 16). But the partial-wave expansion is **not variational**: it
   changes the total-energy functional, not merely the basis (paw-review §6).

### 2.2 Generalized overlap identity

From `⟨ψ|ψ'⟩ = ⟨Tψ̃|Tψ̃'⟩`, dropping cross-site terms (valid for local
operators when the expansions are converged: `φ−φ̃` and `ψ̃−(ψ̃₁)` never
co-vanish nowhere — see paw-review Eq. 20 discussion), the auxiliary-space
metric is

    Ô = 1 + Σ_a Σ_{ij} |p̃_i⟩ (⟨φ_i|φ_j⟩ − ⟨φ̃_i|φ̃_j⟩) ⟨p̃_j| .

For the density (a local operator) this becomes `n = ñ + Σ_a (n₁_a − ñ₁_a)`
with the one-center densities built from the one-center density matrix
`D_ij = Σ_n f_n ⟨ψ̃_n|p̃_j⟩⟨p̃_i|ψ̃_n⟩` (paw-review Eqs. 21–24). I checked the
cancellation structure myself: `(φ−φ̃)` is compactly supported in the sphere,
`(ψ̃ − ψ̃₁)` is small inside the sphere if the expansion is converged, and the
two are zero in complementary regions, so parts 2 and 3 of the paw-review
decomposition vanish for local operators. For genuinely nonlocal operators
they must be kept — this is exactly the point where an implementation that
assumes pointwise locality silently loses terms.

Consequences to encode in a consumer:

- Orthonormality is **generalized**: `⟨ψ̃_n|Ô|ψ̃_m⟩ = δ_nm`. Ordinary Euclidean
  orthogonality of smooth orbitals is the wrong invariant (first-pass paw.md
  already observed the residual path carries `H_ij − ε O_ij`; this is the
  same statement at the formalism level).
- `Ô` must be positive definite for the constrained minimization to be a
  well-posed metric. It is, provided the partial-wave set is complete enough
  and the duality is exact (§3.2).

### 2.3 Linearization approximation

The `φ_i` are energy-independent atomic solutions (bound or unbound, at chosen
reference energies), replacing the energy-dependent scattering solutions of
APW. The energy functional is then exact only in the span of the partial-wave
basis; the error is controlled by the number of partial waves per `l`
(paw-review §6: "typically one or two"). The PAW energy reduces to a
pseudopotential energy if the one-center correction `ΔE(D)` is truncated after
the linear term in `D` (paw-review Eq. 32) — PAW is a pseudopotential method
whose nonlocal part adapts to the instantaneous occupation matrix.

### 2.4 Compensation density and the multipole condition

The smooth density plus a compensation density `n̂(r) = Σ Q̃_{ij}^{lm} g_l`
must reproduce the electrostatic multipoles of the true charge (including the
pseudized nucleus-core object `ñ_{Zc}`) so that the Hartree potential of the
smooth description is exact outside every sphere (GPAW paper Eqs. 10–16;
paw-review Eq. 30). The shape functions `g_l` are compactly supported in the
sphere and L-normalized. Where `n̂` is **allowed to enter** is precisely the
Blöchl/Kresse disagreement (§4).

## 3. Corrections and errata found

### 3.1 2010 two-formulation comparison (paw-formalism)

- **Blöchl XC form:** `Exc[ñ+ñc] + Σ_a (Exc[n_a+n_ac] − Exc[ñ_a+ñ_ac])`.
- **Kresse XC form:** the same but with `n̂` added to both smooth and one-center
  pseudo arguments.
- The paper shows the Kresse form's extra `n̂` inside the XC functional can
  produce large unphysical curvature/discontinuity of the pseudo XC potential
  near `rc` (Li, Si, Cu examples), shifting equilibrium lattice constants
  (LiF GGA: 0.006 nm discrepancy; Cu GGA bulk-modulus/latice shifts; their
  Table 2). The root cause is that one-center cancellation terms must cancel
  numerically; they are evaluated on different representations (Fourier vs
  radial), so cancellation requires smooth integrands, which `n̂` destroys.
- Remedies demonstrated: use the Blöchl form; or choose better-behaved shape
  functions (Bessel RRKJ-type, Gaussian) if a consumer insists on the Kresse
  form. ABINIT adopted the Blöchl option from version 6.x.
- Footnote 1 of paw-formalism also records that Blöchl's original `n̂`
  definition includes nuclear/core contributions treated separately in the
  Kresse formulation — a recurring source of convention confusion.

### 3.2 2019 correction (paw-correction)

- New failure mode of the **Kresse form**: when the valence compensation
  charge `n̂_a = q_eff·s(r)` is negative somewhere (sign of `q_eff` depends on
  core/valence partitioning and `rc_a`; measured `q_eff` < 0 for P, S, Cl, Cs
  — common elements), the density argument of the XC functional can go
  **negative** inside the sphere. Most codes silently return zero for
  `E_xc`/`v_xc` there; in the generator this yields radially discontinuous
  unscreened local potentials.
- Consequences: a binding curve can look fine while **phonon spectra change
  drastically** (NaCl DFPT example) — the error hides in derivatives.
- Remedy in ATOMPAW ≥ 4.1.0.4: datasets are only flagged/made available for
  Kresse-form consumers if `ñ_c(r) + n̂_a(r) ≥ 0` on the whole radial range;
  achieved by shrinking the core-pseudization radius (increasing `ñ_c`) and
  adjusting `n̂`. Convergence properties of the dataset must be rechecked
  afterward (the fix changes the dataset, not just a flag).
- The paper records (as understanding, not verified here) that VASP implements
  a positive-density correction of similar intent, and QE's ld1 holds
  positive-compensation as a design principle. Older ATOMPAW datasets used
  with Kresse-form codes are explicitly declared unsafe.

**Inheritance check for us:** the two-formulation choice binds the *consumer*,
not just the generator. A consumer implementing the Blöchl XC argument
(n̂ excluded from XC) is numerically the more stable target, and it is what
ABINIT/JTH-generation assumes by default. Any consumer that reads VASP-style
datasets must implement the Kresse argument semantics (n̂ included) because
those datasets' unscreened potentials were constructed consistently with
them — this is a dataset-consumer matching constraint, formalized in §6.

### 3.3 Dataset-level fixes recorded in JTH v2.0 (jth-v2-validation)

Concrete evidence that these failure modes occur in production tables:

- 3 elements (Si, Se, Lu) modified to avoid a **non-positive-definite overlap
  matrix**.
- 14 elements (La, Cl, S, Kr, Y, Rn, Sr, Ar, B, P, Ba, Ce, Pr, Rb) modified
  for **positive XC density argument** under the Kresse–Joubert approach
  (explicitly noted as not needed for ABINIT's Blöchl form).
- 33 elements re-generated on 1500/2000-point radial grids; Cu, Rh, Re, Os
  had genuine convergence issues tied to radial resolution, not just grid-size
  bookkeeping.
- Light (500-point interpolated) variants are offered for speed — i.e. the
  table itself treats radial interpolation as an accuracy knob.

### 3.4 Generator-level errata (ATOMPAW release notes, WFU download page)

Version notes on the acquisition page record a major pseudopotential
construction bug fixed in 4.2.0.4, another for large `l`/large basis sizes in
4.2.0.5, and a finite-nucleus/scalar-relativistic fix in 4.2.0.6 (tested with
"loggrid 2001", fix described as imperfect). Datasets generated by older
generators inherit those defects; dataset provenance must include the
generator version, not merely the generator name.

## 4. Projector completeness and convergence

The formalism is exact when the partial-wave basis is complete inside each
sphere (jth §2: the transformation "implicitely supposes that the partial wave
basis is complete"). With a complete basis, results are independent of
pseudization choices, shape functions and `rc` (paw-review §6: "this choice
does not influence the converged results"). Practical convergence facts:

- One to two partial waves per `l` channel is the standard; three for
  conduction-band work (jth §3.3; GPAW paper §II).
- With `N` projectors per channel, exactness holds for functions lying in the
  span of the corresponding `N` smooth partial waves; the residual error is
  the part of `ψ̃` orthogonal to that span inside the sphere, partly absorbed
  by the plane waves (paw-review §3). Truncation errors are therefore
  environment-dependent — hardest where the physical wave function deviates
  most from the atomic reference (e.g. semi-core chemistry, high pressure).
- ATOMPAW ≥ 4.1.0.6 turns completeness into a stop condition: it diagonalizes
  the overlap matrix in the projector-function basis and aborts if any
  eigenvalue < 1e-10, interpreting this as an incomplete pseudobasis (WFU
  release notes; the abinit `paw2.md` tutorial shows an example printout whose
  smallest eigenvalue is ~7e-3).

## 5. Overlap positivity, ghost states, and what a consumer must still check

**Why `Ô` can lose positivity.** `Ô = 1 + S_nonlocal` where the nonlocal piece
is built from duality-constrained projectors. If the partial-wave set is
effectively linearly dependent inside the sphere (overcomplete or degenerate),
the nonlocal part over-corrects and an eigenvalue of `Ô` can reach zero or go
negative — the metric stops bounding the norm, and generalized eigenproblems
develop spurious solutions. The JTH v2 Si/Se/Lu fixes are production instances.

**Ghost states.** Distinct but related: a ghost is a spurious bound state of
the pseudo Hamiltonian. Generator-side signature: a discontinuity in the PAW
logarithmic-derivative curve at an energy where the exact atomic log-derivative
is continuous (jth §3.3 and the abinit `paw2.md` tutorial §on log-derivatives).
Usual cures: move reference energies apart, change the local-potential
pseudization scheme (deep norm-conserving-style local potentials are prone to
ghosts; Bessel pseudization of `V_AE` is the robust fallback, with `r_loc`
between ~0.6–0.8 `rc_a`), or promote semi-core states to valence.

**Guard hierarchy** (generator does most; a consumer must not assume the rest):

1. Generator: duality by construction (Vanderbilt/Blöchl/RRKJ schemes, jth
   §2.3), overlap-eigenvalue stop, positivity condition for Kresse-form use,
   log-derivative inspection.
2. Consumer at load time: recompute or verify duality `⟨p̃_i|φ̃_j⟩ = δ_ij` on
   its own interpolation grid; diagonalize `Ô`'s nonlocal part (per `l`
   channel) and reject/floor below a stated tolerance; check `ñ_c + n̂ ≥ 0`
   over the radial grid **iff** the consumer evaluates XC with the Kresse
   argument; check the monopole of the augmentation difference against the
   stored value (the VASP first pass observed exactly such a moment
   recomputation/check in `radial.F`).
3. Consumer at run time: XC density arguments must be domain-checked (functionals
   are undefined for negative densities; silent zero-return is a defect, not a
   remedy — paw-correction §4); sphere overlap is allowed to be small but must
   be reported; cross-site terms are dropped only under the locality argument
   of §2.2.

## 6. Radial integration and grid errors

- **Grid choice.** Logarithmic grid `r_i = a·(exp(d·i) − 1)` is the generator
  standard (jth §3.2 records the form; the H JTH-XML carries the same
  functional form as an attribute). Rationale: core norm must integrate to the
  core-electron count with high accuracy; the log grid concentrates points
  near the nucleus. The GPAW/ABINIT XML variant `r_i = a·i^{−1}` style grids
  also exist (the JTH v1.1 validation notes ABINIT had to code the GPAW
  reciprocal grid `r(i) ∝ 1/i` to consume GPAW's table — datasets do not share
  a grid convention).
- **Error near `rc`.** The one-center cancellation requires the AE−pseudo
  difference to vanish smoothly at `rc`; discontinuities there (bad shape
  function, coarse grid, wrong unscreening) leak directly into energies and,
  worse, derivatives. The 2010/2019 failures are both `rc`-boundary failures.
- **Discretization transfer to grids.** GPAW's double-grid (Ono–Hirose)
  restriction of localized functions matters enormously: evaluating projectors
  directly on the coarse grid produced ~55 meV energy oscillations as an atom
  moves between grid points vs < 0.15 meV with the restriction (gpaw-paw Fig. 3
  discussion); forces improved to ≤ 0.006 eV/Å. Any real-space consumer needs
  an equivalent treatment and a test that energy-vs-atom-position periodicity
  error is bounded.
- **Radial resolution as a dataset attribute.** JTH v2 moved 33 elements to
  1500/2000-point grids and re-optimized four (Cu, Rh, Re, Os) for radial
  convergence; light 500-point variants trade accuracy for speed. Radial
  re-interpolation is a real error source, so consumers should treat grid
  density like a cutoff.
- **Quadrature placement.** The VASP first pass found radial quadrature weights
  sometimes pre-absorbed into tabulated potentials (`radial.F` observation).
  A reconstruction from tables must know whether weights are included;
  double-counting or dropping them is a silent error class (proposed test in
  §9).

## 7. Transferability and the JTH validation methodology

What makes a dataset transferable (jth §3–4, gpaw-paw §VII, paw-review §6):

- **Log-derivative match:** PAW atomic-Hamiltonian log-derivatives should
  overlay the exact atomic ones across the relevant energy window, matching by
  construction at the chosen reference energies; a discontinuity signals a
  ghost. Reference energies too close together produce "hard" projectors;
  too far apart damage log-derivative accuracy.
- **Hardness/efficiency:** smaller `rc_a` → smoother physics but larger plane
  wave cutoffs; overlap of augmentation spheres in solids must stay small.
  The Δ-factor methodology quantifies accuracy *at* a stated cutoff (Δ
  converged only by ~20 Ha for the JTH table; Na/Ni show multi-meV errors at
  10 Ha — a hard dataset is not a transferable one).
- **Reference configurations:** semi-core states for TM/rare-earth chemistry;
  excited configurations for charged/oxide use; Δ is measured on elemental
  ground-state structures, so compound tests (GBRV rocksalt/perovskite/
  half-Heusler/zinc-blende; magnetic moments of TM oxides) are needed — JTH v2
  adds exactly those, with per-cutoff Δ1 tables embedded in the XML
  (`pw_ecut low/medium/high`).
- **All-electron anchor:** Δ = RMS EOS difference against WIEN2k all-electron
  references; its known limitations (dependency on AE tuning, element scaling
  with V₀·B, Δ1 renormalization) are recorded in jth §4.2.

JTH v2.0 headline numbers (their report): mean Δ = 0.43 meV, Δ1 = 1.09 meV at
20 Ha over 71 elements; structure tests ~0.14 % lattice-parameter RMS; TM-oxide
moments within ~0.1 μB of AE.

## 8. Dataset–consumer contract (draft)

Which dataset attributes bind a consumer, and how each is checked. Sources:
POTCAR header tokens are publicly documented (vasp.at wiki POTCAR page; tokens
observed in the local samples); PAW-XML is the public esl.cecam.org spec; the
ABINIT `pawtab_type` extract enumerates the independent-implementation view.

| Attribute | Binds what | Consumer check |
| --- | --- | --- |
| Valence/core split (`ZVAL`, `core`/`valence`) | charge neutrality, core energy, compensation sign (`q_eff`) | sum of `ZVAL` over species equals electron count; core energy handled iff flagged |
| XC functional of generation (`LEXCH`; XML `xc_functional`) | consistency of `ñ_c`, unscreened potential, and XC argument semantics | mismatch allowed only as an explicit operator choice; record it, never silently inherit |
| XC formulation family (Blöchl vs Kresse argument) | whether `n̂` enters the XC density | a VASP-lineage dataset implies the Kresse argument; verify `ñ_c+n̂ ≥ 0` or refuse |
| Augmentation radii (`RCORE`/`RAUG`/`RDEP`/`RCLOC`; XML radii) | sphere construction, grid alignment, shape support | sphere boundaries aligned to the radial grid (first-pass `paw.F` observation); spheres must not overlap beyond a reported bound |
| Cutoffs (`ENMAX`/`ENMIN`, `EAUG`; `pw_ecut`) | plane-wave adequacy for wave functions and augmentation/one-center products | `EAUG` ≥ `ENMAX` class checks; treat as lower bounds from dataset validation, not guarantees |
| Radial grid definition + size | all interpolation and quadrature | re-derive grid from the stored equation; duality and moment checks on the consumer grid (§5) |
| Partial waves, projectors, per-`l` counts | completeness class, `Ô` spectrum | duality test; overlap eigenvalue floor; log-derivative copy where supplied |
| Compensation shape (`shape_type`: sinc², Gaussian, Bessel; `rshp`) | Fourier transforms used in electrostatics; smoothness at `rc` | multipole condition test (§9); Fourier table consistency if stored |
| Moments `q_ijl`, `dij0`, `sij`, `kij` | nonlocal operators, on-site kinetic | quadrature-inclusion convention must be pinned (weights pre-absorbed or not) |
| Kinetic/tau densities (`coretau`, meta-GGA) | meta-GGA consumers | absent for older datasets ⇒ meta-GGA refused, not approximated (mirrors `has_coretau` flag pattern in abinit extract) |
| Semicore/GW/hard variants (`_sv`, `_GW`, `_h`, …) | which physics the dataset can represent | variant is part of identity; a `_GW` dataset consumed for plain DFT changes results |
| Generator name+version, date | inherited errata (§3.4) | provenance recorded and compared against known bad versions |

**Failure modes of mismatched generation/consumption** (each observed in the
literature above): negative XC density arguments (§3.2); discontinuous
unscreened local potentials (§3.2); non-positive overlap (§3.3); radial
under-resolution (§3.3); older datasets missing method-required blocks (first
pass, VASP public POTCAR notes); grid-convention mismatch between tables
(GPAW reciprocal grid, §6).

## 9. Proposed discriminating tests (for the eventual implementation)

Each with a red-demonstration idea and the error class it catches. All are
executable checks on parsed data and reconstructed quantities; none needs VASP
to run.

1. **Projector duality** — parse any dataset, rebuild on the consumer grid,
   assert `|⟨p̃_i|φ̃_j⟩ − δ_ij| ≤ tol_grid(n_points)`. Red: wrong spline order or
   dropped weights in interpolation. Catches: parser/interpolation defects.
2. **Generalized overlap identity** — for random smooth vectors `ψ̃`:
   `⟨Tψ̃|Tψ̃⟩ == ⟨ψ̃|Ô|ψ̃⟩` to roundoff, with `Tψ̃` built by explicit one-center
   reconstruction on a fine radial representation. Red: sign flip in `sij` or
   wrong `O_ij` factor (√(4π)·ΔL=0 convention vs raw moment). Catches:
   augmentation operator errors; also validates `Ô` positivity numerically
   (min eigenvalue must be ≥ the dataset's floor).
3. **Augmentation exactness at the completeness limit** — for a synthetic
   dataset whose partial-wave span is closed (e.g. rebuild a smooth function
   *from* the partial-wave expansion), energy/density corrections must be
   independent of shape-function choice and of `rc` shifts within the grid.
   Red: shape-function dependence in a complete span. Catches: missing
   cancellation terms, double-counted quadrature.
4. **Multipole condition** — integrate `r^l·(augmentation difference)`
   against `Y_LM` inside `rc` and assert equality with the stored moments; and
   assert the smooth Hartree potential is continuous (value and slope) across
   `rc`. Red: wrong shape normalization `g_l` (the L-normalization of §2.4).
   Catches: electrostatic leakage across sphere boundaries.
5. **XC-domain guard** — for a Kresse-argument consumer, evaluate
   `ñ + ñ_c + n̂` on the radial grid and refuse datasets violating
   positivity; demonstrate red with a deliberately generated negative-`q_eff`
   configuration (P/Cl-like) and show the guard rejects it. Catches: the 2019
   failure mode; also catches silent negative-density evaluation.
6. **Ghost rejection** — scan PAW vs atomic log-derivatives from stored
   reference energies; assert no discontinuity where the atomic curve is
   continuous; assert overlap spectrum floor. Red: synthetic dataset with a
   ghost-producing deep local potential. Catches: dataset pathology accepted
   by a naive consumer.
7. **Radial refinement convergence** — re-interpolate all radial tables onto
   2× and 4× denser grids; atomic one-center energies must converge
   monotonically with a stated slope bound. Red: mis-scaled log-grid `d`, or
   quadrature weights applied twice. Catches: grid/quadrature convention
   errors (the `radial.F` hazard).
8. **Energy-vs-atom-position periodicity** (real-space consumers) — bound the
   energy variation as an atom translates one grid step; with double-grid
   restriction it must be ≪ the raw-projection value (GPAW measured two orders
   of magnitude difference). Catches: missing restriction scheme.
9. **Unscreening consistency** — the stored local potential must behave as
   `v_H[ñ_{Zc}]` at large `r` with the right asymptotic charge
   (`(Q−Z)/r` class, jth §2.4 note) and be continuous at `r_loc`. Red: 2019-style
   discontinuous unscreened potential. Catches: wrong unscreening convention
   (`usepotzero`-class differences in the abinit extract).
10. **Cutoff-slope audit** — reproduced Δ1-vs-cutoff tables (JTH v2 embeds
    them in XML) give an external oracle: a consumer at the recommended
    cutoffs must land near the published Δ values on the same structures, with
    deviations attributable to its own numerics. Catches: aggregate consumer
    error, not a single term.

## 10. Implementation and reconstruction hazards

Consolidated from the first pass and this reading; each is a place where a
correct-looking reconstruction silently differs:

- Array-shape coincidence is not meaning-coincidence: occupations, projector
  amplitudes, moments, compensation functions and on-site potential matrices
  share layouts (first-pass paw.md §"distinct objects").
- Quadrature weights may be pre-absorbed into tabulated radial potentials;
  contractions read in isolation look "wrong" both ways (§6).
- Real-space projector optimization changes the finite representation:
  reciprocal vs real-space results with the same dataset differ by
  convergence, not identity (first-pass `optreal.F`/`nonlr.F`).
- Phase caches for reciprocal projectors are keyed by sampling point; ion
  motion must invalidate them (first-pass `nonl.F`).
- Datasets are not strictly immutable during a calculation: core-relaxation
  and atomic-recalculation paths replace derived content (first-pass
  `core_rel.F`, `rhfatm.F`).
- Complex/noncollinear occupation-to-moment transforms cannot be inferred
  from the real, spin-paired case (conjugation, independent matrix elements);
  abinit's separate imaginary-`nabla` arrays are a structural reminder.
- Grid-boundary alignment (sphere radius snapped to the radial grid) changes
  radii by grid increments — reproduce it or mismatch every cancellation.
- Generator errata propagate into datasets silently (§3.4): provenance must
  include generator version.

## 11. Licensing terms: datasets and ATOMPAW

- **VASP potpaw datasets (quarantine/potpaw_LDA.64, potpaw_PBE.64).** The
  files carry VASP copyright/notice headers (observed `COPYR` lines: use,
  copying and all other rights regulated by the VASP license agreement;
  without a valid VASP license, no use, copying or distribution). They are
  **not redistributable under Apache-2.0 and cannot ship in Git or releases**
  — consistent with INERTIA's rules: quarantined material stays out of Git;
  VASP test fixtures/datasets are not adopted merely because we can inspect
  them (quarantine section), and OSS distribution needs independently sourced
  or generated scientific data (first-pass paw.md). Consequences: our defaults
  must be "operator supplies licensed datasets" for VASP-parity work; any
  portable data package must be built from datasets we are licensed to
  redistribute.
- **PAW-XML format.** Publicly documented specification (esl.cecam.org
  Paw-xml); format tokens and structure are free to implement — that is an
  interoperability contract, not code to copy.
- **POTCAR header tokens.** Publicly documented on the vasp.at wiki; same
  status: interface names/tokens allowed, implementation text not.
- **ATOMPAW (acquired, §13).** GPL-3.0 (repo LICENSE and bundled COPYING).
  Fine to acquire, study and run as an inert external generator; GPL code
  cannot be linked into or copied into our Apache-2.0 codebase. Datasets it
  generates are program output; whether they carry any copyleft obligation is
  a question to settle deliberately before building a distribution package on
  them (open question §12).
- **JTH table.** Distributed via ABINIT's atomic-data site; the pinned
  `paw_jth_datasets` repo carries a GPLv3 LICENSE (recorded in the campaign
  report). Redistribution terms of the XML table itself should be confirmed
  from the ABINIT ATOMICDATA distribution before shipping a copy; reading and
  consuming it in research is unproblematic.

## 12. Open questions, with return triggers

1. **Kresse–Joubert 1999 full text not acquired** (publisher-only; no arXiv or
   legitimate open copy found this pass). Return trigger: library/publisher
   access; needed to check the exact USPP→PAW mapping and their dataset
   conventions firsthand rather than through Torrent/Holzwarth's descriptions.
2. **Blöchl 1994 acquired but not deep-read.** The re-derivation here used the
   Blöchl review and GPAW paper; the original's hyperfine/nodal details and
   its compensation-charge definition (including nuclear terms — the footnote
   discrepancy) should be checked against it before design. Trigger: start of
   subsystem design.
3. **Independent-implementation source depth.** Only sparse GPAW/DFTK/QE
   extracts exist locally; the ABINIT `m_pawtab` datatype was readable but the
   on-site XC/overlap routines were not. Trigger: next tranche of bucket 3;
   extract full GPAW `gpaw/atom/`+`paw` paths and ABINIT `libpaw` into the
   temp workspace.
4. **VASP's own positive-density remedy** is reported second-hand in
   paw-correction ("our understanding…"). Trigger: when tracing VASP's dataset
   admissibility checks in source; do not treat the second-hand claim as
   parity evidence.
5. **GPL generator → dataset output terms.** Needed before any portable data
   package decision. Trigger: licensing work stream.
6. **Meta-GGA datasets** (kinetic density, `coretau`, generalized Kohn–Sham
   generation, ATOMPAW splinesolver) barely touched; paw-correction's
   reference [12] explicitly limits its analysis to ≤ GGA. Trigger: bucket 5
   (XC) expedition.
7. **Noncollinear/complex overlap conventions** and spin-orbit dataset blocks
   remain untraced. Trigger: magnetic/spin work.
8. **Real-space projector optimization objective** (VASP `optreal.F`) and its
   error estimates: first pass left the objective unstudied. Trigger:
   real-space consumer design.
9. **Radial-grid convention diversity** (log vs reciprocal vs linear; grid
   count vs accuracy) deserves a systematic cross-table comparison when we
   choose our internal representation. Trigger: dataset-format design.

## 13. Acquisition record

| Item | URL / provenance | SHA-256 | Bytes | License / terms |
| --- | --- | --- | --- | --- |
| ATOMPAW 4.2.0.6 source tarball | `http://users.wfu.edu/natalie/papers/pwpaw/atompaw-4.2.0.6.tar.gz` (official WFU download page, link "atompaw-4.2.0.6.tar.gz"; GitHub mirror: github.com/atompaw/atompaw) | `20dee459f96b06fa6cc1cacd1dad640b841203eda45fe0d9410fa8d70a5052b1` | 8,026,379 | GPL-3.0 (bundled COPYING; GitHub repo license badge). Placed at `quarantine/references/ground-state/atompaw-4.2.0.6.tar.gz`; not built, not run |
| Blöchl 1994, PRB 50, 17953 (27 pp.) | `https://users.wfu.edu/natalie/s11phy752/lecturenote/BlochlPhysRevB.50.17953.pdf` (WFU course page; publisher: APS) | `a74d1f7c884153880c8c98b36a354b0d3af1c20777231e33d6b7965ad86589f6` | 5,118,150 | Copyright APS; author-hosted research copy, placed (git-ignored) at `papers/exvasperated/ground-state/blochl-1994-paw.pdf` |
| Kresse–Joubert 1999, PRB 59, 1758 | Not acquired. APS paywall; no arXiv or legitimate open version found. Access note recorded; do not bypass | — | — | — |

Assessment of ATOMPAW terms for quarantine acquisition: **suitable**. GPL-3.0
reference generator, official WFU provenance, existing PAW-XML output matches
the public spec our consumers would read; keep inert, keep quarantined.

## 14. Honest limits of this pass

Deep-read six papers and the ABINIT datatype extract; re-derived the core PAW
steps and checked them; inspected two real dataset families structurally; two
acquisitions completed, one explicitly blocked. Not done: original-paper deep
reading (both newly acquired/blocked items), independent-implementation body
reading beyond the datatype, any numerical experiment, and the
dataset-consumer contract is a draft to be validated against actual parsing
work. A useful partial pass with explicit triggers; nothing above should be
read as design approval.

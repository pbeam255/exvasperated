# Expedition: localized spaces, embedding and analysis

Focused expedition for bead `exv-8lk.12`, bucket 12 of the
[core outline](../core-program-outline.md). 2026-11-29. This is research only:
no code was written, no reference experiment was run, and no design was
drafted. No tracked file other than this report was modified. Findings below
are re-derived or checked against the named sources; source locations are in
our own words. No VASP source text is quoted.

## 1. Scope and reading record

The expedition covers: the spread functional and its variants; gauge freedom
and the localization-minimum landscape; the disentanglement/window problem;
Wannier interpolation of observables; population definitions at survey depth
(Mulliken, Löwdin, Hirshfeld/stockholder, Bader as named boundary); the PAW
reconstruction of localized observables; and embedding bath construction
(DMET in full; DMFT only at the survey boundary, per the division of labor
with bucket 13).

Deep-read (section-complete):

- `papers/exvasperated/advanced-methods/wannier97.txt` — Marzari–Vanderbilt,
  "Maximally-localized generalized Wannier functions for composite energy
  bands" (arXiv cond-mat/9707145 = PRB 56, 12847, 1997). All sections and
  Appendices A–C. This is the campaign's `advanced-wannier97` record; the
  earlier inspection covered only the abstract and local-minimum discussion,
  so the gradient derivation, special cases and appendix geometry are read
  here for the first time.
- `papers/exvasperated/advanced-methods/disentangle01.txt` — Souza,
  Marzari, Vanderbilt, "Maximally-localized Wannier functions for entangled
  energy bands" (arXiv cond-mat/0108084 = PRB 65, 035109, 2001). Full text.
- `papers/exvasperated/advanced-methods/wannier-variational.txt` — Damle,
  Levitt, Lin, "Variational formulation for Wannier functions with entangled
  band structure" (arXiv 1801.08572, 2018). Full text including Appendix A
  (gradient) and the free-electron-gas sections.
- `papers/exvasperated/advanced-methods/dmet12.txt` — Knizia, Chan, "Density
  matrix embedding: a simple alternative to dynamical mean-field theory"
  (arXiv 1204.5783v2 = PRL 109, 186404, 2012). Full text.
- Acquired this pass and deep-read at method level (applications skimmed
  with a reason): `papers/exvasperated/advanced-methods/yates-interpolation.pdf`
  — Yates, Wang, Vanderbilt, Souza, "Spectral and Fermi surface properties
  from Wannier interpolation" (arXiv cond-mat/0702554 = PRB 75, 195121,
  2007): Sections I–II read in full (interpolation algebra, band gradients
  and Hessian, degenerate perturbation, adaptive broadening); benchmark
  sections skimmed. `papers/exvasperated/advanced-methods/slwf-marianetti.pdf`
  — Wang, Lazar, Park, Millis, Marianetti, "Selectively localized Wannier
  functions" (PRB 90, 165125, 2014): abstract and method section (subset
  functional, center constraints, symmetry preservation) read; application
  figures skimmed.

Background read in order: `INERTIA.md` Exvasperated section;
`docs/research/reference-campaign/advanced-methods.md` (bucket-12 section and
recorded open questions); `docs/research/first-pass/localized.md` (the VASP
source first pass this expedition deepens). Integration reads:
`expeditions/geometry-symmetry.md` (tolerance inventory, k-folding,
minimum-image and degeneracy policies), `expeditions/stationary-electronic.md`
(subspace rotation, residuals, occupations), `expeditions/xc-spin-orbital.md`
(+U/constraint potentials and composition), `expeditions/atomic-data-paw.md`
(generalized overlap identity, one-center reconstruction), and the bucket-13
report `expeditions/screening-correlation.md` (which explicitly defers the
DMFT bath/solver side to this report's territory).

Implementation sources inspected (quarantined archives, extracted to a
temporary directory outside the repository; nothing built or run):

- Wannier90 pin `c4a924a53acb` (catalog record `advanced-wannier90`):
  `src/disentangle.F90` (module structure, `dis_main`, window selection via
  `dis_windows`/`dis_windows_proj`, the frozen-window projection route
  `dis_proj_froz`, extraction loop structure and its convergence test
  `internal_test_convergence`), `src/wannierise.F90` (`wann_omega` including
  the symmetry-adapted `use_ss_functional` branch and the SLWF+C attribution
  in its header comment, phase machinery `wann_phases`, Γ-only variant
  `wann_main_gamma`), `src/overlap.F90` (module header: allocation and
  read/write of M and A matrices only), `src/ws_distance.F90`
  (per-pair Wigner–Seitz minimum image with degenerate-image bookkeeping),
  and the module inventory of `src/` as a whole.
- PySCF pin `08235bf71c4e` (catalog record `advanced-pyscf`): `pyscf/lo/`
  module inventory, `pyscf/lo/orth.py` (`lowdin`, `schmidt`, meta-Löwdin
  grouping), `pyscf/scf/hf.py` `mulliken_pop`/`mulliken_meta`, and
  `pyscf/mcscf/dmet_cas.py` (the DMET-CAS bath selection: meta-Löwdin bath
  space with an occupancy threshold).

Not read, deliberately: cRPA04, minimax, MP2/RPA-forces and the GW/BSE
holdings (bucket 13); the ML holdings (bucket 15); VASP `mlwf.F` bodies
beyond what the first pass recorded; the Marzari et al. RMP 84, 1419 (2012)
review (not held; candidate acquisition recorded in open questions); the
correlation expedition's `screening-correlation.md` cRPA sections in detail.

## 2. Established mathematics

### 2.1 Spread functional and its split

For an isolated group of J bands, generalized Wannier functions are defined
by per-k unitary rotations |u_nk⟩ → Σ_m U_mn^(k)|u_mk⟩ of cell-periodic Bloch
functions, followed by the BZ Fourier sum. The MV spread functional is

    Ω = Σ_n (⟨r²⟩_n − |r̄_n|²),   r̄_n = ⟨0n|r|0n⟩,  ⟨r²⟩_n = ⟨0n|r²|0n⟩,

minimized over the gauge matrices U^(k). The remaining freedoms at the
minimum are exactly three (MV §II C): an overall phase per Wannier function,
permutations among them, and the home-cell assignment (translation of any
Wannier function by a lattice vector). Everything else is fixed *given the
band space and the k-mesh* — the localization choice is a procedure with a
declared objective, not a canonicalization of the bands (§3 below).

The decisive decomposition (MV Eqs. 13–18, 34–36):

    Ω = Ω_I + Ω_D + Ω_OD,

with, on a mesh of N_k points with neighbor vectors b and weights w_b
satisfying Σ_b w_b b_α b_β = δ_αβ (MV Appendix B: one shell suffices for
cubic meshes — Z = 6/8/12 for sc/bcc/fcc; up to six pairs Z = 12 for the
worst triclinic case),

    Ω_I  = (1/N_k) Σ_b w_b tr[ P(k) Q(k+b) ],
    Ω_OD = (1/N_k) Σ_b w_b Σ_{m≠n} |M_mn^(k,b)|²,
    Ω_D  = (1/N_k) Σ_n Σ_b w_b ( −Im ln M_nn^(k,b) − b·r̄_n )².

Here M_mn^(k,b) = ⟨u_mk|u_n,k+b⟩ and Q = 1 − P. Key identities, all checked:

- The spillage tr[P(k)Q(k+b)] = ½‖P(k) − P(k+b)‖² ≥ 0 measures the mismatch
  of neighboring band subspaces; Ω_I is the mesh average of spillage, is
  gauge-invariant, and is *also* the BZ average of the trace of the quantum
  metric dl² = tr[P(k)Q(k′)] of MV Appendix C. Ω_D and Ω_OD are positive
  definite and gauge-dependent.
- Ω_I is the part that cannot be reduced by gauge choice: it measures the
  k-dispersion of the band-projection operator itself ("change of
  character" across the zone). For an isolated group it is fixed by the
  band space; for an entangled group it is a functional of the *chosen
  subspace* S(k), which is what disentanglement minimizes (§4).
- The finite-difference definition of ⟨r²⟩_n is not unique (MV Eq. 33):
  replacing 1 − |M_nn|² by −2 Re ln M_nn gives an equally valid mesh
  formula with the same b→0 limit and the same lattice-shift covariance
  (MV Eq. 24: r̄_n → r̄_n + R, ⟨r²⟩_n → ⟨r²⟩_n + 2r̄_n·R + R² under
  |u_nk⟩ → e^{−ik·R}|u_nk⟩). Any implementation pins one of these forms as
  part of its interface.
- The gradient (MV Eq. 52, with R_mn = M_mn M_nn*, R̃_mn = M_mn/M_nn*,
  q_n = Im ln M_nn + b·r̄_n, T_mn = R̃_mn q_n):

      G^(k) = 4 Σ_b w_b [ A(R^(k,b)) − S(T^(k,b)) ],

  where A[X] = (X − X†)/2 and S[X] = (X + X†)/2i act on the Hermitian and
  anti-Hermitian parts. The mesh update step ε = α/4w (w = Σ w_b) is fixed
  so that the highest-frequency phase-rotation mode is marginally stable at
  α = 1 (MV §IV D): the descent on a phase that rotates opposite senses on
  nearest-neighbor k-points returns to the solution for α = ½ and is
  marginally unstable at α = 1, and α = 1 is used in practice. This is a
  stability-derived step-size, not a tunable accuracy knob.

### 2.2 Special cases that become exact statements

- **One dimension** (MV §III, §IV C 1): the minimizers of Ω are exactly the
  eigenfunctions of the band-projected position operator P x P. On a finite
  mesh, Ω_D can be driven to zero exactly by a phase recursion on the Berry
  phases λ_n (product of M_nn^(k,b) around the mesh, normalized to the
  N_k-th root), while Ω_OD retains an O(b²) remainder. The parallel-transport
  construction (hermitianize each M via its SVD unitary part, accumulate Λ,
  diagonalize Λ = VλV†, rescale by γ_n = λ_n^{1/N}) generalizes the Berry
  phase and yields the polarization directly; but it does not generalize
  cleanly to 3D, where the Ω minimization is preferred and differs from the
  parallel-transport answer only at O(b²).
- **Isolated band in 3D** (§IV C 2): only Ω_D remains; the stationarity
  condition reduces to a Laplace equation for the gauge phase field φ(k).
  The gauge connection A(k) = i⟨u_k|∇_k u_k⟩ has a gauge-fixable
  longitudinal part and a gauge-invariant transverse part (the Berry
  curvature); the minimum Ω_D is set by the Berry curvature. This is the
  clean statement that a *part* of the localization problem is topological,
  not numerical: no gauge choice can remove the curl of the connection.
- **Inversion symmetry** (§IV C 3): for Si's four valence bands, each
  maximally localized Wannier function acquires its own inversion symmetry
  about its bond center (an outcome of the minimization, not an input), so
  Ω_D → 0 exactly; Ω_OD remains nonzero, related to the nonzero Berry
  curvature tensor of the composite group. The paper is explicit that
  symmetry requirements plus band-spanning do not uniquely determine the
  WFs — the Ω minimization does the remaining work.
- **Γ-only / molecular supercells** (§IV C 4): energies converge
  exponentially with supercell size, but Ω converges only as L⁻², because
  the nearest-neighbor finite-difference representation of ∇_k is the
  limiting error. Remedies are recorded (phase-shifted denser mesh, or
  periodic position operators x̃,ỹ,ź) but neither is adopted in the
  original. Consequence: spread values from Γ-only supercell workflows are
  not mesh-converged observables and must not be compared as if they were.
- **Realness** (§V B): WFs can always be chosen real (u_nk = u*_n,−k),
  and the steepest-descent flow preserves that condition; the conjecture
  that the global minimizer is real is empirically supported but unproven.
  False local minima, in contrast, are generically complex (§3).

### 2.3 Localization-minimum landscape

- **False minima are real and characterized** (MV §IV D 2): starting from
  arbitrary gauges (random phases, code-order eigenstates), steepest descent
  "often" traps in local minima whose WFs are genuinely complex, with
  erratic oscillations and spreads an order of magnitude off. The mechanism
  is inconsistent branch cuts in Im ln M_nn (naive |q| ≤ π choices); some
  |q_n| approach π at a false minimum while all |q_n| ≪ π at the global
  one. The escape procedure — flip the branch by 2π for the few largest
  |q_n| and continue descending — is itself part of the method. No trap was
  ever observed starting from physically motivated trial projections.
- **What the minimum depends on** (SMV §IV): the minimized Ω is a function
  of the *window* too. For Cu d-bands, widening the window from
  [−9.59, −0.29] eV to [−9.59, 12.21] eV monotonically lowers Ω_I/Ω
  (15.37/16.49 → 7.63/7.67 bohr², their Table I); in the complete-set limit
  the spread could be made arbitrarily small with correspondingly flat
  interpolated bands. Therefore a spread value is meaningful only relative
  to a declared window/subspace; it is not a property of the material.
- **Multiple minima of equal standing** (SMV §IV B 2): for the Cu s-d
  complex, Ω_I has two degenerate minima (one per tetrahedral interstitial
  site); starting from atom-centered trial orbitals the algorithm passes a
  plateau (saddle) and spontaneously breaks the symmetry into one of them.
  This is a symmetry-broken pair of *equally valid* localized descriptions —
  the same phenomenon class as the spin-state branch selection the
  stationary-electronic expedition documented for SCF (their §2.9).
- **Algorithm-dependent minima** (DLL18 §4): on silicon valence+conduction,
  Wannier90's disentanglement+localization converged to orbitals in two
  spread classes (3.16⁴ + 3.59⁴ Å², total 27.00) while the variational
  method found eight equal spreads (3.15 each, total 25.177) from the same
  SCDM start; feeding the variational result into Wannier90 forced it to
  the same point. On copper with a σ = 5.0 SCDM guess, Wannier90's
  disentanglement failed to converge even at 10⁵ iterations while the
  variational method converged robustly for the whole σ sweep. The
  DLL authors' own summary (their §4.1): spread value and interpolation
  quality "may not be directly connected" — the three methods' silicon
  interpolation errors were 0.069/0.083/0.112 eV max against spreads of
  25.2/27.0/45.2 Å².
- **The disentanglement split is one alternation, not a full solve**
  (DLL18 §3.3): the constrained problem is inf Ω s.t. U*U = I_Nw and
  U_f U_f* = I_Nf (frozen-window condition, equivalent to the (X,Y)
  factorization and to partly occupied WFs). SMV's procedure optimizes
  Ω_I over Y (subspace choice) once to self-consistency, then Ω̃ over X —
  a single alternation of a splitting method. The variational formulation
  minimizes the joint objective, always reaching spread ≤ the two-step
  result, while often giving similar interpolation.

### 2.4 Disentanglement, windows and rank decisions

SMV §III, checked against the pinned Wannier90 implementation:

- **Windows.** An outer window selects N_k(k) ≥ N states per k; the
  subspace S(k) ⊆ F(k) is chosen among N-dimensional subspaces to minimize
  Ω_I. An *inner* window (SMV §III G) pins M_k ≤ N states that must appear
  exactly in S(k); the remaining N − M_k directions come from the
  complement, initialized from the eigenvectors of Q_inner P_G Q_inner
  (largest eigenvalues: maximal overlap with the projected trial space
  subject to orthogonality to the frozen states). In the pinned Wannier90,
  the frozen-route is a distinct code path (`dis_windows_proj` +
  `dis_proj_froz` vs `dis_windows`), and the symmetry-adapted mode
  explicitly refuses the inner window (a recorded capability boundary).
- **The iteration** (SMV Eqs. 17–22): at each k, diagonalize
  Z^(i)(k) = Σ_b w_b P̂_(k+b)^(i−1) in the window basis and keep the N
  largest-eigenvalue eigenvectors (eigenvalues ≤ Σ_b w_b, with equality
  only when the state lies in all neighbor subspaces). Damping mixes
  projectors, α ∈ (0, 1.33], α = 0.5 typical (SMV Eq. 19; the paper records
  instability cases requiring the mixing, with a footnote that for α ≠ 1
  Eqs. 12/18 are equivalent only at self-consistency). Convergence is
  judged on the change of Ω_I over a window of iterations (Wannier90's
  `internal_test_convergence`: all |history| < dis_conv_tol over a fixed
  window — a *plateau* criterion, not a stationarity proof).
- **Rank decisions.** The number of states per k varies with the window;
  the disentangled subspace dimension N is user-declared; frozen states
  are carried exactly; degenerate eigenvalues of Z (λ = Σ w_b) mean the
  state already lies in all neighbor subspaces and any rotation within
  that eigenspace is equivalent. There is no unique canonical subspace:
  the Cu result shows the *complement* subspace (the "s band") is
  determined only after choosing to keep five d states, and the natural
  basis it produces (t²d⁵, interstitial-centered orbitals) is not
  constructible from s and p orbitals alone (their Table IV).
- **Initialization.** Trial localized orbitals (Gaussians with angular
  characters) are projected onto window states and Löwdin-orthonormalized
  (SMV Eq. 23; via SVD A = ZDV). Ω_I minimization is robust to bad
  initializations; Ω̃ minimization is not (silicon sp³ case, their §IV C 2:
  one initialization reaches the global 85.41 bohr², the other traps at
  101.97 with symmetry preserved — a real, documented local minimum).
- **SCDM as initialization** (DLL18 §3.4): pick N_w columns of the
  quasi-density matrix f(H(k)) via QR with column pivoting at one anchor
  k₀ (usually Γ), then Löwdin-orthonormalize the column-selected gauge per
  k. No trial orbitals, no initial gauge, deterministic; the frozen window
  is not exactly represented (the projector P_f(k) is discontinuous in k,
  so exactness is abandoned for smoothness — and this is recorded as the
  price).

### 2.5 Wannier interpolation of observables

Yates–Wang–Vanderbilt–Souza (2007) is the dedicated interpolation reference
(acquired this pass; it was absent from the campaign's holdings while the
bead asked to "check" Souza–Marzari–Vanderbilt 2001 — that paper is on disk
and covers interpolation only briefly via its §III F).

- **What interpolates faithfully.** Any periodic one-electron operator:
  tabulate its M×M matrix in the Wannier gauge O^(W)(R) = ⟨n0|Ô|mR⟩,
  Fourier-transform to O^(W)(k) = Σ_R e^{ik·R} O^(W)(R), then rotate to the
  Hamiltonian gauge by diagonalizing H^(W)(k) (Yates07 Eqs. 12–16). Bands
  are exact *at the mesh points inside the inner window* and approximate
  (but connectivity-correct) between them; their §II B: "the correct band
  connectivity is obtained" — avoided crossings are never mistaken for
  crossings, "no matter how weak the spin-orbit interaction." Eigenvalue-
  only interpolation schemes (their introduction) lose connectivity and
  become unstable near crossings — this is the documented failure class
  of the alternative.
- **Derivatives.** Band gradients and Hessians are analytic (Yates07
  Eqs. 26–30): v_n = (1/ħ)U†H_α^(W)U diagonal element (Hellmann–Feynman
  form in the projected basis), and the effective-mass tensor carries
  H_αβ^(W) plus D^(H)_α-crossed terms, with
  D^(H)_nm,α = (U†∂_αU)_nm = H_nm,α^(H)/(E_m − E_n) off-diagonal. The
  derivative of the interpolated Hamiltonian is itself analytic:
  ∂_α H^(W) ↔ Σ_R e^{ik·R} iR_α H^(W)(R), and ∂² carries −R_α R_β. The
  full velocity operator splits into diagonal (gauge-covariant) and
  off-diagonal Berry-connection terms that are *not* individually
  gauge-covariant (their Eq. 18 and following discussion) — a concrete
  gauge-covariance contract for any velocity consumer.
- **Degeneracies.** At (near-)degenerate points, first-order degenerate
  k·p perturbation theory (diagonalize H_α restricted to the degenerate
  subspace, rotate U accordingly) with a second-order fallback for the
  Hessian. The implementation thresholds are stated in the paper: eigenvalue
  proximity 10⁻⁴ eV, and second-stage gradient proximity 0.1 eV·Å
  (Yates07 §II C 4). This is one of the few places in the studied corpus
  where a *degeneracy tolerance is owned and published* — compare the
  geometry expedition's finding that VASP-side degeneracy identification
  is nowhere defined (geometry-symmetry.md §10, question 7).
- **Sampling.** Adaptive broadening ties the Gaussian/Methfessel–Paxton
  width to the mesh: W_nk = a|∂E_nk/∂k|Δk (type II) and the corresponding
  gradient-difference form (type III), so W stops being an independent
  knob; their Fig. 3 shows fixed-width broadening either smearing van-Hove
  features or ringing where the level spacing exceeds W. Type-I integrals
  of insulators need no smearing once interpolation is cheap.
- **Error structure.** The interpolation error is governed by the decay
  of H^(W)(R) with |R| (exponential for exponentially localized WFs), and
  the minimum-image / Wigner–Seitz choice of the R-sum (Yates07 §II B 1:
  FFT-parallelepiped vs Wigner–Seitz supercell, boundary-sharing weights,
  or sphere truncation) is a declared convention. The pinned Wannier90
  implements the per-pair Wigner–Seitz minimum image with degenerate-image
  multiplicity (`ws_distance.F90`, `wdist_ndeg`, with an explicit bound
  ndegenx = 8 on the number of cells touching one point) — the same
  degenerate-minimum-image discipline the geometry expedition established
  for real-space phases (its §5, item 4).
- **Tie to the geometry report's k-reduction policies.** The interpolation
  mesh, its irreducible reduction, and the fold-to-first-zone rule all
  enter twice: once as the ab-initio mesh on which M matrices are built
  (where the geometry report's tolerance discontinuities change the
  neighbor lists and hence Ω_I), and once as the dense evaluation mesh
  (where weights and folding must satisfy the Σw = 1 identity of the
  geometry report §2). A Wannier workflow inherits every k-classification
  discontinuity of the producing calculation.

### 2.6 Populations at survey depth

Four families with different mathematical objects (the first pass's warning
that "several different scientific objects share this area" is exactly
this):

- **Mulliken.** Populations from the density matrix in a nonorthogonal
  basis: pop_i = Σ_j D_ij S_ji (PySCF `mulliken_pop`, an einsum over
  D·S rows). Basis-rotation gauge-dependent by construction; diffuse
  functions can carry negative populations. PySCF's `mulliken_meta`
  reduces (not removes) the dependence by orthogonalizing within
  core/valence/Rydberg subgroups after pre-orthogonalization to
  ANO/MINAO/fractionally-occupied atomic references — a *declared
  reference-basis choice*, exactly the kind of construction our
  representation must record rather than silently default.
- **Löwdin.** Populations in the S^{-1/2}-orthogonalized basis (PySCF
  `orth.lowdin`: eigendecompose S, drop eigenvalues ≤ 1e-15, rescale).
  The cutoff is an explicit rank policy; a rank-deficient overlap is
  silently truncated there rather than reported — in our system this
  must become a reported failure per the project's explicit-failure rule.
- **Hirshfeld (stockholder).** A real-space density partition, not an
  orbital population: w_a(r) = ρ_a^0(r−R_a) / Σ_b ρ_b^0(r−R_b) from
  *free-atom* reference densities, charges from integrating the bonded
  density minus the scaled free-atom density, plus atomic multipoles for
  electrostatics. The publisher abstract (fully public on the Springer
  landing page, even though the article is paywalled) states the
  prescription, its motivation (well-localized fragments, transferable
  charges and moments, external potential and interaction energies) and
  the sample molecules; the full-text acquisition status is in §9. The
  known structural dependency — the free-atom reference state — is what
  the iterative-stockholder family (implemented in VASP's
  `stockholder.F90`, first pass: atom-centered radial densities iterated
  against the total density with core charge added, mixed updates,
  species-averaged norms, final norm adjustment to the electron count)
  and the scaled-Hirshfeld/CM5 families address. Iteration changes the
  partition definition itself: original Hirshfeld and iterated Hirshfeld
  are *different declared models*, and the first pass's caution that
  post-hoc norm adjustment does not validate the partition applies to
  both.
- **Bader.** Named here as a boundary only: zero-surface-flux basins are
  a separate specialization (grid-resolution sensitivity of the critical-
  point structure, nontrivial in PAW), deliberately not re-derived this
  pass; return trigger in §8.

**PAW reconstruction of populations** (tie to atomic-data-paw.md §2.2):
all populations above are *pseudo-space* quantities unless the augmentation
is added back. The PAW report's generalized overlap identity
Ô = 1 + Σ_a Σ_ij |p̃_i⟩(⟨φ_i|φ_j⟩ − ⟨φ̃_i|φ̃_j⟩)⟨p̃_j| is the metric that
makes ⟨ψ̃|Ô|ψ̃⟩ the all-electron norm; the corresponding one-center charge
is built from the density-matrix difference of all-electron and smooth
partial waves (paw-review Eqs. 21–24). Consequences recorded there and
binding here: (i) orthonormality of localized quantities is generalized,
never plain Euclidean; (ii) a population accumulated from plane-wave
coefficients alone is not an all-electron population — the localized first
pass observed exactly such a bare accumulation in the sampled k-projection
route (`k-proj.F`), which must be preserved as *its own defined quantity*,
not silently presented as a full charge; (iii) the M-matrix contract for
Wannier construction is the same issue in disguise (§6); (iv) XC-domain
rules (negative density undefined; silent zero is a defect, PAW report
§5) bind the stockholder denominator Σ_b ρ_b^0, which is positive by
construction only as long as the reference densities are — a
positivity check belongs at the partition input, not as a silent floor.
Orbital occupation matrices in the atomic sphere (first pass `sphpro.F`):
diagonalized small matrices with a square-root-of-|eigenvalue| helper and
no local eigensolver-status check — the rank/sign policy there is another
undeclared threshold of the same class as Löwdin's 1e-15.

### 2.7 Embedding bath construction (DMET; DMFT at the boundary)

Knizia–Chan 2012, read in full. The quantum variable is the local
(single-particle) density matrix, not the Green's function; all quantities
are frequency-independent. The construction:

1. Take a mean-field lattice Hamiltonian h = T + u (u a to-be-determined
   on-site mean-field operator, the DMET analogue of the DMFT self-energy)
   with Slater-determinant ground state |Φ⟩.
2. Schmidt-decompose |Φ⟩ across the impurity/environment bipartition.
   The environment Schmidt rank equals the impurity Hilbert-space
   dimension, so the bath is *exactly one bath site per impurity site*
   with no discretization error at the mean-field level — the bath size is
   fixed algebraically, not fitted (their features (iii)–(iv)).
3. Build the impurity Hamiltonian H_imp by projecting h onto the Schmidt
   basis: bath on-site terms ε̃_β, impurity–bath coupling v, and the
   physical impurity interaction U. The cluster extension (L impurity
   sites, their Eq. 7) is the cellular-DMFT analogue and breaks
   translational invariance.
4. Self-consistency: minimize the difference between the *total* density
   matrices (impurity + bath) of the H_imp ground state and the h ground
   state (their Eq. 5) — a declared variant; local-DM-only matching is the
   simpler alternative and the paper records that the choice matters
   numerically, in the same way different self-consistency conditions
   distinguish DMFT flavors.
5. Lattice observables are approximated by impurity-model expectation
   values: the local density matrix trivially; the energy per site from
   the terms of H_imp containing impurity operators (their Eq. 6). This is
   the method's central approximation, and it is exact in the two limiting
   cases they verify: U = 0 (h = H, embedding exact) and the atomic limit
   t = 0 (coupling v = 0, decoupled sites).

What the bath size *means*: 2L single-particle sites for L impurity sites;
bath states beyond the Schmidt rank do not exist (the decomposition is
exhaustive at mean-field level); entanglement beyond mean field is carried
by the interacting impurity solve, not by more bath sites. Correlation
function accuracy improves with cluster size (their Figs. 1–3: single-site
DMET already 0.12% at U = 1 in 1D, 4% at U = 4; Mott-gap shape reproduced
with error decreasing with cluster size), so "bath-size convergence" in
DMET means *cluster-size* convergence — a different knob from DMFT's
bath discretization. DMET has no bath-discretization error by construction
but is not variational and not frequency-resolved; deep DMFT (bath
discretization, impurity solvers, dynamical quantities) is explicitly the
bucket-13 correlation expedition's territory — their report states the
bath/solver side "belongs to the localized [story]" only at the GW+DMFT
composition level, and this report covers exactly the static-embedding
construction above, no further.

PySCF survey fact: the pinned tree contains DMET only as `mcscf/
dmet_cas.py` — a bath-orthonormalized variant used for CASSCF initial
guesses, selecting bath orbitals from a meta-Löwdin space by an occupancy
threshold (default 0.05, a module-level config constant) — not the
self-consistent Knizia–Chan construction (the original prototype lives
outside PySCF, per the paper's footnote 24). Any reconstruction must not
conflate the two: DMET-CAS has no u self-consistency, and its bath size is
threshold-driven, not Schmidt-rank-driven.

## 3. The gauge/minimum landscape — synthesis

The picture the sources establish jointly:

1. **Localization is a procedure.** Given (band space, window, k-mesh,
   objective, initialization, optimizer, branch policy), the maximally
   localized set is determined up to the three trivial freedoms (§2.1).
   None of those inputs is canonical, and each can change the outcome —
   the DLL18 silicon/copper results are published counterexamples to
   treating "the MLWFs" as a unique object.
2. **Ω_I is the invariant core.** It depends only on the subspace projectors
   (band space or disentangled S(k)) and the mesh; it equals the BZ-average
   quantum-metric trace; and for an insulator's occupied manifold it is the
   experimentally measurable polarization fluctuation (SMV §III B, citing
   the MV relationship). Everything the gauge can still change lives in
   Ω_D + Ω_OD.
3. **Topology bounds gauge-fixing.** The Berry-curvature (transverse) part
   of the single-band problem cannot be gauged away (§2.2); Ω_D's minimum
   is set by it. For composite bands the analogous statement is Ω_OD ≠ 0
   even with inversion symmetry (Si). A spread value below the
   topologically forced remainder is not reachable by better optimization.
4. **Degenerate minima are legitimate outcomes.** The Cu interstitial pair
   is the standing example: two minima of equal Ω_I, symmetry-breaking
   selected by initialization dynamics. Our design requirement follows the
   stationary-electronic expedition's branch rule: report the arrived-at
   outcome; never claim uniqueness the mathematics does not provide; make
   the branch a recorded consequence of declared inputs.
5. **Spread is not interpolation quality.** The published counterexample
   pairs (silicon: spread 25.2 vs 45.2 Å² with 0.069 vs 0.112 eV max error;
   the DLL authors' own remark) mean acceptance criteria for the localized
   subsystem must be per-observable: spread *and* interpolation error
   *and* window coverage are separately declared and separately checked.

## 4. Window and disentanglement decisions (the branch inventory)

Each decision below is a named branch a researcher or workflow must be able
to declare, with its recorded consequences:

| Decision | Options seen in sources | Recorded consequence |
| --- | --- | --- |
| Band space | isolated group vs disentangled subspace vs larger-than-target space | SMV: target bands exactly in the subspace (their t²d⁵/sd⁵ comparison, Table IV symmetry capture); DLL: frozen window constrains gauge and caps localization smoothness |
| Outer window | narrow vs wide | SMV Table I: Ω monotonically decreases with width; interpolated bands shift (L₁ mixing); degeneracy of the objective |
| Inner (frozen) window | none vs energy range vs frozen projections | SMV §III G: exact reproduction inside; Wannier90: separate code path, incompatible with sitesym mode (pinned source) |
| Subspace size N | minimal vs extra states "for symmetry" | SMV Cu: S7 with two interstitial WFs restores symmetry and improves spread over S6; extra bands are ignored downstream |
| Initialization | physical trials vs SCDM vs random | MV: false minima from arbitrary starts; SMV: local minima of Ω̃; DLL: SCDM deterministic but does not represent frozen bands exactly |
| Objective | total Ω vs per-orbital (SLWF) vs subset with fixed centers/symmetry | SLWF14: subset functional Ω′ over J′ interesting orbitals with the rest as sacrificial; Lagrange-multiplier center constraints; point-symmetry preservation; cost is spread increase (their GaAs/SrMnO₃/Co cases) |
| Gauge conventions | real WF condition (u_nk = u*_n,−k) vs guided phases | MV §V B; Wannier90 `wann_phases` guided-gauge machinery; branch cuts of ln M_nn part of the interface |
| Optimizer | steepest descent α = 1 vs CG/line search vs Riemannian L-BFGS (DLL) | MV marginal-stability derivation; DLL §3.2 implementation note; convergence failure modes published (Cu σ = 5.0) |
| Mesh Γ-only vs full | separate algorithm branches | MV §IV C 4 L⁻² spread convergence; Wannier90 `*_gamma` variants; parity testing must cover both paths |

The window decision interacts with the geometry report's k-reduction
policies: windows are energy classifications per k-point; the same
tolerance-discipline questions (strict vs non-strict window bounds at a
band edge sitting exactly on the boundary) are of the same class as the
cutoff-membership boundary the geometry report documents (its §5, item 2),
and no studied source defines the window-boundary comparison rule — it
must be declared by us.

## 5. Population definitions and PAW reconstruction — the contract

A population result is a function of declared choices, all of which our
representation must carry (proposal; no code):

1. **Space identity:** orbital-basis populations (Mulliken/Löwdin/
   projection-onto-local-functions) vs real-space partitions
   (Hirshfeld/stockholder/Bader) are different types; the result record
   names the family and its declared reference (basis, atom densities,
   iteration scheme, grid).
2. **Augmentation policy:** for PAW, every population either adds the
   one-center reconstruction or is explicitly a pseudo-space observable
   with its own name (the k-projection quantity of the first pass).
   Reconstruction uses the one-center density matrix D_ij and the
   all-electron partial-wave overlaps; consistency requirement:
   Σ_a (all-electron partition integral) = Σ over grid of the
   pseudo-density partition + Σ_a one-center augmentation charge, to
   roundoff (test §7.10).
3. **Rank/threshold policy:** Löwdin's 1e-15-class overlap truncation,
   meta-Löwdin grouping, occupation-matrix eigensolver floors, DMET-CAS's
   0.05 bath threshold — each is a declared number with a failure mode,
   not a silent floor. Where a studied source floors silently (PySCF
   `lowdin`; the first-pass sphpro helper), our consumer reports instead.
4. **Gauge disclosure:** Mulliken-family numbers are basis-gauge
   dependent; a result compared across orbital sets is meaningless unless
   the orbital set is part of the identity (the same discipline as the XC
   report's "declared model, not a label" rule, their §5.1).

## 6. Implementation and reconstruction hazards

From the sources and the pinned implementations, in addition to the first
pass's recorded facts:

- **The M-matrix is an augmented contract.** The pinned Wannier90 contains
  no ultrasoft/PAW augmentation terms (the old `alphafz`/`fzcore`-style
  corrections are gone from `overlap.F90`; the module only allocates and
  reads M and A). The producer of M must deliver *augmented* overlaps
  ⟨u_k|u_(k+b)⟩ — VASP does this through its PAW-aware overlap helper
  (localized first pass, `mlwf.F` neighbor-overlap route). A replacement
  that computes M from smooth functions only silently corrupts Ω_I, the
  disentanglement eigenvectors and every interpolated observable. This is
  the population/augmentation hazard of §5 in its purest form.
- **Γ-only is a different algorithm.** Separate extraction, spread and
  minimization branches exist for the Γ-only case in Wannier90
  (`dis_extract_gamma`, `wann_main_gamma`, `wann_omega_gamma`); spread
  convergence there is L⁻²-limited regardless of internal convergence
  flags. Parity comparisons of spreads across the two paths are invalid.
- **Branch cuts and phase machinery are interface, not detail.** Ω_D's
  Im ln M_nn terms, the guided-phase option, and the false-minimum escape
  procedure (MV §IV D 2) all depend on the log-branch convention; a
  reconstruction that fixes |q| ≤ π naively reproduces the documented
  false minima. Wannier90 carries explicit phase/sheet bookkeeping
  (`wann_phases`, `csheet`/`sheet`) — treat it as contract.
- **Hermitianization can hide error.** Both the VASP matrix-object route
  (first pass `wannier_mats.F`: explicit Hermitian symmetrization of the
  reconstructed operator) and the general interpolation symmetrize the
  small anti-Hermitian part of an imperfect Fourier reconstruction; raw
  residuals should be available for diagnostics (first pass's own
  recommendation) before any symmetrization is trusted.
- **Degenerate-image and minimum-image policy.** ws_distance's per-pair
  Wigner–Seitz images with multiplicity (ndegenx = 8 bound) match the
  geometry report's discipline; the bound is fine-structure (8 cells
  touching one point is the cube-vertex maximum) and must be surfaced,
  not inherited blindly for higher-dimensional pathologies.
- **Occupation/µ interplay for localized observables.** Occupations of
  Wannier-projected bands inherit the stationary-electronic report's
  smearing findings: advanced smearings are non-monotone with possibly
  non-unique µ (their §2.6), so any occupation-weighted localized
  observable (charge per Wannier function, DFT+U occupation matrices,
  DMET fragment densities) inherits the root-selection policy declared
  there. The subspace-rotation approximation (small-denominator
  suppression in VASP's `subrot.F`, stationary report §2.4 open item)
  feeds directly into localization quality: the Wannier machinery
  consumes rotated subspaces whose rotations were computed approximately.
- **DMET variants are not interchangeable.** DMET-CAS (bath by occupancy
  threshold, no u self-consistency) and Knizia–Chan DMET (Schmidt bath,
  total-DM matching) differ in bath size semantics and in what is exact;
  a compatibility surface that exposes "DMET" without naming the variant
  is wrong by construction.
- **Energy expression is part of the embedding.** DMET's lattice energy
  per site counts only the impurity-containing terms of H_imp (their
  Eq. 6); reconstructing an "impurity energy" that adds bath terms
  double-counts; reconstructing one that drops the coupling v terms loses
  the embedding entirely. The first pass's embedding observations (SVD
  used only when occupied states outnumber selected embedding states;
  explicit termination after output; single-spin/single-k guards) are the
  VASP-side interface facts to reconcile with this mathematics in the
  detailed design — no claim of parity follows from either alone.

## 7. Proposed discriminating tests

Proposals only; none executed. Each names the oracle idea and a red
demonstration that fails for a real violation (teeth come at
implementation time).

1. **Ω_I gauge invariance.** Random per-k unitary rotation of the Bloch
   states; Ω_I (mesh spillage contraction) invariant to roundoff; Ω_D,
   Ω_OD change. Red: an implementation computing Ω_I from |M_nn|² only
   (dropping off-diagonal spillage terms) fails on any multi-band
   degenerate test — a real error, not a tautology.
2. **Lattice-shift covariance.** |u_nk⟩ → e^{−ik·R}|u_nk⟩ must shift
   r̄_n → r̄_n + R and ⟨r²⟩_n per MV Eq. 24, leaving Ω unchanged. Red: a
   naive finite-difference center without the phase term.
3. **1D projected-position identity.** Synthetic two-band 1D model:
   minimizers equal eigenvectors of P x P; Ω_D → 0 at the minimum; Ω_OD
   = O(b²) with mesh refinement. Red: an optimizer converging to a state
   that does not diagonalize P x P.
4. **False-minimum demonstration (branch-cut teeth).** Multi-band 1D/2D
   model with random-phase initialization: the naive |q| ≤ π branch
   policy converges to a measurably larger Ω than the branch-flip escape
   procedure; assert the implementation reports and escapes. Red: silent
   acceptance of the false minimum.
5. **Window-monotonicity disclosure.** Cu-like synthetic narrow+wide band
   model: Ω_min decreases monotonically with window width (SMV Table I
   pattern); assert the spread is reported together with the window. Red:
   any equality rule comparing spreads across different windows.
6. **Disentanglement vs variational outcome reporting.** Silicon-like
   8-band frozen-valence workload: two methods reach different minima
   (DLL18's published numbers as the oracle class); assert both are
   reported as outcomes and neither is asserted unique. Red: a
   "spread equality across methods" check.
7. **Mesh-point exactness inside the frozen window.** Interpolated
   eigenvalues at ab-initio mesh points, inside the inner window, equal
   the direct calculation to machine precision (SMV §III G semantics);
   outside the window they may differ. Red: an implementation that
   perturbs frozen bands (broken frozen projection).
8. **Connectivity preservation.** Weak avoided-crossing model (small
   SOC-like coupling): interpolated bands reproduce the avoided crossing;
   band gradients from analytic interpolation match finite differences
   of the interpolated energies away from crossings, and the degenerate
   k·p machinery handles the crossing (Yates07's Pb Γ–K case is the
   template). Red: eigenvalue-only interpolation; raw derivative across
   a crossing.
9. **Degeneracy-threshold disclosure.** The interpolation degeneracy
   thresholds (10⁻⁴ eV / 0.1 eV·Å in Yates07) are declared numbers;
   sweep a model through the boundary and assert the policy change is the
   documented discrete one. Red: silent threshold behavior (the same
   discipline as the geometry report's tolerance inventory).
10. **Population reconstruction consistency.** For a PAW workload:
    Σ_a Hirshfeld-partition integrals of the reconstructed all-electron
    density equals the pseudo-density partition plus one-center
    augmentation charges, to roundoff; and Σ_a q_a = electron count.
    Red: a pseudo-only partition missing augmentation (charge imbalance
    of the augmentation magnitude).
11. **Mulliken gauge-dependence demonstration.** Rotate the atomic basis
    (or add a diffuse shell): Mulliken populations move; meta-Löwdin
    moves less; a real-space partition is unchanged. Red: any claim of
    basis-independent orbital charges.
12. **DMET limiting identities.** U = 0: DMET energy equals the mean-field
    lattice energy exactly; atomic limit: equality with decoupled-site
    energetics; 1D Hubbard cluster-size ladder (L = 1, 2, 4) approaches
    the paper's published Bethe-ansatz-anchored values monotonically.
    Red: an implementation failing U = 0 has a bath or self-consistency
    defect; a threshold-bath variant (DMET-CAS class) is expected to fail
    these and must be named as a different method.
13. **Spread convergence class.** Γ-only molecular workload: Ω converges
    as L⁻² with supercell size (MV §IV C 4), distinguishable from the
    exponential convergence of energies; assert the report distinguishes
    the two convergence classes. Red: comparing Γ-only spreads across
    supercell sizes as if mesh-converged.

## 8. Open questions with return triggers

1. **Hirshfeld 1977 full text** — still unacquired after this pass's
   bounded attempts (§9). The publicly available abstract and the
   open Hirshfeld-lineage literature (scaled Hirshfeld 2026, Hirshfeld
   atom refinement 2014 — identified but not retrievable by this agent)
   carry the construction; the original's own treatment of the
   free-atom reference state and its multipole conventions should be
   read firsthand before designing partition machinery. Trigger:
   library/publisher access; or before implementing any real-space
   partition.
2. **The bead's "Soulairol" reference** — no author or paper under that
   name was found in bounded searches of the localization literature.
   The constrained-localization reference the bead plausibly meant is
   Wang–Lazar–Park–Millis–Marianetti's selectively localized Wannier
   functions (acquired this pass). Parent session to confirm the
   intended referent.
3. **Marzari et al. RMP 84, 1419 (2012) review** — not held; it would
   consolidate the PAW/US-pseudopotential overlap corrections and the
   "optimal projections" line (Mustafa–Coh–Cohen–Louie) that the first
   pass's automatic-projection route raises. Trigger: detailed design of
   the projection/localization interface.
4. **Deep DMFT** (bath discretization, impurity solvers, dynamical
   quantities) — deliberately not covered beyond the DMET survey; the
   bucket-13 report owns the interaction-construction side and defers
   the bath/solver side. Trigger: GW+DMFT or DFT+DMFT composition work
   (screening-correlation.md §3.5 and their open item 10).
5. **Bader analysis** beyond this survey — grid-resolution sensitivity
   and PAW interplay are unsurveyed. Trigger: any charge-partitioning
   design work that needs topological partitions.
6. **Degeneracy-threshold specification on the VASP side** — Yates07
   publishes its own interpolation thresholds; VASP-side degeneracy
   identification remains undefined (geometry report OQ 7). Trigger:
   bucket-7 solver studies; our own design must otherwise own the
   undefined behavior explicitly.
7. **Rank-deficient polar-factor construction in the projection route**
   (first pass `locproj.F` observation): physical consequences of
   unrejected small singular values remain unresolved. Trigger:
   population/projection detailed design.
8. **Exponential localization of composite-band 3D WF minimizers** —
   open mathematics (MV §V A; des Cloizeaux partial results; Nenciu
   single-band). Practical consequence bounded by DLL18's algebraic-decay
   free-electron result for the *entangled* case: minimizers of the
   second moment need not be exponentially localized even where better
   gauges exist. Trigger: tail-sensitive observables (e.g. electron–
   phonon matrix elements) in the phonons/eph expedition.
9. **Spinor/noncollinear localization** — the sources read are
   spinless; spinor Wannier functions, spin textures and the magnetic
   interpolation observables are untouched. Trigger: magnetic-workload
   design; coordinate with the geometry report's spinor machinery (§3).

## 9. Acquisition record

Acquired this pass into `papers/exvasperated/advanced-methods/`:

| Slug | Source | URL | SHA-256 | Bytes | License/access |
| --- | --- | --- | --- | --- | --- |
| yates-interpolation | Yates, Wang, Vanderbilt, Souza, "Spectral and Fermi surface properties from Wannier interpolation", PRB 75, 195121 (2007), arXiv:cond-mat/0702554v1 | `https://arxiv.org/pdf/cond-mat/0702554v1` | `784dcccaa5bd2c0b6cf49b5911c0d0add6a18c402a769d314d6d3d9d7ca297c9` | 620,820 | arXiv nonexclusive-distrib deposit (2007); author-deposited full text; retained locally for study |
| slwf-marianetti | Wang, Lazar, Park, Millis, Marianetti, "Selectively localized Wannier functions", PRB 90, 165125 (2014) | `https://www.chrismarianetti.org/static/publications/prb_90_165125_2014_wang.pdf` (author's publication page) | `073def692af58a4e10488db4b018a8a4f7e8148e016e7b9b93049e6dd0be167a` | 1,413,137 | Copyright APS; author-hosted research copy; retained locally for study |

**The named acquisition: Hirshfeld 1977 — not acquired (blocked, not
bypassed).** Attempted routes, all bounded and legitimate: OpenAlex
(`is_oa: false`, no OA location, no repository fulltext flag);
Semantic Scholar (`openAccessPdf` status CLOSED); the publisher landing
page (Springer Nature Link: subscription content; buy-PDF USD 39.95;
the abstract and reference list are fully public there and were read);
the author's institutional record (Weizmann Institute Esploro entry
exists but exposes no public scan); targeted searches for repository
copies. One citation correction recorded en route: the bead and this
campaign's metadata give the title as "…for describing molecules in
retrosynthetic reactions"; the DOI `10.1007/BF00549096` title is
**"Bonded-atom fragments for describing molecular charge densities"**
(Theoretica Chimica Acta 44(2), 129–138, 1977) — the OpenAlex, Semantic
Scholar and Springer records agree on the latter. The campaign record
already carried the correct title; the bead text should be reconciled.

**Hirshfeld-lineage open sources identified but not retrievable by this
agent** (bot-protection blocks; recorded, not bypassed):
- "The Scaled Hirshfeld Partitioning: Mathematical Development and
  Information-Theoretic…" (Entropy 28(3), 362, 2026; DOI
  10.3390/e28030362; open access; OA URL
  `https://www.mdpi.com/1099-4300/28/3/362/pdf`; download 403 via Akamai
  from this environment).
- Jayatilaka/Hirshfeld-atom-refinement line: "Hirshfeld atom
  refinement" (IUCrJ 3, 2014; DOI 10.1107/S2052252514014845; open at
  `https://journals.iucr.org/m/issues/2014/05/00/fc5002/fc5002.pdf`
  per OpenAlex; also ZORA mirror `zora.uzh.ch/105473/1/fc5002.pdf`;
  both blocked — IUCr 403, ZORA behind an Anubis challenge).

**Already held and deep-read this pass** (no new download): Marzari–
Vanderbilt 1997 (`advanced-wannier97`, on disk as `wannier97.pdf`;
campaign record `doi 10.1103/PhysRevB.56.12847`, arXiv assumed-1991-2003
deposit terms), Souza–Marzari–Vanderbilt 2001 (`advanced-disentangle01`),
Knizia–Chan 2012 (`advanced-dmet12`), Damle–Levitt–Lin 2018
(`advanced-wannier-variational`). Implementation pins referenced with
their catalog hashes: Wannier90 `c4a924a53acb`, PySCF `08235bf71c4e`.

**Not attempted after confirming the access pattern:** original CM5
(Marenich et al., J. Chem. Theory Comput., ACS) and iterative-stockholder
(Bultinck et al.) primaries — same publisher class as the blocked items;
recorded as pending, not silently assumed available.

## 10. Honest limits

- No numerical experiment of any kind was run; every quantitative claim
  about behavior is quoted to its source's own benchmark or derivation
  (MV Tables I–V; SMV Tables I–IV; DLL18 Tables 4.1–4.6; Yates07
  Tables I/III and Fig. 3; Knizia–Chan Figs. 1–5).
- The VASP-side picture rests on the first pass's bounded body reading;
  the Wannier/DMFT/embedding driver bodies (`mlwf.F` full setup,
  `dmft.F` contractions, `embed.F` unread methods) remain unread, so
  no parity claim is made anywhere in this report.
- Wannier90 inspection was structural (module maps, selected routines,
  error paths); the minimization inner loops and the postw90 observable
  bodies were not read line-complete. PySCF inspection was limited to
  the population helpers and DMET-CAS.
- The Hirshfeld original remains unread firsthand; the stockholder
  construction above rests on the public abstract plus secondary open
  sources and VASP's own implementation shape from the first pass. The
  scaled-Hirshfeld and HAR papers were identified but not retrieved.
- Errata: no formal errata were located for any of the five core papers
  this pass (none searched exhaustively; a bounded check would be
  appropriate before design). The one correction found is the Hirshfeld
  title in the bead text (§9).
- The bucket boundary with bucket 13 is respected: DMFT's bath
  discretization, impurity solvers and dynamical quantities are not
  derived here; this report's embedding content is the DMET static
  construction and the interface points the screening-correlation report
  records.
- This is a partial pass with explicit triggers; nothing above is design
  approval. The report should be integrated into the expeditions README
  by the parent session (the README is a tracked file outside this
  expedition's write scope).

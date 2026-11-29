# Expedition: stationary electronic calculations

Focused expedition for bead `exv-8lk.7`, bucket 7 of the
[core outline](../core-program-outline.md). 2026-11-29. This is research only:
no code was written, no reference experiment was run, and no design was drafted.
Findings below are re-derived or checked against the sources named; source
locations are given in our own words. No VASP source text is quoted. Public
interface tokens (ISTART, ICHARG, ALGO, IALGO, EDIFF, NELM, NELMDL, LMAXMIX and
friends) come from the public VASP wiki and are cited there.

## 1. Scope and reading record

The expedition covers: the SCF loop as a nonlinear fixed-point problem; what
mixing does mathematically; the Kerker preconditioner and the DIIS/Broyden
families; eigensolver structure for plane-wave Hamiltonians; occupations,
entropy and the Mermin free energy; the distinction between nonlinear and eigen
residuals; what an early stop loses; and how initialization, branch selection
and continuation enter the calculation. It leaves force/stress derivation depth
to the derivatives expedition (`exv-8lk.8`) and the response coupling to that
expedition; the interface points are noted below.

Deep-read (full or section-complete):

- `papers/exvasperated/ground-state/scf.txt` — Woods, Payne and Hasnip,
  "Computing the Self-Consistent Field in Kohn–Sham DFT", arXiv:1905.02332v2.
  All sections I–VII including the scf-xn benchmark tables.
- `papers/exvasperated/ground-state/cold-smearing.txt` — Marzari, Vanderbilt,
  De Vita and Payne, PRL 82, 3296 (1999). Full text, including the cold
  smearing definition Eq. (1) and the occupancy-above-2 remark.
- `papers/exvasperated/ground-state/fermi-energy-smearing.txt` — dos Santos and
  Marzari, "Fermi energy determination for advanced smearing techniques",
  arXiv:2212.07988v2 (acquired this pass; deep-read §I–III including Figs. 3–6).
- First pass `first-pass/electronic-solution.md` (2026-09-24), which established
  the VASP-side facts this report builds below: driver dispatch and delay
  settings (`electron.F`), the convergence helper's inputs (`electron_common.F`),
  solver variants and their stopping rules (`davidson.F`, `david_full.F`,
  `david_inner.F`, `rmm-diis.F`, `steep.F`), subspace rotation (`subrot*.F`),
  mixing state packing and history (`mix.F`, `broyden.inc`, `broyden.F`,
  `diis.F`), occupation integration (`dos.F`, `fermi_energy.F`, `tet.F`).
- Design drafts `docs/design/calculation-model.md` §3–§5 (drivers, trial vs
  accepted sessions, family table row 7) and
  `docs/design/calculation-history.md` (§1–§3: what is recorded, restore vs
  continue vs initialize-from), plus the teeth-test framing of
  `docs/design/verification.md` §2–§3 and the trial/session obligations in
  `docs/design/calculation-time.md`.

Skimmed with a reason:

- `papers/exvasperated/ground-state/verification.txt` — Bosoni et al.
  (arXiv:2305.17274), targeted at the smearing sections: main-text §"smearing"
  discussion, Fig. 3 (erbium EOS under Cold/FD/Gaussian), SI §S10 (force vs
  smearing temperature and k-mesh), and the protocol decisions around
  E vs E − TS vs extrapolated E − TS/2.
- `papers/exvasperated/ground-state/sssp.txt` — Prandini et al. (arXiv:1806.05609),
  targeted at the convergence-protocol sections: dual/energy-convergence
  measures, the fixed Marzari–Vanderbilt smearing of the efficiency library, and
  the robust Fermi–Dirac 0.3 eV convention for partially occupied bands.
- Independent implementation trees (quarantined archives, extracted to a
  temporary directory outside the repository):
  - DFTK `5a94a1407fa6`: `src/scf/mixing.jl` (SimpleMixing, KerkerMixing with
    the G=0 component copied outside the preconditioner, KerkerDosMixing,
    DielectricMixing, χ0Mixing; density vs potential vs generalized (ρ,τ)
    mixing interfaces), `src/scf/anderson.jl` (adaptive history dropping,
    conditioning monitor, restart), `src/scf/self_consistent_field.jl`
    (`next_density`: unconverged-eigensolver warning, minimal-occupation
    instability warning, occupation threshold), `src/Smearing.jl` and
    `src/occupation.jl` (occupation/entropy/divided-difference functions,
    `FermiBisection` for monotone vs `FermiTwoStage` for non-monotone
    occupations), `src/scf/scf_callbacks.jl` (three distinct convergence
    criteria: energy, density history norm, force).
  - Quantum ESPRESSO `61569eb48023`: `PW/src/mix_rho.f90` (header identifies
    Johnson's modified Broyden; factorization failures raise `errore`),
    `KS_Solvers/Davidson/cegterg.f90` (occupied/empty threshold split
    `btype`, `empty_ethr = max(5·ethr, 1e-5)`, eigenvalue-change convergence
    test per band, `notcnv` reporting), `PW/src/electrons.f90` (driver), and
    `PW/src/rotate_wfc.f90` / `restart_in_electrons.f90` locations only.
  - GPAW `2c0c73577daf`: `gpaw/mixer/base.py` (metric object, spin
    charge/magnetization channel transformation before mixing, history list),
    `gpaw/mixer/{msr1,pulay,multi}.py` locations; `gpaw/old/eigensolvers/
    {rmmdiis,davidson,cg}.py` (solver docstrings: subspace diagonalization →
    residuals → preconditioned improvement → orthonormalization; RMM-DIIS
    two-trial-step structure).
- Public VASP wiki: [ISTART](https://www.vasp.at/wiki/index.php/ISTART)
  (oldid 37120), [ICHARG](https://www.vasp.at/wiki/index.php/ICHARG)
  (oldid 37119), [ALGO](https://www.vasp.at/wiki/index.php/ALGO) (oldid 37346),
  retrieved 2026-11-29 for restart/initialization and solver-selection
  semantics.

Not read, deliberately:

- `anderson-global.txt` (Zhang, O'Donoghue, Boyd, arXiv:1808.03971) — acquired
  this pass; abstract and its use through `scf.txt` §IV A 4 read, full
  convergence proof not yet worked through.
- `inhomogeneous-preconditioning.txt` (Herbst & Levitt, arXiv:2009.01665) —
  acquired this pass; introduction, model construction and its classification
  of instability sources read; numerical comparison sections skimmed only.
- `ace.txt`, `jth.txt`, `coulomb.txt`: they enter this report only through the
  first-pass findings (exchange-operator rebuild guards, on-site PAW state in
  the mixer payload, frozen-density/non-self-consistent boundary cases); their
  own content belongs to buckets 3, 6 and 4.
- Original Broyden/Kerker/Pulay/Johnson/Eyert/Methfessel–Paxton/
  Marzari–Vanderbilt–Payne/Mermin/Davidson/Knyazev papers: paywalled this pass;
  see the acquisition record.

## 2. Established mathematics with sources

### 2.1 The SCF loop is a nonlinear fixed-point iteration

Given the external potential and the exchange–correlation functional, the
Kohn–Sham map K takes an input density ρin, builds the Hartree and XC
potentials, solves the (nonlinear, because H depends on its own eigenvectors)
eigenproblem, and assembles the output density from the lowest N eigenfunctions
(scf.txt §III B, Eqs. 8–9). Self-consistency is the fixed point K[ρ*] = ρ*;
the residual map R[ρ] = K[ρ] − ρ turns this into a root-finding problem. Two
points from the source matter for our design:

- The fixed point is a *stationary point* of the Kohn–Sham functional, which is
  necessary but not sufficient for a local minimum: convexity would be needed
  for sufficiency, and the approximate functional is not convex in general —
  maximally so in spin-polarized theory, where many minima are interpreted as
  metastable spin states (scf.txt §III B and §III F; §II B of the same paper
  states that solving the Euler–Lagrange equations is necessary, not
  sufficient, for optimality, and that verifying global optimality is difficult).
- A density produced mid-iteration need not be non-interacting
  v-representable; the authors note this "appears to not be an issue in
  practice" but flag the mathematical question as open (scf.txt §III B,
  footnote 1). The set of admissible densities is not characterized; our types
  should not pretend it is.

Damped (linear) mixing is the Krasnosel'skii–Mann / averaged iteration
ρn+1 = ρn + α R[ρn] (scf.txt Eq. 21). Convergence follows if K is non-expansive
(‖K(ρ1) − K(ρ2)‖ ≤ ‖ρ1 − ρ2‖) for some α ∈ (0,1); contraction (k < 1) gives the
Banach q-linear rate (scf.txt §III E). The empirical wisdom that *some* α
converges (at maybe impractically slow rates) is exactly the statement that the
Kohn–Sham map is usually dominated by its linear response in a large region
about the current iterate (scf.txt §III E, end).

### 2.2 Mixing is sequence acceleration on a nonlinear map, and the preconditioner is a model dielectric

Linearizing K about the fixed point gives δρout = J δρin with Jacobian
J = χ0(hxc) (the interacting susceptibility), so the error propagator of linear
mixing is (I − J); the "dielectric" is ε0 = I − J (scf.txt Eqs. 34–38). Newton's
method is ρn+1 = ρn + ε0⁻¹ R[ρn] (Eq. 40). The exact ε0 is unaffordable, so all
practical mixers are (i) a model of ε0⁻¹ (preconditioner) plus (ii) a multisecant
correction built from iteration history. DFTK's `mixing.jl` states the same
decomposition explicitly: the mixing rule approximates
J⁻¹ = (1 − χ0(vc + Kxc))⁻¹, and DFTK separates "formulating the fixed point"
(the map) from "mixing" (the acceleration), with density-, potential- and
generalized-(ρ,τ)-mixing interfaces.

The Kerker preconditioner P = α |G|²/(|G|² + |G0|²) (scf.txt Eq. 117) is the
RPA dielectric model of a homogeneous system: for a metal, χ̃0 is constant
(Thomas–Fermi), so the Coulomb kernel amplifies long-wavelength error components
by 4π/|G|² — the mathematical content of "charge sloshing" (scf.txt §III H,
Eqs. 44–46). For insulators χ̃0 ∝ |G|² cancels the Coulomb factor and the
dielectric eigenvalues are O(1) — the formal statement behind "insulators
converge easily" (Eq. 48). Two further generic amplification sources are the
Adler–Wiser denominator εn − εm → 0 for gapless systems, and unit-cell length in
any direction (the smallest |G| shrinks; scf.txt §III H). The XC kernel is
negligible for the *conditioning* analysis in the semi-local case because it is
density-local (polynomial in ρ and derivatives, no explicit x-dependence), but
in spin-polarized theory the spin density interacts *only* through the XC
kernel, so the spin channel is not preconditioned by a Kerker-type scheme at
all; DFTK's `KerkerMixing` documents and implements exactly this (the spin
channel passes through unless a DOS-difference parameter is set), and the same
paper notes no common model-dielectric scheme preconditions the spin response
(scf.txt §IV C end). Known failures of the model: metal–insulator interfaces
have region-dependent response that the scalar model cannot capture
(prequ conditioning can even hinder there; scf.txt §III H), anisotropy is
outside the model, and an artificial phase change during iterations invalidates
history already accumulated (scf.txt §III H; demonstrated for an isolated iron
atom).

The preconditioner parameters α and |G0| are numerical controls. scf.txt §VI
samples them over the scf-xn suite and finds the Kresse–Furthmüller defaults
(α = 0.8, |G0| = 1.5 Å⁻¹) approximately Pareto-optimal; both too-small damping
and too-large |G0| cost robustness (Table I; Fig. 11). This is a statement about
a benchmark distribution, not about any individual system: nothing in the
mathematics identifies α = 0.8 with physics. Our design should keep α, |G0| and
history length as declared, per-calculation numerical controls with their
benchmark status recorded, per the "mixing parameter selection is numerical
control, not physics" requirement of the bead.

### 2.3 The DIIS/Broyden family: one underlying optimization problem

The modern defaults in plane-wave codes are preconditioned multisecant methods
(scf.txt §II; QE's `mix_rho.f90` header implements Johnson's modified Broyden;
VASP's first pass identified the same family in `broyden.F`). The unifying view
(scf.txt §IV A, following the cited literature):

- Broyden's first/second methods are rank-one updates of the (inverse) Jacobian
  satisfying the most recent secant condition while minimizing the Frobenius
  distance to the previous (inverse) Jacobian (Eqs. 60, 63, 64, 66).
- Multisecant variants enforce the last m secant conditions simultaneously
  (Eqs. 68–72). Type-I optimizes the Jacobian, type-II the inverse; type-II is
  consistently better for density mixing in the benchmark and the cited
  experience.
- Pulay/DIIS/Anderson is the same type-II problem in a different dressing:
  minimizing ‖Hn − H0‖F subject to the secant conditions reproduces the
  coefficient linear system of Pulay's original residual-minimization
  formulation (Eqs. 81–87). Weighted variants (Vanderbilt–Louie, Johnson,
  Eyert) differ only in the penalty weights; the review shows with which
  weight choices the familiar named methods are recovered (§IV A 2–3).
- Convergence: linear mixing is globally convergent under non-expansiveness
  (q-linear); quasi-Newton methods are q-superlinear *locally* but have no
  global guarantee — the review is explicit that they "sacrifice guaranteed
  global convergence" (§IV, opening) and its benchmark indeed shows Broyden/
  Pulay variants failing roughly 20–35% of the deliberately ill-conditioned
  suite while EDFT converges ~95% (Table I). Global variants exist and cost
  efficiency: guaranteed-reduction and periodic Pulay (interleaved linear
  steps with a progress inequality, proof cited), restart/flush of history,
  and regularization (Tikhonov/Powell) of the subspace inverse (§IV A 4).
  DFTK's `anderson.jl` implements a practical subset: adaptive dropping of
  stale iterates, a condition-number cap on the subspace matrix, and bounded
  history m.

Two implementation-relevant facts with teeth-test value: first, the multisecant
methods only satisfy all past secant conditions when past differences are
mutually orthogonal — in practice they are not, so what a mixer "remembers" is a
compromise that must be treated as method state (scf.txt §IV A 1, after
Eq. 61). Second, the G = 0 component is special everywhere: the Kerker factor
vanishes there, DFTK's Kerker mixing copies the mean outside the preconditioner
("otherwise it never gets updated"), and VASP's simple mixer treats the origin
separately (first pass, `mix.F`; `broyden.F` differs in its origin treatment —
a cross-mixer behavioral difference a shared implementation must represent).

### 2.4 Eigensolvers for plane-wave Hamiltonians

All three reference trees structure the iterative solution of
(H − εS)ψ = 0 the same way: subspace diagonalization, residuals,
preconditioned residual corrections, (re)orthonormalization (GPAW solver
docstrings; QE `cegterg.f90` header; VASP first pass for `davidson.F`,
`david_full.F`, `rmm-diis.F`, `steep.F`).

- Blocked Davidson builds a block subspace {ψ, P·residual} per batch and
  diagonalizes the projected Hamiltonian (and, with PAW, the projected overlap
  S); the full variant maintains H and S actions and solves a generalized
  subspace problem (first pass; GPAW Davidson). Its convergence test is a
  per-band eigenvalue-change threshold with occupation-weighted residual
  summaries (first pass `davidson.F` 741–780; QE tests |ew − e| < ethr per
  band, `cegterg.f90` ~line 556).
- RMM-DIIS minimizes the residual band by band with two trial steps
  (ψ' = ψ + λPR + λPR') and reorthogonalization (GPAW `rmmdiis.py` docstring);
  it is not globally robust and is documented by the public wiki as the least
  robust setting, needing good starting orbitals and a delay phase (ALGO
  `VeryFast`, public wiki).
- LOBPCG (DFTK default) is the block preconditioned subspace iteration on the
  three-dimensional per-block subspace {ψ, Pψ_prev, P·residual}; DFTK exposes
  it as the default eigensolver of its SCF driver.
- Subspace rotation (VASP `subrot.F`; ALGO `Subrot`, IALGO 4) is a distinct
  operation: diagonalizing the subspace Hamiltonian within the span of the
  current orbitals. It changes orbitals by an in-subspace unitary and does not
  add subspace directions; the public ALGO table lists it as rarely used
  standalone, and the first pass recorded its approximate variant suppressing
  rotations near small energy denominators — an approximation requiring its own
  accuracy analysis later.

What each solver assumes: a usable preconditioner (usually the diagonal
|k+G|⁻² kinetic preconditioner in plane-wave codes), a subspace size, and —
critically — a set of bands worth converging. QE's Davidson splits thresholds
by band type: occupied bands at ethr, empty bands at max(5·ethr, 10⁻⁵)
(`cegterg.f90` ~line 127); the public wiki documents VASP's analogous
optimization of barely occupied bands (WEIMIN) and the first pass recorded
occupation-weighted residual summaries in `davidson.F`. Both are the same
principle: effort is allocated by occupation, and the *reported* residual is a
weighted summary that can conceal a weakly weighted state (first pass, "Several
different meanings of convergence coexist"). DFTK additionally warns when the
eigensolver reports unconverged but the SCF continues, and separately warns
when the minimum occupation over computed bands exceeds its threshold — an
explicit check that enough bands exist to represent the density
(`next_density`, `self_consistent_field.jl`).

### 2.5 Two different residuals, two different claims

The nonlinear (charge) residual R[ρ] = ρout − ρin measures the fixed-point
equation. The eigen residual ‖(H − εS)ψ‖ measures how well the current orbitals
solve the eigenproblem *at the current Hamiltonian*. Neither substitutes for the
other:

- The outer loop can be stopped on energy/eigenvalue change while the density
  residual is still large; the first pass established that VASP's common
  convergence helper receives energy change and a solver-supplied eigenvalue
  change, not a density norm, with mixing happening later under its own
  conditions (`electron.F` 639–650, 719, 777–850). The public OSZICAR
  documentation makes the same separation visible: column dE (energy change),
  column "d eps" (band-structure energy change), column rms (eigen residual
  ‖(H−εS)Ψ‖) and column rms(c) (charge-density change in the mixer) are
  distinct quantities printed per step (public ALGO wiki page).
- Conversely, a converged charge residual at an imperfectly converged
  eigensolve means the density is self-consistent only to the achieved eigen
  accuracy; DFTK continues with a warning in exactly that case
  (`next_density`). QE's per-band thresholds make empty-state accuracy
  explicitly looser — a deliberate policy a response consumer must know about
  (`cegterg.f90` `btype`/`empty_ethr`).
- The design draft's teeth tests already pair the two residuals
  (`docs/design/verification.md` §3: "Derivative comparisons that hold model,
  branch, occupation and basis convention fixed"; `calculation-time.md` §4:
  stage and completion-order tests). This expedition supplies the scientific
  reason the pairing is mandatory: the charge residual conflates eigensolver
  error and mixer error in one norm; separating them is the only way to
  attribute an inaccurate observable to the right control.

### 2.6 Occupations, entropy and the Mermin free energy

With fractional occupancies, the minimized functional is the Mermin-KS free
energy E[{φi},{fi},T] = Σi fi ⟨φi|−½∇²|φi⟩ + Hartree + external + XC − T·S,
with S = Σi s(fi) and, for Fermi–Dirac, s(f) = −f ln f − (1−f) ln(1−f)
(scf.txt Eqs. 26–28). Occupancies are variational parameters; smearing schemes
fix a functional form f((ε−µ)/σ) and add µ as a Lagrange multiplier for the
electron count. The occupation/entropy pair must satisfy the identity
s′(x) = x·f′(x) (DFTK `Smearing.jl` documents and implements exactly this
relationship, crediting the standard finite-T derivation); this is a concrete
consistency property any implementation of a smearing family must satisfy and
is testable per family.

The smearing families and their properties, as established by the sources in
hand:

- Fermi–Dirac: monotone, positive, well-defined inverse; free energy has a
  quadratic σ dependence at small σ (verified also by Bosoni SI S10 and
  dos Santos Eq. 10 discussion).
- Gaussian: monotone, positive, similar quadratic behavior; dos Santos and
  Marzari derive that Gaussian and FD results coincide for all practical
  purposes when the FD broadening is scaled by λ ≈ 2.565 (derived assuming a
  locally constant DOS around µ), with forces agreeing slightly less well and
  the match degrading where the DOS varies strongly or gaps are small
  (fermi-energy-smearing §III D, Fig. 3). Bosoni's erbium Fig. 3 confirms the
  two are "essentially equivalent after a renormalisation by a factor ≈ 2.565".
- Methfessel–Paxton: Hermite (delta-expansion) broadening of order N; moments
  of the entropy expansion vanish through order 2N+1, so first-order free
  energy is σ-independent, but the occupation function oscillates and is
  *not positive*; N = 1 is the practical choice (fermi-energy-smearing §III C,
  Eqs. 24–26).
- Marzari–Vanderbilt cold smearing: Gaussian plus a first Hermite correction
  chosen so the first and second moments of the broadening vanish while the
  occupation stays positive (cold-smearing.txt Eq. 1; fermi-energy-smearing
  Eq. 27). Zero first and second moments mean neither the free energy nor its
  parameter derivatives (forces, stress) carry the quadratic σ dependence —
  the stated design purpose (cold-smearing.txt §"cold smearing" paragraph).
  The original application used σ = 0.5 eV with a Baldereschi point
  (cold-smearing.txt §methods).

Both advanced families are non-monotone. Consequences established by dos Santos
and Marzari (their §III F, Figs. 5–6): N(µ) can have several roots — up to
three non-equivalent chemical potentials for Methfessel–Paxton on their
pyrochlore example, two for cold smearing on Bi2Ge2Te5 — most often in
insulators/semiconductors where a smearing was applied blindly by a
high-throughput workflow. Plain bisection can converge to a wrong root; their
protocol prospects with Gaussian+bisection, then Newton-minimizes [N(µ)−N0]².
DFTK encodes this as `FermiTwoStage` for non-monotone smearing vs
`FermiBisection` for monotone smearing (`occupation.jl` header comment citing
the same arXiv paper). VASP's modern Fermi procedure in the first pass
(midpoint estimate, then bisection, `fermi_energy.F` 139–251) is in the
bisection family; the first pass recorded its acceptable counting-error
semantics but not a non-uniqueness guard, which is now a concrete question for
compatibility behavior (see §5).

The sigma→0 limit and extrapolation: the sources establish (a) the small-σ
expansions and the moment cancellations above; (b) that in the σ→0 limit the
k-mesh sampling error diverges — Bosoni's SI S10.1 shows forces not converged
at σ→0 even for dense meshes, and dos Santos Fig. 4(a) the same; and (c) that
which energy is *reported* (internal E, free energy E − TS, or extrapolated
E − TS/2, the latter valid for FD and Gaussian smearings per the cited
literature) changes EOS minima significantly (Bosoni §"smearing" text and
their protocol bullet list). Nothing in these sources makes E − TS/2 an exact
identity for cold or MP smearing; it is recorded there specifically as a
FD/Gaussian expression. The extrapolated zero-σ energy is therefore a model
choice — one more place where the code must expose a declared choice, not a
silent default. Reported free-energy conventions were also flagged by the
first pass (`dos.F` entropy accumulation consumed by the total energy).

### 2.7 Direct minimization and the same map without mixing

EDFT (Marzari–Vanderbilt–Payne) and the all-band conjugate-gradient/damped
dynamics family minimize the functional over orbitals directly; the density is
a dependent quantity with no history (scf.txt §IV D). The critical structural
difference the review demonstrates (their Fig. 9): in direct minimization the
energy along a line search is evaluated with the *fixed* potential of the
initial orbitals — updating potentials along the line is what SCF does, and
that overestimation of the usable step is identified as a root cause of charge
sloshing in SCF. EDFT is global by construction and converges ~95% of scf-xn
but at drastically lower efficiency (Table I: η = 0.00003); the review's
guidance is that EDFT is for when SCF diverges, and modern work aims at
stabilized SCF with EDFT-like robustness. For metals, direct minimization must
also optimize occupancies (the subspace density matrix in the EDFT formulation,
scf.txt Eq. 126 and surrounding text), which is the direct-optimization analog
of the occupation machinery above. VASP's direct-optimization driver with
occupation gradients was seen in the first pass (`electron_all.F`; public ALGO
`All/Conjugate` with line-search diagnostics over coefficients, rotation and
partial occupancies).

### 2.8 Incomplete stationarity: what an early stop loses

Converged means: the charge residual is below its control, the eigen residual
is below its (occupation-weighted) control, and the energy change is below
EDIFF. Each control leaves an error the observable inherits. What the sources
establish about stopping early:

- Energy-change thresholds bound the *energy*, not observables: SSSP's whole
  protocol exists because energy convergence is not a proxy for phonon, band,
  cohesive-energy or pressure convergence (sssp.txt protocol sections);
  Bosoni's smearing section shows EOS minima moving with smearing and with the
  energy convention.
- Force and stress carry the free-energy derivative, hence the smearing
  σ-dependence and the k-mesh/sampling error at small σ (Bosoni SI S10.1;
  cold-smearing.txt's moment argument for why cold smearing was adopted for
  MD). The derivative depth belongs to `exv-8lk.8`; the interface point for
  this expedition is that electronic stopping controls (EDIFF, smearing
  family/σ, empty-state thresholds, mixer convergence) are inputs to the
  force-accuracy question and must be recorded with the derivative claim.
- Electronic entropy: at fixed electron count the free energy contains −T·S;
  an SCF stopped early has a partially converged µ and hence a partially
  converged entropy term; the magnitude is O(σ²)-dependent for FD/Gaussian and
  canceled to higher order for cold/MP first-order free energies (§2.6).
- Occupancy sloshing and artificial phase changes mid-iteration can leave the
  final state history-dependent in the *physical* sense: which branch the
  iteration lands on (§2.9) — an early stop near a level crossing is not a
  small perturbation of the answer, it may be a different state.

None of this is a license to smooth or fudge: the INERTIA direction forbids
silently finishing an unconverged calculation, and the design draft requires
the app not to turn electronic nonconvergence into "good enough for forces" on
its own (`calculation-model.md` §3).

### 2.9 Branch selection, initialization and continuation

The "no unique desired physical state" requirement of the bead is directly
supported by the literature:

- An infinity of self-consistent densities exist for a given external potential
  and functional; interest is in local minima, and the Kohn–Sham map itself does
  not select one (scf.txt §III B, citing the v-representability literature).
- Spin-polarized systems have many minima interpreted as metastable spin
  states; there is no generally successful initial-guess method for spin
  densities — the spin density is initialized to zero or scaled by specified
  magnetic moments, which is precisely why spin-polarized calculations converge
  harder and why the initial spin state is a researcher's declared choice
  (scf.txt §III G). The scf-xn suite applies spin polarisation following Hund's
  rules *so that* algorithms converge to the same fixed point — an explicit
  admission that without that choice the endpoint is not unique (scf.txt §V).
- The aufbau principle iteratively applied biases toward minima but guarantees
  neither local nor global optimality; binary aufbau occupation may not even
  exist (C2's hole below the HOMO; ensemble v-representability), which is the
  formal backing for smearing/constraint machinery as researcher choices rather
  than solver defaults (scf.txt §III F).
- Initial density: superposition of pseudoatomic densities is the standard
  guess, accurate for well-separated atoms, poor for polar materials and
  far-from-equilibrium structures (scf.txt §III G). VASP public semantics
  match: ICHARG = 2 (superposition), ICHARG = 1 (read CHGCAR and extrapolate
  linearly from old positions with the LMAXMIX truncation caveat), ICHARG = 4
  (potential), ICHARG = 5 (external occupation corrections each step, for
  DFT+DMFT embeddings), ICHARG ≥ 10 (non-self-consistent; public ICHARG wiki
  page). ISTART = 0/1/2/3 selects from-scratch, restarted-with-repadded-basis,
  restarted-constant-basis, and full restart with orbital/charge prediction
  from two prior MD steps (public ISTART wiki page; TMPCAR).

Initialization is therefore a declared policy tuple: density source
(ICHARG-class), orbital source (ISTART/INIWAV-class), spin state (initial
moments), occupation scheme (smearing family, σ, fixed occupations,
constraints), solver (ALGO/IALGO-class with its class: self-consistency-cycle
vs direct optimization vs postprocessing), and delay steps (NELMDL) that run
the eigensolver at fixed density first. The public ALGO table's structure —
class column separating self-consistency-cycle from direct-optimization from
postprocessing modes, plus the warning that potential-only functionals are
supported only by the iterative class — is exactly the kind of declared-choice
structure the design's `CalculationSpec` wants to carry.

What a restart reuses is narrower than "everything": VASP's ISTART = 1
re-pads the plane-wave set to the new cutoff/cell; the mixer and solver history
is not carried across runs through WAVECAR/CHGCAR (compatibility exports "may
carry less history than the native method record" — `calculation-history.md`
§6). The design's narrower persistence commitment (selecting a recorded point
recovers the state actually recorded there, including its retained history;
continuation appends a branch; `calculation-history.md` §1) is compatible with
and more honest than the file-based restart: whether the recorded state
suffices for a given continuation is the method's own declared question. This
expedition's contribution: for the electronic family, the state that matters
beyond orbitals and density is mixer history (Broyden vectors, weights, step
counters), occupation/µ state, solver delay/validity flags, and the
auxiliary functional state (on-site occupations, kinetic density when the
functional needs it — first pass `broyden.F` 100–238 packing; DFTK's
generalized (ρ, τ) mixing is the same requirement appearing independently).

### 2.10 Composition

The SCF driver composes with geometry drivers and response solves through
explicit stage schedules (`calculation-model.md` §3 examples). What this
expedition adds at survey depth: the electronic session is the unit that owns
mixer history and initialization policy; a geometry driver's trial/accepted
distinction must keep the electronic session of the accepted configuration
separate from trial sessions (§4 of the model draft, mixer history produced
during a rejected trial is not committed); wavefunction/charge extrapolation
between ionic steps is an *electronic initialization* choice, not a default
(the ICHARG = 1 linear extrapolation and ISTART = 3 prediction are explicit,
user-visible modes in the public documentation — the same distinction). A
response solve needs a defined reference state with its occupation and empty
state accuracy — the QE `btype`/`empty_ethr` and VASP weighted-residual
findings above are the reasons a response family must demand declared
empty-state accuracy. Deep coupling study belongs to the response expedition;
the interface noted here is the declared-accuracy handshake.

## 3. Corrections and errata

- ground-state.md §"Electronic convergence" (line 84–88) describes cold
  smearing as connecting "positive occupations to free-energy and
  derivative behavior". Correct but incomplete: the occupation function is
  positive-definite but *non-monotone*, and spin-degenerate occupancies can
  exceed 2 (cold-smearing.txt explicitly remarks this causes no practical
  difficulty). The non-monotonicity creates a non-unique chemical potential
  (dos Santos Fig. 5(b)). The bucket-7 holdings should not be read as "cold
  smearing occupations are unproblematic".
- scf.txt Table I lists "Kerker" (pure Kerker-preconditioned linear mixing)
  as less robust than plain Pulay under identical parameters — the
  preconditioner alone does not rescue convergence; the acceleration family
  and history management dominate. Do not read "Kerker" as a synonym for "the
  fix for charge sloshing" in our design notes; it is one component.
- The frequently quoted "E − TS/2 extrapolation" is valid specifically for
  Fermi–Dirac and Gaussian smearings per Bosoni's cited sources; no source in
  hand states it for cold or Methfessel–Paxton smearing, whose first-order
  free energy is already σ-independent by moment cancellation. Reporting an
  extrapolated energy for the advanced smearings needs its own justification.
- dos Santos and Marzari's Gaussian↔FD equivalence factor (λ ≈ 2.565) is
  derived under a locally-constant-DOS assumption; the match degrades where
  the DOS varies strongly or for small-gap insulators, and forces match less
  well than energies (their §III D). Treat the "FD and Gaussian are
  interchangeable" folklore as approximately true only under those conditions.
- The first pass noted VASP's convergence helper "can withhold convergence
  until mixing has occurred" (`electron_common.F`). The public ALGO page
  documents that rms(c) appears only after the NELMDL delay phase — the two
  observations together mean a converged-looking early iteration (before
  mixing starts) reports no charge residual at all. Any test comparing
  convergence traces must account for the delay phase; a naive
  "residual present and small" predicate is red on all pre-mixing iterations.
- The public ALGO page (current wiki) distinguishes ALGO = Fast phases more
  precisely than the first pass could from source alone: `Fast` runs Davidson
  for the initial phase and RMM-DIIS thereafter with one Davidson sweep per
  ionic step (except the first), and `VeryFast` semantics changed in vasp.6.0.0
  with `Old Fast`/`Old VeryFast` compat selections. Compatibility work should
  treat solver schedules as versioned behavior, not a single fixed schedule
  (the first pass had already concluded "a solver name is insufficient to
  reconstruct its actual schedule"; the wiki confirms this is a deliberate,
  versioned property).

## 4. Initialization, branch and continuation analysis

The chain that determines which branch a calculation lands on:

1. **Declared physical choices**: spin treatment and initial moments; smearing
   family/σ or fixed occupations; constraints; charge state; functional. Each
   of these selects the functional landscape whose minima are being sought
   (§2.9). Changing any of them is a new problem construction
   (`calculation-model.md` §4 table).
2. **Declared initialization**: density source, orbital source, delay steps,
   solver class. These select *where on the landscape the iteration starts*,
   which for non-convex functionals is part of the branch selection. The
   literature offers no alternative: there is no general spin-density guess
   (scf.txt §III G), and aufbau iteration is a bias, not a selector.
3. **Numerical path**: preconditioner parameters, mixer family and history,
   solver thresholds including the occupied/empty split. These change the
   trajectory, and because the iteration is not path-independent on a
   non-convex landscape, they can change the endpoint (two different α values
   on a bistable system is the canonical case; the scf-xn suite's spin
   initialization remark is the documented instance).

Consequently the design requirement that branch selection be an explicit
researcher choice maps onto: the researcher declares (1) and (2); the method
reports the outcome as *an* outcome (stopping criterion met, branch arrived at)
without claiming it is the global or unique state; and recorded points carry
enough of (1)–(3) that continuation recovers the recorded state including its
retained history (`calculation-history.md` §1–§3). For the electronic family,
the minimal recorded payload implied by the analysis is: orbitals, densities
(all channels the mixer mixes: charge, magnetization, on-site/one-center state,
kinetic density where used — first pass `broyden.F`), occupations and µ,
mixer history and counters, solver validity/delay flags, and the declared
controls of §4 items 1–2. The DFTK and QE trees independently keep the same
kinds of state (DFTK `AndersonAcceleration.iterates/residuals/errors`;
QE `mix_rho.f90` history arrays), so this is not a VASP-specific quirk.

Restart continuity of mixing history is a method question with a real
numerical answer: continuing with vs without mixer history changes the
trajectory; continuing *without* is the `initialize_from` semantic of the
history design (explicit selection of quantities), not `continue`. The two
operations must remain distinct in the electronic family precisely because
the mixer history is method state with trajectory consequences, not a cache.

## 5. Implementation and reconstruction hazards

- **Non-unique chemical potential with advanced smearings.** Bisection on
  N(µ) can return a documented-wrong root; VASP's modern path is
  midpoint-then-bisection (`fermi_energy.F` first pass). Whether a two-stage
  (or equivalent) guard exists in VASP's current form is unresolved from the
  public documentation; the first pass's legacy root-search remains unread.
  Reconstruction hazard: any compatible implementation must decide and
  declare which root it reports; silent root choice is forbidden by the
  project direction. DFTK's `FermiTwoStage` (citing dos Santos & Marzari) is
  the independent implementation precedent.
- **Mixer state is wider than the visible charge grid.** Coarse-grid density,
  PAW one-center state, kinetic density, separate preconditioning scales
  (first pass `broyden.F`); GPAW transforms to charge/magnetization channels
  before mixing for metric reasons (`mixer/base.py`). An implementation that
  mixes only the visible grid red-flagged by a payload mismatch test, not by
  inspection.
- **G = 0 and near-origin handling.** Kerker factor zero at G = 0; DFTK copies
  the mean; VASP's simple and Broyden mixers treat the origin differently
  (first pass). Reconstruction with a different origin policy changes
  convergence and possibly the electron-count accounting path.
- **Weighted residual summaries.** Occupation-weighted residuals can hide a
  weakly weighted (nearly empty or degenerate) state (first pass; QE's
  explicit `empty_ethr` makes the same policy visible). Reporting must
  separate occupied from empty accuracy; consumers (response, GW) must be
  able to demand better.
- **Failure propagation asymmetries.** QE's mixer raises on factorization
  failure (`mix_rho.f90` `errore` calls); VASP's atomic-DIIS helper can return
  an error the caller ignores (first pass `diis.F`); Davidson inner loops
  retry smaller subspaces or stop bands. A faithful reconstruction needs the
  failure semantics per component, not a uniform exception policy.
- **LMAXMIX-class truncation on restart.** On-site densities are stored to a
  limited l and a restart therefore carries less state than a converged
  self-consistent density; energies can differ, "large for DFT+U" (public
  ICHARG page). This is a documented, physically consequential lossy export —
  exactly the case `calculation-history.md` §6 says to document per format
  rather than paper over.
- **Meta-GGA kinetic density on restart.** A missing TAUCAR leaves an empty
  kinetic density updated only after the delay phase (public ICHARG page): a
  silent difference between "restarted" and "continued" runs.
- **Versioned solver schedules.** ALGO `Fast`/`VeryFast` behavior changed in
  vasp.6.0.0 (public page); the first pass recorded delay-conditioned solver
  selection in `electron.F`. Compatibility adapters must version these
  schedules.
- **Occupation threshold interplay with band count.** DFTK warns when the
  minimal occupation over computed bands is too large (not enough bands);
  QE's empty-state threshold slack; VASP's WEIMIN-class handling of barely
  occupied bands (public page). A reconstruction with a different band count
  or threshold policy changes which states are accurate and by how much.

## 6. Proposed discriminating tests

All are proposals; none has been implemented. Each names the claim it guards
and a red demonstration that fails for a real violation, per the teeth-test
standard.

1. **Mixer path dependence is represented, not erased.** Claim: two SCF runs
   to the same tolerance on a bistable system (competing spin states) may end
   at different branches; the outcome must report the branch, not assert
   path-independence. Red: an equality rule that treats two runs as equal
   because they share geometry/cell/functional but not initial spin state
   (hysteretic/bias-sensitive workload per `verification.md` §2's
   "same coordinates, different histories" row).
2. **Residual pairing.** Claim: outcomes expose charge residual and eigen
   residual (occupied and empty separately) as distinct reported quantities;
   no acceptance path is driven by one alone. Red: a synthetic state with
   energy change below tolerance but charge residual above (a near level
   crossing mid-sloshing) must be distinguishable from a converged one by the
   reported fields; an energy-only acceptance is red.
3. **Occupation–entropy consistency per smearing family.** Claim: s′(x) =
   x·f′(x) holds for every implemented smearing family (DFTK documents the
   identity). Red: an entropy polynomial inconsistent with its occupation
   function breaks the identity numerically on an analytic grid — a real
   error, demonstrably caught, not a tautology.
4. **Smearing family limits and non-uniqueness.** Claim: FD and Gaussian
   coincide after the ≈2.565 scaling on a locally-constant-DOS model and
   diverge where the DOS varies; MP/cold smearing can have multiple µ roots.
   Red: a bisection-only µ-finder returns a wrong root on the P8S28Zr4-shaped
   analytic spectrum from dos Santos Fig. 5(a); the two-stage protocol finds
   the documented correct one. Cheap (analytic DOS, no SCF).
5. **σ→0 extrapolation is a declared model.** Claim: E, E−TS and the FD/Gaussian
   E−TS/2 extrapolation differ, with the difference growing as the DOS varies
   around µ. Red: on an analytic two-peak DOS, the extrapolated value is off
   the dense-mesh small-σ reference by more than the declared tolerance;
   silently applying the FD extrapolation to cold/MP smearing is red.
6. **Kerker parameter sensitivity.** Claim: convergence behavior responds to
   α and |G0| as the benchmark establishes (defaults near-optimal; too-small α
   hurts robustness). Red: a linear-model fixed-point problem with a
   prescribed dielectric spectrum (metallic |G|⁻² amplification) diverges with
   the wrong preconditioner; a green implementation converges with defaults
   and reports iteration counts consistent with the spectrum. No DFT code
   needed — the linear model is the discriminating instrument.
7. **Restart-continuity of mixing history.** Claim: `continue` from a recorded
   point resumes with the recorded mixer history; `initialize_from` with
   selected quantities restarts the history deliberately. Red: an adapter that
   silently drops mixer history on `continue` produces a different trajectory
   than uninterrupted execution on a moderately conditioned problem —
   measurable as iteration-count divergence beyond the declared tolerance;
   per `verification.md` §2's "Resume with missing history" row the *native*
   resume must fail loudly instead.
8. **Empty-state accuracy handshake.** Claim: a response/postprocessing
   consumer receives (or rejects) a declared empty-state accuracy with the
   reference state. Red: a consumer given a reference state whose empty bands
   were converged to the loose threshold (QE `empty_ethr`-class) produces
   visibly wrong response quantities vs a tight-threshold reference — the
   mismatch must be visible in the declared fields, not absorbed.
9. **Delay-phase observability.** Claim: pre-mixing iterations report no
   charge residual rather than a fake one. Red: a report generator that
   assumes a residual column exists for every iteration mislabels
   delay-phase steps; the corrected report distinguishes them.

## 7. Open questions with return triggers

- **VASP's current µ-determination guard.** Does the modern bisection path
  have any protection against non-unique roots for non-monotone smearings, and
  what exactly does the legacy root search do (`fermi_energy.F` legacy section
  unread)? Return trigger: compat adapter implementation for smearing
  occupations; or a user workload on a small-gap insulator with smearing.
- **Spin-channel preconditioning.** No common model-dielectric scheme
  preconditions the spin response (scf.txt §IV C); DFTK's ΔDOS parameter is a
  manual knob. What is the state of the art, and what should our mixer offer
  beyond "declare the knob"? Return trigger: mixer detailed design; magnetic
  workloads failing to converge.
- **LOBPCG/Davidson subspace-size and restart policies** for the blocked
  solvers, especially interaction with the mixer delay phase (DFTK's own TODO
  on band increases between SCF steps is documented in `next_density`).
  Return trigger: eigensolver detailed design.
- **Global-convergence variants** (Zhang–O'Donoghue–Boyd type-I Anderson;
  guaranteed-reduction Pulay; MSB1/MSB2 with trust regions): which, if any,
  to offer as declared fallbacks without silently changing the procedure.
  Requires reading `anderson-global.txt` fully. Return trigger: mixer design.
- **Extrapolation conventions for advanced smearings** (is there a defensible
  σ→0 report for cold/MP beyond the first-order free energy?).
  Return trigger: results/reporting design; derivatives expedition findings.
- **Subspace-rotation approximations** (small-denominator suppression in
  `subrot.F`) and their accuracy envelope. Return trigger: any use of
  ALGO-class Subrot or the inner-SCF paths (`subrot_scf.F`).
- **Composition with response** (declared-accuracy handshake details, stage
  schedules): deliberately left to the response expedition; trigger noted at
  its interface in §2.10.

## 8. Acquisition record

Acquired this pass into `papers/exvasperated/ground-state/` (PDFs plus pdftotext
extraction; provenance in `stationary-acquisitions.json`):

| Slug | Source | URL | SHA-256 (prefix) | Bytes | License/access |
| --- | --- | --- | --- | --- | --- |
| fermi-energy-smearing | dos Santos, Marzari, "Fermi energy determination for advanced smearing techniques", arXiv:2212.07988v2 | https://arxiv.org/pdf/2212.07988 | e9fc6736… | 1,685,861 | arXiv (non-exclusive license; author-hosted open access) |
| inhomogeneous-preconditioning | Herbst, Levitt, "Black-box inhomogeneous preconditioning for self-consistent field iterations in DFT", arXiv:2009.01665v3 | https://arxiv.org/pdf/2009.01665 | 4c713c06… | 1,881,544 | arXiv (non-exclusive license) |
| anderson-global | Zhang, O'Donoghue, Boyd, "Globally convergent type-I Anderson acceleration…", arXiv:1808.03971 | https://arxiv.org/pdf/1808.03971 | 605188a5… | 890,176 | arXiv (non-exclusive license) |

These belong to bucket 7 cleanly (mixing and occupations), so they were placed
with the ground-state collection as instructed; no other area's collection was
touched.

Attempted and blocked (HTTP 403 from publishers; no subscription barriers
bypassed): Kerker, PRB 23, 3082 (10.1103/PhysRevB.23.3082); Johnson, PRB 38,
12807 (10.1103/PhysRevB.38.12807); Methfessel–Paxton, PRB 40, 3616
(10.1103/PhysRevB.40.3616); Marzari–Vanderbilt–Payne ensemble-DFT PRL 79, 1337
(10.1103/PhysRevLett.79.1337); Knyazev LOBPCG, SIAM J. Sci. Comput. 23, 2167
(10.1137/S1052623498321548; Cloudflare challenge); Pulay, Chem. Phys. Lett. 73,
393 (10.1016/0009-2614(80)80396-4; redirects to paywalled ScienceDirect).
Not attempted after confirming the family's access pattern: Mermin 1965,
Davidson 1975, Eyert 1996, Vanderbilt–Louie 1984, Marks–Luke 2008,
Kudin–Scuseria–Cancès EDIIS 2002 — same publishers/era, recorded as blocked by
analogy, not silently assumed available. These remain acquisition tasks; the
review's own equations (scf.txt §IV) covered their content sufficiently for
this report's claims.

## 9. Honest limits

- No VASP execution, no reference-code execution, no numerical experiment of
  any kind was run; every quantitative claim about behavior is quoted to its
  source's own benchmark or derivation, not reproduced.
- The VASP-side picture rests on the first pass's bounded body reading plus
  current public wiki pages; the legacy Fermi root search, the full Broyden
  matrix update (`broyden.F` unread ranges), full restart algebra of
  `david_full.F`, and tetrahedron occupation formulas remain unread. Claims
  touching those areas are correspondingly provisional.
- `anderson-global.txt` and `inhomogeneous-preconditioning.txt` are acquired
  and partially read only; their quantitative comparisons are not yet
  integrated.
- The original method papers (Broyden, Kerker, Pulay, Johnson, Methfessel–
  Paxton, MVP 1997, Mermin, Davidson, Knyazev) are paywalled and unread in the
  original; the equations above follow the review's presentation plus the
  independent implementation trees. Errata in those originals, if any, are not
  covered.
- The physics claims here concern the mathematical structure of the methods
  and their documented behaviors; whether any particular calculation found the
  state a researcher wants remains, per the governing warning and the design
  drafts, a researcher's declared choice and a per-workload scientific
  question — not something this expedition (or any solver) can certify.

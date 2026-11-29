# Expedition: XC, spin and orbital terms

Focused expedition for bead `exv-8lk.5`, bucket 5 of the
[core outline](../core-program-outline.md). 2026-11-29. This is research: no
reference experiment was run, no code was written, and no design was drafted.
Mathematics below is re-derived or checked against the named sources; source
locations are given in our own words. No VASP source text is quoted.

## 1. Scope and reading record

Deep-read (section-complete):

- `papers/exvasperated/ground-state/pbe.txt` — PBE, PRL 77, 3865 (1996), all
  conditions (a)–(g), Eq. (7)–(15), and the paper's own "sacrificed" list.
- `papers/exvasperated/ground-state/r2scan.txt` — r²SCAN, arXiv:2008.03374:
  SCAN construction, rSCAN regularization and its broken constraints, r²SCAN
  restoration, potential behavior, grid sensitivity.
- `papers/exvasperated/ground-state/libxc-paper.txt` — Libxc 2012 paper
  (argument conventions, derivative orders, families, GGA potential
  derivation) plus the pinned Libxc tree in
  `quarantine/references/ground-state/libxc-db80b1dc…tar.gz`, extracted to a
  temporary directory outside the repository. The pinned tree is **Libxc
  7.1.2** (July 2026; `configure.ac`), MPL-2.0. Studied: `src/xc.h` (full
  public API), `src/gga_x_pbe.c`, `src/mgga_x_tb09.c`, `src/mgga_x_r2scan.c`
  and reference tables in `src/references.c`, the evaluation harness
  `src/work_gga.c`/`work_gga_inc.c`, and the release history `NEWS` (ends at
  5.0.0) and `ChangeLog.md` (5.0.0 → 7.1.2, plus an unreleased 7.2.0 section).
  The ChangeLog's release notes are unusually detailed implementation errata;
  they are used below.
- `papers/exvasperated/ground-state/scan.txt` — SCAN, PRL 115, 036402 (2015):
  the 17-constraint list and the α construction (supplementary section).
- `papers/exvasperated/ground-state/eich-spin-stiffness.txt` — Eich,
  Pittalis, Vignale, PRB 88, 245102 (2013): longitudinal vs transverse spin
  gradients, exact-exchange gradient expansion of a weakly noncollinear gas.
  This paper is the theoretical core of the noncollinear resolution (§4).
- `papers/exvasperated/ground-state/eich-gross-ssw.txt` — Eich, Gross, PRL
  111, 156401 (2013): the spin-spiral-wave (SSW) functional, transverse
  gradients, zero-torque theorem, local torque.
- `papers/exvasperated/ground-state/peralta-noncollinear.txt` — Peralta,
  Scuseria, Frisch, PRB 75, 125119 (2007): the quantum-chemistry
  noncollinear generalization and an explicit comparison of the
  implementations used by plane-wave codes.
- `papers/exvasperated/ground-state/xc-torque-semilocal.txt` —
  Tancogne-Dejean, Rubio, Ullrich, PRB 107, 165111 (2023): GGA-type
  noncollinear functional with exchange-correlation torques.
- `papers/exvasperated/ground-state/xc-torque-effects.txt` — Huebsch, Tran,
  Marsman (VASP Software GmbH), 2026 (arXiv:2501.04124): a first full PAW
  implementation of a spin-current-DFT XC functional with XC spin torque,
  including the review of why the traditional construction has no torque.
- `papers/exvasperated/ground-state/su2-rotation-noncollinear.txt` — Gaul,
  2026 (arXiv:2605.31203): covariant extension of arbitrary collinear
  functionals to noncollinear DFT through local SU(2) rotations in u(2)
  representation space; shows the canonical and Scalmani–Frisch schemes as
  approximations to it.
- `papers/exvasperated/ground-state/sharma-exx-torque.txt` — Sharma et al.,
  PRL 98, 196405 (2007): exact-exchange noncollinear torque (the reference
  behavior semilocal torques are judged against).
- `papers/exvasperated/ground-state/tsga-rigorous.txt` — Csirik, arXiv
  2611.34301 (Nov 2026): rigorous error bound for a fixed-axis transverse
  spin-gradient approximation; read at the level of abstract/main results.
- `papers/exvasperated/ground-state/dftu-review.txt` — Himmetoglu, Floris,
  Janotti, de Gironcoli, IJQC 114, 14 (2014): DFT+U formulations, double
  counting, forces. The primary Dudarev 1998 / Liechtenstein 1995 texts are
  closed access (§9); their formulations are read through this review.
- `papers/exvasperated/ground-state/cococcioni-linear-response.txt` —
  Cococcioni, de Gironcoli, PRB 71, 035105 (2005): linear-response U.
- `papers/exvasperated/ground-state/relativistic-periodic.txt` — Franzke,
  Schosser, Pauly, PRB 109, 165144 (2024): two-component relativistic
  periodic DFT, SOC operator structure, gradients and stress.
- `papers/exvasperated/ground-state/kummel-oep-2003.txt` — Kümmel, Perdew,
  PRL 90, 043004 (2003): OEP background only (see honest limits).

Skimmed or used as specifications:

- VASP public wiki: `I_CONSTRAINED_M`, `M_CONSTR`, `LAMBDA`, search pages
  for constrained moments and `METAGGA` (via the first pass). The wiki names
  Ma & Dudarev, PRB 91, 054420 (2015) as the constrained-moment reference
  and gives the penalty functional and potential formulas in full.
- Libxc issue tracker via the GitLab API: open issue #460 (2023) "Noncollinear
  functional by Tancogne-Dejean, Rubio and Ullrich"; discussions endpoint
  requires login, so only the issue record was read.
- `docs/research/expeditions/geometry-symmetry.md` §3 and §10 question 2, and
  the XC sections of `first-pass/xc.md` and `first-pass/paw.md` (2019
  finding) — carried in as questions, not re-derived.

Unread, deliberately: the primary texts behind paywalls (PBE erratum, PBEsol
erratum, r²SCAN correction, Ma–Dudarev 2015, Dudarev 1998, Liechtenstein
1995, Dederichs et al. 1984, Hobbs–Kresse–Hafner 2000, Scalmani–Frisch 2012,
Zhang–Yang comment, SCAN-grid supplementary); the DFT+U force derivations'
full algebra (read through the review's Eqs. 48–51 only); the relativistic
paper's implementation sections beyond the Hamiltonian structure; the
Csirik proofs.

## 2. Established mathematics

### 2.1 PBE: construction and the constraints it enforces

PBE is an LSD-based GGA, `E_xc^GGA = ∫ d³r n [e_xc^unif(r_s, ζ) + H(r_s, ζ, t)]`
with `t = |∇n|/(2 k_s n)` (k_s the Thomas–Fermi screening wave number) and
`s = |∇n|/(2 k_F n)` a second dimensionless gradient, related by a fixed
constant (χ = (3π²/16)^{1/3} ≈ 1.2277, per the paper's notation). The
correlation gradient term H is fixed by three conditions and one ansatz
(paper Eqs. 3–8):

- (a) slowly varying limit: H → (e²/a₀) β φ³ t², with β ≈ 0.066725 the
  high-density limit of the correlation gradient coefficient (Ma–Brueckner
  / Geldart–Langreth–Perdew line), and φ(ζ) the spin-scaling factor;
- (b) rapidly varying limit: H → −e_c^unif, so the correlation energy
  density vanishes (the correlation hole sum rule can only be satisfied by
  a zero hole at large reduced gradient);
- (c) uniform scaling to the high-density limit: E_c must scale to a
  constant, so H must cancel the −ln r_s singularity of e_c^unif;
- the resulting ansatz (Eq. 7) is `H = (e²/a₀) γ φ³ ln{1 + (β/γ) t²(1 + A t²)
  / (1 + A t² + A² t⁴)}` with `A = (β/γ)[exp(2 e_c^unif / (γ φ³ e²/a₀)) − 1]⁻¹`
  and γ = (1 − ln 2)/π² ≈ 0.031091. A separate expression (Eq. 9) handles
  the high-density scaling limit for the correlation; its quality is
  benchmarked on the two-electron ion of charge Z → ∞ (LSD −2Z, PW91 −Z,
  PBE −0.0482, exact −0.0467 Hartree).

Exchange is fixed by four conditions (Eqs. 10–14):

- (d) uniform scaling: `E_x^GGA = ∫ e_x^unif(n) F_x(s)` with `F_x(0) = 1`
  (uniform-gas limit);
- (e) exact spin scaling: `E_x[n↑,n↓] = (E_x[2n↑] + E_x[2n↓])/2`;
- (f) linear response: `F_x(s) → 1 + μ s²` as s → 0 with
  `μ = β(π²/3) ≈ 0.21951`, chosen so that the exchange second-order
  coefficient cancels the correlation second-order coefficient: LSD linear
  response is good and the gradient expansion is not, so PBE arranges the
  total xc second-order term to vanish;
- (g) Lieb–Oxford: the spin-polarized enhancement must stay below the bound
  implied by `E_xc ≥ −1.679 ∫ n^{4/3}`, giving `F_x(s) ≤ 1.804`; the ansatz
  `F_x(s) = 1 + κ − κ/(1 + μ s²/κ)` with κ = 0.804 satisfies it. (Becke
  proposed the same form earlier with empirical κ = 0.967, μ = 0.235.)

**What PBE deliberately violates.** The paper itself lists the sacrificed
exact conditions: (1) the correct second-order gradient coefficients for E_x
and E_c *separately* — exchange gets μ ≈ 0.2195 instead of the exact
exchange GE2 coefficient 10/81 ≈ 0.1235, because condition (f) cancels the
correlation term; (2) the nonuniform scaling of E_x in the s → ∞ limit —
`F_x` saturates at 1 + κ = 1.804 while the exact enhancement grows without
bound (compatible with Lieb–Oxford, incompatible with exact scaling).
Correlation, by contrast, recovers GE2 exactly (condition a). Any
implementation or reparametrization must be honest about which of these it
keeps: PBEsol restores the exchange GE2 coefficient (μ = 10/81) and gives up
the linear-response condition; RPBE replaces the rational form by
`1 + κ(1 − exp(−μs²/κ))` and thereby loses GE2.

### 2.2 SCAN, rSCAN, r²SCAN

SCAN (PRL 115, 036402, 2015) is a meta-GGA of the form
`E_xc = ∫ n ε_xc^unif F_xc(r_s, ζ, s, α)` with the iso-orbital indicator
`α = (τ − τ_w)/τ_unif`, τ = ½ Σ_occ |∇ψ|², τ_w = |∇n|²/8n (von Weizsäcker),
τ_unif = (3/10)(3π²)^{2/3} n^{5/3}. Its supplementary list names 17 exact
constraints (for exchange: negativity, spin scaling, uniform density
scaling, fourth-order gradient expansion, nonuniform density scaling, tight
two-electron bound; for correlation: nonpositivity, GE2, uniform scaling
high- and low-density, zero correlation for one-electron spin-polarized
densities, nonuniform scaling; for both: size extensivity, the general
Lieb–Oxford bound, weak ζ dependence at low density, static linear response
of the uniform gas, the two-electron Lieb–Oxford bound) and 5 appropriate
norms (uniform/slowly-varying densities, jellium surface, H, He/rare-gas
Z → ∞, two-electron ion). α = 0 (single orbital), 1 (uniform gas), and
large (metallic bonding/intermediate regime) pick interpolation branches.

**The numerical problem.** SCAN's switching functions are constructed to
have *all* derivatives zero at α = 1 (that is how GE2/GE4 contributions from
α are eliminated), which produces a function with poor numerical behavior:
on localized-basis grids SCAN's G3 atomization error varies
unpredictably by a factor of ~2 across integration-grid levels (r²SCAN
paper Fig. 1), the XC potential develops plateaus at α = 1 and sharp
oscillations, the atomic potential diverges in the density tail (blocking
pseudopotential generation), and α itself diverges in the tail. The same
paper records that the grid problem does **not** appear in VASP
(plane-wave) — SCAN converges there — while r²SCAN converges with fewer SCF
iterations than SCAN. This is parity-relevant: our plane-wave implementation
will not see the worst of it, but atomic-data generation (PAW expedition
territory) will.

**rSCAN** (Bartók–Yates, JCP 150, 161101, 2019) regularizes α as
`α_e = (τ − τ_w)/(τ_unif + τ_r)` with τ_r = 10⁻⁴, then `α₀ = α_e³/(α_e² +
α_r)` with α_r = 10⁻³, and replaces SCAN's interpolation by polynomials. It
stabilizes numerics but breaks the uniform-density limit (for a uniform gas
α_e → 1/(1 + τ_r/τ_unif) ≠ 1, so rSCAN never exactly reduces to LSDA), the
uniform/nonuniform scaling properties, and GE2/GE4. Mejía-Rodríguez &
Trickey (comment, JCP 151, 207101, 2019, with a Bartók–Yates response,
207102) showed transferability is degraded, with atomization errors roughly
twice SCAN's.

**r²SCAN** (Furness et al., JPCL 11, 8208, 2020) restores constraints while
keeping numerics: `ᾱ = (τ − τ_w)/(τ_unif + η τ_w)` with η = 10⁻³ (finite
everywhere, same range as α), rSCAN's polynomial interpolation, an exchange
`x(p) = {C_η C_2x exp[−p²/d_p²] + μ_AK} p` eliminating the spurious dF/dᾱ
contributions at ᾱ → 1 (C_η = 20/27 + 5η/3, C_2x ≈ −0.16274, d_p² = 0.316
fixed by SCAN's rare-gas/jellium-surface norms), and a correlation term
∆y (Eq. 10) restoring GE2C for ∇ζ = 0 (exactly for spin-unpolarized and
fully polarized, approximately between). What r²SCAN trades away: GE4X —
SCAN's fourth-order gradient expansion for exchange (which requires either
the Laplacian or SCAN's integration-by-parts handling of τ) is deliberately
given up; the paper defers the GE4X debate to later work. The potential is
smooth (Fig. 3), making pseudopotential generation and second functional
derivatives (XC kernels) practical. De-orbitalized variants exist
(r²SCAN-L, Mejía-Rodríguez & Trickey; Libxc also carries a functional of
that family); they substitute a model τ(n, ∇n, ∇²n), which restores the Fe
magnetic moment to LSDA/PBE level and slightly reduces accuracy — the
explicit τ carries fully nonlocal density information that the model
discards (r²SCAN paper, closing discussion).

### 2.3 Libxc 7.x as a consumer contract

From the pinned 7.1.2 tree (`src/xc.h`, harnesses, ChangeLog) and the 2012
paper:

- **Spin treatment.** `xc_func_init(p, id, nspin)` accepts only
  `XC_UNPOLARIZED (1)` or `XC_POLARIZED (2)`. There is no noncollinear
  interface in any released version through 7.1.2 (July 2026) — see §4.
- **Arguments.** LDA: rho(np·nspin). GGA: rho, sigma(np·{1,3}) where
  sigma = |∇n|² per channel and the cross term ∇n↑·∇n↓ (Quantum-chemistry
  convention; converting to/from partial derivatives w.r.t. ∇n is the
  caller's chain rule, as the 2012 paper states). Meta-GGA: rho, sigma,
  lapl(np·nspin), tau(np·nspin). Everything in atomic units.
- **Families and derivative orders.** Families LDA/GGA/MGGA plus hybrid
  variants and kinetic-energy functionals. Derivative orders 0 (energy
  density), 1 (potential), 2 (kernel), 3 (LDA third derivatives) and — new
  in 7.x — 4. Outputs are a struct of per-order arrays
  (`xc_{lda,gga,mgga}_out_params`) or the legacy flat interface (the mgga
  one has 70+ parameters — the VASP first pass's "argument storm" has a
  direct analogue here). Per-order convenience entry points
  (`xc_gga_exc_vxc_fxc`, …) take only requested outputs. Availability is
  per functional via `XC_FLAGS_HAVE_EXC/VXC/FXC/KXC/LXC` and per *build*
  via `XC_MAXORDER`: a library built with a lower order leaves the
  corresponding function pointers NULL, and `xc_mgga` infers the requested
  order from which output pointers are non-NULL. Callers must check flags,
  not pointer-availability, before choosing call shapes.
- **Domain handling is the library's, and it floors rather than fails.**
  The harness screens points with total density below `dens_threshold`
  (returns zero), floors rho, sigma (via `sigma_threshold`), tau and zeta
  to thresholds, and — for polarized calls — clamps the cross sigma to the
  Cauchy–Schwarz boundary `±(σ_↑↑ + σ_↓↓)/2`, *plus* a few-ulp headroom
  (`16·ε·s_ave`): the in-code comment documents that exact arithmetic
  guarantees are not enough because rounding at the boundary can leave the
  kernel's own recomputed `σ_↑↑ + 2σ_↑↓ + σ_↓↓` negative (measured −5e-29),
  making even the *energy* NaN, and that a zero total gradient makes the
  ubiquitous `xt = sqrt(σ_t)/n^{4/3}` chain-rule factor `0·∞`. The
  harness also has an optional `XC_CHECK_NUMERICS` mode trapping SIGFPE
  and a post-loop NaN/Inf scan. **This is a designed numerical contract,
  not an accident — but it is a flooring contract, and it is in tension
  with the project rule that negative density arguments are undefined and
  silent zero is a defect (PAW expedition 2019 finding).** A consumer that
  wants explicit domain failures must validate before calling, because
  Libxc will not tell it.
- **Potential-only functionals exist as a build category.** TB09/mBJ and
  BJ06 exchange live under `src/maple2c/mgga_vxc/` (potential-only code
  generation) rather than `mgga_exc/`; the unreleased-7.2.0 ChangeLog
  states the test-suite inventory exempts "functionals that define only a
  potential, with no energy density … by construction rather than by a
  list". So "potential-only" is a first-class concept in the reference
  library, not an implementation accident.
- **Metadata and versioning.** Each functional has number/kind/name/
  family/flags/references/external parameters (with names, descriptions,
  defaults), hybrid parameters `cam_omega/cam_alpha/cam_beta` (short-range
  fraction = cam_alpha + cam_beta, long-range = cam_alpha — an explicit
  convention note against literature ambiguity), and NLC parameters.
  `xc_version.h` constants pin the build. Functional IDs are the API:
  `xc_funcs_removed.h` records retirements, and the unreleased 7.2.0 notes
  the one historical ID reuse (104, `GGA_X_HERMAN`, released 2.2.3–6.0.0,
  reassigned in 7.1.0) — a caller compiled against the old library would
  silently get a different functional. Newer releases refuse ID reuse in
  the generator.
- **Numerical hygiene is release-visible.** 7.1.2 rewrote 11,881 `pow()`
  calls (integer/rational powers evaluated arithmetically; measured
  accuracy of e.g. x^{5/3} halved), explicitly disabled floating-point
  contraction in both build systems (FMA re-rounding shifted second
  derivatives past tolerance and made results machine-dependent),
  established SSE2 as the 32-bit baseline, and the unreleased 7.2.0
  reports a third/fourth-derivative accuracy screen against
  arbitrary-precision oracles that found accuracy losses in *roughly half
  the library* (277 failures across 52 functionals) and fixed them by
  rewriting kernels into cancellation-free forms.
- **License history.** LGPL-3.0 through 4.0.x; MPL-2.0 from 4.1.0
  (2018-05-07) onward (ChangeLog.md). The pinned tree's COPYING is
  MPL-2.0.

### 2.4 DFT+U

Read through the Himmetoglu et al. review (originals closed access):

- **Occupations.** Site-indexed occupation matrices `n^{Iσ}_{mm'}` are
  built by projecting KS states onto a chosen localized orbital set (in
  PAW: the atomic channels, with all-electron radial overlaps — the
  first-pass `LDApU.F` observation). The effective interactions come from
  screened Slater integrals: U = F⁰, and for d shells
  J = (F² + F⁴)/14.
- **Liechtenstein-type (fully rotationally invariant) formulation.** The
  correction keeps the full electron–electron matrix with the a₀ angular
  coefficients; it depends on the occupation matrices through their trace
  invariants (Tr[n·n], and the cubic term), i.e. on *all* eigenvalues of
  the occupation matrix, not just its trace. This is what "rotationally
  invariant" means concretely: invariant under unitary rotations of the
  orbital set, which mix the m components of n.
- **Dudarev-type (simplified) formulation.** Keep only F⁰ (set
  F² = F⁴ = J = 0, a₀ = δδ): `E_U = (U/2) Σ_σ Tr[n^σ (1 − n^σ)]`. It is
  still rotationally invariant (depends on Tr[n] and Tr[n²] per spin),
  needs a single parameter, and in practice the exchange is folded in as
  `U_eff = U − J`. The review is explicit that the U_eff substitution is
  **not** fully justified: the dropped J-proportional terms are of the
  same order as the ones that make the parallel-spin correction negative,
  and explicit J is needed for noncollinear magnetism, multiband metals,
  heavy-fermion systems and (per a cited study) some Fe-based
  superconductors. For non-orthogonal orbital bases, rotational invariance
  additionally requires a covariant-contravariant formulation.
- **Double counting.** Both flavors are cast as
  `E_LDA+U = E_LDA + H_Hub − ⟨H_Hub⟩` with a model Hubbard Hamiltonian;
  the variants differ in what ⟨·⟩ is. The fully-localized-limit (FLL,
  "atomic limit") version is appropriate for insulators (it creates the
  xc-potential discontinuity) and misbehaves for metals; the
  around-mean-field (AMF) version penalizes occupation fluctuations about
  the mean and improves metallic/weakly-correlated cases. The review calls
  the double-counting term an open issue: no general, flexible choice
  exists.
- **U determination (named, not resolved here).** Empirical fitting to
  experiment (explicitly criticized); supercell constrained-occupation
  approaches (Anisimov et al., LMTO); linear response
  (Cococcioni–de Gironcoli: `U = χ₀⁻¹ − χ⁻¹` from the supercell response
  of site occupations to a site potential, internally consistent with the
  chosen occupation definition); and constrained/cRPA families. This is a
  later-bucket question.
- **Forces.** Because E_U depends on atomic positions only through the
  occupation matrices, the Hellmann–Feynman theorem reduces the Hubbard
  force to the *explicit* derivative: `F = −(∂E_U/∂n) · ∂n/∂R`, where
  ∂n/∂R involves only the derivatives of the atomic (projector/partial
  wave) factors, since the KS states are stationary. Implementations that
  treat the atomic subspace as fixed (drop ∂n/∂R) get wrong forces; the
  review also notes that most treatments neglect the variation of U
  itself with ionic positions, an assumption stated, not derived.

### 2.5 Spin–orbit coupling

From the relativistic-periodic paper and standard Pauli expansion:

- Relativistic effects split into scalar-relativistic (mass–velocity p⁴,
  Darwin) and spin-dependent (spin–orbit) terms. The two-component
  quasi-relativistic Hamiltonian is
  `H = Σ_i [σ⁰ h⁰_{SO-less} + σ·h^SO_i + V_ee + V_NN]`: a scalar
  one-particle Hamiltonian plus a vector operator contracted with the
  Pauli matrices; the SO integrals are antisymmetric in real space.
- The Pauli/Dirac origin: expanding the Dirac Hamiltonian to order 1/c²
  gives the spin–orbit operator `H_SO = (1/(4m²c²)) σ·(∇V × p)`, which for
  a central potential reduces to `(1/(2m²c²r)) (dV/dr) σ·L`, i.e. L·s
  coupled by the screened derivative of the potential. For light elements
  SOC is a small perturbation on the scalar-relativistic Hamiltonian; for
  heavy p/d blocks it is comparable to scalar-relativistic effects and
  needs a variational two-component (X2C-type) treatment or perturbative
  schemes beyond first order.
- In plane-wave/PAW practice the SOC operator is assembled as a 2×2
  spinor matrix from the L and s channel structure of the (relativistic)
  pseudopotential/PAW data: the local-potential part through the central
  σ·L form and the nonlocal projector part through SO-extended projector
  blocks. The relativistic-periodic paper gives the modern 2c machinery
  for energies, gradients and stress in a periodic code, and states the
  two consequences that bind the XC subsystem: (i) a noncollinear XC
  formulation is required in general, and (ii) for closed-shell systems
  Kramers symmetry can be exploited, simplifying the XC evaluation.
- Meta-GGAs under SOC formally require the kinetic-energy density augmented
  with the paramagnetic current density (τ → τ + current term); tests
  cited there show TASK- and Minnesota-type functionals are sensitive to
  the current term while TPSS-family are rather insensitive. Forces and
  stress with SOC/current terms need the extra terms the SCDFT works
  describe (the spin current transforms as a rank-2 tensor under a product
  of spatial and spinor transformations).

## 3. Corrections and errata

Formal errata located (the errata chain the brief asked to chase), with
status of each text:

| Paper | Correction | Where recorded | Text read? |
| --- | --- | --- | --- |
| PBE, PRL 77, 3865 (1996) | Errata, PRL 78, 1396 (1997) | Libxc reference DB cites it for every PBE variant; Crossref has it; OpenAlex marks bronze OA | No — APS endpoints block programmatic fetch (Cloudflare 403, prola 502, OpenAlex content 401). Content unknown; the campaign's standing note stands. |
| PBE's predecessor (Perdew et al., "Atoms, molecules, solids, surfaces", PRB 46, 6671 (1992)) | Erratum PRB 48, 4978(E) (1993) | Cited inside the PBE paper's own reference list | No |
| PBEsol, PRL 103, 026403 (2009) | Erratum PRL 106, 179902 (2011) | Libxc reference DB (PBEsol entry) | No |
| PW86 exchange (PRB 33, 8800 (1986)) | Erratum PRB 40, 3399 (1989) | Crossref and Libxc reference DB | No |
| Perdew-86 correlation | Erratum PRB 34, 7406 (1986) | Libxc reference DB | No |
| HSE, JCP 118, 8207 (2003) | Erratum JCP 124, 219906 (2006) | Libxc reference DB (relevant to bucket 6 too) | No |
| VSXC, JCP 109, 400 (1998) | Erratum JCP 129, 219901 (2008) | Libxc reference DB ("corrected to point at the erratum" in a recent release) | No |
| Ortiz–Ballone uniform-gas QMC, PRB 50, 1391 (1994) | Erratum PRB 56, 9970 (1997) | Libxc reference DB | No |
| Proynov–Salahub PRB 49, 7874 (1994) | Erratum PRB 57, 12616 (1998) | Libxc reference DB | No |
| Proynov–Kong, PRA 79, 014103 (2009) | Erratum PRA 95, 059904 (2017) | Libxc reference DB | No |
| SCAN, PRL 115, 036402 (2015) | **No formal erratum located** (Crossref, OpenAlex title search, Libxc reference DB) | Corrections flow through rSCAN (JCP 150, 161101 (2019)), the Mejía-Rodríguez–Trickey comment/response (JCP 151, 207101/207102 (2019)) and r²SCAN | n/a — null result, recorded per the brief |
| r²SCAN, JPCL 11, 8208 (2020) | Correction, JPCL 11, 9248 (2020) | Libxc reference DB cites it alongside the paper | No — ACS behind Cloudflare; content unknown |
| Zhang–Yang, Comment on "GGA Made Simple", PRL 80, 890 (1998), with PBE Reply (PRL 80, 891) | A published criticism of PBE's linear-response/GE2 sacrifice | Crossref/OpenAlex | No (closed) |

Two concrete parameter-level divergences that *implementations* must own,
found in the pinned Libxc tree (my own words from `src/util.h` and
`src/gga_x_pbe.c`):

- The PBE exchange slope is `μ = β·π²/3`. The paper prints β ≈ 0.066725,
  giving μ ≈ 0.219510; Libxc's default `MU_PBE` uses a more precise
  β = 0.0667245506…, giving μ = 0.21951497…; Libxc keeps a separate
  functional variant for the paper-rounded value and another for the
  "Gaussian implementation" values. These differ in the fifth decimal —
  invisible per point, but a cross-code regression trap and a
  provenance-of-parameters question our implementation must answer
  explicitly (which constant is "PBE"?).
- The exact GE2 exchange coefficient 10/81 and the PBEsol slope μ = 10/81
  are kept as exact rationals in Libxc; any implementation rounding them
  will diverge from both references at high s.

Implementation-level errata worth a table of their own (from the Libxc
ChangeLog, release-numbered): 5.1.0 fixed several numerical overflow
errors "affecting especially the SCAN family"; 5.1.0 also fixed KT3, OL1,
OL2, K_PERDEW, a preprint-vs-published mismatch in MS2B, a sign error in
HCTH_P76, and (per a later release) updated the β of modified-SCAN
correlation "per request of the authors"; 7.1.0/7.1.1 fixed an
LDA_C_RPAF coefficient typo "confirmed by the author", corrected the P86
erratum entry, and documented genuine poles in a published
parametrization; the unreleased 7.2.0's arbitrary-precision derivative
screen (277 failures across 52 functionals) is the most striking example
that even the reference library's *own* hand- and generated-derivative
history accumulates silent accuracy losses. Two lessons for us: (a) an
errata table for a numerical subsystem must include implementation
releases, not only paper errata; (b) derivative-order accuracy is where
silent losses concentrate.

## 4. Noncollinear XC: resolution of the deferred question

The geometry expedition left open (§10 question 2): pseudo-collinear
evaluation on (n ± |m|)/2 versus direct invariants, and how their
derivatives differ near m → 0. The literature, plus the pinned Libxc
evidence, resolves this cleanly.

### 4.1 The construction taxonomy

**C1 — Pseudo-collinear ("canonical", longitudinal-only).** Evaluate an
untouched collinear functional on the pseudo-spin densities
n± = (n ± |m|)/2 with all vector ingredients *projected* on the local
direction m̂ = m/|m|:

- gradient invariants from `m̂·(∂ᵢm)` — which is exactly
  `∂ᵢ|m|` (chain-rule identity, since the perpendicular part of ∂ᵢm is
  m̂-orthogonal), so σ± = |∇n±|² etc. built this way equal what you get
  from FFT-differentiating the composed fields n± — the constructions
  used by VASP-family codes (described in the open literature by
  Eich–Pittalis–Vignale as the approach of Hobbs–Kresse–Hafner, and in
  Peralta–Scuseria–Frisch as "other implementations"; our first pass saw
  exactly this in `fexcg.F` with a floor in the m̂ normalization) and the
  construction used by QE (field gradients of n1, n2);
- kinetic densities τ± = (τ ± m̂·u)/2, where u = Σ ∇ψ†σ·∇ψ is the
  spinor-current-like vector (Peralta et al., their kinetic-density
  section). The transverse part of u is dropped.

Properties (all sourced or derived): LSDA in this form is the *correct*
noncollinear LSDA — rotationally covariant, exact uniform-gas limits, and
at p → 0 its second derivative in m reproduces the uniform-gas spin
stiffness (e(n,|m|) = e(n,0) + ½A(n)|m|² + …; ∂e/∂m = m̂·(f_{n+} −
f_{n−})/2 → 0 continuously, so the *energy and its m-gradient are
differentiable at m = 0*, with no 1/|m| blow-up in the pullback). The
structural deficiencies: B_xc is everywhere parallel to m, so the xc
local torque `m × B_xc` vanishes identically (zero-torque theorem
satisfied trivially — global ∫ m × B_xc = 0), and the xc functional
contributes nothing to the transverse (spin-wave) stiffness at any
polarization; the GGA gradient invariants see only |∇|m||, never the
direction field. Where m passes through zero, m̂ is undefined and the
projected invariants need a normalization floor — the energy stays
direction-independent because the pullback coefficient vanishes there,
but potentials expressed through m̂ pick up a gauge-arbitrary direction,
and functional derivatives "become ill-defined" in low-spin-density
regions (Gaul 2026, summarizing the documented failures; the first pass
saw the corresponding floors in the VASP source).

**C2 — Equal-footing invariants (Scalmani–Frisch).** Redefine the σ's of
an untouched collinear GGA using the *full* `(∇m)·(∇m)` and
`(∇n)·(∇m)` with a sign function fixing the cross term's sign. Produces
a non-parallel B_xc (local torque), and is the only route that keeps the
functional untouched and still sees direction changes. Documented defect:
it treats longitudinal and transverse magnetization gradients on an
equal footing, which contradicts the exact-exchange gradient expansion
at finite polarization (below); the Eich–Pittalis–Vignale analysis shows
it is justified only in the weak-polarization limit or the strongly
inhomogeneous limit q ≳ 2k_F↑. Also direction-singular at m = 0 (its
sign function needs m̂).

**C3 — Transverse-gradient functionals (SSW/TSGA).** Extend the LSDA
itself: use the spin-spiral-wave state of the uniform electron gas as
local reference (Eich–Gross PRL 111, 156401). The functional depends on
transverse invariants built from first and second gradients,
`D_T = |m̂ × (∇⊗m)|²/m²`-type quantities (with the second-gradient
counterpart d_T), packaged as an enhancement `S_xc(n, m, s, q)` fitted in
RPA over the SSW parameter domain. It produces a non-parallel B_xc with a
nonzero *local* torque while satisfying the zero-torque theorem globally,
reduces to LSDA as D_T → 0, and — per the 2026 Csirik analysis — admits a
rigorous error bound O(N^{5/6}) relative to an O(N) energy for slowly
varying spiral phase. A perturbative precursor (Katsnelson–Antropov 2003)
and a fixed-axis rigorous variant (Csirik 2026) exist. Katsnelson–
Antropov-style constructions are also what the "paramagnetic
susceptibility route" in the brief refers to: the transverse (magnon)
response of the uniform gas is the physical anchor the functional is
built to reproduce.

**C4 — Spin-current DFT (SCDFT) functionals with XC torque.** The
fuller framework: the basic variables are the 2×2 spin density, 2×2
kinetic-energy density and the paramagnetic spin-current tensor; the XC
potential becomes a 2×2 matrix and the XC "magnetic field" gains a
component perpendicular to m. Pittalis–Vignale–Eich supply the
construction; Tancogne-Dejean–Rubio–Ullrich (PRB 107, 165111, 2023) built
a semilocal GGA-with-torques on it; and — decisive for us — Huebsch,
Tran and Marsman (VASP Software GmbH, 2026, arXiv:2501.04124) implemented
a first full PAW version inside VASP, including the force/stress extra
terms and a proposed "magnetic scaling" recipe for porting other
functionals. Their paper also reports a parallel CRYSTAL (Desmarais–Erba–
Vignale–Pittalis) implementation of a noncollinear SCAN within the same
framework. The U(1)×SU(2) gauge structure is the invariant statement
(presented in PRB 96, 035141 (2017) per their citations).

**C5 — Orbital-dependent exact exchange.** EXX-OEP yields a torque
naturally (Sharma et al., PRL 98, 196405, 2007; Ullrich, PRB 98, 035140,
2018, on the Hubbard dimer). This is the qualitative reference: every
semilocal torque scheme is judged against EXX-KLI torque patterns (the
Gaul and Huebsch papers both do exactly this on Cr trimers).

**C6 — Covariant u(2) construction (Gaul, 2026).** Write the density as
a matrix ρ = ρ_µ G_µ in u(2) space (G_µ = {1, σ}/2), apply a local SU(2)
rotation U₀(r) that diagonalizes it, evaluate the collinear functional on
the matrix-valued density and pull back the *whole* gradient-expansion
coefficient tensor covariantly. The canonical (C1) and Scalmani–Frisch
(C2) constructions emerge as zeroth/first-order approximations to this;
SF's sign function is recovered by a projected perturbation (their Eqs.
20–25). Claimed advantages: well-defined functional derivatives, correct
collinear limit, local torque, and a first-principles connection between
collinear and noncollinear gradient expansions — with semilocal variables
acquiring distinct longitudinal/transverse dependencies at higher order
(their abstract).

### 4.2 What the exact theory pins down

The Eich–Pittalis–Vignale gradient expansion (exact exchange, weakly
noncollinear gas at finite spin polarization p = m/n) is the quantitative
anchor. Decomposing ∇⊗m into a longitudinal part (∥ m̂, magnitude change)
and a transverse part (⊥ m̂, direction change), the exchange energy
correction takes the form (their Eq. 17)
`δE_x ≈ ½ ∫ [α|∇n|² + α_∥ |m̂·(∇m)|² + 2α_× ∇n·(m̂·∇m) + α_⊥ |m̂ × ∇m|²]`,
with four *distinct* coefficients. Results, in their own terms:

- the longitudinal coefficient α_∥ reduces at p → 0 to the known
  Engel–Vosko result α_∥ = −5π/(36 (3π²n)^{4/3}) (with α_× → 0);
- the transverse coefficient α_⊥ differs from α_∥ at any finite
  polarization, the difference growing with p;
- at p → 0 the two response sectors converge only non-uniformly (the
  small-q radius of convergence of the transverse sector is set by the
  Stoner continuum edge k_F↑ − k_F↓, which collapses as p → 0), so the
  two q² coefficients do *not* become equal in that limit — the paper
  reports the transverse coefficient approaching 5/4 × the longitudinal
  one (the response-function q² coefficients stand 2:1, combined with the
  different transverse-Lindhard normalization). Physically no direction
  is preferred at p = 0; the mismatch is a statement about
  paramagnon-dominated response, not a paradox.
- validity condition: the expansion requires the local transverse
  wave vector |(∇m)_⊥|/m < k_F↑ − k_F↓, packaged as a dimensionless
  transverse gradient ξ analogous to the density-gradient s (their Eq. 45).

Consequences for the constructions: C1 sees only the longitudinal
invariants (it cannot produce α_⊥ at all); C2 weights both equally
(exactly reproduces neither ratio); C3/C4 are built to carry the
transverse physics; and no construction that reuses an untouched
collinear GGA can reproduce the four-coefficient structure at finite p —
that is a mathematical fact about the information content of the
ingredients, not an implementation choice.

### 4.3 The resolution

- **Under which assumptions is each construction correct?**
  - C1 is *exact* for the LSDA (there is nothing to choose at rung 1) and
    is the correct way to reuse untouched collinear GGA/mGGA functionals
    for *static* energetics of systems whose magnetization does not
    strongly twist: it preserves every uniform-gas limit, is
    rotationally covariant, and has continuous energy and m-gradient at
    m → 0. It is *structurally wrong* whenever the physics is the spin
    texture itself — magnon dispersions, domain walls, skyrmions,
    frustrated moments, spin dynamics — because the xc torque and the xc
    transverse stiffness are identically zero. The VASP public
    documentation and the 2026 VASP-team paper both treat it as the
    inherited default with known limits.
  - C2 is a defensible patch in the near-paramagnetic or
    strongly-inhomogeneous regimes and is otherwise contradicted by the
    exact gradient expansion; its m → 0 sign function is
    direction-singular. Not a good default.
  - C3/C4 are the established *physically correct* extensions for
    transverse physics, with C4's SCDFT form the one now implemented in a
    major PAW code (VASP 2026) and C3 carrying the rigorous-bound
    pedigree. Their costs: new ingredient (spin current), new potential
    structure (2×2 XC matrix / vector potential), new force and stress
    terms.
  - C5 is the qualitative oracle; C6 is the most promising general recipe
    for porting arbitrary functionals covariantly with well-defined
    derivatives, but is new and unproven at scale.
- **Derivatives near m → 0, concretely.** The geometry expedition's worry
  decomposes into four statements:
  1. The *energy* of C1 (and of LSDA in any form) is continuous in m at
     m = 0 and its gradient w.r.t. m tends to zero — the pullback
     coefficient vanishes faster than any m̂ ambiguity matters
     (derivation in §4.1). So there is no energy discontinuity to fear.
  2. What is genuinely undefined at m = 0 is the *direction* m̂; any
     implementation must floor it, and the floor must be proven not to
     leak into energies or forces (a direction-dependence test, §7.8).
  3. The transverse invariants used by C3 (`|m̂ × ∇m|²`) are smooth
     functions of the smooth vector field m — e.g. for
     m = ε(cos φ, sin φ, 0), |m̂ × ∇m|² = ε²|∇φ|² exactly, with no
     singular term (derivation; also implicit in the SSW construction,
     where the SSW gas has D_L = 0 identically). C3-type functionals are
     *smoother* across the paramagnetic limit than C2.
  4. The exact theory's own irregularity at p → 0 is the non-uniform
     convergence of the transverse sector (the 5/4 coefficient above) —
     an inherent property of the electron gas response, which any
     transverse-aware GGA must decide how to treat (TSGA handles it by
     construction from the SSW reference, not by expansion).
- **What VASP-family codes use.** C1 (pseudo-collinear, projected) —
  confirmed three ways: our first-pass source observation, the open
  description of the Hobbs–Kresse–Hafner construction, and the Peralta
  paper's comparison. As of 2026 VASP additionally offers an SCDFT
  XC-torque functional (C4) implemented in PAW. Libxc, through 7.1.2,
  offers none of this: only nspin ∈ {1, 2}; the noncollinear interface
  question from the geometry expedition resolves to "it never appeared"
  (open upstream issue #460, 2023, tracking the Tancogne-Dejean
  functional). Any noncollinear XC in our system is therefore our own
  construction — consistent with the project's ownership preference, and
  a reason the §4 resolution matters more than a library toggle would.

## 5. Consumer-contract draft for XC evaluation (what binds a caller)

Drafted from Libxc 7.1.2's actual behavior plus the project's rules; this
is a proposal to bind our own evaluation entry point, whatever backs it
(our kernels or Libxc).

1. **Declared model, not a label.** A functional selection is a record:
   component list (kind, family, coefficients, external parameters), spin
   mode (collinear | polarized | noncollinear-construction C1…C6),
   derivative-order request, and the XC-domain policy. "GGA-PBE" alone
   does not identify a calculation (the VASP first pass and Libxc's own
   parameter variants agree on this).
2. **Domain contract precedes evaluation.** Inputs (per point: n ≥ 0 per
   channel or (n, m) with n ≥ |m|, σ within the Cauchy–Schwarz cone,
   τ ≥ τ_w within roundoff, lapl finite) are validated by the caller;
   violations are explicit undefined-state failures, not floors. Library
   flooring (Libxc `dens_threshold` etc.) is an implementation detail
   that must be documented per version and must never mask a domain
   violation the caller would have caught. Negative density arguments
   are undefined; silent zero is a defect (PAW expedition rule, now with
   a concrete conflict to manage).
3. **Derivative orders are requested, and availability is checked.** The
   call carries an order (0–4); the backing must either support it or
   fail explicitly. "Array exists" is not "derivative is accurate":
   Libxc's 7.2.0 screen shows the reference library itself shipped
   silently degraded second+ derivatives for half its functionals for
   years. Any consumer comparing derivatives against finite differences
   is testing the right thing.
4. **Energy vs potential vs kernel are separate deliverables.** A
   potential-only functional (mBJ-type) is a distinct type: energy and
   force queries on it fail explicitly (VASP public doc; Libxc's
   vxc-only code generation; the project's explicit-failure rule). No
   silent zero energy, no silent local-only energy substitution.
5. **Units and conventions are part of the record.** Atomic units at the
   pointwise boundary; σ as squared-gradient invariants; hybrid mixing
   conventions (short-range vs long-range fractions) stated per the
   library's documented convention; spin-scaling handled by the
   functional, never by the caller (a caller that spin-scales a
   correlation functional double-counts).
6. **Version pinning with visible identity.** The evaluation result is a
   function of (functional record, library version, build derivative
   order, parameter precision). Record all four; treat a library change
   as a model change for comparison purposes (7.1.2's pow()/FMA changes
   moved results at the tolerance level; functional-ID 104 was reused
   across versions).
7. **Noncollinear mode declares its construction.** Because C1–C6 differ
   in physics (not just bookkeeping), the declared model must name the
   construction; "noncollinear + PBE" is ambiguous exactly where it
   matters (torque, spin stiffness, m → 0 handling).
8. **Composition with other subsystems.** The XC pointwise result is
   consumed through the grid operators (the first pass's adjoint
   relationship between grid and pointwise derivative still applies);
   PAW one-center XC terms (core contractions, 2019-correction density
   arguments) enter as separate validated contributions; constraint,
   +U and SOC potentials add to the Hamiltonian but must be tracked
   separately in energies and band-sum corrections (first-pass
   observations).

## 6. Implementation hazards

- **Substituting a collinear approximation for a declared noncollinear
  model.** With no library interface to lean on, the shortcut is to build
  σ/τ invariants per spin channel — silently C1. It must be an explicit,
  declared construction (§5.7), or parity comparisons against VASP will
  "pass" while both miss the same physics.
- **Flooring conflicts.** Our explicit-failure doctrine vs Libxc's
  internal floors: double flooring can make an out-of-domain input
  produce a plausible number. Validate first; optionally set library
  thresholds to zero in a tested configuration.
- **σ cross-term boundaries.** Antiparallel spin gradients put σ_↑↓ on
  the Cauchy–Schwarz boundary; rounded arithmetic can leave the total
  gradient negative (Libxc measured −5e-29) and NaN even the energy.
  Guard the two combinations the kernel actually forms, with headroom —
  the failure is not exotic, it occurs at inversion centers.
- **sqrt(σ) chain-rule losses.** Functionals even in |∇n| must be handed
  σ (the square), never sqrt(σ): the σ-linear term's second derivative
  is exactly zero but assembles from cancelling 1/σ-sized pieces in
  floating point (the dominant failure class of Libxc's 7.2.0 screen).
  Our kernel generator/derivation pipeline must prefer squared arguments.
- **FMA/contraction and pow() hygiene.** Contract-less arithmetic and
  integer-power expansion are reproducibility requirements, not style:
  Libxc made both explicit because third derivatives were
  machine-dependent and 2–18× slower otherwise.
- **Higher derivatives from numerical differencing.** The first pass saw
  the VASP local evaluator obtain second/third derivatives from
  finite differences of potentials with a fixed relative step; its
  zero-density behavior, step sensitivity and mixed-derivative symmetry
  are exactly the class of silent losses Libxc's oracle screen exposed.
  Own analytic derivatives or fail explicitly.
- **SCAN-family numerics.** Grid sensitivity in localized bases, α = 1
  plateaus, tail divergence blocking pseudopotentials; r²SCAN trades
  GE4X away; de-orbitalized variants change magnetic moments. Any SCAN
  support must state which of these transformations it is shipping.
- **m → 0 handling in noncollinear potentials.** m̂ floors are
  direction-gauge choices; energies must be proven direction-independent
  (test below), and forces near m = 0 must not inherit a floor-induced
  discontinuity from the potential expression.
- **DFT+U forces.** Dropping ∂n/∂R (frozen atomic subspace) breaks force
  consistency; the covariant-contravariant correction is required for
  non-orthogonal projection bases; U(R) variation is an explicit
  assumption to record.
- **SOC composition.** mGGA under SOC formally needs the current-density
  τ; Kramers reduction applies only to closed shells; stress/force extra
  terms are rank-2-tensor bookkeeping (SCDFT works enumerate them).
- **Version- and build-dependent semantics.** Derivative-order build
  caps, per-release numerical hygiene changes and the historical ID
  reuse all bind the *consumer*, not just the library.

## 7. Proposed discriminating tests

Proposals only; none executed. Red-demonstration ideas state the
violation each would catch; teeth come at implementation time.

1. **Uniform-density limit.** Constant density, tiny uniform gradient:
   PBE (and every GGA) must return LSDA exactly as s → 0 (F_x(0) = 1,
   H ~ β t²). Red: implement F_x with a sqrt(σ)-based cancellation and
   watch the s → 0 limit lose digits (the Libxc-documented failure).
2. **GE2 coefficients, separately.** Single-plane-wave weak modulation;
   extract the q² coefficients of E_x and E_c independently. Expected:
   PBE exchange coefficient = μ ≈ 0.2195 ≠ 10/81 (deliberate), PBE
   correlation = β, their sum satisfying condition (f); PBEsol exchange =
   10/81 exactly. Red: a kernel with μ = 10/81 quietly turns PBE exchange
   into PBEsol exchange; a kernel with the wrong β breaks condition (f).
3. **Parameter-provenance pins.** Sample F_x(s) against both documented μ
   values; the implementation must fail the test if the record does not
   declare which it uses. Red: swapping 0.21951497 ↔ 0.21951024 (a real
   cross-code divergence) passes silently unless the record is checked.
4. **Coordinate-scaling identity.** `E_x[λ²n(λr)] = λ E_x[n]` (exchange,
   uniform scaling) for PBE and r²SCAN; rSCAN must *fail* it (a
   documented breakage — a red case we keep to detect accidental reuse).
5. **Spin-scaling identity.** For every exchange functional including the
   noncollinear pseudo-channels:
   `E_x[n↑,n↓] = (E_x[2n↑] + E_x[2n↓])/2`. Red: an implementation
   applying an enhancement to total density.
6. **Lieb–Oxford envelope.** `F_x^{spin-pol}(s) ≤ 1.804` on a sampled
   grid; high-density two-electron-ion correlation limit per Eq. (9).
   Red: an r²SCAN restoration that overshoots the bound.
7. **Erratum-detection cases.** Where a paper erratum changed numbers
   (PBEsol κ-family, RPAF cL, MS2B preprint/final, SCAN-family β update),
   keep both readings as named variants with a test asserting which one
   is live. Red: an implementation silently reproducing the
   pre-publication value (the MS2B case happened to Libxc).
8. **m → 0 direction independence.** Noncollinear state with |m| = ε,
   direction rotated through many angles: energy and forces must be
   direction-independent to roundoff as ε → 0. Red: an unfloored m̂
   (NaN at m = 0) or a floor leaking into the energy (direction-dependent
   numbers).
9. **Transverse-invariant smoothness.** The rotating-plate field
   m = ε(cos φ, sin φ, 0): `|m̂ × ∇m|² = ε²|∇φ|²` must hold pointwise and
   be smooth as ε → 0. Red: computing the invariant through an undefined
   m̂.
10. **Zero-torque theorem.** Grid integral of `m × B_xc`: exactly zero
    for C1 and for any shipped transverse functional (global constraint);
    local torque nonzero for transverse functionals on a Cr-trimer-like
    test, pattern comparable to the EXX-KLI references. Red: a
    construction breaking U(1)×SU(2) invariance (the documented defect
    class).
11. **LSDA spin stiffness / susceptibility anchor.** e(n, m) quadratic
    coefficient at p → 0 vs the uniform-gas spin stiffness; plus the C1
    statement that no GGA gradient term contributes to the transverse
    stiffness at any p. Red: a pseudo-collinear GGA that introduces
    spurious direction-change dependence.
12. **XC-domain guard.** Feed a reconstructed PAW density that goes
    negative inside the sphere (the 2019-correction scenario, per the
    PAW expedition) and a nonpositive pseudo-density point: the
    evaluation must fail with the domain error, never a zero or a floored
    value. Red: a silent floor producing a plausible number.
13. **Potential-only type enforcement.** An mBJ-type selection must fail
    explicitly on energy/force query. Red: zero energy returned (the
    defect pattern the first-pass review corrected, now as teeth).
14. **Derivative-oracle spot checks.** Third derivatives of an LDA
    against arbitrary-precision or finite-difference-with-step-sweep
    references (mirroring Libxc's 7.2.0 practice); include the zero-
    density and fully-polarized endpoints the first pass flagged.
15. **+U force consistency.** Two-site model: analytic Hubbard force
    (explicit ∂n/∂R only, per HF) vs finite difference of E_U. Red: a
    frozen-subspace implementation.
16. **Kramers pairing under SOC.** Closed-shell 2c Hamiltonian: pairwise
    degeneracy of the spectrum; the SO operator assembly from s and L
    must respect spin-reversal symmetry. Red: a channel-construction
    error that breaks the pairing.
17. **Grid sensitivity of SCAN-like functionals** (bounded experiment,
    later): reproduce the r²SCAN paper's qualitative claim — SCAN energy
    varies across integration grids while r²SCAN is stable — as a
    criterion for atomic-grid choices in dataset generation.

## 8. Open questions with return triggers

1. **PBE erratum and r²SCAN correction texts.** Both are identified and
   blocked; the PBE erratum is the one the campaign has chased twice.
   Return trigger: any full-text availability; until then, parameter
   provenance (test 3) is the only defense. The PBEsol erratum and the
   Zhang–Yang debate are in the same boat.
2. **Noncollinear construction choice for v1.** Recommendation-shaped,
   not decided: C1 for parity (declared, with its limits stated), C4
   (SCDFT, following the 2026 VASP pattern) as the improvement path.
   Return trigger: detailed XC subsystem design, after the electronic-
   solution expedition settles spinor representation reuse.
3. **Noncollinear potential algebra.** The first pass left the stress/
   divergence algebra of the grid operator open; the covariant chain
   rule through ∇|m| (adjoint of the projection) is the piece our
   implementation must derive independently. Return trigger: XC
   implementation planning.
4. **GE4X restoration question** (r²SCAN deferred it; a Furness et al.
   JCP 156, 034109 (2022) follow-up exists in Libxc's reference DB but
   was not read). Return trigger: deciding SCAN-family coverage.
5. **SOC in PAW/plane-wave data.** The operator structure is clear;
   dataset-side content (SO channels in PAW data, generation) is the
   atomic-data expedition's return trigger.
6. **Constraint methods beyond penalty.** The VASP-documented reference
   is Ma–Dudarev 2015 (closed); the Lagrange-variant literature
   (Dederichs et al. 1984) is closed. Prompt flags "Wu–Selloni" and
   "PPF": no constrained-magnetic-moment paper by Wu & Selloni could be
   located in OpenAlex/S2 searches, and "PPF" could not be identified
   (Peralta–Scuseria–Frisch is "PSF"); flag for the parent session to
   reconcile intended referents. Return trigger: constraints design.
7. **U determination.** Named approaches only (empirical, supercell,
   linear response, cRPA). Return trigger: the +U implementation bucket;
   Cococcioni–de Gironcoli is on disk and deep-readable then.
8. **Libxc noncollinear upstream.** Issue #460 open since 2023; no
   release with the interface through 7.1.2. Return trigger: if we
   reconsider library dependence for noncollinear XC; otherwise moot.
9. **mBJ parameter self-consistency** (grid + one-center update cadence,
   restart behavior) — first-pass open point, needed before any mBJ
   support. Return trigger: potential-only method design.

## 9. Acquisition record

Full records with URLs, SHA-256 and byte counts are in
`papers/exvasperated/ground-state/xc-expedition-acquisitions.json`
(git-ignored, alongside the other campaign records). Acquired (PDF + text
extract, arXiv preprint versions unless noted): SCAN (arXiv 1504.03028),
rSCAN (arXiv 1903.01007), Eich–Gross SSW (1212.3658), Eich–Pittalis–
Vignale (1309.4905), Peralta–Scuseria–Frisch (cond-mat/0612604),
Sharma et al. EXX torque (cond-mat/0510800), Ullrich orbital-dependent
noncollinear (1805.06417), Csirik TSGA (2611.34301), Tancogne-Dejean–
Rubio–Ullrich torques (2208.07729), Huebsch–Tran–Marsman SCDFT torque
(2501.04124), Gaul SU(2) rotations (2605.31203), Franzke–Schosser–Pauly
relativistic periodic (2305.03817), Himmetoglu et al. DFT+U review
(1309.3355), Cococcioni–de Gironcoli (cond-mat/0405160), Kümmel–Perdew
OEP (cond-mat/0212426). Licenses: arXiv non-exclusive for preprints;
published versions APS/AIP/ACS as recorded; Libxc pinned tree MPL-2.0
(LGPL-3.0 before 4.1.0, per ChangeLog).

Blocked, recorded not bypassed: PBE erratum (PRL 78, 1396 — bronze OA
per OpenAlex but APS serves a Cloudflare challenge to all programmatic
routes); r²SCAN correction (ACS, same); Kulik perspective (AIP + MIT
DSpace challenge pages); Dudarev 1998, Liechtenstein 1995, Ma–Dudarev
2015, Dederichs et al. 1984, Hobbs–Kresse–Hafner 2000, Scalmani–Frisch
2012, Zhang–Yang comment (closed access, no legal OA copy located —
their formulations were read through the open sources that quote them).
The VASP public wiki pages (I_CONSTRAINED_M and related) were read as
public interface documentation; the formulas above follow from them and
are cited to the wiki plus the Ma–Dudarev paper it names.

No reference code was built, installed or executed; the Libxc tree was
extracted to a temporary directory outside the repository for reading
and not modified.

## 10. Honest limits

- The headline resolution (§4) rests on a small set of papers read fully
  (EPV, Eich–Gross, Peralta, Gaul abstract-level, Huebsch, Tancogne-
  Dejean) — the quantitative α_∥/α_⊥ constants are quoted from EPV's
  text as extracted; the garbled pdftotext algebra (Eqs. 33–44) was not
  re-derived symbol-by-symbol, so the *finite-p* coefficient values and
  the exact 5/4 factor should be re-checked from the PDF's equations
  before any implementation claims them. The qualitative conclusions
  (four-coefficient structure, non-uniform p → 0 convergence, C1's
  structural zero torque, m → 0 continuity) are robust across sources.
- The exact-exchange gradient expansion is exchange-only; the
  correlation transverse stiffness has no comparable published
  coefficient set that I located (TSGA handles it via the SSW reference,
  not a coefficient).
- Libxc reading covered the API, harnesses, parameter tables, reference
  DB and release notes; the generated kernel bodies were sampled
  (PBE, r²SCAN, TB09), not audited wholesale — consistent with how the
  campaign treated the tree, and with our ownership plans.
- DFT+U is grounded through the review; the primary texts
  (Liechtenstein, Dudarev, Anisimov line) remain unread, and the
  force-derivation algebra was read only through the review's Eqs.
  48–51. The rotations/double-counting summary above is therefore as
  strong as the review, not as the originals.
- SOC is the thinnest section: the operator structure and 2c machinery
  are grounded (Franzke et al. + standard Pauli expansion), but the
  PAW-dataset-side and stress/force algebra were not studied beyond
  what that paper states.
- No numerical experiment was run anywhere in this expedition; every
  "expected" value above is from the sources or a paper-level
  derivation, and the test list is unexecuted.
- The geometry-symmetry expedition's open question 2 is now owned and
  answered at the level available from open literature; the residual
  (noncollinear potential algebra, item 3 of §8) is implementation
  work, not more reading.

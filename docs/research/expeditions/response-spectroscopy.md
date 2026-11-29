# Deep expedition: response and spectroscopy

Bead `exv-8lk.10`, VASP bucket 10 (perturbation response, polarization and
finite field, optical quantities, magnetic response, NMR/hyperfine/EFG, core
levels). 2026-11-29. This is the focused scientific re-grounding for the
response/spectroscopy subsystem before its detailed design. Research only: no
code was written, no reference experiment was run, no reference code was built
or executed, and no tracked file other than this report was modified
(quarantined trees were extracted only into a temporary workspace outside the
repository; acquired PDFs went to git-ignored `papers/`). Findings are in my
own words with source locations. Statements are tagged **[FH]** first-hand (I
read the text or code this pass) or **[SH]** second-hand (established through
another implementation, documentation, or a project report).

## 1. Scope and reading record

Background read in order: `INERTIA.md` (scientific-routines section, quarantine
rules, no-certification/teeth doctrine), `docs/research/reference-campaign/dynamics-response.md`
(bucket-10 sections: DFPT review, GIPAW, XANES, the declared gaps in
hyperfine/EFG, SOC response and sum rules), `docs/research/first-pass/response.md`
(the VASP source first pass this expedition deepens). The delivered
expeditions constrain or own parts of the territory; their relevant content is
integrated, not re-derived:

- `expeditions/forces-stress.md` — the derivative-consistency classes and the
  Pulay/HF split from the DFPT review's Eqs. 129–161 are mapped there; this
  report extends to response derivatives and does not re-derive the force-side
  material. It also already flagged the metallic smearing/occupation
  derivatives and the fixed-N_PW basis policy.
- `expeditions/atomic-data-paw.md` — one-center reconstruction, the `Ô`
  generalized-overlap operator, rc-boundary hazards, quadrature conventions,
  dataset-consumer matching. The PAW response section below leans on it.
- `expeditions/stationary-electronic.md` — incomplete stationarity, the
  two-residual structure (charge vs eigen), smearing families and their
  moment properties, the declared-accuracy handshake it deliberately left to
  this expedition (§2.10). This report owns that handshake (§7).
- `expeditions/xc-spin-orbital.md` — XC functional derivative chains
  (Libxc's derivative orders and the 7.2.0 accuracy screen), noncollinear
  constructions, SOC operator structure.
- `expeditions/geometry-symmetry.md` — spinor/SO(3)↔SU(2) content, Kramers
  degeneracy, irreducible-mesh weights.
- `expeditions/electrostatics-boundaries.md` — the Stengel–Spaldin fixed-D
  functional, sawtooth/gate field families, cutoff-kernel stress consistency;
  the polarization *theory* itself was left to this expedition.

Papers read this pass:

- **dfpt** — Baroni, de Gironcoli, Dal Corso, Giannozzi, RMP 73, 515 (2001)
  (arXiv:cond-mat/0012092; held from the campaign), read from the linear
  response section through the implementations section: Sternheimer/occupied
  projection, the metals section II.C.4 (smearing, occupation response, the
  α_pv shift), monochromatic perturbations, E-field response, the Berry-phase
  pointer, the 2n+1 theorem and its DFT proof (Eqs. 112–123), the
  Wannier-route χ⁽²⁾ (Eqs. 124–128), the USPP response section III.B
  (overlap operator, augmented density, the four force-constant terms and the
  two non-orthogonality terms), and the localized-basis Pulay statement. [FH]
- **gipaw** — Pickard & Mauri, PRB 63, 245101 (2001) (arXiv:cond-mat/0101257;
  held), read in full including Appendices A and the tables. [FH]
- **xanes** — Taillefumier, Cabaret, Flank, Mauri, PRB 66, 195107 (2002)
  (arXiv:cond-mat/0207733; held), read in full. [FH]
- **finite-field** — Souza, Íñiguez, Vanderbilt, PRL 89, 117602 (2002)
  (arXiv:cond-mat/0205633; held), read in full. [FH]
- **finite-field-pead** — Nunes & Gonze, PRB 63, 155107 (2001)
  (arXiv:cond-mat/0101344; **acquired this pass**), read at the structure
  level: the four problems of the finite-field formalism and their remedies,
  the generalized Sternheimer equations with the position-operator
  decomposition, the 2n+1/2n+2 variational structure of the expansion. [FH]
- **polarization-chapter** — Resta & Vanderbilt, "Theory of Polarization: A
  Modern Approach" (book chapter, author-hosted at Rutgers; **acquired this
  pass**), read in full: current-based definition, discrete Berry phases,
  quantum of polarization, branch structure, Wannier-center mapping, Born
  charges, proper vs improper piezoelectricity, finite-field extension, the
  KS-polarization caveat (Gonze–Ghosez–Godby), localization tensor. [FH]
- **polarization-localization** — Souza, Wilkens, Martin, PRB 62, 1666 (2000)
  (arXiv:cond-mat/9911007; **acquired this pass**), read at the level of the
  main results: the quantum metric Ω_I as polarization fluctuation, the
  fluctuation–dissipation link to optical conductivity, insulator/metal
  divergence. [FH]
- **ad-dfpt** — Schmitz, Ploumhans, Herbst (arXiv:2509.07785; held), read at
  the DFPT-structure level: the Dyson-equation form (its Eq. 5), the
  density-matrix representation with orbital and occupation perturbations
  (its Eq. 15), the minimal gauge, the split of χ₀ into occupied sum-over-
  states plus Sternheimer for the empty side. [FH]
- **polar-vertex** — Verdi & Giustino, PRL 115, 176401 (2015; held): the
  long-range/short-range vertex separation built on Born charges and ε∞.
  [FH, targeted]

Quarantined implementation trees extracted to
`/private/var/folders/.../T/opencode/exv-8lk-10/` (NOT the repo) and read
structurally, no builds or runs:

- **QE** (`q-e-61569eb48023`): `LR_Modules/` — `setup_alpha_pv.f90` (computes
  the α shift "See Eq. (30) in Baroni et al. RMP 73, 515" with Gaussian and
  Fermi–Dirac energy-window logic), `ch_psi_all.f90` (applies
  `H − εS + α_pv·P_v`, i.e. the metric-consistent metallic Sternheimer
  operator), `efermi_shift.f90` (Fermi-energy response for q=0 metallic
  perturbations; its `def` array is sized 3 "used only at Gamma"), the
  `twochem` variables for two-chemical-potential systems, `addusddens_pulay.f90`
  (the non-SCF, moving-projector augmentation term, "Eq. B31 of PRB 64,
  235118"), `lr_addusddens.f90` (the SCF augmentation term from `dbecsum`),
  `lr_sm1_psi.f90` (applies S⁻¹, citing Walker–Gebauer JCP 127, 164106),
  `lr_sym_paw.f90` and PAW-aware response symmetry. `PHonon/PH/` —
  `dvpsi_e.f90` (computes `P_c⁺ x|ψ⟩`, the review's Eq. 44), `dvpsi_e2.f90`
  (the fixed part of the second-derivative field potential), `dvanqq.f90`
  (int1/int2/int4/int5, Eqs. B20–B24 of the same PRB), `drho.f90` (the PAW
  path rebuilds `dbecsumort` explicitly), `d2nsq_bare`/`dnsq_bare` (DFPT+U
  occupation-matrix response), `dynmat_us`, `compute_drhous`. `PW/src/
  paw_onecenter.f90` (2806 lines, ground-state one-center machinery; not read
  at body level) and `upflib/paw_variables.f90` (module record: `ddd_paw`
  = D¹ − D̃¹ Hxc part). `PP/src`/`XSpectra/src/paw_gipaw.f90` — the PAW
  reconstruction module for momentum/GIPAW matrix elements in XAS postprocessing. [FH]
- **ABINIT** (`abinit-edbeb6602`): `src/72_response/` — `m_dfpt_vtorho.F90`
  (density-from-potential stage; its header carries `doccde` = derivative of
  occupations w.r.t. energy and `fermie1` = Fermi-energy response as explicit
  inputs — the metallic occupation response enters as data), `m_dfpt_vtowfk`
  (wavefunction-from-potential), `m_dfpt_scfcv` (the response SCF loop),
  `m_d2frnl` (second-order energy), `m_dfpt_fef`/`dfptff_gradberry`
  (finite-field Berry response), `m_strain`, `m_ddk`, and
  `m_dfpttd_berrycurv`. `src/67_common/m_berryphase*.F90` (polarization). [FH]
- **DFTK** (`DFTK.jl-5a94a1407fa6`): `src/response/chi0.jl` — the full header
  derivation of χ₀ with the metallic terms: `δρ = LDOS·δεF +
  Σ_{n,m} (fn−fm)/(εn−εm) ρnm ⟨ρmn|δV⟩` and `δεF = ∫δV·LDOS/DOS`, exactly the
  structure of the review's Eqs. 68–70; `src/response/hessian.jl`
  (`solve_ΩplusK_split` = Sternheimer/ε_adjoint split GMRES, occupation
  threshold); `src/response/cg.jl`, `inexact_gmres.jl`. Note DFTK is
  norm-conserving-PSP only — its response machinery carries no augmentation
  obligations, which is itself diagnostic of what a PAW response must add. [FH]
- **GPAW** (`gpaw-2c0c73577daf`): `gpaw/response/` is a dielectric-function/
  BSE machinery (`chi0.py` sum-over-states, `df.py`, `bse.py`, `g0w0.py`);
  GPAW's linear response to fields is finite-difference based. No PAW
  perturbation-response body exists in the tree. [FH]

VASP public documentation consulted: the wiki page *Berry phases and finite
electric fields* (PEAD description, the electric-enthalpy term and the
field-coupled Hamiltonian, its citations), and the first-pass-recorded public
behavior of the optical and magnetic-response drivers. [FH for the wiki page]

## 2. Established mathematics with sources

### 2.1 The linear-response problem and its self-consistent cycle

Setup identical to the review: the BO energy's first derivative is the HF term
(its Eq. 21); second derivatives (Eq. 22) need the **first-order density
response** `∂n/∂λ`, which linearizes Eqs. 16/15/13 into the coupled set
`∆n → ∆V_SCF → ∆ψ → ∆n` (its Eqs. 23, 27, 25) [FH, dfpt.txt]. The Sternheimer
equation `(H_SCF − ε_n)|∆ψ_n⟩ = −(∆V_SCF − ∆ε_n)|ψ_n⟩` (Eq. 25) is singular
because `H − ε` has a null eigenvalue; since the density responds only to the
part of a perturbation that couples occupied to empty states, the fix is the
replacement `RHS → −P_c ∆V_SCF|ψ_n⟩` plus the shifted operator
`(H + αP_v − ε)` (Eq. 30) [FH]. Three structural facts carry forward:

1. **Only occupied states are needed.** The conduction states never have to be
   enumerated; the equation is solved iteratively with the trial vector
   orthogonal to the occupied manifold (Eq. 30 and QE's `ch_psi_all`), at a
   cost comparable to the ground-state SCF. [FH]
2. **q-space decoupling.** Fourier components of the perturbation at `q` and
   `−q` are conjugate; each Fourier component is an independent self-consistent
   problem on lattice-periodic functions (Eqs. 31–36). Translation invariance
   forbids a force response at `q′ ≠ q` (IFC statement after Eq. 84). [FH]
3. **Variational form.** The same equations are Euler equations of the
   quadratic functional `E⁽²⁾` (its Eq. 53), whose error is quadratic in the
   orbital error; mixed second derivatives therefore admit variational
   expressions (Gonze line, Sec. II.C.3). This is the basis of the
   2n+1/2n+2 structure in §2.4 and of the PEAD expansion (§2.5). [FH]

### 2.2 The metallic extension: what breaks and what the smearing formulation does

The insulating formalism requires a clear-cut occupied/empty separation. In a
metal a perturbation changes orbital occupations: with a smearing function
`δ̃` the density becomes `n = Σ θ̃((εF−ε_n)/σ)|ψ_n|²` (Eq. 65), and its
first-order variation has **two** pieces (Eq. 68): the orbital-response piece
`θ̃_Fn[ψ*∆ψ + c.c.]` and the **occupation/Fermi-level response** piece
`|ψ_n|²·δ̃_Fn(∆ε_F − ∆ε_n)` [FH]. The occupation piece depends on the
thermodynamic ensemble (fixed µ vs fixed N) and is absent at fixed µ [FH].
Substituting the sum-over-states ∆ψ and using the occupation identity
`θ̃(x)+θ̃(−x)=1`, the density response becomes the smooth
generalized-denominator expression (Eqs. 69–70), where the ratio
`(θ̃_Fn − θ̃_Fm)/(ε_n − ε_m)` is replaced by `−δ̃_Fn` in the limit `ε_m → ε_n`
— **finite for any nonzero smearing**, which is exactly what tames the
Sternheimer singularity at the Fermi surface [FH]. The response equation
becomes (Eq. 72) `(H + Q − ε_n)|∆ψ_n⟩ = −(θ̃_Fn − P_n) ∆V_SCF|ψ_n⟩` with a
nonsingularizing shift `Q = Σ α_k |ψ_k⟩⟨ψ_k|`, α_k = max(ε_F + ∆ − ε_k, 0),
∆ ≈ 3–4σ (Eq. 74); P_n is the occupation-weighted occupied projector (Eq. 73)
[FH]. At tiny σ on an insulator the metallic equations reduce numerically to
the insulating ones — stated explicitly in the review [FH]. Three
consequences with test content:

- **q = 0 perturbations shift the Fermi energy**; the density response gains
  the extra term `n(ε_F)·∆ε_F` (Eq. 75), charge neutrality of the perturbed
  system fixes `∆V_SCF(q→0) = −(∆n_ext − ∆n_lf)/n(ε_F) + O(q²)` (Eq. 78), and
  the conventional route zeroes the macroscopic electrostatic component and
  enforces neutrality through the compensating Fermi shift (Eq. 79) [FH].
  QE implements precisely this (`efermi_shift.f90`, with `dos_ef`, `ldos`,
  and the `dbecsum` update carrying the `def·becsum1` term) [FH].
- **Fermi-surface sampling**: perturbations at `q = 2k_F` diverge in 1D,
  smear in 2D, and are volume-suppressed in 3D — except for nested parallel
  Fermi-surface sheets, which is the physical origin of Kohn anomalies; fine
  sampling near an anomaly is mandatory (Sec. II.C.4 end) [FH].
- **The generalized (USPP/PAW) metric enters here, not only in the ground
  state.** QE's metallic solver applies `H − εS + α_pv·P_v` [FH,
  `ch_psi_all.f90`], i.e. the eigenvalue is measured against the overlap
  operator `S` and the shift multiplies the occupied projector; with PAW this
  `S` is the `Ô` of the PAW expedition. The non-orthogonality term of the
  USPP response (below, §3) acquires the smearing-weighted form (review Eq.
  155), and ABINIT carries the metallic response as explicit data
  (`doccde`, `fermie1` in `m_dfpt_vtorho`'s interface) rather than
  recomputing it [FH].

The modern alternative formulation is the density-matrix/Dyson route: from
`P = f(H)`, differentiating the SCF stationarity gives
`(1 − χ₀K) ∂P/∂θ = χ₀ ∂H/∂θ`, where χ₀ = ∂f/∂H (the **independent-particle
susceptibility including the occupation derivative**) and K = ∂H/∂P [FH,
ad-dfpt.txt Eq. 5]. Its orbitally resolved form is
`δP = Σ_n (δf_n ψ_nψ_n† + f_n δψ_n ψ_n† + ψ_n δψ_n†)` with a declared minimal
gauge, and χ₀'s application splits into a sum-over-states part over occupied
contributions plus an iterated Sternheimer solve for the empty side [FH,
ad-dfpt.txt Eq. 15 and Methods]. DFTK's `compute_χ0` header derives the same
content on the grid: `χ₀` has kernel `LDOS·LDOS/DOS +
Σ (f_n − f_m)/(ε_n − ε_m) ρ_nm ρ_mn` — the metallic and insulating terms
merge with the convention `(f(x)−f(x))/(x−x) = f′(x)` [FH, chi0.jl]. This is
the "generalized-overlap" statement in its cleanest form: the denominator
structure is `f′` at degeneracy, and the response operator is nonsingular
precisely because the smearing makes `f′` finite. Two ensemble caveats:
`f′` can be positive or negative depending on the smearing scheme (positive
for Fermi–Dirac-like occupations; the cold-smearing occupation is positive
but non-monotone, so `f′` changes sign — the stationary-electronic
expedition's finding), and the fixed-N/fixed-µ distinction changes whether
the εF column appears in the response operator at all [FH].

### 2.3 Macroscopic fields, polarization and the E-field response cycle

The scalar potential `eE·r` is unbounded and non-periodic; the linear-regime
resolution is (i) compute off-diagonal matrix elements of `r` via the
commutator `[H, r]` (Eq. 37), reduced to the momentum operator for a local
potential and containing an explicit nonlocal contribution otherwise
(Baroni–Resta line; Eq. 38's local-only statement), and (ii) solve the
screened-field cycle `E = E₀ − 4πP` with the local-field parts iterated at
**fixed screened field** (its Eqs. 39–47), computing P only at the end via
the `ψ̄` vectors (Eq. 45) [FH]. The dielectric tensor follows (Eq. 49). The
three-denominator structure (`(ε_c − ε_v)⁻³` behavior through ψ̄) is why
dielectric constants need substantially denser k-meshes than ground-state
energies [FH, Sec. II.C.2 end]. The QE implementation realizes the ψ̄ vector
as `dvpsi_e` computing `P_c⁺ x|ψ⟩` and `dvpsi_e2` as the constant part of the
second-order field potential [FH].

**Polarization itself is not this commutator object at finite order** — the
Berry-phase theory replaces `⟨r⟩` with the phase of occupied-state overlaps
across k-strings (§4 below). The review already notes the equivalence: at
equal accuracy, linear-response and Berry-phase routes give identical
polarization derivatives within numerical uncertainties (Sec. II.D.2) [FH],
and the finite-field paper's authors verify it: DFPT and finite-field Z* and
ε∞ agree in the dense-mesh limit, with sparse-mesh discrepancies attributed
to the different handling of k-space derivatives [FH, finite-field.txt
Table I discussion].

### 2.4 The 2n+1 theorem and its DFT role

Statement (review Eqs. 112–121): knowledge of wavefunction derivatives to
order n determines energy derivatives to order 2n+1 — a consequence of the
variational principle at an extremum [FH]. The DFT proof uses the expansion
of `E[ψ⁽⁰⁾+∆ψ, λ]` in independent ∆ψ, λ variables; the coefficient of the
linear-in-∆ψ⁽ˡ⁾λˡ term in `E⁽²ⁿ⁺¹⁾` is exactly the extremum condition `f⁽²ⁿ⁺¹⁻ˡ⁾`
which vanishes [FH]. Practical content: third derivatives (phonon linewidths,
Raman intensities, χ⁽²⁾) come from first-order wavefunctions, so the cost is
of the order of harmonic work [FH]. The explicit third-order energy (Eq.
122) contains the XC third-order kernel `K⁽³⁾` and the `∂²V/∂λ², ∂³V/∂λ³`
terms; it cannot be used directly when one perturbation is an electric field
(the `⟨ψ_m|∆V|ψ_n⟩` denominator at n=m is undefined), which is what drove the
Wannier-representation route of Dal Corso–Mauri (Eqs. 124–128) [FH].
Gonze–Vigneron proved the first explicit expressions; Gonze extended to
fourth order, where even-order derivatives are variational in the lower-order
wavefunction derivatives (2n+2 structure) [FH; also PEAD's restatement,
finite-field-pead.txt lines 161–164]. The PEAD paper's generalized
Sternheimer hierarchy (its Eq. 59) is the all-order version: order-i
equations couple `H⁽ʲ⁾ϕ⁽ⁱ⁻ʲ⁾` to Lagrange-multiplier terms, solved in
increasing order with the normalization conditions (its Eq. 58) fixing the
gauge [FH].

**Erratum-level check on the review**: the campaign already holds the
Giustino e-ph erratum as the example of reference-code shared errors; for
this review, no erratum was located this pass, but two reading-level cautions
stand: (a) its "PW's have the absence of Pulay terms" statement needs the two
qualifications already recorded by the forces-stress expedition (λ-independent
basis as a *set* under a fixed-cutoff policy; and nonlocal/PAW projectors
reintroduce Pulay-class terms by construction); (b) its metallic section's
∆ ≈ 3–4σ shift and "simple choice" α_k = occupied bandwidth + 3σ are
heuristic numerical controls, not physics. [FH]

### 2.5 Strain response and the fictitious-Hamiltonian route

A homogeneous strain changes boundary conditions, so perturbation theory
needs the common-basis trick: the fictitious strained Hamiltonian `H̃ᵅ =
H(r/α, α∂/∂r)` obeys the strained boundary conditions and is unitarily
equivalent to the unstrained one; the energy difference `Eᵅ − Ẽᵅ` is the
perturbative object (review Eqs. 100–105) [FH]. What it computes are **bare**
elastic constants (clamped ions); internal relaxation adds the
`λ = λ⁰ − Ω Σ ζ (C⁻¹) ζ` correction (Eqs. 107–111) and internal-strain
parameters ζ couple displacements to strain [FH]. Piezoelectricity follows
as `∂P/∂ε` (equivalently stress under field, the two definitions connected
through the second-order energy expansion Eq. 110), with the two
contributions often nearly cancelling — convergence of their sum demands
tighter tolerances than either term [FH]. The strain route belongs with the
forces-stress expedition's stress operator; the response-side obligation is
that the strain perturbation's potential derivative (`∂V/∂ε` under the
fictitious-Hamiltonian bookkeeping) shares the *same* cell-geometry policy
(cutoff sphere, augmentation-sphere scaling, α selection) as the stress it
is compared against — this is the forces-stress report's "geometry surrogate
is part of the stress operator" rule transplanted to response. [FH]

### 2.6 Polarization: the modern theory at working depth

Grounded through the acquired Resta–Vanderbilt chapter [FH, polarization-
chapter.txt], with the finite-field paper and Souza–Wilkens–Martin as
companion sources.

**Definition.** Macroscopic polarization is not the cell dipole per volume;
every such definition fails (surface dependence of the sample dipole,
cell-shape dependence of the cell integral, non-uniqueness of P_micro from
∇·P = −ρ) [FH, chapter §§1–2]. The quantity is defined by **change**:
`∆P = ∫ j dt` over the cell, i.e. the accumulated adiabatic current as a
parameter λ moves the system (chapter Eqs. 5, 11–12); it is a bulk,
surface-insensitive, intensive property *because* it is defined by interior
current flow, and the system must remain **insulating along the whole path**
or the transient current is undefined [FH]. Only derivatives (ε, pyro-
electric, piezoelectric, Born charges) are directly measured; spontaneous
polarization is measured through reversal or through a centrosymmetric
reference path [FH].

**Berry-phase form.** `Pⁿ = −ie/(2π)³ ∫_BZ ⟨u_nk|∇_k|u_nk⟩ dk + P_ion`
(chapter Eqs. 19–20, sign conventions per its Eq. 26 with `P_n =
(e/2πΩ)φ_n R̂`); in the discrete representation the phase is
`φ_n = Im ln Π_j det S(k_j, k_{j+1})` along strings, averaged over the k⊥
plane (chapter Eqs. 22, 25–27) [FH]. Equivalently, each occupied band
contributes a charge −e at the Wannier center `r_n = ΩP_n/e + R` (chapter
Eq. 35): the Berry phase maps distributed charge onto a lattice of Wannier
point charges [FH].

**Branch structure and the quantum.** The phase is defined mod 2π; the
formal polarization is a **multivalued vector**, well-defined only mod the
quantum `eR/Ω` for any lattice vector R (chapter Eqs. 29–31) [FH]. Averaging
the string phases over the k⊥ plane requires a branch cut **continuous in
k⊥** — the chapter's concrete example: values 0.75π, 0.85π, 0.95π, −0.95π
must be remapped so the last is 1.05π before averaging, or the average is
wrong (chapter §3.3) [FH]. `∆P` from Eq. 31 is single-valued along a
specified path but endpoint-only evaluation determines it only mod eR/Ω; in
practice polarization differences are small against the quantum (perovskite
~0.3–0.6 C/m² vs quantum ~2 C/m²), and doubt is resolved by computing P at
intermediate path points and checking small per-step ∆P [FH]. The quantum
also afflicts the *ionic* term (nuclear positions mod R), which is why
symmetry alone cannot even fix whether a centrosymmetric crystal's
polarization lattice contains zero (the KNbO₃/BaTiO₃ dichotomy: both cubic
with different polarization lattices — chapter §3.4, its Eq. 32) [FH].

**Born charges as the n-chain link.** `Z*_s,αβ = (Ω/e) ∂P_α/∂u_sβ` at zero
field (chapter Eq. 9), equivalently the force induced by a field,
`F_s,α = −e Σ_β Z*_s,βα E_β` (chapter Eq. 37) — the two definitions are
identical via the second-order energy [FH]. Born charges obey the acoustic
sum rule `Σ_s Z*_s = 0` (rigid translation induces no polarization; chapter
Eq. 38, citing Pick–Cohen–Martin PRB 1, 910 (1970)) [FH]. They are typically
strongly anomalous in partly covalent oxides (KNbO₃: Nb 9.1, O 6.6 vs
nominal 5 and 2) because polarization is a current-flow property, not a
charge-partition property [FH]. They are the input of the long-range
polar electron–phonon vertex (polar-vertex: `g^L` from a point dipole
`p = e Z*·u` screened by ε∞, with the Fröhlich vertex as the isotropic
special case) [FH, polar-vertex.txt] — i.e. Born charges are where
polarization, phonons and transport (bucket 11) meet response.

**KS-polarization caveat (important for response design).** The Berry-phase
polarization computed from Kohn–Sham orbitals is **not, in general, the
correct many-body polarization**: exact DFT requires a density+P
Hohenberg–Kohn generalization with an "exchange-correlation electric field"
`E^KS − E` (Gonze–Ghosez–Godby, chapter §5.4); in finite geometries the
longitudinal part of P is correct and the transverse part need not be [FH].
For semilocal functionals the practical magnitude is small, but the
statement belongs in the declared-model record of any polarization result.

**Localization connection.** The quantum metric Ω_I (second cumulant of the
Berry phase) measures the mean-square polarization fluctuation and, via
fluctuation–dissipation, relates to the absorptive optical conductivity;
it is finite in insulators, divergent in metals — the modern statement of
the insulating state (chapter §5.5; Souza–Wilkens–Martin) [FH]. This is the
structural link from the polarization branch machinery to the optical
sum-rule oracles of §5.

### 2.7 Finite fields: the electric-enthalpy method and its mesh stability

Grounded through Souza–Íñiguez–Vanderbilt [FH, finite-field.txt] and
Nunes–Gonze [FH, finite-field-pead.txt], with the electrostatics expedition's
Stengel–Spaldin record.

**Functional.** `F = E_KS − Ω P_mac·E` with P from the **discretized**
Berry phase on a mesh `N₁×N₂×N₃` (finite-field.txt Eqs. 1–2) [FH]. The
field-polarized Bloch states are not eigenstates; they represent a density
matrix that stays periodic, and a state minimizing F is stationary for the
adiabatically switched problem (its insulating-like properties (i)–(ii)) [FH].

**Mesh stability is the central scientific content.** The discrete mesh
amounts to a finite ring; F has local minima only below a critical field
`E_c` with `eE_c·aᵢ ≈ E_gap/Nᵢ` — the Zener-tunneling length crossing the
ring perimeter — verified in a three-band tight-binding model; above `E_c`
the minima disappear and only long-lived resonances exist (finite-field.txt
Fig. 1 discussion) [FH]. Therefore **refining the k-mesh at fixed field is
not a routine improvement**: each refinement lowers the mesh's own `E_c`,
and the same field can be stable on a sparse mesh and unstable on a dense
one. The escape is the submesh decomposition: compute Berry terms on sparse
submeshes (each above its own `E_c`) and average, while E_KS can use the
fine mesh (finite-field.txt "one possible concern" paragraph) [FH]. The
Nunes–Gonze variational formulation reaches the same boundary: local minima
exist only in an infinitesimal polarization region without the
regularization, and the reciprocal-space regularization restores a finite
basin [FH, finite-field-pead.txt].

**Forces and stresses at finite field.** At a stationary point of F the
force is the standard HF expression from E_KS alone (the Berry term has no
explicit position dependence) [FH]. The stress, however, is
boundary-condition sensitive: holding the potential drop `Vᵢ = −E·aᵢ` fixed
vs holding E fixed gives different stresses, related by
`σ⁽ᴱ⁾ = σ⁽ⱽ⁾ − (fe/2πΩ) Σ E_α(aᵢ)_β(φ_el + φ_ion)` (finite-field.txt Eq. 5);
σ⁽ᴱ⁾ generally has an **antisymmetric (torque) part** and depends on the
branch cut of the multivalued polarization, while σ⁽ⱽ⁾ is a symmetric
torque-free bulk quantity; the derivative of σ⁽ᴱ⁾ in the field is the
"improper" piezoelectric tensor and `dσ⁽ⱽ⁾/dE` the "proper" one (its Eq. 6)
[FH]. The polarization quantum's strain derivative is zero, so the proper
piezoelectric response carries no branch ambiguity (chapter §4.3) [FH].
This mirrors the electrostatics expedition's Stengel content: the fixed-D
Legendre family, the Maxwell stress term, and the LO/TO force-constant
split `4π(Z·q̂)(Z·q̂)/(Ω q̂·ε∞·q̂)` [SH, electrostatics §3.6].

**The VASP implementation** (public wiki *Berry phases and finite electric
fields*): PEAD-type electric enthalpy with the field-coupled Hamiltonian
term `−Ω E·δP/δ⟨ψ|`, occupied-band restriction and phase-history state
(first pass: `pead.F` stores an initial phase state and combines wrapped
phase differences, with the recorded spin-loop concern that the phase
difference at 3831–3832 selects the first spin channel for both current and
initial arrays — unverified whether reachable; flagged, not claimed) [FH
wiki; SH first pass].

### 2.8 GIPAW: the gauge problem and its PAW resolution

Grounded through Pickard–Mauri [FH, gipaw.txt read in full].

**The problem.** A uniform magnetic field's all-electron observables are
gauge invariant, but a finite partial-wave representation is not: with a
single augmentation region the gauge origin must sit at the atomic site
(minimal |A|², negligible valence–core coupling — what makes the
pseudopotential approximation viable at all), and with many regions only one
site can hold the origin; the PAW transformation `T` does not reproduce the
translational phase `exp(i r·t×B/2c)` that Bloch states acquire under rigid
translation in a field, so PAW eigenenergies are **not** translationally
invariant in a field (gipaw.txt §III.C) [FH].

**The construction.** The field-dependent transformation
`T_B = 1 + Σ e^{i r·R×B/2c}|φ_Rn − φ̃_Rn⟩⟨p̃_Rn| e^{−i r·R×B/2c}` (its Eq. 16)
carries the phase in the **operators** (contrast GIAO, where the phase is
attached to basis functions, and IGLO, where it is attached to occupied
orbitals — the paper's own distinction, §III.D) [FH]. The resulting
Hamiltonian (Eq. 19) has the correct translational invariance; expanded to
first order in B, `H̄⁽¹⁾ = (1/2c)(L + Σ_R R×v_R^nl)·B` with
`v_R^nl = (1/i)[r, V_R^nl]` — the nonlocal velocity term (Eqs. 20–22) [FH].

**Reconstruction obligations.** The current operator's GIPAW form (Eqs.
23–30) splits into the bare paramagnetic current plus per-site **paramagnetic
augmentation** `∆J_p` (AE−pseudo difference of J_p inside the sphere) and
**diamagnetic augmentation** `∆J_d` — both vanishing outside augmentation
regions (§III.F) [FH]. The finite-system current (Eqs. 34–40) and the
periodic "crystal approach" (Eqs. 41–46, 52–54) express everything through
the Green function `G(ε_o)` and the velocity operator; position operators
are eliminated via the generalized f-sum rule (below, §5.2), yielding terms
involving only short-ranged operators (§V) [FH].

**Reconstruction simplifications and their limits (the paper's own).** The
derivation assumes equal norms of AE and pseudo partial waves inside the
sphere — a **norm-conservation step** that arbitrary PAW datasets do not
satisfy exactly (the campaign's standing caveat); the b⁽¹⁾ term vanishes
exactly only with one projector per channel, and the implementation finding
is that **at least two projectors per channel are required for transferable
current corrections** — in contrast to Van de Walle–Blöchl's hyperfine
finding (§III.B, §VIII.F) [FH]. The conversion from augmentation currents to
induced fields uses an **on-site approximation**: only correction currents
within the augmentation region contribute to `B_∆p, B_∆d` at the nucleus
(§VIII.E) [FH]. The G=0 component of the induced field is not a bulk
property (surface currents; sample-shape magnetostatics) and is supplied by
the ansatz `B_in(G=0) = (8π/3) χ B` for a spherical sample, with χ_bare
extracted from the q→0 second difference of the F tensor (Eqs. 61–65) [FH].
The velocity and the crystal-approach limits are evaluated by **numerical
k-space derivatives** with a shared step (0.01 bohr⁻¹ typical), chosen
against noise — a declared numerical control [FH].

**Validation pattern.** Molecular shifts vs quantum-chemical IGAIM
(Table I); the three approaches (molecular, molecular-sum-rule, crystal)
agree to ~0.1 ppm in sufficiently large cells **if** the generalized f-sum
rule holds well — with incomplete bases the molecular approach converges
much slower, which is the diagnostic the sum rule provides (Table II and
§VII) [FH]. Pseudopotential-robustness: the bare contribution moves >10 ppm
with core radius while the corrected total stays within ~1 ppm (Table III)
— the GIPAW corrections are what make the observable pseudopotential-
independent [FH]. All-electron comparison: diamond valence shift at 800/1400
Ry vs GIPAW, 1.39 ppm difference (Table IV) [FH].

## 3. PAW response reconstruction: what reconstructs, and the hazards

Which response quantities reconstruct inside augmentation spheres, extending
the PAW expedition's one-center story (`Ô`, one-center densities, compensation
multipoles) to first-order quantities. The DFPT review's USPP section III.B
is the structural template [FH], with PAW specialization.

**The response density.** The first-order density has, besides the smooth
orbital-response part, the augmentation-charge displacement term `δn(r)` from
`∂Λ/∂u` (Λ the augmentation operator; review Eq. 153) plus the
**non-orthogonality term** `δn^ortho(r) = −2 Σ ψ_n (∂S/∂u)|ψ_m⟩⟨ψ_m|Λ|ψ_n⟩`
(Eq. 154) — the response of the generalized metric itself, with the
metallic smearing-weighted generalization (Eq. 155) [FH]. QE implements the
pair: `lr_addusddens.f90` (SCF augmentation from `dbecsum` built out of the
Sternheimer dψ) and `addusddens_pulay.f90` (the non-SCF, moving-projector
term = review Eq. B31 of the USPP DFPT paper PRB 64, 235118), and the
Fermi-shift contribution is added separately (`ef_shift`) [FH]. A
reconstruction that drops the Pulay-like augmentation term or the
orthogonality term is silently wrong; the two are separable contributions
to the same object, which makes them per-piece testable (§8, test 10).

**The perturbed Sternheimer equation with the moving metric.** The
generalized first-order equation is
`(H − ε_n S)P_c⁺|∂ψ_n/∂u⟩ = −P_c⁺[ ∂V_KS/∂u − ε_n ∂S/∂u ]|ψ_n⟩`
(review Eq. 150), with `∂V_KS` carrying the `∫(∂V_Hxc/∂u)Λ|ψ⟩` augmentation
piece (Eq. 151) [FH]. The `∂S/∂u` term is the response of the overlap
operator — the `Ô` story at first order — and the valence-space component of
`∂ψ/∂u` is *not* solved for but reconstructed from the differentiated
orthonormality constraint (Eq. 142), giving the force-constant term `C⁽⁴⁾`
(Eq. 149) [FH]. In the norm-conserving limit `S = 1`, the valence-space
contribution vanishes identically (stated in the review) — so the term's
existence is a pure generalized-metric effect and a discriminating test of
any PAW response implementation [FH].

**Force constants: four electronic terms** (review Eqs. 145–148): C⁽¹⁾
(second derivative of the potential at fixed density, including `∂²S` and
the ε·∂²S piece), C⁽²⁾ (first-derivative wavefunctions against the
first-derivative potential, the Sternheimer output), C⁽³⁾ (augmentation
displacement × potential change — the analog of the augmentation force), C⁽⁴⁾
(the orthogonality term) [FH]. QE's `dvanqq.f90` computes int1/int2/int4/int5
= Eqs. B20–B24 of the USPP DFPT paper and `dynmat_us` assembles [FH]. The
forces-stress expedition's augmentation-force term inventory is the
static limit of this list; the response side adds C⁽³⁾/C⁽⁴⁾ which have **no
norm-conserving counterparts** (review's own note) [FH].

**One-center response quantities.** One-center PAW response (derivatives of
the on-site density matrix D_ij and of the one-center energies) enters
through the differentiated `ddd_paw`-class terms; PAW datasets carry
augmentation/compensation and projector derivatives (`dvanqq`'s Q-function
derivatives; ABINIT's PAW response modules build `pawrhoij` derivatives).
The PAW expedition's rc-boundary rule applies with multiplied force: the
one-center cancellation requires the AE−pseudo difference to vanish
**smoothly** at rc, and response observables probe the *derivatives* of
those differences — the 2010/2019 failure modes "manifest first in
derivatives" (phonons changed drastically with fine binding curves) [SH,
atomic-data-paw §3, §6].

**Near-nucleus observables** (hyperfine, EFG, core spectra) are the extreme
case: their physics lives entirely inside the augmentation sphere, where the
smooth representation is worst. The GIPAW paper's opening argument is
exactly this: pseudopotentials lose the nodal structure and fail for
quantities that depend on the wavefunction at the nucleus; PAW
reconstruction (Van de Walle–Blöchl for hyperfine; Petrilli et al. for EFG;
Pickard's core spectra) is the remedy, and each is its own derivation, not
a free byproduct [FH, gipaw.txt §I]. VASP's own `hyperfine.F`/`egrad.F`
evidence from the first pass: the all-electron contact estimate is replaced
by a relativistic helper's result (first-pass observation), and the EFG
radial contribution extrapolates the difference of AE/pseudo Hartree
potentials' angular components divided by r² toward the nucleus — the
1/r² extrapolation is the reconstruction of the second derivative of 1/r at
the origin, i.e. exactly the near-nucleus reconstruction class [SH, first
pass].

**The completeness argument, quantified for response.** The XANES derivation
shows the cleanest case: the transition amplitude's augmentation terms
collapse to a single smooth-reconstruction term |ϕ̃⟩ = Σ|p̃⟩⟨φ|O|ψ_i⟩ because
`⟨r|O|ψ_i⟩` is supported inside the sphere where the partial-wave expansion
is complete (xanes.txt Eqs. 5–7) [FH]. Every response observable's
reduction has the same structure; its validity is exactly the
partial-wave-completeness condition of the PAW expedition (§4), and
incomplete channels (or channels missing from the dataset) leave residual
augmentation terms that a reconstruction assuming completeness silently
drops [FH].

## 4. Polarization and finite field: the composed story

Composed from §2.6–2.7 into the working picture our implementation must
carry; the electrostatics expedition's field families (sawtooth, gate,
fixed-D Stengel, pulsed Umari–Pasquarello) are the boundary-condition
context [SH].

1. **What polarization is**: an accumulated adiabatic current, defined by
   change, multivalued mod eR/Ω, computable as a discretized Berry phase on
   strings, requiring insulating behavior along the path. A stored
   polarization value is meaningless without its branch/phase history; a
   comparison of polarizations across two preparations must either share a
   continuous branch path or compare differences along a specified path
   (chapter §3.3–3.4) [FH].
2. **Response connects through Born charges and ε∞** (the n-chain link):
   Z* = ∂P/∂u (DFPT route, Eq. 9/95 of the review) = ∂F/∂E (field route);
   ε∞ = ∂P/∂E; LO–TO non-analyticity `4π(q·Z)(q·Z)/(Ω q·ε∞·q)`; polar EPI
   vertices [FH]. Each is obtainable by DFPT, finite difference of Berry
   phases, or finite fields — and the finite-field paper's authors show all
   three agree in the dense-mesh limit [FH].
3. **Finite field as an oracle and as a method.** As a method it gives
   nonlinear-order quantities (χ⁽²⁾, field-polarized structures,
   field-induced transitions) that perturbative DFPT reaches only with
   heavy machinery (the review's χ⁽²⁾ route needs Wannier functions and a
   special-purpose program; finite differences of the electric enthalpy
   compute arbitrary-order susceptibilities cheaply) [FH]. As an oracle it
   cross-checks DFPT: their agreement window is exactly the region below
   the mesh's critical field; the failure mode above it is *disappearance
   of the minimum*, not a wrong number — an implementation must detect
   minima-loss (e.g. the θ-scan of the finite-field paper's Fig. 1: the
   enthalpy along a CG update direction develops a secular slope) rather
   than report a number [FH].
4. **The mesh-stability conditions**, concretely: field stability requires
   `eE·aᵢ < E_gap/Nᵢ` per direction [FH]; refinement lowers `E_c`
   (submesh decomposition is the documented remedy); the same statement in
   the Stengel fixed-D language is the displacement-variable condition the
   electrostatics expedition recorded [SH]. A proposed finite-field
   calculation's field and mesh are therefore **jointly** declared inputs,
   not independent knobs.
5. **Quadrupole/branch traps.** Formal vs effective polarization differ
   when the centrosymmetric reference does not carry zero formal
   polarization (KNbO₃ vs BaTiO₃) — a spontaneous-polarization value can be
   wrong by a quantum even at perfect numerics [FH]. The improper/proper
   piezoelectric distinction (torque part, branch dependence of σ⁽ᴱ⁾)
   matters whenever polarization is nonzero (chapter §4.3, finite-field.txt
   stresses) [FH]. Interface bound charge carries its own `mod e/A_int`
   ambiguity (chapter Eq. 43) [FH].
6. **Metals**: polarization is not defined (Faraday cage); the finite-field
   machinery is insulator-only; VASP's own PEAD path rejects metallic
   occupations in polarization evaluation (first-pass observation) [FH/SH].

## 5. Spectroscopy observables and sum-rule oracles

### 5.1 NMR/hyperfine/EFG at survey depth

- **Chemical shifts** via GIPAW current response (§2.8) with core
  contributions treated as rigid constants evaluated in an all-electron
  atomic code (Gregor–Mauri–Car result, reconfirmed by the GIPAW paper's
  tables) [FH].
- **Hyperfine** (Van de Walle–Blöchl, blocked acquisition): Fermi contact
  (spin density at the nucleus), dipolar and orbital terms; PAW
  reconstruction of the core spin density is the enabling step; the VASP
  first pass located the assembly (`hyperfine.F`: isotropic/anisotropic
  Fourier terms with distinct origin handling, AE/pseudo radial
  contributions, relativistic helper replacing the plain contact estimate)
  [SH]. Relativistic corrections (scalar-relativistic core, possibly SOC
  orbital terms) are part of the observable, not an optional extra [SH].
- **EFG** (Petrilli–Blöchl–Blaha–Schwarz, blocked): the observable is the
  traceless second-derivative tensor of the electrostatic potential at the
  nucleus, conventionally reported as `V_zz` and asymmetry η; the smooth
  (Fourier) part omits the origin; the near-nucleus part is the PAW radial
  reconstruction of the difference of AE/pseudo Hartree potentials'
  l=2 angular components extrapolated as r²→0; the quadrupole coupling
  constant converts EFG to the measured frequency [SH, first pass + open
  literature]. The traceless/origin conventions and the compensated-charge
  construction are exactly the electrostatics expedition's G=0/background
  hazard class at second-derivative level [SH].
- **EPR g-tensor / spin response**: a separate GIPAW-lineage method
  (Pickard–Mauri PRL 88, 086403 (2002), not acquired); SOC response is the
  declared campaign gap and remains open here (§9).

### 5.2 Sum rules as oracles

- **Generalized f-sum rule** (GIPAW Appendix A): for any pair of
  time-reversal-odd `O` and time-reversal-even `E` Hermitian operators,
  `−4 Re ⟨OG(E,H)⟩_occ-commutator identity` holds — its Eq. A7 — and is the
  algebraic device that eliminates position operators from periodic
  expressions [FH]. It is simultaneously (a) the proof device for the
  crystal/molecular approach equivalence and (b) a **numerical oracle**: its
  violation measures basis incompleteness and reconstruction error, and its
  agreement between the three GIPAW approaches is the published 0.1 ppm
  consistency check (Table II) [FH].
- **Optical f-sum rule** (Thomas–Reiche–Kuhn): the high-frequency weighted
  spectral moment of the dielectric response is fixed by the electron count
  (πne²/2m-type content). In the plane-wave optical machinery this
  constrains the frequency-integrated absorption against the number of
  electrons in the states included; incomplete empty-state spaces or wrong
  augmentation of velocity/momentum matrix elements show up as sum-rule
  deficits [SH, established literature; not deep-read this pass — Martin
  1963 blocked]. The first pass's recorded optical assembly facts are the
  place the check attaches: distinct density and current response
  accumulations, the zero-frequency prescription (subtract the ω=0 value
  before dividing by ω², copy the second frequency entry to the first),
  optional Drude intraband, and broadening/tetrahedron conventions — all
  part of the reported result [SH, first pass].
- **Acoustic sum rule** `Σ_s Z*_s = 0` [FH, chapter Eq. 38]: a cheap
  per-calculation check on Born charges; VASP's own driver mean-removes and
  symmetrizes the Born tensor before storing (first-pass observation), so a
  consumer comparing raw vs sum-rule-enforced tensors must know which
  convention it received [SH, first pass].
- **Berry-phase branch consistency** and the χ̄ (magnetization) G=0 ansatz
  (GIPAW Eq. 62–63) are the magnetic-side analogs of branch/macroscopic
  conventions [FH].
- **Core-spectrum normalization**: the XANES cross section is a Fermi
  golden rule object with PAW-reconstructed matrix elements (§3); its
  per-edge integrated weight is fixed by the dipole matrix elements and
  the core occupancy — a consistency check on the reconstruction and the
  broadening, at survey depth [FH/SH].

### 5.3 Core spectra (XANES/ELNES)

The XANES paper's method [FH]: (i) impurity model — a core hole on the
absorbing atom in a large supercell, screened by the self-consistent
response of the valence electrons to all orders (vs the Bethe–Salpeter
route's RPA screening at linear order; the paper's three stated differences
— DFT vs GW eigenvalues, screening treatment, plane-wave supercell vs
ground-state eigenstate basis) [FH]; (ii) the transition amplitude reduces
by the completeness argument to a single smooth vector `|ϕ̃⟩` (Eqs. 5–8) —
**the PAW reconstruction obligation** [FH]; (iii) the recursion method turns
the cross section into a continued fraction from Lanczos vectors started at
`|ϕ̃⟩`, so no explicit empty-state diagonalization is needed; the
terminator is the simple constant-(a_N,b_N) form, and the iteration count N
scales with 1/γ [FH]. Physical facts established by its applications:
medium-range order (~6 Å sphere for diamond C K-edge; supercell convergence
16→54→128→250 atoms), core-hole essentiality (α-quartz Si K-edge white line
appears only with the core hole), GW-as-scissors adequacy within ~0.5 eV,
and the peak-b exaggeration problem shared with the BS route ("still
unclear" in the paper's own words) [FH]. The first pass's `cl_shift.F`/
`core_con_mat.F` observations are the VASP-side counterpart (core-hole
radial density construction, potential-reference alignment of radial
energy shifts, projector×radial-matrix-element×broadened-transition
contraction) [SH].

## 6. Implementation and reconstruction hazards

Consolidated; each is a place where a correct-looking reconstruction
silently differs:

1. **Two augmentation response terms, one object.** SCF augmentation
   (`dbecsum` from dψ) and the Pulay-type moving-projector term
   (`becsumort`/`alphasum` in QE) both feed the same density response; a
   reconstruction including one only is invisible in most checks that
   exercise the dominant term [FH, QE + review Eqs. 153–155].
2. **Occupation response is not optional for metals**, and its presence
   depends on the ensemble (fixed µ drops it); ABINIT passes `doccde`/
   `fermie1` as explicit data, QE recomputes and shifts the Fermi level,
   DFTK builds the ε-adjoint — three different contract shapes for the
   same mathematics; our interface must pick one knowingly and declare the
   ensemble [FH].
3. **The εF shift enters dbecsum too**: QE's `ef_shift` updates the
   augmentation sum with `def·becsum1` — a near-Fermi PAW one-center
   contribution a reconstruction might forget [FH].
4. **`def` array dimension is Gamma-bound** ("used only at Gamma where the
   dimension of irreps never exceeds 3") — a structural assumption in the
   implementation; response at general q with Fermi shifts needs its own
   bookkeeping [FH].
5. **Norm-conservation and projector-count assumptions.** GIPAW's b⁽¹⁾
   vanishing (one projector/channel) and the XANES recursion's norm
   assumption are both dataset-dependent simplifications; the paper's own
   finding is that **two projectors per channel** are needed for
   transferable current corrections — a dataset-consumption requirement
   joining the PAW expedition's contract table (which currently carries
   per-l counts but no response-adequacy floor) [FH].
6. **On-site approximations in observable assembly.** GIPAW's
   correction-fields use only on-site augmentation currents; VASP's EFG
   extrapolates radial 1/r² components; VASP's hyperfine replaces the
   contact estimate with a relativistic helper. Each is a stated
   approximation whose validity window belongs in the observable's record
   [FH/SH].
7. **G=0/macroscopic conventions.** The induced-field G=0 component is
   sample-shape magnetostatics supplied by an ansatz (spherical-sample
   8π/3 χ); the optical current-response conversion has its zero-frequency
   prescription; the EFG omits the origin. All are the electrostatics
   G=0-hazard class at observable level [FH/SH].
8. **k-derivative numerical steps.** GIPAW evaluates the velocity and the
   crystal-approach limits by finite k-differences at a shared step
   (0.01 bohr⁻¹) chosen against noise; the dielectric constant's
   three-denominator structure makes it k-mesh hungry. Declared numerical
   controls, not physics [FH].
9. **Phase/branch state is persistent state.** PEAD stores an initial
   phase state and wraps differences; the first pass recorded the
   spin-channel selection concern in the phase history (`pead.F`
   3831–3832) and the conditioning/branch-correspondence limits of the
   determinant helpers. Continuation across ionic steps must preserve
   branch continuity or re-derive it explicitly [FH wiki; SH first pass].
10. **Metallic + tetrahedron/fixed-occupation early returns** in the
    optical driver, and the single-parallel-group early return in the
    older matrix-element path — route restrictions, not universal physics;
    tracing consumers before generalizing [SH, first pass].
11. **The handshake gap**: a response solve inherits the reference state's
    electronic accuracy; QE's empty_ethr split, VASP's weighted residuals,
    and the response drivers' own refinement-then-restore loop (first
    pass: at most three Davidson refinements, threshold restored
    regardless) mean a response result is only as converged as its least
    accurate participating sector [SH].

## 7. The response-composition handshake (owned by this expedition)

The stationary-electronic expedition §2.10 deferred the declared-accuracy
handshake to here. What a response solve must receive, and declare back,
as explicit fields (not defaults):

**Received from the electronic family:**

1. Occupation model: smearing family, σ (or fixed occupations), electron
   count, converged µ and its residual; the ensemble declaration
   (fixed-N vs fixed-µ) for the response.
2. Residuals: charge residual and eigen residual **separated**, with
   occupied and empty sectors separately quantified (the two-residual
   structure).
3. PAW one-center state: on-site occupation matrices D (all channels the
   functional and the response need — LMAXMIX-class limits named), and
   whether dataset-carried derivative tables (projector/Q-function
   derivatives, radial integrals) were regenerated or consumed.
4. Basis/geometric policy identity: cutoff policy, augmentation radii,
   XC functional record with derivative-order availability (the XC
   expedition's consumer contract; response needs order-2 kernels at
   minimum, K⁽³⁾ for third-order observables).
5. For field/polarization work: the branch/phase state, or the explicit
   instruction that it will be re-derived along a declared path.

**Declared back by the response solve:**

6. Which perturbation (wave-vector, direction, ensemble) was solved at
   which internal tolerance, and whether the response self-consistency
   reached its own criterion or exited on stagnation/iteration exhaustion
   (the first pass's termination findings).
7. Which post-hoc operations were applied (symmetrization, mean removal,
   sum-rule enforcement) — so raw and projected tensors remain
   distinguishable (the forces-stress report's post-hoc rule).
8. Whether each response observable's reconstruction used dataset-borne
   simplifications (norm conservation, on-site approximations, one
   projector per channel) and what that bounds.

Red-teeth targets for the handshake are in §8 tests 13–14.

## 8. Proposed discriminating tests (with red demonstrations)

Executable checks for the eventual implementation; none needs VASP; each
names the error class and a concrete red demonstration. Sibling-owned tests
are referenced, not duplicated.

1. **Occupation-limit regression.** Metallic-response machinery with σ ≪
   gap on an insulator must reproduce the insulating response to within a
   σ-scaled bound (review's stated reduction). Red: an implementation whose
   metallic branch changes the insulator's answer (missing occupation-
   response term, wrong α shift). Catches: §2.2 structure, §6.2.
2. **Fixed-µ / fixed-N distinction.** Same metal, q=0 perturbation: fixed-µ
   response (no εF term) vs fixed-N response (with the Eq. 79 shift) differ
   by a computable amount; both must be obtainable, and each must satisfy
   perturbed charge neutrality. Red: an implementation that always applies
   the Fermi shift (or never) — compared against the analytic two-level
   model where the shift is the only difference. Catches: ensemble
   conflation; the Eq. 78 neutrality identity.
3. **Two-level metallic model.** Analytic two-band (or three-band TB, as
   the finite-field paper did) system with smearing: density response and
   dielectric constant vs the closed-form `(θ̃_Fn−θ̃_Fm)/(εn−εm)` expression
   including the εm→εn limit. Red: a δ̃ limit implemented as a hard
   threshold (singularity at degeneracy), or wrong sign of f′ for the
   smearing family. Catches: the generalized-denominator identity.
4. **Fermi-surface sampling test.** Nested-Fermi-surface model (1D two-band
   at half filling): response at q = 2k_F diverges as σ → 0; away from
   nesting it stays bounded. Red: an implementation that damps the 2k_F
   response silently (unphysical smoothing violating the declared-physics
   rule). Catches: Kohn-anomaly physics; sampling convergence policy.
5. **2n+1 consistency.** For an analytically solvable or FD-reference
   system: third-order energy (or χ⁽²⁾) from first-order wavefunctions vs
   finite difference of the second-order quantity; and the fourth-order
   variational check (2n+2). Red: a wavefunction-gauge error that cancels
   in second order but not third (the classic 2n+1 detector). Catches:
   §2.4; also the review's Eq. 123 → 128 Wannier reduction if implemented.
6. **Polarization branch consistency.** Compute P along a small-distortion
   path at several amplitudes; assert per-step ∆P ≪ quantum and continuous
   phase evolution; assert the k⊥ average reproduces the remapped
   (0.75π…1.05π) example on a synthetic string family. Red: blind
   [−π,π] wrapping before averaging; an equality rule comparing endpoint
   polarizations without branch correspondence. Catches: §2.6 branch
   structure; first-pass branch-correspondence follow-up.
7. **Acoustic sum rule and symmetry of Born tensors.** Σ_s Z*_s = 0 before
   any post-hoc projection; and the ∂P/∂u vs ∂F/∂E consistency of Z*
   (compute both routes, require tensor agreement within tolerance). Red:
   an implementation whose two routes disagree (a one-sided construction)
   or whose sum rule holds only after forced mean-removal that masks a
   non-uniform error. Catches: §2.6 Born-charge route identity; first-pass
   mean-removal masking hazard.
8. **Finite-field/DFPT agreement window.** Insulator (e.g. the TB model):
   DFPT ε∞, Z* vs finite-field FD values as a function of (mesh, field);
   assert agreement below `eE·aᵢ < E_gap/Nᵢ` and *detectable* failure
   above (minimum-loss detection, not a number). Red: an implementation
   reporting finite-field numbers above E_c without flagging; or a
   "mesh refinement always helps" policy that silently crosses E_c.
   Catches: §2.7 mesh stability; the submesh-decomposition contract.
9. **Stress boundary-condition test.** At fixed field, σ⁽ᴱ⁾ vs σ⁽ⱽ⁾ must
   satisfy the Eq. 5 relation; σ⁽ⱽ⁾ symmetric, σ⁽ᴱ⁾ allowed antisymmetric
   torque part; proper vs improper piezoelectric tensors related per Eq. 6.
   Red: a stress assembled without the branch term, or a symmetric
   σ⁽ᴱ⁾ with the torque silently projected away. Catches: §2.7;
   electrostatics test 9 ownership retained for the Stengel check [SH].
10. **Augmentation-response decomposition.** For a USPP/PAW test atom:
    density response split into SCF augmentation, Pulay-type augmentation,
    orthogonality (δn^ortho), and εF-shift contributions; each piece
    compared against its own finite-difference surrogate (move the atom,
    recompute the piece's defining object). Red: dropping δn^ortho or the
    Pulay term — visible per-piece but hidden in the total. Catches: §6.1;
    extends the PAW expedition's per-piece philosophy to response.
11. **Valence-component reconstruction.** The `∂ψ/∂u` valence-space
    component must vanish identically in the norm-conserving limit and
    match the Eq. 142 reconstruction for a USPP test case. Red: solving
    for the valence component directly (wasted, and gauge-inconsistent) or
    dropping it. Catches: the generalized-metric response term.
12. **GIPAW gauge equivalence.** Molecule in a large cell: crystal,
    molecular, and molecular-sum-rule approaches must agree to the
    published ~0.1 ppm class; translate the molecule by a lattice vector
    and require shift invariance of every contribution (the paper's
    invariance statements). Red: a reconstruction missing the diamagnetic
    augmentation or the velocity commutator — the three approaches diverge
    far beyond basis incompleteness. Catches: §2.8; the generalized
    f-sum rule as the underlying identity.
13. **Generalized f-sum-rule numeric check.** Evaluate the Eq. A7 identity
    numerically for the implemented current operators on a test system;
    its residual is a declared diagnostic, with a threshold derived from
    basis completeness. Red: residual growing unboundedly as the basis
    shrinks faster than the identity predicts — signals operator
    reconstruction error, not basis poverty. Catches: §5.2; the operator
    algebra of §2.8.
14. **Handshake enforcement (design draft SS-class).** A response solve
    must refuse a reference state lacking: separated residuals, declared
    ensemble/smearing, one-center state, branch state for field work.
    Red: a stub that accepts anything — demonstrated by feeding it a
    deliberately under-converged empty sector and showing the observable
    shifts beyond the response's own tolerance while the handshake stays
    silent. Catches: §7; the empty-state accuracy item the stationary
    expedition's test 8 owns — this test owns the *refusal*, not the
    accuracy comparison.
15. **Optical sum-rule deficit detection.** Frequency-integrated optical
    weight vs electron count as empty states are added: the deficit must
    shrink with basis; a reconstruction error in augmentation matrix
    elements produces a *non-shrinking* deficit. Red: constant offset
    under empty-state convergence. Catches: §5.2; the first-pass
    broadening/zero-frequency conventions are held fixed while the check
    runs.
16. **Core-hole supercell convergence (XANES class).** Spectrum vs
    supercell size and γ/terminator, with the diamond C K-edge behavior as
    the qualitative oracle (medium-range convergence, white-line
    appearance with core hole). Red: an implementation whose spectrum
    changes qualitatively between 54 and 128 atoms — core-hole leakage
    across cells. Catches: §5.3 impurity-model scoping; the first-pass
    reference-alignment questions.

## 9. Open questions, with return triggers

1. **de Gironcoli PRB 51, 6773 blocked** (OpenAlex closed; SISSA IRIS scan
   gated behind login/request; APS paywall). The metallic derivation here
   rests on the review's §II.C.4 plus three independent implementations
   (QE, DFTK, ABINIT), which is strong but not the primary text. Trigger:
   acquisition, or the first metallic-response design tranche (the
   α/∆-shift and twochem choices need the original's variational
   restatement).
2. **Resta RMP 66, 899 and King-Smith–Vanderbilt PRB 47, 1651 blocked**;
   the polarization story is grounded through the Resta–Vanderbilt chapter
   (authored by two of the three principals) plus Souza–Íñiguez–Vanderbilt
   and Nunes–Gonze. The original's continuous-k proofs and the
   King-Smith–Vanderbilt discretization details (many-band degeneracy
   handling at high-symmetry points, flagged by the chapter) remain to be
   read. Trigger: polarization design tranche.
3. **Van de Walle–Blöchl PRB 47, 4244 (hyperfine) and Petrilli et al. PRB
   57, 14690 (EFG) blocked.** Hyperfine/EFG derivations here are survey
   depth; the PAW reconstruction obligations and the relativistic-content
   decisions need the originals. Trigger: magnetic/near-nucleus observable
   tranche.
4. **Core-spectra depth**: Rehr–Albers RMP 72, 621 blocked; the BSE route
   (Soininen–Shirley, Onida–Reining–Rubio RMP 74, 601) not acquired. The
   survey-level comparison is in hand; the Bethe–Salpeter depth belongs
   with the correlated-electron expedition (bucket 13), coordinated. 
   Trigger: optical/core-spectra implementation, or bucket 13's BSE pass.
5. **Optical sum rules**: Martin PR 129, 676 blocked; the f-sum rule and
   optical sum-rule content here is established-literature level [SH].
   The optical driver's own conventions (broadening transforms,
   tetrahedra, conductivity kernel — mostly unread in the first pass)
   still need their own body-level study. Trigger: optical quantities
   tranche.
6. **SOC magnetic response / g-tensor / magnon DFPT** (declared campaign
   gap): the first pass located `lr_dot_magnons`, `dmatrix.F` spin-tensor
   assembly and its two local concerns (spin-½ denominator, six-slot
   kernel branch); not studied here. Pickard–Mauri PRL 88, 086403 not
   acquired. Trigger: magnetic-response design; coordinate with the
   geometry expedition's spinor conventions.
7. **Gonze PRB 55, 10337 (adiabatic finite-T DFPT)** — the rigorous
   treatment of occupation response at finite electronic temperature —
   referenced by the survey literature, not acquired. Trigger: metallic
   response design (the fixed-T ensemble variants beyond the review's
   smearing treatment).
8. **Nonlocal XC kernels in response** (hybrid/EXX response, RPA screening
   in field response): located in QE (`lr_nc_mag`, `twochem`), not studied.
   Trigger: bucket 6/13 coordination.
9. **VASP's own response kernels beyond the first-pass ranges**
   (`linear_response.F` displacement reconstruction, `elinear_response.F`
   field sources and commutator derivation, `linear_response_NMR.F`
   full derivation, `optics.F` radial integrals): unread at body level.
   Trigger: source-side bucket-10 deep pass when designing our kernels
   (same pattern as the forces-stress expedition's open question 4).
10. **Two VASP spin-channel / phase-kernel concerns** from the first pass
    (pead.F 3831–3832 spin selection; dmatrix.F concerns) remain
    unresolved; resolving them requires the calling-condition traces.
    Trigger: PEAD spin-polarized workloads or magnetic observable work.
11. **Citation propagation**: the NM stress corpus gains a third element —
    this pass's acquired chapter lists PRB 32, **3780** (1985),
    "Quantum-mechanical theory of stress and force", alongside PRB 32,
    3792; the forces-stress expedition's §11 correction (3806 is Shum et
    al.) stands, and its open-questions table should be read with this
    addition. (This report does not edit that file.)

## 10. Acquisition record

**Acquired this pass**, placed in `papers/exvasperated/dynamics-response/`
with provenance, SHA-256, bytes and terms in
`papers/exvasperated/dynamics-response/expedition-acquisitions.json`
(git-ignored, with the other campaign records):

| Item | Source | SHA-256 | Bytes | License/terms |
| --- | --- | --- | --- | --- |
| Nunes & Gonze, "Berry-phase treatment of the homogeneous electric field perturbation in insulators" (PRB 63, 155107) | `https://arxiv.org/pdf/cond-mat/0101344` | `888fe1f1f2fc1fcb7c550d933f8b38fefce961d8980ac37c0ade412b2e7d1993` | 435,182 | arXiv non-exclusive; APS copyright |
| Resta & Vanderbilt, "Theory of Polarization: A Modern Approach" (book chapter) | `https://www.physics.rutgers.edu/~dhv/pubs/local_copy/dv_fchap.pdf` (author-hosted) | `00a9d6b670a75370b1bfb2978ddf52a236422185829c1b8af3916537f7dc4687` | 941,848 | author-hosted study copy; publisher copyright |
| Souza, Wilkens, Martin, "Polarization and localization in insulators: generating function approach" (PRB 62, 1666) | `https://arxiv.org/pdf/cond-mat/9911007` | `7a4c2892d83c46aebe8d09f322bfdacf3c3dce11bc56f67f71d875f45990f182` | 453,974 | arXiv non-exclusive; APS copyright |

**Attempted and blocked this pass (recorded, not bypassed):**

- de Gironcoli, PRB 51, 6773 (1995), metallic DFPT — OpenAlex: closed, no OA
  URL, no repository fulltext; SISSA IRIS holds the editorial PDF but it is
  login/request-gated ("Visualizza/Apri" behind authentication; the
  request-copy path exists and was not used).
- Resta, RMP 66, 899 (1994) — closed (OpenAlex; also confirms the RMP is
  66, **899**, not the 2050-class page number the bead description's
  shorthand could suggest).
- Van de Walle & Blöchl, PRB 47, 4244 (1993), hyperfine from PAW — closed,
  no repository fulltext.
- Petrilli, Blöchl, Blaha, Schwarz, PRB 57, 14690 (1998), EFG from PAW —
  closed, no repository fulltext.
- Rehr & Albers, RMP 72, 621 (2000), XAFS theory review — closed; OSTI
  carries only the bibliographic record. An academia.edu repost exists and
  was deliberately not used as provenance.
- King-Smith & Vanderbilt PRB 47, 1651; Vanderbilt & King-Smith PRB 48,
  4442 — closed; their content is covered by the acquired chapter's own
  exposition and citations.
- Martin, PR 129, 676 (1963), sum rules — closed.
- **GIPAW errata**: none found. A targeted search surfaced no formal
  erratum for Pickard & Mauri PRB 63, 245101; the paper's own stated
  simplifications (norm conservation in the Appendix-A-adjacent derivation
  step, on-site approximation for the correction fields, single-projector
  b⁽¹⁾ vanishing) are the identified internal caveats, and the
  ultrasoft/PAW extension of the method (Yates, Pickard & Mauri, PRB 76,
  024401 (2007), referenced by the St Andrews page found in the search) is
  the follow-on not yet acquired.

## 11. Honest limits of this pass

- **Primary-text gaps in the core metallic derivation.** de Gironcoli 1995
  (the canonical metallic DFPT paper) is blocked; the metallic mathematics
  is established here through the review's own §II.C.4 (which "closely
  follows de Gironcoli's formulation") and three independent
  implementations. The α_pv energy-window logic, the twochem variant and
  the tetrahedron-based metallic response (`dfpt_tetra_mod` in QE, and
  `dfpt-tetra` classes in ABINIT's `occeig`) were located but not
  studied at derivation level.
- **Polarization theory is grounded through a book chapter plus the
  finite-field papers, not through the two original PRB papers** (both
  closed). The chapter is by Resta and Vanderbilt themselves and is
  thorough; the many-band degeneracy handling in the discretized Berry
  phase and the original's proof details remain unread.
- **Hyperfine, EFG, g-tensor and spin-sum-rule material is survey depth.**
  The blocked originals (§9.3) and the SOC-response gap (§9.6) mean this
  expedition cannot yet re-ground those derivations; the VASP-side
  evidence is the first pass's bounded reading only.
- **Optical quantities**: the f-sum rule content is established-literature
  level [SH], not re-derived; the frequency-grid, broadening and
  tetrahedron machinery of the optical drivers was not studied at body
  level this pass (the first pass's sampled ranges stand).
- **Implementation reading was structural.** QE's `paw_onecenter.f90`
  (2806 lines), the full `linear_response_NMR.F`, DFTK's full solver chain
  and ABINIT's PAW response internals were not read at body level; no
  reference code was built or executed, and no numerical experiment ran.
  Every "published number" above (GIPAW ppm agreements, XANES supercell
  convergence, DFPT/finite-field agreement) is quoted from the sources'
  own validations, not reproduced.
- **The handshake in §7 is a draft** to be validated against the design's
  actual driver/session representation; nothing in this report is design
  approval. The test list (§8) is a set of red-demonstration *designs*,
  not executed checks.
- **VASP-internal deep pass remains a separate trigger** (§9.9), the same
  pattern the forces-stress expedition recorded for bucket 8.

A useful partial pass with explicit triggers; the metallic core, the
polarization/finite-field story and the GIPAW construction are now
re-grounded at first-hand depth, the reconstruction obligations are mapped,
and the spectroscopy observables are established at survey depth with their
oracle structure named.

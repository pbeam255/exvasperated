# Deep expedition: electrostatics and boundaries

Bead `exv-8lk.4`, VASP bucket 4. 2026-11-29. This is the focused scientific
re-grounding for the electrostatics/boundary subsystem before its detailed
design. It is a research pass: no product code was written, no reference code
was built or run, and no tracked file other than this report was modified
(acquisitions went to the git-ignored `papers/exvasperated/electrostatics/`,
reference trees were extracted only into a temporary directory). Findings are
in my own words; source locations are given instead of quotations.

## 1. Scope and reading record

Background read in order: `INERTIA.md` (project direction, scientific-routines
and quarantine rules), `docs/research/reference-campaign/ground-state.md`
(bucket-4 section — the campaign itself recorded bucket 4 as nearly empty, see
§2), `docs/research/reference-campaign/computation.md` (numerical-machinery
overlap), `docs/research/first-pass/electrostatics.md` (the VASP source first
pass this expedition deepens), and the PAW expedition
`docs/research/expeditions/atomic-data-paw.md` §2.4 and §6 (compensation
density, multipole condition, sphere-boundary behavior — this report owns the
electrostatic side of that story).

Papers deep-read (new acquisitions in
`papers/exvasperated/electrostatics/`, text extracts in the temp workspace):

- **ib-cutoff** — Ismail-Beigi, arXiv:cond-mat/0603448 = PRB 73, 233103 (2006):
  real-space truncation of the Coulomb interaction in all three directions
  (sphere), in one confined direction (slab, with the `L_z/2` special choice),
  and in two confined directions (wire, Wigner–Seitz confinement); treatment of
  the residual divergences and of `W_00(q)` in excited-state use. Text was
  already on disk (`papers/exvasperated/ground-state/coulomb.txt`).
- **rozzi-2006** — Rozzi, Varsano, Marini, Gross, Rubio, PRB 73, 205119:
  reciprocal-space analytic cutoffs for 0D/1D/2D-periodic systems, the
  divergence-cancellation mechanism via charge neutrality, the reference table
  of cutoff functions and their `G = 0` limits, supercell-size factors.
- **rozzi-2009** — Castro, Räsänen, Rozzi, arXiv:0903.0707: the same scheme in
  a two-dimensional space (2D/0D and 2D/1D), with an explicit proof that the
  divergent term can be dropped under charge neutrality.
- **sohier-2015** — Sohier, Calandra, Mauri, PRB 91, 165428: 2D cutoff of the
  form `1 − e^{−|q∥|l_z}cos(G_z l_z)`, interlayer-distance inequalities
  `d < l_z < c − d`, and the 2D screening/dielectric definition.
- **sohier-2017** — Sohier, Calandra, Mauri, PRB 96, 075448: full 2D-FET
  framework — cutoff Coulomb in energy, forces, stresses, phonons, EPC; the
  2D Ewald splitting with two independent SR/LR parameters; Appendix C
  (SR/LR separations) and Appendix D (treatment of the `G = 0` singularity,
  including why `v̄c(G = 0) = 0` is equivalent to using the `−2πe²l_z²` limit).
- **sundararaman-arias-2013** — Sundararaman, Arias, arXiv:1302.6204 (companion
  of PRB 87, 165122): Wigner–Seitz truncation as the asymptotically ideal
  regularization; real-space analysis of k-point convergence; the general
  construction of truncated plane-wave kernels in 1, 2 or 3 lattice directions.
- **stengel-2009** — Stengel, Spaldin, Vanderbilt, arXiv:0806.0844 (Nature
  Physics 5, 304): electric displacement as the fundamental variable; the
  constrained-`D` functional, its fixed-`E` and partially transformed forms,
  the Maxwell and "augmented" stress terms, LO–TO consequences.
- **kumagai-oba-2014** — Kumagai, Oba, PRB 89, 195205: extended FNV charged-
  defect correction; atomic-site potential marker; anisotropic point-charge
  model; the finding that the conventional potential alignment is (mostly)
  contained in the image-charge correction.

Skimmed with specific questions: the quarantined implementation trees were
extracted to `/private/var/folders/.../T/opencode/exv-8lk-4/` (NOT the repo)
and read at the level of electrostatics machinery:

- **QE** (`q-e-61569eb4…/`): `PW/src/ewald.f90` (Ewald energy, automatic `α`
  selection, `G=0` and self constants, Martyna–Tuckerman hook), `Modules/
  rgen.f90` (real-space shell generation with minimum-image dtau),
  `PW/src/struct_fact.f90` (unnormalized structure factors),
  `PW/src/v_of_rho.f90` (`v_h`: periodic Hartree kernel `4πe²/G²`, `G=0`
  dropped, `gstart` convention, gamma-only factor, ESM/2D-cutoff dispatch),
  `PW/src/Coul_cut_2D.f90` (Sohier 2D cutoff: factor, long-range local
  potential, Hartree, Ewald, forces, four stress routines),
  `PW/src/ewald_dipole.f90` (Ewald field of dipoles),
  `Modules/makov_payne.f90` + `Modules/compute_dipole.f90` (Makov–Payne and
  dipole/quadrupole diagnostics, Madelung constants, vacuum level),
  `PW/src/extfield.f90`, `add_efield.f90`, `add_gatefield.f90`,
  `compute_dip.f90`, `mix_rho.f90` (sawtooth field, dipole correction, gate
  charged plate, dipole as a mixing variable), `PW/src/esm*.f90` (ESM
  boundary-condition solvers bc1–bc4, ESM Ewald, forces, stresses),
  `PW/src/martyna_tuckerman.f90` (MT smooth Coulomb, Ewald/loc corrections).
- **ABINIT** (`abinit-edbeb660…/`): `src/62_poisson/m_vcoul.F90`,
  `m_barevcoul.F90`, `m_cutoff_sphere.F90`, `m_cutoff_slab.F90`,
  `m_cutoff_cylinder.F90` (Ismail-Beigi-style truncations plus erf/erfc modes
  via `icutcoul` 0/1/2/3/4/5/22/55), `src/54_spacepar/m_spacepar.F90`
  (`hartre` ground-state kernel with `termcutoff`, unbalanced-mode zeroing,
  plus `hartrestr`/`hartredq` derivative routines),
  `src/41_geometry/m_gtermcutoff.F90` (cutoff modes list),
  `src/41_geometry/m_ewald.F90` (Ewald energy and `ewald2` stress),
  `src/62_poisson/m_jellium.F90` (explicit jellium background),
  `src/54_spacepar/m_multipoles.F90` (grid multipoles, origin handling).
- **GPAW** (`gpaw-2c0c7357…/`): `gpaw/poisson.py` (base solver with charged-
  cell branches: homogeneous background, `madelung` correction from
  `gpaw/utilities/ewald.py`, Gaussian-monopole removal for non-periodic
  charged cells, moment removal, metallic-electrode mirror method),
  `gpaw/dipole_correction.py` (erf-shaped dipole-compensating charge +
  potential subtraction, sawtooth for the plane-wave solver),
  `gpaw/new/pw/poisson.py` (charged PW solver with Gaussian compensation and
  explicit energy corrections; `DipoleLayerPWPoissonSolver`),
  `gpaw/utilities/ewald.py` (didactic Ewald class and `madelung`).
- **DFTK** (`DFTK.jl-5a94a140…/`): `src/terms/ewald.jl` (energy+forces Ewald
  with auto `η`, conservative cutoff bounds, phonon `q≠0` generalization and
  dynmat pieces), `src/coulomb.jl` (kernel types: `Coulomb`,
  `ShortRangeCoulomb`, `LongRangeCoulomb`, `SphericallyTruncatedCoulomb`
  (Spencer–Alavi), `WignerSeitzTruncatedCoulomb` (Sundararaman–Arias); singularity
  regularizations: `ProbeCharge` (Gygi–Baldereschi), `ReplaceSingularity`,
  `VoxelAveraged`), `src/terms/hartree.jl` (periodic Green's function
  convention, zero DC), `src/postprocess/stresses.jl` (stress by AD of the
  Hellmann–Feynman energy with fixed ψ).

VASP public documentation consulted (interface tokens only):
`vasp.at` wiki pages `IDIPOL`, `LDIPOL`, `EFIELD`, `LMONO`, `DIPOL`,
`Electrostatic corrections`, `Dipole corrections for defects in solids`
(observations in §7).

One arithmetic re-derivation was checked numerically with small throwaway
scripts in the temp workspace (`ewald_check2.py`, `csccl_check.py`,
`qe_ewald_sweep.py`, `debug_gsum.py`): they verify my own Ewald algebra
against analytic θ-function identities and the known CsCl Madelung constant;
they run no reference code. Two of my first drafts of the algebra were wrong
and were corrected by these checks — the failure modes are recorded in §8
because they are exactly the class of error a future implementation must be
tested against.

## 2. True scope map of the subsystem

The reference campaign recorded bucket 4 as essentially empty (only the
Ismail-Beigi truncation paper). Reading the first-pass report and the
independent implementations shows the true scope is much larger. What belongs
to this subsystem:

1. **Periodic Coulomb machinery**: Ewald sums (ionic point charges), the
   periodic Hartree solve (reciprocal-space `4π/G²` with a defined `G=0`
   rule), the compensating background convention, and the singularity
   regularization at `G+q=0` for k-point sums (auxiliary-function /
   Gygi–Baldereschi probe charge; relevant beyond GW — DFTK applies it to
   Hartree–Fock, DFTK comment: "default value well-tested in VASP").
2. **Boundary kernels**: real-space truncations for 0D/1D/2D confinement
   (sphere/cylinder/slab/Wigner–Seitz/soft-slab families), their `G=0`
   limits, their propagation into ionic potentials, Hartree, Ewald, forces
   and stresses.
3. **Multipole/shape corrections**: dipole (and quadrupole) corrections for
   slabs and molecules; monopole corrections for charged cells; Makov–Payne
   and FNV-family charged-defect corrections; the local-potential alignment
   step.
4. **Applied fields**: sawtooth representations, gate/charged-plate models,
   constrained-`D` finite fields, and the polarization connection (survey
   level here; depth belongs to the response expedition, bucket 10).
5. **Environmental models**: ESM-type semi-infinite boundary solvers;
   implicit-solvent interfaces (survey only).
6. **Charge assembly interfaces**: the density arriving from bucket 3/7
   (smooth + augmentation + core) and what the Hartree solve may assume
   about it.

What does **not** belong here (boundary adjudication):

- **FFT machinery, grid mappings, parallel distributions** (bucket 1 and the
  computation campaign). The electrostatics solve consumes transforms; their
  normalization contracts belong to the FFT study. However the *zero-mode
  extraction* of the density (`charge.F` per first pass) is shared: the
  electrostatic meaning of `ρ(G=0)` must be defined jointly.
- **PAW augmentation itself** (bucket 3): the compensation density and
  multipole condition are dataset constructs; here we own only their
  electrostatic consumption (§5.2).
- **Berry-phase polarization and dielectric response** (bucket 10): the
  finite-field formalism touches polarization; this report records the
  connection, not the response theory.
- **XC double-counting corrections** (bucket 5) and **stress assembly**
  (bucket 8): this report states what each boundary regime demands of the
  ionic/electrostatic stress terms, not the full stress theorem.
- **Nonlocal/exchange singularity** (bucket 6): same `G+q=0` regularization
  mathematics, different operator; the treatment should be shared as a
  kernel-regularization component, not duplicated.

The VASP `electrostatics` partition files map onto this as expected
(`pot_electrostat.F`, `coulomb_cutoff.F[,_gradients]`, `ebs.F`, `dipol.F`,
`extfield/bext/scpc`, `solvation.F` placeholder) — the first pass already
locates them; no new file assignments are proposed here.

## 3. Established mathematics

### 3.1 Conditional convergence and the Ewald splitting

For a periodic array, the Coulomb energy of point charges,

  E ∝ Σ_{R} Σ_{ij} Z_i Z_j / |τ_i − τ_j + R|,

converges only conditionally: terms decay as 1/R and the value depends on the
order (shape) of summation. The Poisson-potential statement (rozzi-2006,
its §II) is the cleanest classification: for a neutral cell without dipole the
potential sum is defined up to a constant; with a dipole the potential diverges
while the field sum converges conditionally; with a net charge the energy
diverges outright (the array contains infinite charge) and the physics is
ill-posed until a neutralizing background is introduced.

Ewald's splitting writes, with a free parameter η > 0,

  1/r = erf(ηr)/r + erfc(ηr)/r.

The erfc part is short-ranged in real space; the erf part is smooth with
Fourier transform 4π e^{−G²/4η²}/G². For a cell of charge Q = ΣZ_i with a
uniform compensating background −Q/Ω, the Ewald energy per cell is

  E = ½ Σ'_{ij,R} Z_iZ_j erfc(ηr_ijR)/r_ijR          (real space, self excluded)
    + (2π/Ω) Σ_{G≠0} |ŝ(G)|² e^{−G²/4η²} / G²        (reciprocal)
    − (η/√π) Σ_i Z_i²                                (erf self correction)
    − π Q² / (2 Ω η²)                                (background erfc pieces)
    + E_surf                                         (G→0 dipole surface term, §3.2)

with ŝ(G) = Σ_i Z_i e^{iG·τ_i} (structure factor, unnormalized — the QE
convention, `PW/src/struct_fact.f90`). Provenance and verification of this
exact form:

- The η-independence is an exact statement. Using the 3D θ-function identity
  Σ_{R∈Z³} e^{−η²R²} = (π/η²)^{3/2} Σ_{m∈Z³} e^{−π²m²/η²}, one shows
  d/dη [E_r + E_g] = 1/√π − π/η³, which is exactly cancelled by the two
  η-dependent constants above. I verified this analytically and numerically:
  for the simple-cubic one-ion-per-cell lattice (Ω=1, Q=1) the combination is
  constant (−1.41864874 e²/a) for η ∈ {0.6, 0.8, 1.0, 1.25, 1.5, 2.0} to 8
  digits, while omitting either constant produces a linear drift in η.
  Any implementation that is not η-invariant has a bookkeeping error — this
  is a teeth-test template (§9, test 1).
- The form reproduces the known CsCl Madelung constant: with +1/−1 at
  (0,0,0)/(½,½,½) of a cubic cell, my evaluation gives E_pair → M = 1.762675
  (literature 1.762677, residual is my real-space cutoff truncation).
- The QE assembly is algebraically identical to the form above after
  unraveling its conventions: `ewald.f90` computes `0.5·e2·(ewaldg + ewaldr)`
  where `ewaldr` is the ordered (double-counted) erfc sum, and `ewaldg`
  contains `−Q²/(4α)` plus the G-sum multiplied by `2·tpi/Ω` (with QE's
  `tpi = 2π`, i.e. a 4π/Ω factor), plus a per-ion `−Z²·√(8α/tpi)` self term;
  the outer ½ halves everything, so the effective reciprocal prefactor is
  2π/Ω and the effective self term is −√(α/π)·ΣZ² with η² = α — exactly the
  standard form. Both checks (α-sweep invariance, CsCl) confirm it. The trap
  that cost me two wrong derivations is recorded in §8.
- The `α` choice is a numerical control, not physics: QE selects it by
  requiring an erfc-tail upper bound on the G-sum error to fall below 1e−7
  (`ewald.f90`, bound `2·charge²·√(2α/π)·erfc(√(tpiba²·gcutm/4α))`), with
  real-space radius `rmax = 4/√α/alat` (erfc(4) ≈ 2e−8). DFTK picks `η` from
  a lattice-norm formula biased toward the reciprocal sum
  (`src/terms/ewald.jl`, `default_η`) and derives integer summation bounds
  from conservative exp/erfc cutoffs. GPAW's utility class uses fixed
  neighbor counts (`Ng=[9,9,9]`, `Nl=[3,3,3]`) — didactic, not production
  (`gpaw/utilities/ewald.py`).

**Forces and stress.** Forces follow from ∂E/∂τ_i: the erfc derivative in
real space plus a reciprocal term from ∂ŝ/∂τ (bringing down −iG factors).
QE keeps them in `PW/src/force_ew.f90` (not read in detail this pass).
Stress requires additionally the Ω, G and cutoff-radius responses; ABINIT
separates it into `ewald2` (`src/41_geometry/m_ewald.F90`, with explicit
real/reciprocal/constant strain contributions). Sohier 2017 (its Eqs. 65–69
and App. A) shows the 2D-cutoff case: the strain derivative of the cutoff
factor β(G) enters every long-range stress contribution, i.e. **the cutoff
geometry is part of the stress operator** — a truncated kernel with the
strain derivative of the untruncated kernel is silently inconsistent.

A structural hazard, confirmed in three codes: **the Ewald parameter is
often a function of the cell** (QE chooses α from `gcutm` and charge; DFTK
computes η from the lattice at term construction; GPAW's `madelung` helper
normalizes G by the longest lattice vector). If α = α(ε) under strain and
the energy expression is differentiated at fixed α, force/stress consistency
is lost at O(∂α/∂ε · ∂E/∂α), which is exponentially small only if α was
well-chosen. The safe convention is to treat α as an explicit input with a
default selection rule, and to document that changing it changes the
truncation error, not the converged energy.

### 3.2 The origin problem: `G=0`/`G+q=0` and what it fixes

The reciprocal Coulomb kernel 4π/G² is singular at G = 0. What is chosen
there is not merely a potential gauge:

- **For the potential**, v(G=0) is the additive constant (static gauge) —
  any value is legitimate as long as the potential's consumer is consistent
  (rozzi-2006 §II, "the value at G=0 … can be chosen to be any number").
- **For the energy**, the G=0 contribution is the electrostatic
  boundary condition of the infinite array. For a neutral cell it is
  harmless (0·0 by neutrality, given the background convention); for a
  dipolar cell the G→0 limit is direction-dependent — (2π/Ω)|ĝ·d|² class —
  and choosing 0 is the "tin-foil" (E = 0) boundary condition. Different
  summation shapes give different energies for the same cell; this is the
  classical surface-term story (rozzi-2006 §II cites the multipole-correction
  and particle-mesh families and leaves the review to the originals; the
  de Leeuw–Perram–Smith boundary-condition series is an access gap, §6).
- **For k-point sums** (exchange, response kernels), the singularity at
  q → 0 is integrable but discretization-sensitive: dropping it costs
  O(N_k^{−1/3}) convergence; the auxiliary-function methods (Gygi–Baldereschi
  and successors) replace the q≈0 contribution by a BZ average of the kernel
  against a smooth probe charge, recovering N_k^{−1} (sundararaman-arias §II).
  DFTK implements this as `ProbeCharge` with α = π²/Ecut ("well-tested in
  VASP" per its comment), `ReplaceSingularity`, and `VoxelAveraged`
  (`src/coulomb.jl`).

Concrete `G=0` values in the boundary-kernel families (rozzi-2006 Table I is
the reference summary; ABINIT `m_cutoff_sphere.F90` header states the same
rule; Sohier 2017 App. D derives the 2D case):

| regime | kernel (G≠0) | G=0 limit | note |
| --- | --- | --- | --- |
| 3D periodic, neutral | 4π/G² | dropped (= background convention) | tin-foil |
| 0D sphere, radius R | 4π/G²(1−cos GR) | +2πR² | finite, sign + |
| 2D slab (IB/Rozzi), R = L_z/2 | 4π/G²(1−e^{−G∥R}cos G_z R) | −2πR² | sign −; divergence restricted to the G∥=0, G_z=0 point via the cos G_z R = 0 property |
| 2D soft slab (Sohier), l_z | same family | −2πe²l_z² (limit), 0 (implemented) | Sohier 2017 App. D proves the two choices give identical potentials and energies once the αZ-type constant is handled |
| 1D cylinder (IB) | 4π/G²(1+G⊥RJ₁K₀ − G_xRJ₀K₁) | divergent on the G_x=0 plane | needs neutrality cancellation or finite-length quadrature (rozzi-2006 Eq. 25) |

The sign flip between the 0D (+2πR²) and 2D (−2πR²) origins is exactly the
"different sign" the VASP first pass observed between the sampled spherical
and slab kernels (`coulomb_cutoff.F` 151–259) — it is physics (the
asymptotic behavior of the truncated kernel), not a discrepancy. Reusing one
regime's origin rule in another regime changes the model.

The divergence-cancellation mechanism (rozzi-2006 §IV; rozzi-2009 §II) is the
second pillar: the cutoff functions for 1D/2D confinement still diverge on
sub-manifolds (the G_x = 0 plane for the wire). The cancellation works because
the *same* divergent term multiplies both the ionic and the electronic
structure factors, and charge neutrality annihilates the coefficient — but
only if (i) the cutoff is applied to both ionic and Hartree potentials
identically, (ii) the h-dependent divergence is isolated identically on both
sides, and (iii) short-range parts are re-added consistently. Rozzi's
supercell-size factors (LC = (1+√3)L, (1+√2)L, 2L for 0D/1D/2D) exist because
the truncated region must not let real-cell densities interact with ghost
images; QE's `Coul_cut_2D.f90` instead follows Sohier and fixes
`l_z = ½·at(3,3)·alat` with a warning that the material must lie in the x-y
plane. Both constraints (density extent vs cutoff extent) are physical
admissibility conditions a user-facing implementation must check, not silent
defaults.

### 3.3 Cancellations: ionic, electronic, compensation

The total energy is only meaningful as a sum; individual pieces carry
infinite or gauge-dependent parts. The cancellation structure that must hold
in an implementation:

1. **Hartree/external/Ewald at G=0.** With the background convention, the
   G=0 Hartree term is dropped and the Ewald background constant appears
   explicitly. QE drops v(G=0) (`v_of_rho.f90`, comment "V(G=0)=0") and
   computes `charge = Ω·Re ρ(G=0)` for diagnostics and Makov–Payne use; the
   ionic local potential's G=0 piece and the Ewald constant must then
   correspond. Any refactor that keeps one half of this pair silent breaks
   the energy by O(Q²).
2. **Band-energy double counting.** The Hartree contribution to the total
   energy is not the band sum's Hartree content; codes add a correction
   (VASP: the −½ contraction helper the first pass found in
   `pot_electrostat.F` 187–218). The standard identity: with E_band =
   Σf⟨ψ|T+v_ext+v_H+v_xc|ψ⟩, one subtracts E_H (so that the physical
   E_H = ½∫ρv_H is counted once). The first pass's "minus one half" is this
   subtraction, expressed through the stored correction; the sign depends on
   what the band sum already contains. This belongs to the joint
   energy-derivation return (with buckets 5 and 7), but the electrostatic
   side of the ledger is fixed here: E_H = ½∫ρv_H always, and every "extra"
   printed electrostatic line must be re-expressed against it.
3. **PAW compensation (electrostatic side).** From the PAW expedition §2.4:
   the smooth density plus compensation charges n̂(r) = Σ Q̃ g_l must
   reproduce the multipoles of the true (pseudo-nucleus + valence) charge so
   that **the smooth Hartree potential is exact outside every augmentation
   sphere** (gpaw-paw Eqs. 10–16; paw-review Eq. 30). The electrostatic
   consequences this expedition owns:
   - The smooth Hartree solve is then a *global* solve for a charge whose
     sphere-interior errors are compensated by the one-center terms; the
     cancellation between ∫ n̂ v_H[n̂-containing smooth density] pieces and
     the radial one-center Hartree corrections is pointwise exact outside
     spheres and approximate only inside them, where the radial grid carries
     the exact part. Where the multipole condition is only satisfied to
     finite l (truncated partial-wave moments), the residual is a sphere-
     boundary leakage of order (r/rc)^{l+1} — the same class as the 2010/2019
     rc-boundary failures (PAW report §3), which manifest first in forces.
   - The smooth vs one-center electrostatic cancellation is *conditional*
     on the same smoothness property as the XC cancellation the PAW report
     identified: if the compensation shape function is rough at rc, the
     Fourier and radial representations of "the same" integral differ
     numerically and the cancellation degrades. Electrostatically this
     appears as energy oscillations under atom motion and stress noise —
     the discriminating tests in §9 (multipole continuity across rc) target
     it.
   - USPP-style structure factors: the augmentation/ionic Fourier content
     enters the Ewald sum through the same structure-factor machinery; the
     core/valence split (ZVAL) decides what the Ewald sum must count versus
     what the compensation carries. A charged-valence dataset consumed
     without matching background/cancellation conventions produces silently
     wrong energies (dataset-consumer matching, PAW report §8, electrostatic
     row).
4. **Gauge/constant chains.** Because each potential is defined up to a
   constant, a consumer must never integrate a stored potential against a
   density without knowing which convention produced it. The VASP first
   pass's warning (`charge.F` zero-mode extraction; "an integral over the
   raw array without those conventions can be wrong even when all its
   values are plausible") generalizes: every electrostatic array must carry
   its G=0 convention and its energy offset convention as data, not as
   implicit knowledge.

### 3.4 Boundary regimes and their derivative consistency

**3D periodic (bulk).** Standard Ewald + periodic Hartree. Forces
(Hellmann–Feynman on a converged density) and stress (Nielsen–Martin
derivative at fixed basis) are well-defined; the stress includes the
electrostatic pieces above plus the α(ε) caveat. The 3D Ewald kernel is the
only regime where the Ewald and the plane-wave Hartree solve share one
consistent Green's function (the periodic Laplacian Green's function with
zero mean — DFTK's `hartree.jl` docstring states exactly this contract).

**2D (slabs, surfaces).** Options, in increasing invasiveness:
- *Large vacuum + dipole correction*: keep the 3D kernel; add a potential
  step (sawtooth in the non-periodic direction) that cancels the field of
  periodic dipole images, with the matching energy and force corrections
  (Neugebauer–Scheffler-class; VASP `LDIPOL/IDIPOL/DIPOL`; QE
  `add_efield.f90` computes the energy correction
  −e²(e_amp − dip/2)·dip·Ω/4π and ionic forces e²(e_amp − dip)·Z·b̂;
  GPAW `dipole_correction.py` adds an erf-shaped compensating charge, solves
  neutral, subtracts the erf potential and the 2π·dip·L/Ω shift, and adds
  2π·dip²/Ω to the energy; the dipole itself is carried as a mixing variable
  in QE `mix_rho.f90` — the SCF treats the potential shift as a self-consistent
  degree of freedom). Bengtsson's dipole-quadrupole extension and
  Neugebauer–Scheffler are the primary references; both remain paywalled
  (§6), but the VASP wiki documents the scheme's usage surface and
  limitations (§7).
- *Coulomb cutoff (kernel replacement)*: Ismail-Beigi/rozzi/sohier families.
  Cleanest scientifically (no ghost images at all), but it must propagate
  into every derivative: forces (`cutoff_force_*`, `esm_force_*`), stresses
  (`cutoff_stres_*` — QE implements four of them; Sohier 2017 Eqs. 65–69 give
  the strain-derivative of the cutoff factor), response (Sohier 2015/2017
  DFPT), and the k-space singularity treatment of any screened interaction.
  ABINIT propagates the same `termcutoff` factor through Hartree, ionic
  pseudopotential and Ewald simultaneously (`m_gtermcutoff.F90` header:
  "Apply a cut-off term to the 1/G²-like terms … Ewald, NC-PSP, Hartree") —
  this shared-factor discipline is the correct architecture; VASP's
  first-pass observation that its sampled setup implements only isolated and
  slab cases (no wire kernel despite a broad validity range) is consistent
  with wire truncation being genuinely harder.
- *ESM*: the slab is sandwiched between semi-infinite media with analytic
  boundary conditions (vacuum / ideal metal / dielectric), solved per
  in-plane G∥ by a 1D FFT along z plus a boundary-condition solve (QE
  `esm_hartree_mod.f90`: bc1 vacuum both sides, bc2 metal, bc3 dielectric,
  bc4 biased metal; `esm_ewald_mod.f90` for the ionic array; force and
  stress modules present). ESM supports charged systems for bc2/bc3 (QE
  rejects charge only for bc1, `esm_common_mod.f90 esm_check`) and replaces
  dipole corrections by physical electrodes (module header). Cell-shape and
  k-point restrictions are checked at init (orthogonality of z to the other
  vectors, k_z = 0), and vc-relax is restricted (`esm_check`).
- *Laue-type 2D Ewald* representations exist in QE (`Modules/lauefft.f90`
  family) for slab-adapted sums; not traced in detail this pass.

Force/stress consistency in 2D: with kernel truncation, the out-of-plane
stress is meaningless as a 3D pressure (the system has a free direction);
codes either restrict to planar stress (Sohier 2017 §D "planar stress for
neutral materials") or supply the full tensor with the cutoff derivatives
included. A 2D regime that reports a zz stress without the cutoff-factor
strain derivative is internally inconsistent — test in §9. QE's Ewald slab
routine lacking a stress argument (first pass, `ebs.F` 1143–1197) is the
same observation: the low-D stress story is genuinely incomplete in places.

**1D (wires) and 0D (molecules).** Truncation families exist (IB wire with
Wigner–Seitz in-plane confinement; rozzi 1D cylinder with the neutrality
cancellation; spherical 0D with the finite 2πR² origin). VASP does not
implement wire corrections (wiki: "Wires: Not implemented"); QE has no
wire path in its sampled Coulomb machinery (first pass). The wire origin
plane (G_x = 0) needs either the finite-cylinder quadrature (rozzi-2006
Eq. 25; convergence study in h mandatory) or the Wigner–Seitz trick
(sundararaman-arias general construction). For 0D, charged molecules are
handled by explicit compensation + corrections (§3.5).

**Mixed/charged boundary conditions.** GPAW refuses charged systems with
mixed periodic/zero BCs except through its metallic-electrode mirror method
(`poisson.py`: `metallic_electrodes = 'single'/'both'`), a reminder that
"which boundary conditions are admissible for a net charge" is a physical
statement each regime must make explicitly, not a numerical fallback.

### 3.5 Charged cells

A net charge in 3D PBC makes the energy diverge: the array contains infinite
charge. Every workable scheme adds a neutralizing device and then corrects
for it. The families, with their assumptions:

- **Homogeneous background (jellium).** The default implicit device: G=0
  dropped, background interaction absent from the energy. ABINIT makes it
  explicit and optional (`m_jellium.F90`: local ionic potential of a
  jellium background or a jellium slab); GPAW subtracts the background from
  the density before solving and adds an optional Madelung constant times
  the charge (`poisson.py`, `madelung(cell)` evaluated from its own Ewald
  class). The VASP wiki states the same status: `LMONO` corrects
  "the interaction of a charged molecule with a homogeneous background",
  printed, not applied.
- **Makov–Payne multipole corrections.** For an approximately spherical
  charge distribution in a cubic cell: E ∝ −α_M Q²/(2εL) + (2π/3ε)(Q·Θ − d²)/L³
  (form as implemented in `Modules/makov_payne.f90`; Madelung constants for
  simple cubic/fcc/bcc hard-coded; the code refuses non-cubic ibrav for the
  full correction and applies it as a *printed* diagnostic). Two recorded
  errata-level facts: the QE code comments state Makov–Payne PRB 51, 4014
  Eq. 15 carries a wrong sign for the quadrupole term (their implementation
  corrects it); the VASP wiki states VASP's quadrupole corrections are only
  correct for cubic supercells and that for excess-electron charged systems
  the recommended practice is extrapolating the 1/L-corrected energy against
  1/L³ by hand. Both are documented-behavior facts a reimplementation must
  reproduce or explicitly supersede.
- **Leslie–Gillan / FNV defect corrections.** For a localized defect charge
  in a dielectric medium: image-charge energy + potential alignment.
  Kumagai–Oba 2014 (acquired) restates and extends FNV: defect charge
  modeled as a point/Gaussian charge screened by the macroscopic (possibly
  anisotropic) dielectric tensor; correction = model Madelung energy in the
  periodic supercell minus the same model in open boundary conditions, plus
  an alignment of the defect-induced potential difference against the model
  potential sampled at "safe" atomic sites outside a Wigner–Seitz-contact
  sphere; their notable results are that (i) the alignment-like term already
  contains the conventional potential-alignment correction (which is
  therefore mostly redundant), and (ii) the anisotropic screening matters
  strongly for layered/low-symmetry materials where the isotropic model can
  be off by large fractions of an eV. Assumptions: defect charge localized
  and encased; screening describable by ε(∞)-class macroscopic tensor;
  perturbation small away from the defect. Known failure: delocalized
  carriers (shallow/defect-state misassignment) make the extracted moments
  meaningless — VASP's wiki says the same in its own terms ("the correction
  formulas are not valid for overlapping charges").
- **Martyna–Tuckerman decoupling.** A smooth (erf-split) Coulomb that makes
  the cell electrostatically finite, with matching correction terms; QE
  carries it as an option of its Ewald (`wg_corr_ewald`, `wg_corr_h`,
  `wg_corr_loc`, citing JCP 110, 2810 Eqs. 4.1/4.3). This is the cleanest
  "charged molecule in a box" treatment among the surveyed codes, at the
  price of a modified long-range interaction everywhere.
- **Gaussian compensation with explicit energy terms.** GPAW's new charged
  PW solver: add a Gaussian of charge Q at the cell center, solve the
  neutral system, subtract the Gaussian's potential, and correct the energy
  by −∫φ_gauss·ρ − Q²·η/√(2π) — the last term being exactly the isolated
  Gaussian self-energy for splitting parameter η² (a value I derived
  independently this pass and which agrees with GPAW's code), with the
  1/r asymptotic behavior of the potential then re-added. This is the
  explicit-undefined-state-handled end of the spectrum: the compensation
  charge is data, its energy terms are itemized, and nothing is silently
  regularized.

**The project-rule reading.** The differences between codes are not merely
numerical: they are different answers to "what system is being computed".
A silent homogeneous background is a *model choice* (an infinite array with
uniform compensating charge); a Gaussian compensation is a different model;
ESM is a third. Per the project's rules (explicit declared physics, no
silent smoothing), our design should make the neutralization device and the
correction scheme explicit, typed inputs of the calculation — with each
combination's admissibility (e.g. background + truncated kernel; background
+ ESM; correction scheme + non-cubic cell) enforced at composition, and
with corrections that are only *diagnostics* (Makov–Payne in QE, LMONO in
VASP) clearly marked as not entering the energy.

### 3.6 Applied fields

Two meanings of "a field is applied", both established:

- **Sawtooth potential (closed-circuit, fixed E in a slab).** The field is a
  potential added to the Hamiltonian: a linear ramp in the non-periodic
  direction, made periodic by a reset (saw) within the vacuum; energy and
  force corrections are added by hand (QE `add_efield.f90`: energy
  −e²(e_amp − dip/2)·dip·Ω/4π with the self-consistent dipole; forces from
  the field acting on ionic charges; VASP `EFIELD` + `IDIPOL/LDIPOL`,
  with the wiki's explicit warning that VASP's field sign convention is
  opposite to the common one — electrons move along the field). The gate
  variant represents the compensating charge of a doped slab by a charged
  plate with its quadratic compensating potential (QE `add_gatefield.f90`,
  citing PRB 89, 245406; Sohier 2017 implements the same FET physics with
  cutoff Coulomb plus a *barrier* potential to keep electrons out of the
  ghost wells — a subtlety the plain sawtooth schemes do not have). The
  sawtooth approach breaks nothing in periodic DFT (the potential is a
  regular function of position) but its energy is the electric-enthalpy-like
  functional, and its derivatives must include the field terms and the
  field-dipole coupling consistently (QE ties `etotefield` into `v_of_rho`
  and subtracts the field contribution from the band energy via `deband` —
  the module header documents this exact bookkeeping).
- **Constrained-`D` / finite-field functionals (open-circuit).** Stengel,
  Spaldin and Vanderbilt (acquired preprint): treat the electric displacement
  D as the fundamental variable, with
  U(D, v) = E_KS(v) + (Ω/8π)[D − 4πP(v)]²,
  P the Berry-phase polarization. Minimizing at fixed D is equivalent to a
  fixed-E calculation with E = D − 4πP updated during SCF; the stress gains
  a Maxwell term (2E_µE_ν − δ_µνE²)/8π and — for USPP/PAW — an "augmented"
  Berry-phase-derivative term; the fixed-D force constants are the LO
  (longitudinal) ones, differing from fixed-E (TO) by 4π(Z·q̂)_α(Z·q̂)_β/(Ω q̂·ε∞·q̂)
  — the same object that appears as the non-analytic LO–TO term in phonons.
  A Legendre transformation connects the fixed-`d`, fixed-`ε̄` and mixed
  (two fixed V, one fixed Q) functionals, with the constant-pressure
  enthalpy U^π = min_η[U − πΩ] making field+strain compositions rigorous.
  Their Pulay-stress-sensitive check (potential step vs ∂U/∂d agreement at
  1e−6 Ha) is a ready-made discriminating test for any finite-field
  implementation (§9).
- **What "field" means for the components.** In every surveyed scheme the
  field enters (i) the Hamiltonian as a potential term, (ii) the energy
  functional with an explicit coupling term (−ΩE·P for fixed E; the U(D)
  quadratic for fixed D), and (iii) the boundary conditions of the
  electrostatic solve (the sawtooth's jump placement is a boundary-condition
  statement; ESM-bc4 is a biased electrode). Umari–Pasquarello's pulsed-field
  method (PRL 89, 157602; access-blocked, §6) is the third family seen from
  the literature side: a periodic δ-spike potential whose average field is
  finite. The Berry-phase connection (polarization P enters the fixed-D
  functional; E·P coupling) is recorded here at survey depth; the response
  expedition owns the polarization theory itself.

VASP's `bext.F` (magnetic B-field, first pass) is a different "field"
(Zeeman term on the spinor Hamiltonian's zero mode) and shares only the
zero-mode plumbing; keep the two field interfaces distinct in design.

### 3.7 Environmental models (survey only)

The surveyed trees show the interface shapes: QE's ESM (physical electrodes,
electrolyte-as-boundary), QE's RISM/3D-RISM and Laue modules (`do_3drism`,
`lauefft`), the Environ plugin hooks (`environ_api_stub`), and GPAW's
solvation subpackage (`gpaw/solvation/`: cavity, dielectric, SJM joint
interface with ESM-like charged electrodes) plus `poisson_extravacuum.py`
(vacuum thickness correction). The scientific content (cavity functionals,
dielectric models, linearized Poisson–Boltzmann families) was not studied;
what belongs to bucket 4 now is only the interface fact: environmental
solvers replace or augment the Poisson solve and therefore must compose with
the boundary-kernel and charged-cell decisions above (QE's first-pass
`scpc.F` observation — a self-consistent potential correction fed a periodic
Coulomb configuration while the surrounding calculation may use a truncated
kernel — is one concrete composition hazard). Deep study is deferred.

## 4. Convention disagreements and normalization traps

| Item | Variants seen | Consequence |
| --- | --- | --- |
| Structure-factor normalization | QE: unnormalized (Σ Z e^{−iGτ}); others fold 1/Ω into the kernel | every prefactor (2π/Ω vs 4π/Ω vs ½) shifts; verify by η-invariance, not by reading |
| Ewald prefactor halving | textbook (½ on real space, full 2π/Ω reciprocal); QE (½ on the assembled total with a 4π/Ω inner factor) | algebraically identical; visually contradictory; source of silent errors when mixing conventions between modules |
| `G=0` of Hartree | dropped with background (QE, VASP, DFTK); explicit background subtraction (GPAW, ABINIT jellium) | charged-cell energies differ by the background terms unless corrections match |
| Cutoff `G=0` value | +2πR² (0D), −2πR² / −2πe²l_z² (2D), quadrature (1D), 0 (implemented soft-slab) | regime mixing changes the model; Sohier App. D shows 0 is admissible for 2D only with the full constant bookkeeping |
| Stress definition | Sohier 2017 notes its stress differs from QE's by a sign; Nielsen–Martin convention in DFTK docstring | cross-code stress comparisons need a stated convention |
| Field sign | VASP `EFIELD` opposite to common convention (wiki warning) | parity-facing: token-compatible but semantically flagged |
| Dipole center | VASP `DIPOL` snapped to the nearest FFT grid point (wiki) | apparent dipoles from grid snap; documented VASP limitation |
| Makov–Payne validity | cubic cells only (QE errore; VASP wiki); quadrupole sign fix in Eq. 15 (QE comment) | non-cubic charged cells: only monopole term admissible |

## 5. Acquisition record

New acquisitions placed in `papers/exvasperated/electrostatics/` (created
this pass; cleaner than appending to `ground-state/` because the campaign's
bucket-4 shelf was nearly empty — this is the "say so" the task allows).
All are arXiv postprints; each carries the arXiv non-exclusive license and
the journal copyright; they are study copies, not redistribution copies.

| Item | URL / provenance | SHA-256 | Bytes | License/terms |
| --- | --- | --- | --- | --- |
| Sohier, Calandra, Mauri 2017 (PRB 96, 075448) | `https://arxiv.org/pdf/1705.04973` | `2a64d0291a511dc8e62300edd3d2f4491184aa233078bc03d68e021124c5156b` | 779,362 | arXiv license; APS copyright |
| Sohier, Calandra, Mauri 2015 (PRB 91, 165428) | `https://arxiv.org/pdf/1503.02530` | `7f92df8f29de8dafecbcfa2181759b2857d89e16251cc00d57a56a065b15d64b` | 244,780 | arXiv license; APS copyright |
| Rozzi et al. 2006 (PRB 73, 205119) | `https://arxiv.org/pdf/cond-mat/0601031` | `077971b433a891e2050ddb6a40cda6e68b13b9eaca7a66ce726df873ae9d83cd` | 385,414 | arXiv license; APS copyright |
| Castro, Räsänen, Rozzi 2009 (arXiv:0903.0707) | `https://arxiv.org/pdf/0903.0707` | `2951b71d9687a5727d39a976934b7d00a1c1a361ae363b2863f1c76ae0d59a3a` | 100,917 | arXiv license |
| Sundararaman, Arias 2013 (arXiv:1302.6204, companion of PRB 87, 165122) | `https://arxiv.org/pdf/1302.6204` | `d3e13cc3d99a8e4461a4d066b42c3cb267937c622f3d43269adf3794167523cf` | 598,719 | arXiv license; APS copyright |
| Stengel, Spaldin, Vanderbilt 2009 (arXiv:0806.0844 = Nat. Phys. 5, 304) | `https://arxiv.org/pdf/0806.0844` | `d5141b85d11677973120af02516e58510bd2c3e4b93bd29fa1b89677249d327f` | 237,986 | arXiv license |
| Kumagai, Oba 2014 (PRB 89, 195205) | `https://arxiv.org/pdf/1402.1226` | `143c98e989f8092fcd9ba05faed25f3debce9171113b0bf2a8a4e9309542d058` | 547,633 | arXiv license; APS copyright |

Provenance/JSON: `papers/exvasperated/electrostatics/acquisition.json`
(7 records, parsed and verified).

**Access blocks (recorded honestly; do not bypass):**

- **Makov–Payne, PRB 51, 4014 (1995)** — APS paywall; no arXiv era. The
  scheme, constants and the Eq.-15 quadrupole sign erratum are documented
  from QE's implementation comments and the VASP wiki; the original remains
  needed for a first-principles re-derivation.
- **Neugebauer–Scheffler, PRB 46, 16067 (1992)** and **Bengtsson, PRB 59,
  12301 (1999)** — paywalled; no open copy found. The dipole-correction
  mathematics is reconstructed from QE/GPAW implementations and the VASP
  wiki; original derivations (especially Bengtsson's quadrupole extension)
  still owed.
- **Leslie–Gillan, J. Phys. C 18, 973 (1985)** — paywalled.
- **Gygi–Baldereschi, PRB 34, 4405 (1986)** — paywalled; method understood
  from DFTK's `ProbeCharge` and sundararaman-arias §II.
- **Otani–Sugino ESM, PRB 73, 115407 (2006)** — paywalled; not on arXiv.
  ESM physics read from QE's module suite; the original's derivation of the
  bc1–bc4 boundary conditions is still owed.
- **Martyna–Tuckerman, JCP 110, 2810 (1999)** — paywalled; QE implements and
  cites its Eqs. 4.1/4.3.
- **Freysoldt, Neugebauer, Van de Walle: PRL 102, 016402 (2009), PRB 79,
  112101 (2009), and the Rev. Comput. Chem. 28, 142 (2014) review** — all
  paywalled; MPG PURE search unusable this pass. Kumagai–Oba (acquired)
  restates the FNV scheme; the originals are still the reference for the
  correction's derivation details.
- **Lany–Zunger PRB 78, 235104 (2008)** — paywalled.
- **Spencer–Alavi PRB 77, 193110 (2008)** — paywalled; DFTK cites it for
  `SphericallyTruncatedCoulomb`.
- **Sundararaman–Arias PRB 87, 165122 (2013) (journal version)** — paywalled;
  the arXiv companion (acquired) contains the same truncation construction.
- **de Leeuw, Perram, Smith, Proc. R. Soc. A 373 (1980) boundary-condition
  series** — royal society site behind a JS challenge; not acquired. This
  is the rigorous Ewald boundary-condition treatment the report currently
  lacks (§3.2 surface terms rest on secondary statements).
- **Ewald 1921 (Ann. Phys.) and a modern rigorous Ewald/PME treatment**
  (e.g. Essmann et al. JCP 103, 8577) — not acquired; searches did not find
  open copies. The Ewald algebra used here is my own derivation, verified
  numerically; a citable modern treatment is still owed for the report's
  bibliography.
- **Payne et al., RMP 64, 1045 (1992)** — attempted; APS behind a JS
  challenge.
- **Umari–Pasquarello PRL 89, 157602 (2002)** — paywalled, not on arXiv.
  (The task's "Umari–Possamini" is Umari & Pasquarello.)

## 6. Implementation and reconstruction hazards

Consolidated; each is a place where a correct-looking reconstruction silently
differs. Sources: first-pass electrostatics report plus this pass's reading.

1. **The ½/4π/Ω prefactor chain.** QE's assembly (`0.5·e2·(ewaldg+ewaldr)`
   with a `2·tpi/Ω` inner factor and doubled constants) equals the textbook
   form only when every piece is unraveled together. My own first two
   re-derivations were wrong (a `2·tpi` misread in my scratch script, and an
   erroneous "continuum approximation" for the embedded self term). Any
   translation of a code formula into our algebra must be validated by the
   η-invariance test and a Madelung-constant anchor, never by inspection.
2. **η/α as a function of the cell** (§3.1): stress consistency requires a
   policy (fixed α vs α(ε) with the derivative included).
3. **Origin rules are regime-specific** (§3.2, §4): a shared "origin handler"
   keyed by regime, each with its own limit value and admissibility check
   (density extent vs cutoff extent; material in the x-y plane for QE's 2D
   implementation), not a global default.
4. **Divergence cancellation is a two-sided contract**: the cutoff must
   apply identically to ionic and Hartree structure factors, and the
   short-range re-additions must match. ABINIT's single shared `termcutoff`
   factor is the discipline to copy; per-callsite ad-hoc factors are where
   the cancellations break.
5. **Cutoff derivatives belong to the kernel**: forces and stresses must use
   the truncated kernel's derivatives (including the β(G) strain derivative);
   using untruncated derivative formulas with truncated energies is a silent
   inconsistency (Sohier 2017 Eqs. 65–69 exist precisely for this).
6. **Low-D stress incompleteness is real**: QE's slab Ewald has no stress
   argument; VASP implements no wire corrections. Parity means reproducing
   *documented behavior*, including its gaps — and saying so in output
   (undefined vs zero, per project rules).
7. **Dipole correction as SCF degree of freedom**: the self-consistent dipole
   (QE mixing variable; VASP automatic center with history — `dipol.F`
   per first pass) makes continuation and mixing state part of the
   electrostatics contract; restarts must preserve or re-derive it
   explicitly.
8. **Charged-cell models are model choices** (§3.5): background type,
   correction family and their composition must be typed inputs; diagnostic
   corrections (QE Makov–Payne, VASP LMONO/IDIPOL-without-LDIPOL) must be
   distinguishable from energy-entering corrections. VASP's own wiki
   documents that for charged bulk defects the printed corrections are
   meaningless without the manual ε-scaling and quadrupole subtraction —
   a parity-compatible reimplementation can do better, but must not silently
   change printed numbers that downstream tools consume.
9. **Grid-snapped dipole centers** (VASP wiki) introduce apparent dipoles;
   our representation should carry the center in physical coordinates and
   state the grid relation explicitly.
10. **ESM admissibility checks** (cell orthogonality in z, k_z=0, charge
    restrictions per bc, vc-relax restrictions) are part of the method's
    definition; they belong in composition logic, not runtime surprises.
11. **gstart/zero-mode representation** (QE: `gstart==2` iff G=0 is in the
    stored list, gamma-only specific) — representation-dependent branches
    (self/background constants added only when G=0 is stored) must be
    re-derived from the algebra, not copied shape-for-shape.
12. **The energy sign of "corrections"**: the −½ Hartree correction helper
    (first pass) and the field-energy terms live on top of a band-energy sum
    whose content varies with the electronic-solution path; the full ledger
    derivation (with buckets 5/7/8) is still owed before printed components
    are compared across codes.

## 7. VASP public-documentation observations (parity-facing)

From the vasp.at wiki (GNU FDL; interface tokens and documented behavior —
allowed material):

- `IDIPOL` selects monopole/dipole/quadrupole corrections per direction (1–3)
  or all (4, molecules); corrections are computed as energy differences
  between the current supercell and the same multipoles with one lattice
  vector at infinity; `LDIPOL` additionally corrects the potential (slab
  only; orthorhombic requirement documented); `DIPOL` sets the center,
  snapped to the nearest FFT grid point; `LMONO` suppresses dipole output
  and prints the charged-cell monopole correction.
- Documented limitations (Electrostatic corrections page): wires not
  implemented; quadrupole corrections correct only for cubic cells; charged
  slab energies do not converge with vacuum (relative energies only with
  fixed vacuum); potential corrections orthorhombic-only; excess-electron
  systems need manual 1/L vs 1/L³ extrapolation.
- `Dipole corrections for defects in solids` documents a manual, multi-step
  procedure (ε=1 printed corrections that are "meaningless" as printed;
  quadrupole subtraction against a reference neutral cell; LDIPOL
  impossible for bulk defects) — i.e. VASP's own charged-defect correction
  story is a documented workaround rather than an automated scheme
  (consistent with the pre-FNV era of the implementation).
- `EFIELD` magnitude in eV/Å, applied along `IDIPOL` direction, sign
  convention opposite to the common one.

## 8. Proposed discriminating tests (red demonstrations included)

Executable checks for the eventual implementation; each has a concrete
failure it catches. None needs VASP; all can be built from our own
primitives plus the anchors above.

1. **η-invariance of the Ewald energy** (teeth test for §3.1): compute the
   full assembly for a set of η values and a fixed structure; assert
   spread < tolerance. Red: any prefactor/self/background bookkeeping error
   (demonstrated this pass: both of my wrong draft algebras fail this test
   with visible linear drift). Include the charged case (Q≠0) — the
   background constant is only exercised there.
2. **Madelung anchors**: CsCl (M = 1.762677) and the SC one-component
   plasma (−1.41865 e²/a, my computed value, cross-checked by η-invariance)
   as external anchors. Red: a wrong self term shifts CsCl to M ≈ 2.74
   (demonstrated in the scratch check).
3. **Direct-sum consistency in a finite cluster**: build a finite
   (non-periodic) ion configuration; compare its direct O(N²) Coulomb
   energy with the Ewald energy of the same ions in a cell padded until
   image interactions are exponentially dead, with and without the 0D
   spherical cutoff (origin +2πR²). Red: using the periodic zero-mode rule
   (drop G=0) for the isolated case — the energy differs by exactly the
   background/self bookkeeping.
4. **Cutoff-regime origin audit**: for the same density, evaluate the
   Hartree energy with each regime's kernel and assert the documented
   origin value appears (0D +2πR²; 2D −2πR²; soft-slab 0 with the Sohier
   App. D constants). Red: sharing one origin rule across regimes (the
   exact error class the VASP first pass warned about).
5. **Multipole condition at rc (PAW tie-in)**: from a parsed dataset,
   integrate r^l·(augmentation difference)·Y_LM and compare with stored
   moments; assert the smooth Hartree potential is C¹ across rc.
   Red: a shape function with wrong L-normalization (the PAW report's
   proposed test 4; electrostatic side owned here).
6. **Dipole-correction force continuity**: for a slab with a dipole, check
   that the corrected total force on the slab is zero when the correction
   is converged and that the potential is flat in the vacuum (GPAW/QE
   behavior). Red: a correction that shifts the potential but omits the
   matching force term (`forcefield` in QE) — atoms feel a spurious
   constant field.
7. **Charged-cell sign conventions**: compute a charged molecule's total
   energy with (a) homogeneous background, (b) Gaussian compensation with
   explicit terms (GPAW-new style), (c) MT decoupling; assert agreement of
   the *physical* energy at the stated convergence, and assert the printed
   correction lines match their documented formulas (QE Makov–Payne with
   the quadrupole sign fix; VASP wiki formulas). Red: sign flip in the
   background constant −πQ²/(2Ωη²) (detectable by η-invariance with Q≠0).
8. **Stress consistency under truncation**: for a 2D system with the soft
   slab cutoff, differentiate the total energy numerically with respect to
   in-plane strain and compare with the analytic stress assembled from the
   cutoff-modified expressions (Sohier 2017 Eqs. 67–69). Red: analytic
   stress assembled from untruncated derivative formulas — disagreement
   appears first in the off-diagonal terms through β(G)'s strain
   derivative.
9. **Finite-field internal consistency (Stengel check)**: at fixed D,
   verify ∂U/∂d equals the computed potential step ε̄ to tight tolerance,
   and that the fixed-D force constants reproduce the LO frequencies (vs
   fixed-E TO) with the 4π(Z·q̂)(Z·q̂)/(Ω q̂·ε∞·q̂) difference. Red: missing
   Maxwell or augmented stress terms — the Pulay-stress-sensitive
   discrepancy Stengel et al. use as their own stringent test.
10. **k-space singularity regularization**: for an exchange/response kernel
    on a Monkhorst–Pack mesh, compare the probe-charge-regularized `G+q=0`
    value against a dense supercell reference; assert the N_k^{−1} rather
    than N_k^{−1/3} convergence class (sundararaman-arias §II). Red:
    dropping the singular term.

## 9. Open questions, with return triggers

1. **Rigorous Ewald boundary conditions and the surface-term story** (de
   Leeuw–Perram–Smith; a modern PME treatment): not acquired. Return
   trigger: design of the Coulomb component's boundary-condition types, or
   any need to support non-tin-foil summation shapes.
2. **Original dipole-correction papers** (Neugebauer–Scheffler, Bengtsson):
   the schemes are understood from implementations; the original derivations
   (especially Bengtsson's quadrupole extension and its VASP adoption) are
   owed before claiming parity of the *correction formulas*. Trigger:
   dipole-correction implementation tranche.
3. **ESM derivation details** (Otani–Sugino): bc1–bc4 boundary conditions
   understood structurally from QE; the original derivation and its
   applicability limits owed. Trigger: ESM tranche.
4. **Charged-defect correction originals** (Leslie–Gillan, Makov–Payne,
   Freysoldt 2009/2014): schemes understood from Kumagai–Oba + code +
   wiki; originals owed for the derivation-level check and for the errata
   trail beyond the QE-commented quadrupole sign. Trigger: defects work.
5. **VASP's own truncation-kernel and dipole machinery internals**
   (`coulomb_cutoff*_gradients` contractions, `dipol.F` full path): the
   first pass scoped them; this expedition did not re-open VASP source
   beyond the first pass's record. Trigger: when we design our kernel
   representation and want the VASP-observed behavior as a comparison
   oracle.
6. **PME / particle-mesh for electronic structure**: not surveyed (MD-born
   technique; plane-wave DFT codes use direct Ewald because G-space is
   already spectral). Trigger: if a future large-cell or real-space
   consumer needs it.
7. **Implicit solvation and continuum embedding**: survey only (§3.7).
   Trigger: dedicated environmental-models tranche.
8. **Wire-regime production status across codes**: VASP lacks it; QE's
   sampled paths lack it; ABINIT has cylinder truncation in the GW/poisson
   layer. A cross-code survey of wire-kernel forces/stresses is owed before
   designing ours. Trigger: wire/nanotube workloads.
9. **Field-pulse methods** (Umari–Pasquarello) and their relation to the
   sawtooth and constrained-D families: access-blocked. Trigger: finite-field
   design.
10. **Laue/2D-Ewald representations** in QE (`lauefft` family): located, not
    read. Trigger: 2D Ewald design alternative to kernel truncation.

## 10. Honest limits of this pass

Deep-read: Ismail-Beigi, rozzi-2006 (full), rozzi-2009 (full), sohier-2015
(method sections), sohier-2017 (method + Appendices C/D), stengel-2009
(full), sundararaman-arias (through the truncation construction), kumagai-oba
(introduction, scheme sections, Fig. 1 discussion). Implementation reading
was targeted (file/dataset level, no builds, no runs); QE's `force_ew.f90`
and ABINIT's `hartrestr`/`hartredq` derivative bodies were located but not
read line-by-line, so the force/stress statements rest on structure,
headers and the Sohier/ABINIT derivations rather than full code audits.
The VASP source was not re-opened beyond the first pass's recorded
observations. Numerical checks were hand-rolled and modest (cubic lattices
only); they validated my algebra, not any reference implementation. The
report's Ewald form is verified; the surface-term/`E_surf` statement is
qualitative (access gap §9.1). The charged-defect and environmental-model
sections are survey-depth by design. This is a useful partial pass with
explicit triggers; nothing above is design approval.

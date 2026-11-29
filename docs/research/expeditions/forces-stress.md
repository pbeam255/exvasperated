# Deep expedition: forces, stress and derivatives

Bead `exv-8lk.8`, VASP bucket 8, plus the correlated (MP2/RPA) derivative side
from the advanced-methods campaign. 2026-11-29. This is the focused scientific
re-grounding for the derivative subsystem before its detailed design. It is a
research pass: no code was written, no reference experiment was run, and no
tracked file other than this report was modified (quarantined reference trees
were extracted only into a temporary workspace; the failed acquisitions of §11
left no files behind). Findings are in my own words; source locations are given
instead of quotations. Statements are tagged **[FH]** first-hand (I read the
text or code this pass) or **[SH]** second-hand (established through another
implementation, documentation or the project's earlier reports).

## 1. Scope and reading record

Background read in order: `INERTIA.md` (scientific-routines section and
quarantine rules), `docs/design/results-and-continuation.md` §1 — the
consumer-side anchor: forces/stress must identify the energy/occupation/basis
convention being differentiated, and **an absent stress is not a zero tensor** —
`docs/research/reference-campaign/ground-state.md` (bucket-8 row), and
`docs/research/reference-campaign/advanced-methods.md` (correlated-forces
holdings). The first passes deepened here are `first-pass/ions.md` (primary:
the `force.F`/stress assembly evidence), `first-pass/paw.md`,
`first-pass/response.md` and the occupation/entropy notes in
`first-pass/electronic-solution.md`. Two delivered expeditions constrain this
one's derivative-side conclusions and are integrated throughout:
`expeditions/atomic-data-paw.md` (one-center derivative story, rc-boundary
hazards, quadrature-weight conventions) and
`expeditions/electrostatics-boundaries.md` ("the cutoff geometry is part of
the stress operator", the α(ε) hazard, cancellation contracts). The delivered
`expeditions/geometry-symmetry.md` already supplies the lattice/reciprocal
conventions this report leans on and its open-questions table recorded the
Nielsen–Martin citation confusion (extended in §11).

Papers read this pass (all already held; text extracts under
`papers/exvasperated/`):

- **rpa-forces** — Ramberger, Schäfer, Kresse, PRL 118, 106403 (2017), CC-BY:
  full text. The compact Green's-function derivation of non-Hellmann–Feynman
  forces for RPA/MP2 (§7).
- **ad-dfpt** — Schmitz, Ploumhans, Herbst, arXiv:2509.07785: full text. AD
  combined with DFPT in DFTK; its Fig. 3 data on FD step size vs SCF tolerance
  for elastic constants, and the error-estimate propagation to forces, are the
  concrete quantitative anchors of §6.
- **cold-smearing** — Marzari, Vanderbilt, De Vita, Payne, PRL 82, 3296 (1999)
  (held from the campaign as the Al(110) ensemble-DFT application): the
  zero-moment broadening statement and its explicit extension to the
  derivatives (forces, stress) — §2.6.
- **dfpt** — Baroni et al., J. Phys.: Condens. Matter 13, 9041 (2001) review
  (held in `dynamics-response/`): the HF/Pulay split (its Eqs. 21/22, 129–161)
  and the PW-vs-localized-basis Pulay statements — §2.2.
- **mp2-solids** — Schäfer, Ramberger, Kresse, arXiv:1611.06797 (LT-MP2):
  the concluding statement that MP2 forces follow from the Green's-function
  route — §7.
- Targeted passages: **scf** (Woods–Payne–Hasnip) and **verification**
  (Bosoni et al., the 960-EOS workflow paper) for force-convergence
  methodology (its Fig. S10.1: force vs k-mesh and smearing broadening).

Quarantined implementation trees extracted to
`/private/var/folders/.../T/opencode/exv-8lk-8/` (NOT the repo) and read at
the force/stress-structure level (no builds, no runs):

- **QE** (`PW/src/`): `forces.f90` (driver; per-term force arrays, sum-rule
  and drift handling, SCF-correction diagnostic), `force_ew.f90` (Ewald
  force), `force_us.f90` (separable-nonlocal force with `deff − ε·qq`),
  `addusforce.f90` (augmentation/Q-function force, formula in its docstring),
  `addusstress.f90`/`stres_us.f90`, `force_cc.f90`/`force_corr.f90` (NLCC and
  Chan–Bohnen–Ho SCF-correction forces), `stress.f90` (assembly) and the
  `stres_loc/har/xc(knl)/cc/ewa/mgga/nonloc_dft` family (file-level).
- **ABINIT** (`src/67_common/`): `m_stress.F90` (the `stress` driver — its
  header defines the strain convention, records an NM erratum, lists every
  contribution; `strhar` read in full), `m_forces.F90` (the `forces` driver —
  output decomposition `grhf`/`gresid`/`grxc`/`grnl`/`gred`, symmetrization
  note, translational sum rule).
- **GPAW** (`gpaw/new/`): `pw/stress.py` (the most compact open inventory of
  PAW stress terms; read in full), `wave_functions.py` (`force_contribution`
  — the projector-derivative nonlocal force), `pw/pot_calc.py` (local and
  compensation-charge force hooks), `ibzwfs.py` (force assembly loop).
- **DFTK** (`src/postprocess/`): `forces.jl`, `stresses.jl` (both read in
  full — the stress definition, Voigt conversions, AD-of-HF-energy route and
  the explicit "derivative within the discretisation" contract).

VASP public documentation (GNU FDL; interface tokens and documented behavior):
the wiki pages **Pulay stress** and **PSTRESS** (both read this pass; the
electrostatics report already covers the electrostatics pages).

## 2. The structure of a force: which derivative of which functional

Setup for everything below: the discrete energy being differentiated is

    E[{R_a}, ε; {ψ̃_n}, {f_n}]

— a functional of the ionic positions `R_a`, the cell deformation `ε`, the
smooth orbitals and their occupations, evaluated through a PAW/USPP
reconstruction on a chosen basis policy. Every force/stress term below is
`−∂E/∂R_a` or the strain derivative, with a stated convention for what is held
fixed. The recurring scientific content is *which dependencies are explicit
and which are killed by stationarity*, and stationarity is always with respect
to the **same discrete functional** that reports the energy.

### 2.1 The Hellmann–Feynman term

Origin: the explicit dependence of the Hamiltonian (local potential, Ewald
ionic interaction, external fields) on `R_a` or `ε`, with orbitals fixed.
At a stationary point of the Kohn–Sham problem the implicit orbital response
vanishes. The DFPT review derives this for nonlocal pseudopotentials as its
Eqs. 129–131: the generalized eigenproblem `H|ψ⟩ = ε S|ψ⟩` leaves an
explicit-potential HF term **plus** a term `Σ_n ⟨ψ_n|∂(H − ε_n S)/∂λ|ψ_n⟩`
that vanishes exactly only when (i) the electronic state is self-consistent
for the discrete problem and (ii) the basis does not depend on the
perturbation [FH, dfpt.txt]. This is the clean statement of the whole
subsection structure: **the HF term alone is the force only at stationarity
and with a λ-independent basis; every deviation generates one of the
corrections below.**

Implementation form: the local-potential force contracts the (Fourier)
density with `iG·e^{−iG·R}` against the local potential — QE's `force_lc`
with the local-force kernel the VASP first pass observed (`force.F` 800–848);
the ionic part is the Ewald derivative [FH, QE `force_ew.f90` header and
`forces.f90` driver].

### 2.2 The Pulay term and the plane-wave exception

For a basis `{χ_i(λ)}` that depends on the perturbation, the second term
above does not vanish; the extra contribution is the Pulay term
[Pulay's 1969 paper is access-blocked this pass, §11; the DFPT review's
localized-basis section states the origin and the requirement "very careful
account of Pulay terms" — FH, dfpt.txt].

The classical plane-wave statement — "PW's … the absence of Pulay terms in
the calculation of energy derivatives. As a consequence the HF expressions …
are valid without any correction when a PW basis set is used" [FH,
dfpt.txt] — **needs two qualifications before it can be trusted in a
reimplementation**:

1. It holds for a basis that is genuinely λ-independent. A fixed **cutoff
   sphere** is λ-independent as a set only if the G-vector set is re-derived
   under strain/atom motion from a fixed energy cutoff; a fixed **number** of
   plane waves is *not* a λ-independent basis in this sense, because the
   effective cutoff then varies with the cell.
2. It holds for norm-conserving local potentials. USPP/PAW add projectors,
   augmentation and compensation charges with explicit position and cell
   dependence — these are Pulay-type terms by construction, not corrections
   to an exception (§2.4).

VASP's actual policy is documented publicly [FH, vasp.at wiki *Pulay
stress*]: **the number of plane waves N_PW is held constant during a
relaxation**, so the effective cutoff changes with cell volume and shape
("the shape of the cutoff region changes from a sphere to an ellipsoid"), and
**restarting the calculation resets the basis** (the G-vector sphere is
re-selected at the current cell). The wiki names the consequence *Pulay
stress*: an unphysical stress from the unconverged basis that biases volumes
downward, vanishing (in practice) at converged cutoff, and nearly uniform —
mostly a constant shift of the diagonal stress elements. The same page records
that "all energy changes are strictly consistent with the stress tensor"
within one fixed-NPW branch: the printed stress **is** the derivative of the
fixed-NPW energy, and the error is the difference between that derivative and
the complete-basis derivative, not an inconsistency between the code's own
energy and force [FH, wiki]. This is exactly the "basis policy is part of the
derivative" requirement of the design draft, in its concrete VASP form.

### 2.3 Occupation and entropy terms

With fractional occupations the variational functional is the Mermin free
energy, not the band sum. The force must be the derivative of the free
energy; using `Σ_n f_n ε_n` instead silently assumes stationary occupations.
The response first pass recorded the derivative machinery: the ionic-response
loop perturbs eigenvalues in both directions and differences occupations,
entropy and Fermi level [FH, first-pass response.md].

The cold-smearing paper provides the sharpest published statement, and it is
about derivatives specifically: a broadening with zero first and second
moments makes the electronic free energy free of quadratic dependence on the
broadening temperature, "**and neither do its derivatives with respect to any
external parameter** (e.g. the Hellmann–Feynman forces, or the stress
tensor)" [FH, cold-smearing.txt]. Two consequences:

- The choice of smearing scheme is observable in forces/stress, not just in
  energies; a scheme choice made to accelerate SCF termination (the campaign's
  recorded concern) changes derivative behavior unless the moment conditions
  hold.
- Positive-definiteness of occupations was introduced by that scheme
  *because* the zero-moment schemes before it required negative occupations,
  which propagate into density and derivative pathologies [FH, same text].

The verification paper's supplementary data quantifies the neighboring
sampling issue: a converged force (0.001 eV/Å) on a displaced atom requires
k-mesh and smearing to be tuned together, with small broadening on sparse
meshes giving unstable forces [FH, verification.txt, its Fig. S10.1
discussion].

### 2.4 PAW/USPP-specific contributions

These implement the general rule: differentiate **everything** the
augmentation construction made position- or cell-dependent. Sources: PAW
expedition §2 for the transformation-operator structure this leans on; QE and
GPAW for the term inventory.

1. **Nonlocal/projector force.** Position dependence of the projectors and
   of the overlap operator:
   `F^NL_a = 2 Re Σ_n f_n Σ_ij ⟨∂p̃_i/∂R_a|ψ̃_n⟩ (D_ij − ε_n O_ij) ⟨p̃_j|ψ̃_n⟩`.
   GPAW computes exactly this structure — projector derivatives against
   orbitals, contracted with `dH_ii` minus eigenvalue times `dO_ii`
   [FH, gpaw `wave_functions.py force_contribution`]. QE's `force_us` is the
   same term with `deff = deeq − ε·qq_at` and `⟨∂β/∂G|ψ⟩` built by multiplying
   `vkb` by `−iG` [FH, force_us.f90]. For plain NC pseudopotentials `O = 1`
   and the ε·O part is absent — the term does not vanish, it degenerates to
   the separable-nonlocal derivative.
2. **Augmentation/compensation-charge force.** The Q-function (compensation
   charge) moves with the atom and the potential responds:
   `F_a = Σ_G Σ_lm iG e^{−iG·R_a} V*(G) Q_lm(G) becsum(lm, a)` [FH, QE
   `addusforce_g` docstring; also gated on `okvan` — augmentation-only].
   This is the electrostatic cancellation contract of the electrostatics
   report §3.3 seen from the force side: the compensation charge, the smooth
   Hartree solve and the one-center terms must be differentiated consistently
   or the cancellation leaks into forces first.
3. **One-center (radial) terms.** Derivatives of the one-center energy
   `ΔE(D)` and of the reconstruction against `R_a` through the projector
   amplitudes; the radial quadrature weights may be pre-absorbed into the
   tabulated potentials, so a derivative read in isolation can look wrong
   both ways [SH, PAW expedition §6, first-pass `radial.F` observation].
   Real-space projector optimization changes the finite representation, so
   reciprocal and real-space derivative paths agree only at convergence
   [SH, PAW expedition §10].
4. **rc-boundary and augmentation-sphere strain response.** Under strain the
   augmentation spheres scale as part of the cell: their radii, shape
   functions and the compensation multipole condition all acquire strain
   derivatives. GPAW's stress assembly carries this as separate
   `stress_contribution` methods for the projector set, the compensation
   charge, the local `vbar` and the compensation density [FH, gpaw
   `new/pw/stress.py`]. This is the PAW twin of the electrostatics report's
   "cutoff geometry is part of the stress operator": any geometry surrogate
   (cutoff kernel, augmentation sphere, FFT-aligned sphere radius) that
   enters the energy is part of the stress operator, and its strain
   derivative is non-optional.
5. **NLCC (partial core corrections).** The core-correction density
   `n_core(R_a)` enters the XC argument; its derivative is its own force
   term (QE `force_cc`) and its own stress term (`stres_cc`) [FH, QE driver
   structure]. A consumer that mixes NLCC into the energy but not the force
   (or vice versa) violates the §5 contract — this is one of the mix-and-
   match hazards the task named, and both QE and ABINIT carry it as an
   independent assembled term (ABINIT: `corstr` from `mkcore`, with PAW and
   NC method branches) [FH, m_stress.F90].
6. **Entropy/free-energy terms** per §2.3; ABINIT's force driver carries an
   explicit entropy term in its assembly [FH, m_forces.F90 local variables],
   and its SCF-incomplete correction `gresid` is computed from the potential
   residual directly rather than from an atomic-superposition approximation
   [FH, m_forces.F90 output list: "forces due to the residual of the
   density/potential"].

### 2.5 Incomplete stationarity

Force error from an unconverged SCF is the class QE treats explicitly: the
Chan–Bohnen–Ho correction term (PRB 47, 4771 (1993), cited in the routine's
header [FH, force_corr.f90]) approximates the true charge by a free-atom
superposition and contracts it with `V_out − V_in`:

    F_scc ≈ Σ_G ρ_at(G)·G·(V_out − V_in)(G)   (per atom, with phase factors)

and the driver prints the diagnostic "**SCF correction compared to forces is
large: reduce conv_thr**" whenever the total-force norm is below ten times
the SCF-correction norm [FH, forces.f90 522–524]. That heuristic ratio is a
ready-made teeth-test template (§8, test 9). ABINIT instead carries the exact
potential residual into a force term (`gresid`) rather than approximating the
density [FH, m_forces.F90] — two different resolutions of the same contract,
worth recording because a reimplementation must pick one knowingly.

Quantified force-error-vs-residual relations belong to the electronic-solution
expedition (`exv-8lk.7`, parallel report); the interface this report owes it:
the derivative-side requirement is that force consumers can obtain (a) the
residual measure that the force's error scales with, and (b) the CBH-style
correction term separately inspectable — matching the design draft's demand
that a result identify the stage at which its quantities were evaluated.

### 2.6 What assembles it all (implementation cross-check)

QE's driver [FH, forces.f90] sums per-term arrays — nonlocal, local, NLCC,
Hubbard, Ewald-ionic, SCF correction, dispersion (London/D3/XDM/TS/MBD),
fields, Martyna–Tuckerman, RISM — then applies: per-polarization drift
removal (subtract the mean force) in ESM/gate/QM-MM branches, optional rigid
rotation removal, symmetry projection (`symvector`, commented "should not be
needed, but …"), fixed-coordinate zeroing **after** printing, and unit
factors (a Ha→Ry factor 2.0 on TS/MBD forces; a −2.0 on the D3 return).
GPAW's force path adds the orbital-dependent contribution via
`apply_orbital_dependent` in addition to the projector and potential pieces
[FH, ibzwfs.py forces()]. ABINIT's driver outputs the decomposition
(`grhf`, `gresid`, `grxc`, `grnl`, Ewald, vdW) and only then enforces the
translational sum rule on the Cartesian array [FH, m_forces.F90 docstring].
The VASP first pass adds the decisive VASP-side facts: force evaluation
**mutates and restores electronic state** (`force.F` 1385–1670), symmetry is
applied after all additions, and drift removal is conditional
[first-pass ions.md].

Two structural warnings for any reconstruction, both [FH]-level:

- A test of the final force vector alone cannot localize which constituent
  derivative, projection or state transition failed (first-pass ions.md, and
  visible in every driver above: the sum hides everything).
- Sum rules, symmetrization and drift removal are **applied post hoc** in all
  three codes. They are conventions layered on a derivative, not part of it;
  a consumer comparing "forces" across codes must know which of these were
  applied (the response first pass already made the same point for Born
  charges).

## 3. Stress: the Nielsen–Martin construction, second-hand by necessity

The originals stayed closed this pass (§11): **every statement about the
Nielsen–Martin construction below is second-hand**, established through
independent implementations and public documentation, and flagged as such.

The construction, as three independent implementations state it:

- ABINIT [FH, m_stress.F90 header]: `strten(i,j) = (1/ucvol)·dE_tot/d ε(i,j)`
  with the strain map `r → r + ε·r`, `ucvol` the **unstrained** volume; it
  cites NM PRB 32, 3792 (1985), notes its own "normalizations … differ
  somewhat", and records an **errata-level note: the first term of NM's
  equation (2) should carry a minus sign** (the kinetic contribution to
  stress), attributed in the header to D. Allan's 1992 notes. For the
  Kleinman–Bylander separable stress it cites Bylander–Kleinman–Lee PRB 42,
  1394 (1990).
- DFTK [FH, stresses.jl docstring]: `σ = (1/|Ω|)·dE[(I+ε)L]/dε|_{ε=0}`,
  citing NM PRB 32, 3792 (1985), with Voigt vector
  `[σ_xx σ_yy σ_zz σ_zy σ_zx σ_yx]`.
- DFTK's AD route [FH, stresses.jl]: the stress is computed by forward-mode
  AD of the Hellmann–Feynman energy (fixed ψ) under a rebuilt, strained
  basis — i.e. the discrete energy with the strained lattice, evaluated by
  recomputing density/τ from the fixed orbitals. The docstring scopes the
  claim: stresses are "the derivative of the obtained DFT energy with respect
  to the lattice **within the discretisation** encoded in the basis", and may
  therefore not respect physical symmetries the discrete basis cannot
  represent; symmetrization is an explicit separate operation. This is the
  same "within the discretisation" contract as forces.jl's, and it is the
  honest statement of what a plane-wave code's stress is.

The term inventory follows §2 term-for-term (kinetic, local, Hartree, XC +
gradient + meta-GGA, core correction, Ewald, nonlocal, augmentation, entropy
at finite T). QE's assembly [FH, stress.f90] additionally exposes: the XC
stress diagonal as `−(E_xc − ∫n v_xc)/Ω` before gradient corrections; a
smoothed-cutoff kinetic factor (`qcutz/ecfixed/q2sigma` — a softened cutoff
sphere whose factor multiplies the kinetic-stress G-dyadics, i.e. a slightly
different kinetic functional when enabled); explicit early refusal of
USPP+Berry-field stress; and the printed per-component table. ABINIT's
diagonal assembly includes the "trivial" virial terms `strsii = −E_ii/Ω`
plus a `qvpotzero` correction tied to its G=0 local-potential convention —
the same `usepotzero`-class convention the PAW expedition flagged [FH,
m_stress.F90; SH, PAW expedition §9 test 9] — and its Hartree stress
(`strhar`, read in full) is the analytic G-dyadic at fixed density with
`−E_H/Ω` on the diagonal [FH].

**What the PRL 50, 697 (1983) paper itself adds that we do not have
first-hand**: the generalized virial-theorem form and the all-component
statement for interacting systems (its abstract, [SH, OpenAlex record]);
"explicit expressions … for local-density-functional calculations … tested by
ab initio pseudopotential [calculations] on silicon" with lattice constant,
bulk moduli and elastic constants [SH, same abstract]. The construction above
is the strain-derivative form the implementations use; whether it is
*identical* to NM's virial form, or equal only at stationarity (as virial and
strain-derivative forms usually are), **is not established by this pass** —
that is precisely the kind of question the original would answer, and it is
recorded as an open question (§10.1).

### 3.1 PAW stress terms and their consequences from the sibling expeditions

- From the electrostatics expedition [SH, §3.1/§6.5]: the strain derivative
  of a truncated Coulomb kernel's cutoff factor β(G) enters every long-range
  stress contribution (Sohier 2017 Eqs. 65–69); an analytic stress built from
  untruncated derivative formulas is silently inconsistent, and the shared
  truncation factor (ABINIT's `termcutoff` discipline) is the architecture
  that keeps the cancellation two-sided. The α(ε) hazard: an Ewald parameter
  chosen as a function of the cell makes fixed-α stress inconsistent at
  O(∂α/∂ε·∂E/∂α); the derivative-side convention is to treat α as an explicit
  input with a documented selection rule.
- From the PAW expedition [SH, §6/§10]: sphere-boundary smoothness is a
  derivative-first observable (the 2010/2019 failures "manifest first in
  forces"); the double-grid restriction bounds the energy-vs-position
  oscillation (55 meV raw → < 0.15 meV) and, correspondingly, forces
  (≤ 0.006 eV/Å); quadrature-weight pre-absorption is a silent
  energy/derivative mismatch class; sphere radii snap to the radial grid, so
  "the same" radius differs by grid increments between implementations.
  All four are stress/force hazards, not just energy hazards — the
  derivative-side ownership is this report's (§8, tests 4 and 6).

## 4. Convention traps

| Item | Variants observed | Consequence |
| --- | --- | --- |
| Stress sign | Sohier 2017's stress "differs from QE's by a sign" [SH, electrostatics report §4]; ABINIT/DFTK define σ = +(1/Ω)dE/dε (positive σ = energy rises under that strain) [FH] | Cross-code stress comparisons need a stated sign; a reciprocal sign swap of off-diagonals survives visually plausible tensors |
| Voigt ordering | ABINIT: (1,1),(2,2),(3,3),(3,2),(3,1),(2,1) [FH, output writes σ(3,2) as component 4]; DFTK: [xx yy zz zy zx yx] [FH] — same convention | Reordering is invisible in 3×3 form and silently corrupts 6-vector interchange (FFT-style packing comparisons, elastic-tensor exchange) |
| Voigt shear factors | DFTK builds (I+εL) with off-diagonals v/2 but reads them back **without** the ½ [FH, voigt_strain_to_full vs full_strain_to_voigt] | The classic γ = 2ε trap: "Voigt strain = tensor components" vs "engineering shear γ" differ by a factor 2 in every off-diagonal derivative |
| Volume in the prefactor | ABINIT and DFTK divide by the **unstrained** volume [FH]; VASP reporting multiplies by a pressure conversion / cell volume [SH, first-pass ions.md] | Strained-vs-unstrained volume in σ = (1/Ω)dE/dε is an O(ε) difference; matters at finite strain and for third-order constants |
| Basis policy | VASP: fixed N_PW, effective cutoff varies, restart resets [FH, wiki]; DFTK: derivative "within the discretisation" [FH]; QE: optional smoothed cutoff factor [FH, stres_knl] | The stress is a derivative of a policy-dependent functional; comparing stresses across policies compares different functionals |
| Drift/sum rules | QE: subtract mean force per polarization in ESM/gate/QMMM branches [FH]; ABINIT: fcart "corrected by enforcing the translational symmetry" [FH]; VASP: conditional drift removal [SH, first-pass ions.md] | Raw-derivative comparisons vs sum-rule-enforced ones differ at the 1/nat level; and the sum rule can mask a genuine error that happens to be uniform |
| Symmetrization | QE `symvector`/`symmatrix` "should not be strictly necessary" [FH]; GPAW symmetrizes the stress over its symmetry list [FH]; DFTK refuses to promise physical symmetry of raw derivatives [FH] | Agreement after projection can hide disagreement in the underlying derivative (response first pass made the same point for Born charges) |
| Unit factors per term | QE: Ha→Ry factor 2.0 on TS/MBD forces; −2.0 on D3; dispersion stress adapters do **not** divide by volume, the reporter does [FH for QE factor placement; SH for the VASP adapter/volume split] | Per-term unit/convention audits must be anchored by an η-invariance- or FD-style test, not by reading |
| Coordinates of forces | DFTK: forces wrt **fractional** lattice vectors by default, Cartesian behind a covector mapping [FH]; VASP relaxation compares Cartesian force norms and a restricted cell-driving tensor [SH, first-pass ions.md] | A transpose/dual confusion between fractional and Cartesian force vectors changes the metric, not just the units |
| Fixed coordinates | QE zeroes fixed components after printing and after sum-rule handling [FH] | Printed "forces" and consumed forces can differ; parity tooling must sample at the same point |

Design-draft compliance: the draft requires one documented internal
convention. Concrete proposal (to be settled in design, recorded here because
it follows from the table): σ = (1/Ω₀)·dE/dε with ε the **tensor** strain
(Voigt vector holds tensor components, no engineering γ), Voigt order
(1,1),(2,2),(3,3),(3,2),(3,1),(2,1); forces = −dE/dR in Cartesian, atom order
as supplied; the basis policy (fixed-N_PW vs fixed-cutoff) named in the same
record as the derivative it differentiates; sum rules and symmetrization
listed as post-hoc operations with their own identity switches, so a raw
derivative remains inspectable.

## 5. Derivative consistency classes

The operative requirement: **forces, stress and energy are derivatives of one
and the same discrete functional.** Established inconsistency classes, each
observed either in the implementations above or in the sibling expeditions:

1. **Basis policy mismatch** (§2.2, §3): energy from one basis policy,
   derivative from another — the fixed-N_PW Pulay stress is exactly a
   derivative of a different functional than the complete-basis energy
   researchers read off the same relaxation [FH, wiki + DFTK docstrings].
2. **Truncated-kernel energy with untruncated derivative** — the
   electrostatics report's §6.5 hazard, Sohier's Eqs. 65–69 exist for it [SH].
3. **α(ε) selection** — fixed-α stress with a cell-dependent α policy [SH,
   electrostatics §3.1].
4. **XC energy/potential/derivative triple** — a functional family whose
   energy and potential (and stress via the XC stress formula) must come from
   one definition; the campaign's Libxc/r²SCAN notes (energy, potential and
   response derivatives need separate inspection; regularization changes the
   approximation) [SH, ground-state campaign §"Numerical improvements"].
5. **NLCC toggling** (§2.4.5): the same correction must appear on both sides
   of every derivative.
6. **Occupation/entropy consistency** (§2.3): band-energy forces with
   free-energy reporting (or vice versa); smearing scheme change altering
   forces/stress through the moment structure.
7. **Quadrature/weight conventions** (PAW expedition §6): weights
   pre-absorbed on one side of a derivative but not the other.
8. **G=0 and background conventions** (electrostatics §3.3): the energy and
   its derivatives share the same background/origin bookkeeping or diverge by
   O(Q²) — the derivative twins of the η-invariance test.
9. **Compensation-charge placement** (PAW XC-formulation story, 2010/2019):
   where n̂ enters the XC argument changes forces/phonons even when binding
   curves look fine [SH, PAW expedition §3].

### Incomplete stationarity, quantitatively

Established relations available now:

- QE's operational heuristic: flag when `|F_total| < 10·|F_scc-correction|`
  [FH, forces.f90] — a ratio test between the force norm and the SCF-
  incompleteness correction norm, with the remedy "reduce conv_thr".
- The AD-DFPT paper's Fig. 3 [FH]: relative error of the **elastic tensor**
  (second derivative of E) versus SCF tolerance, for FD at step sizes
  h = 10⁻³/10⁻⁵/10⁻⁷ and for AD-DFPT. FD degrades badly at loose SCF
  tolerance, with strong step-size dependence (small h amplifies SCF noise);
  AD-DFPT "proves to be the most precise at looser tolerances". While this
  is about stress second derivatives, the mechanism (FD noise floor set by
  incomplete stationarity vs step size) transfers to first derivatives, and
  gives the concrete guidance that the optimal FD step moves with SCF
  tolerance.
- CBH correction as a published, implemented estimate of the leading
  force error from non-self-consistency (§2.5), with ABINIT's residual-based
  alternative.

Deep SCF content (solver-residual to force-error bounds) is the parallel
exv-8lk.7 report's to establish; the interface requirement is recorded in
§2.5.

## 6. Finite differences and AD as oracles

### What FD can and cannot catch

**Can**, when constructed as a derivative of the *same* discrete functional:

- The total-energy derivative consistency of the as-implemented code,
  including every policy (basis policy, α policy, cutoff kernels), because FD
  perturbs inputs and re-runs the real pipeline.
- Per-piece errors, if each contribution's energy surrogate is differentiated
  separately (the per-term arrays of §2.6 make this practical); a missing
  augmentation force shows as a per-piece FD mismatch even when the total is
  dominated by other terms.
- The Pulay machinery specifically: FD **within** one branch (fixed N_PW,
  no restart) differentiates the fixed-N_PW energy — if the analytic stress
  matches that FD but the energy-volume minimum disagrees with the
  pressure-zero (the wiki's Fig. 1 test), the analytic derivative includes
  the policy while the *converged-limit* claim is what fails; conversely FD
  **across a restart** differentiates the re-selected basis and the
  FD-minus-analytic difference is a direct measurement of the omitted Pulay
  term [FH — constructed from the wiki's own restart statement; a proposed
  test in §8].

**Cannot** (or only under conditions):

- Cancellation hazards. Two mutually cancelling pieces each carrying an error
  whose difference is invisible in the total energy are invisible to any FD
  of the total. The design draft's "cancelling pack/unpack" lesson applies
  verbatim: FD sees the composite; only per-piece probes (or an independent
  re-derivation of one piece) see the hidden error.
- Cutoff discontinuities in the *policy*, if the FD path never crosses one
  (e.g. strain FD small enough that no G-vector enters/leaves the sphere).
  The discrete energy is piecewise smooth in the inputs; FD on a smooth
  piece says nothing about the branch boundaries. A deliberate G-vector-count
  sweep (Ecut ramp at fixed cell) is the probe for that class, not strain FD.
- Errors applied consistently to energy and derivative (§5 class): a wrong
  quadrature convention used on both sides is FD-invisible and needs an
  independent anchor (Madelung-style constants, cross-implementation
  agreement, physical limits).

Step size versus truncation: for central differences the error is
`c₂h² + σ_SCF/h` with σ_SCF the SCF noise; the ad-dfpt Fig. 3 data [FH]
demonstrate both terms and the movement of the optimum with SCF tolerance.
A step-size **ramp** (not a single step) is the minimum viable FD protocol;
a ramp whose minimum error fails to decrease as SCF tightens indicates a
derivative inconsistency (a wrong Pulay-type term), not noise.

### What AD can and cannot catch

- AD differentiates the implemented code exactly, including every branch and
  policy: its derivative is *the* derivative of the discrete energy. DFTK's
  stress [FH, stresses.jl] is literally the AD gradient of the HF energy
  under a rebuilt strained basis — the policy (fixed ψ, basis rebuilt at
  strained lattice) is explicit in the construction.
- AD does **not** establish that the underlying mathematics is smooth or that
  the discrete derivative represents the intended physical derivative — the
  campaign's recorded caveat [SH, ground-state.md]. Where branch conditions
  flip (a G-vector entering the basis, a symmetry dropping), the AD
  derivative exists only piecewise like the FD one.
- Naive AD through an iterative SCF differentiates the solver iteration, not
  the stationary point; handling stationarity implicitly is why the AD-DFPT
  framework combines AD with DFPT rather than replacing it [FH, ad-dfpt
  abstract and §"AD does not replace DFPT"]. For stress at fixed ψ the
  explicit-part AD suffices (DFTK's route); for response-consistent
  derivatives the implicit chain through the SCF stationarity condition is
  required.
- AD of a force error estimate (∂F/∂P·δP propagation, the paper's Eq. 14)
  shows a second AD role: cheap derivative machinery for error propagation,
  validated against high-cutoff references across 21 solids [FH, ad-dfpt
  Fig. 8].

## 7. Correlated derivatives (MP2/RPA forces): a separate delivery class

Primary source read in full [FH]: Ramberger–Schäfer–Kresse, PRL 118, 106403
(2017), CC-BY.

The structural facts it establishes:

- In the RPA the first derivative of the energy with respect to the Green's
  function is the GW self-energy: `δE_RPA/δG = Σ_GW` (its Eqs. 16–18, via the
  log expansion of the RPA correlation energy and the χ–G relation). This is
  the keystone that makes correlated forces compact.
- The force is a trace over a **first-order one-particle density matrix**
  and its first energy moment:
  `F_i = −Tr[ρ^(1) ∂H_KS/∂R_i] + Tr[γ^(1) ∂S/∂R_i]`, with
  `ρ^(1) = ∫dν G F G` and `γ^(1) = i∫dν ν G Σ_GW G` (Eqs. 1, 13–15).
- The fundamental difficulty is **nonvariationality**: the perturbation-theory
  energy is evaluated on KS orbitals from a different Hamiltonian, so the
  HF shortcut (stationarity kills the δρ term) applies only to the HF part
  evaluated at the HF density (its Eq. 11); the correlation part keeps a
  nonzero non-HF contribution.
- Position-dependent overlap operators (`∂S/∂R`) are incorporated by the same
  Green's-function algebra (the paper's stated motivation for the framework
  in a PAW context) — the same generalized-metric bookkeeping as §2.4's
  `dO` term, one level up.
- Validation pattern [FH]: five-digit agreement against numerical
  differentiation of the correlated energy, plus MD total-energy drift as
  the physical force-consistency test (their Fig. 1: ~250 RPA-MD steps of
  diamond at 2000 K with flat total energy), plus phonons (their Fig. 3).
- Cost structure [FH]: a force ≈ 10× an RPA energy evaluation, ~10–50× a
  hybrid force, ~10³× a semilocal force; `∂H/∂R_i` per displacement obtained
  by linear response and comparable in cost to `ρ^(1)`, `γ^(1)`.

MP2: the same derivation applies with the second-order self-energy `Σ^(2)`
replacing `Σ_GW` (stated in the paper's closing) [FH]; the LT-MP2 paper
(held) confirms from its side that forces "should be possible" along this
route and defers to it [FH, mp2-solids.txt conclusion]; the Gaussian-orbital
precedents (Del Ben–Hutter–VandeVondele JCP 143, 102803 (2015) for MP2 solids;
Burow et al. and Rekkedal et al. for molecules) are the paper's refs [3–5]
[SH, from its reference list].

**Why a separate delivery class.** The extra machinery over ground-state
forces is qualitatively different: orbital-response/CPHF chains (`∂H/∂R` via
linear response), imaginary-frequency integrations with their own convergence
(the time/frequency-grid machinery of the Kaltak–Kresse campaign record),
self-energy evaluation at scale, and the non-HF density-matrix contractions —
none of which shares code paths with semilocal DFT forces, and all of which
have their own error controls. The held paper also shows the *validation*
must be separate: the FD oracle at correlated level requires a full correlated
energy per displacement, and the MD-drift test is the affordable physical
check.

**What the held record does not establish**: RPA/MP2 **stress**. The PRL
derives forces only; the campaign's own note ("force derivation still requires
study" for the journal version; stress nowhere) stands. The strain derivative
of the correlated energy would need the CPHF chain under strain plus the
augmentation/overlap strain response — open, §10.3.

## 8. Proposed discriminating tests (with red demonstrations)

Executable checks for the eventual implementation; none needs VASP; each
names the error class it catches and a concrete way to demonstrate red. Where
a sibling expedition already owns a test, it is referenced, not duplicated.

1. **Stress-vs-energy consistency under the declared policy.** Central FD of
   the discrete energy under the *declared* basis policy (same N_PW rule, no
   restart) versus the analytic stress, all six Voigt components, for a
   skewed cell and a symmetric one. Red: analytic stress assembled from
   derivatives of a different policy (e.g. complete-basis formulas with
   fixed-N_PW energies) — the mismatch appears first in off-diagonals.
   Catches: §5 classes 1–3.
2. **FD step-size ramp.** Force and stress vs h over several decades at two
   SCF tolerances; assert the ramp's minimum error decreases as SCF tightens
   and matches the c₂h² + σ/h shape. Red: a floor that does not move with
   SCF tolerance indicates a derivative inconsistency, not noise (a wrong
   Pulay-type term produces exactly a constant offset). Catches: missing
   augmentation/nonlocal terms; wrong quadrature on one side of a
   derivative. (Template validated in the literature by ad-dfpt Fig. 3
   [FH].)
3. **Fixed-N_PW vs restarted FD (Pulay measurement).** Within one relaxation
   branch, FD stress vs analytic stress must agree (test 1); after a restart
   (basis re-selected), the FD-vs-analytic difference at the same geometry is
   the omitted Pulay term; cross-check against the cutoff-dependence of the
   pressure (the PSTRESS wiki recipe [FH]). Red: an implementation whose
   "Pulay-free" claim comes from comparing across restarts — it measures a
   different functional. Catches: policy confusion in the test harness
   itself; VASP-parity comparisons that silently mix branches.
4. **rc-refinement / grid-noise convergence** (PAW expedition test 7/8,
   derivative side): stress and force noise as an atom translates across
   grid points must shrink under radial-grid and double-grid refinement at
   the GPAW-demonstrated ratios (55 meV → <0.15 meV energy; ≤0.006 eV/Å
   force) [SH, PAW §6]. Red: raw real-space projection without restriction.
   Catches: real-space derivative machinery without the smoothness treatment.
5. **Voigt/sign round-trip.** Apply the documented σ convention, build
   (I+εL), recompute, and assert the (1/Ω₀)dE/dε identity componentwise
   *in both Voigt orderings seen in the wild* (ABINIT's and DFTK's are the
   same; assert a deliberately different ordering fails). Red: engineering-
   vs tensor-shear confusion (factor 2 in off-diagonals); sign flip vs QE's
   convention. Catches: §4 rows 1–3.
6. **Absent-stress explicit failure** (design draft SS1): a result-view test
   requesting stress in regimes where it is undefined — 2D zz without
   cutoff-factor strain derivatives, ESM planar restriction (QE reports only
   planar stress there [FH, stress.f90 ESM branch]), USPP+Berry (QE refuses
   [FH]), an exhausted-iteration result — must return absence/failure, never
   a zero tensor. Red: a zero-returning stub. Catches: silent zero-stress
   regression; the consumer-side anchor of the design draft.
7. **Entropy/occupation consistency.** Metal with smearing: force from the
   free-energy functional vs from the band sum; and a broadening ramp under
   a zero-first-and-second-moment scheme must leave forces and stress
   stationary in the broadening width (the cold-smearing statement [FH]).
   Red: forces drifting quadratically with broadening — a missing entropy
   term or a wrong occupation response. Catches: §5 class 6; also the
   occupation-response machinery the response first pass located
   (`ilinear_response.F` eigenvalue-perturbation loop).
8. **NLCC toggle consistency.** Run with partial-core corrections on/off in
   energy and force separately; force must equal FD of the same-toggled
   energy. Red: NLCC energy with NLCC-free force. Catches: §5 class 5, and
   the dataset-consumer matching of the PAW expedition (some datasets carry
   NLCC arrays, some don't).
9. **SCF-correction diagnostic teeth.** At deliberately loose conv_thr,
   assert the sum-rule ratio diagnostic (`|F| < 10·|F_scc|`) fires, and that
   tightening conv_thr drives F_scc → 0 faster than F does. Red: a force
   path without the correction term or the diagnostic. Catches: §2.5
   contract; also validates the CBH implementation itself against the
   residual-based alternative (ABINIT's `gresid`).
10. **Cutoff-kernel stress consistency** — electrostatics report test 8
    (Sohier Eqs. 67–69); referenced here because it is a stress-operator
    test, owned by that report [SH].
11. **Correlated-force oracle.** RPA/MP2 analytic force vs FD of the
    correlated energy with controlled electronic errors; assert five-digit
    agreement at production settings (the paper's own validation pattern
    [FH]) and MD drift bounded as in their Fig. 1. Red: an inconsistent
    non-HF term (e.g. dropped γ^(1) ∂S/∂R) — drift grows in short MD even
    when static forces look plausible. Catches: §7's separate-class
    machinery, including the overlap-derivative term.

## 9. Implementation and reconstruction hazards

Consolidated from this pass's reading; each is a place where a
correct-looking reconstruction silently differs:

- A force evaluation is not a read-only mapping: the VASP driver saves,
  mixes or restores electronic state, and rebuilds atomic operator matrices
  [SH, first-pass ions.md]. The derivative contract must name which
  electronic state (orbitals? mixed density? reconstructed charge?) is
  being differentiated.
- Per-term arrays carry per-term conventions: unit factors (Ha/Ry 2.0, D3's
  −2.0), gamma-only doublings, and volume division placed at reporting
  rather than in the term [FH, QE drivers; SH, VASP first pass for the
  dispersion adapters]. Reconstructing term-by-term from prints without a
  ledger identity is unsafe; anchor with tests 1/2/5.
- The smoothed-cutoff kinetic factor (`qcutz`) makes even the kinetic stress
  policy-dependent [FH, stres_knl.f90]. A "default off" flag is still a
  branch a reconstruction must reproduce or explicitly supersede.
- Real-space vs reciprocal projector derivative paths agree only at
  convergence; `optreal`-style optimization changes the representation
  [SH, PAW expedition §10]. Phase caches keyed by sampling point must be
  invalidated under ion motion [SH, first-pass nonl.F observation].
- Sum rules, symmetrization, drift removal and fixed-coordinate zeroing are
  post-hoc, ordered differently in different codes, and can mask or expose
  errors depending on order [FH, §2.6].
- The noncollinear force/stress paths are separate code with their own
  spinor contractions (GPAW's `_non_collinear_force_contribution`; QE's
  `deeq_nc`/`qq_so`) [FH]. Deriving from the collinear case silently is the
  documented trap class of the geometry/PAW expeditions.
- The entropy force term exists as an explicit assembly ingredient (ABINIT)
  and as an occupation-response loop (VASP response machinery) — it is not
  an optional extra at finite T [FH/SH, §2.3].
- PAW derivative data may or may not be tabulated in the dataset (the
  dataset-consumer contract of the PAW expedition §8 lists moment/overlap
  tables; whether radial derivative tables must be regenerated per consumer
  is an open format question, §10.6).

## 10. Open questions, with return triggers

1. **Nielsen–Martin originals blocked** (PRL 50, 697; PRB 32, 3792; also
   Gomes Dacosta–Nielsen–Kunc J. Phys. C 19, 3163 (1986)). The stress
   construction here rests on ABINIT/DFTK statements and public wiki
   documentation; the NM-vs-strain-derivative equivalence and the virial
   form's fine print (including the recorded Eq. (2) sign erratum [FH,
   m_stress.F90]) remain to be checked against the original. Trigger:
   library/publisher access, or the analytic-stress design tranche.
2. **Pulay 1969 and a rigorous open treatment of Pulay forces in plane-wave
   PAW**: not acquired (§11). The DFPT review's statements and the
   implementations carry the working content. Trigger: writing the
   analytic-derivative specification.
3. **RPA/MP2 stress** (not forces): open; requires the CPHF chain under
   strain and the correlated strain response. Trigger: correlated-stress
   tranche; coordinate with bucket 13's frequency-grid work.
4. **VASP's own derivative kernels** (`force.F` derivative bodies beyond the
   first-pass ranges, `nonlr.F` force/stress bodies, the USPP augmentation
   stress contractions): unread per this pass's scope. Trigger: source-side
   bucket-8 deep pass when designing our kernels (it will also settle the
   VASP-side Voigt/sign conventions by observation, complementing §4).
5. **Quantified incomplete-stationarity force error**: the CBH correction
   and the ratio diagnostic are heuristics; bounds connecting solver
   residuals to force error are owed to the exv-8lk.7 interface (§2.5).
   Trigger: that report's delivery, or the first implementation of the
   diagnostic (test 9).
6. **Dataset-borne derivative tables**: does a consumer regenerate radial
   derivatives or consume stored ones (and at what grid density)? Joins
   PAW expedition open question 3. Trigger: dataset-format design.
7. **Finite-field stress consistency** (Stengel's potential-step vs ∂U/∂d
   check; Maxwell and augmented terms): scheme understood [SH,
   electrostatics §3.6]; tests owned there, not yet re-derived. Trigger:
   finite-field design.
8. **Meta-GGA stress/force terms** (`stres_mgga`, tau-density stress):
   located, not studied. Trigger: bucket-5 expedition's meta-GGA return.
9. **Hubbard/DFT+U forces and stress** (QE `force_hub`/`stres_hub` present
   in both drivers [FH]): the derivative of the occupation-matrix functional
   belongs with the +U expedition; only its assembly position is recorded
   here. Trigger: bucket-5 +U tranche.

## 11. Acquisition record

**Attempted and blocked this pass (recorded, not bypassed):**

- Nielsen–Martin, PRL 50, 697 (1983), "First-Principles Calculation of
  Stress" — OpenAlex record W2052910633: closed, no OA URL, no repository
  fulltext (`any_repository_has_fulltext: false`). Same result on retry as
  the campaign's first pass.
- Nielsen–Martin, PRB 32, 3792 (1985), "Stresses in semiconductors…" —
  OpenAlex W2038201676: closed (PubMed record exists; no fulltext).
- Gomes Dacosta, Nielsen, Kunc, "Stress theorem in the determination of
  static equilibrium by the density functional method", J. Phys. C 19, 3163
  (1986), DOI 10.1088/0022-3719/19/17/012 — closed.
- Pulay, Mol. Phys. 17, 197 (1969) — Taylor & Francis; HTTP 403 on the
  abstract page.
- Francis–Payne, "Finite basis set corrections to total energy pseudopotential
  calculations", J. Phys.: Condens. Matter 2, 4395 (1990) — flagged bronze OA,
  but IOP serves a JS-challenge HTML page to non-browser fetches (two attempts
  with different user agents, both returning HTML not PDF; ~149 kB challenge
  pages, not saved). The cited-DOI confusion: the VASP wiki's reference [1]
  pairs this article's DOI with the Gomes Dacosta title — the two papers are
  distinct and the wiki's link is wrong; recorded here as an errata note for
  anyone following that citation.

**Citation correction propagating from this pass:** the campaign's/bead's
"Nielsen–Martin PRB 32 pair (3792, 3806)" is half wrong: PRB 32, 3806
(1985) is Shum et al. (photoluminescence of InGaAs/AlInAs wells), not
Nielsen–Martin. The geometry-symmetry expedition already flagged the garbled
"PRL 55, 2552" year/volume; the fuller statement: the NM corpus is PRL 50,
697 (1983) + PRB 32, 3792 (1985), and the sibling report's open-questions
table (its §"Access gaps") should be read with this correction. (This report
does not edit that file.)

**No new files were acquired or placed.** Had any succeeded, a new
`papers/exvasperated/forces/` directory was judged cleaner than appending to
`ground-state/` (created during the attempts and removed again when empty —
the directory layout decision is recorded for the next successful pass).
The held papers listed in §1 were all read from existing acquisitions; their
provenance is in the campaign catalogs (`metadata.json`,
`acquisition.json` records), not duplicated here. The rpa-forces PRL carries
a CC-BY license [FH, its cover block], so its text can be consulted freely;
the others are study copies under their own terms.

## 12. Honest limits of this pass

- No VASP source was re-opened beyond the first passes' recorded observations;
  the bucket-8 derivative kernels (`force.F` bodies, `nonlr.F`, the
  augmentation stress contractions) remain unread at body level. This
  expedition re-grounded the *mathematics and the cross-implementation
  structure*; the VASP-internal deep pass is a separate trigger (§10.4).
- Implementation reading was targeted and structural; no reference code was
  built or run, and no numerical experiment ran this pass — every test in §8
  is a proposal with a red-demonstration *design*, not an executed check.
  (The electrostatics expedition's pattern of scratch-script verification was
  not needed here: the central algebra — strain derivative definitions, FD
  error shapes — is either quoted from sources or elementary.)
- The Nielsen–Martin construction is second-hand throughout (§3); the
  recorded ABINIT erratum note about NM's Eq. (2) is itself a source comment,
  not a checked erratum against the paper.
- The PAW one-center derivative story is owned by the atomic-data-paw
  expedition; this report integrated its consequences (rc-boundary,
  quadrature, double-grid) without re-deriving the radial mathematics.
- The correlated-derivative section covers forces in depth (one paper, fully
  read) and stress not at all beyond identifying the gap (§7, §10.3); the
  CPHF-chain algebra was not re-derived.
- The FD/AD guidance rests on the ad-dfpt paper's published data plus the
  DFTK/GPAW/QE structures; no independent derivative experiment corroborates
  it here.
- This is a useful partial pass with explicit triggers; nothing above is
  design approval.

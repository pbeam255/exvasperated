# Deep expedition: nonlocal exchange and dispersion

Bead `exv-8lk.6`, VASP bucket 6. 2026-11-29. This is the focused scientific
re-grounding for the exact-exchange (hybrid) and dispersion-correction
subsystems before their detailed design. It is a research pass: no code was
written, no reference experiment was run, and no tracked file other than this
report was modified. Findings are in my own words; source locations are given
instead of quotations. Quarantined VASP source was not needed beyond the first
pass's published observations; the reference trees inspected are the pinned
open-source archives, extracted read-only to a temporary directory outside the
repository.

## 1. Scope and reading record

Background read in order: `INERTIA.md` (project direction and composition
rules), [reference-campaign ground-state report](../reference-campaign/ground-state.md)
(bucket-6 section), [first-pass nonlocal-interactions report](../../research/first-pass/nonlocal-interactions.md),
and the delivered expedition reports this one integrates with:
[xc-spin-orbital](xc-spin-orbital.md) (the Libxc consumer contract and the
EXX-OEP torque content), [atomic-data-paw](atomic-data-paw.md) (dataset–
consumer contract, `_GW`/`_h` variants), [geometry-symmetry](geometry-symmetry.md)
(k-mesh fold/weight/tolerance machinery), and the forces/stress and
numerical-primitives reports for derivative conventions.

Open literature deep-read (PDF + text extracts in
`papers/exvasperated/ground-state/`, acquisition record in
`nonlocal-exchange-dispersion-acquisitions.json` in the same directory):

- **vdw-df-dion2004** — Dion, Rydberg, Schröder, Langreth, Lundqvist, PRL 92,
  246401 (2004): the vdW-DF kernel construction, `q0` determination, second-
  order expansion. Erratum PRL 95, 109902 (2005) exists; text not acquired.
- **ts-2009** — Tkatchenko, Scheffler, PRL 102, 073005 (2009): density-derived
  C6 coefficients, Hirshfeld volumes, damping analysis.
- **mbd-2012** — Tkatchenko, DiStasio, Car, Scheffler, PRL 108, 236402 (2012):
  self-consistent screening plus the coupled fluctuating-dipole model; energy
  only (forces were explicitly future work).
- **vdw-df2-2010** — Lee, Murray, Kong, Lundqvist, Langreth, PRB 82, 081101(R)
  (2010): vdW-DF2's exchange and kernel changes.
- **vv10-2010** — Vydrov, Van Voorhis, JCP 133, 244103 (2010): the VV10 kernel.
- **vdwdf-fft-romanperez2009** — Román-Pérez, Soler, PRL 103, 096102 (2009):
  the FFT factorization that makes nonlocal-correlation double integrals
  O(N log N) in plane waves.
- **heyd-thesis-2004** — Heyd's Rice thesis: the full HSE derivation (erf/erfc
  split, SR-only mixing, the derivation of the HSE expression from PBE0).
- **exx-singularity-broqvist2009** — Broqvist, Alkauskas, Pasquarello, PRB 80,
  085114 (2009): singularity correction and k-convergence for energies,
  eigenvalues and charge-transition levels. Erratum PRB 81, 039903 (2010)
  corrects Fig. 7.
- **exx-wstc-sundararaman2013** — Sundararaman, Arias, PRB 87, 165122 (2013):
  Wannier-function analysis of the exchange singularity; Wigner–Seitz
  truncation; comparative convergence of the regularization methods.
- **hybrid-pseudopotentials-yang2018** — Yang, Tan, Rappe, PRB 97, 085130
  (2018): pseudopotential generation consistent with a hybrid functional.
- **fast-hybrid-planewave-lin2018** — arXiv:1801.09263: ACE/SCDM-based Fock
  operator compression in plane waves (supplements the campaign's `ace.pdf`).

Read without a local copy (full text served through search, no file stored):
Sorouri, Foulkes, Hine, JCP 124, 064105 (2006) — the FFT pair-density method
for plane-wave exchange with the Gygi–Baldereschi auxiliary-function
regularization. The GPAW "Planewaves and exact exchange" documentation restates
its energy/gradient expressions and is the readable public record.

Reference trees inspected (read-only temp extractions):

- **Libxc 7.1.2** (MPL-2.0): `src/xc.h` (hybrid fields, accessors, flags),
  `src/hybrids.c` (mixing/range initialization), `hyb_gga_xc_hse.c` (the
  HSE03/HSE06/HSE12/HSEsol/HJS family with its ω-convention documentation),
  `hyb_gga_xc_pbeh.c` (global hybrids), `gga_x_wpbeh.c` (short-range PBE
  exchange), `lda_x_yukawa.c`, NLC plumbing in `functionals.c` and
  `gga_xc_vv10.c`, and the generated `maple2c` wpbeh kernel.
- **DFT-D4 4.2.0** (LGPL-3.0-or-later — see §5.4, *not* Apache-2.0):
  `api.f90` (C API), `damping.f90`/`damping/rational.f90`/`atm.f90`,
  `disp.f90` (the full evaluation driver), `model/type.f90`, `reference.f90`,
  `param.f90` (≈245 functional-keyed parameter sets), `data/`, `numdiff.f90`
  (numerical-Hessian test support), version and license files.
- **Quantum ESPRESSO** (GPLv2 root): `PW/src/exx.f90` (direct + ACE drivers),
  `exx_base.f90` (q-grid, kernels, divergence handling), `exx_std.f90`
  (standard route, stress), `paw_exx.f90`, `us_exx.f90` (augmentation-side
  exchange), `Modules/input_parameters.f90` (option values).
- **ABINIT**: `src/56_xc/m_xchybrid.F90` (hybrids for norm-conserving
  pseudopotentials), `src/66_nonlocal/m_fock.F90` (Fock machinery, its
  `use_ACE` option, and its retrieval of hybrid parameters from Libxc).
- **GPAW** (GPL-3.0-or-later): `gpaw/xc/hybrid.py` (mixing conventions,
  Yukawa/CAM parameter table, Γ-only assertion, PBE setups for EXX),
  `gpaw/hybrids/` (k-point machinery, Wigner–Seitz truncated Coulomb, PAW
  exchange, forces), `gpaw/new/pw/hybrids.py`.

Public documentation read (citable, licensed GFDL 1.2 or open): the VASP wiki
pages "Hybrid functionals: formalism", "Downsampling of the Hartree-Fock
operator" and "Coulomb singularity"; the Grimme group DFT-D3 site and its
manual v3.2 Rev 0.

Deliberately unread: the closed-access primaries listed in the acquisition
record's `blocked` section (HSE 2003, Paier et al. 2006, Ángyán–Gerber–
Marsman 2006, Spencer–Alavi 2008, the D2/D3 papers, XDM originals,
MBD@rsSCS); the deep VASP `fock*.F`/`pawlhf.F` bodies beyond what the first
pass published (those limits stand); the `multicharge` EEQ charge-model
dependency of D4 (external subproject, not in the pinned tree's inspected
scope).

## 2. Established mathematics

### 2.1 Hybrid exchange: the general form and what the parameters mean

A hybrid replaces part of the semilocal exchange by the Fock exchange of the
Kohn–Sham orbitals. The VASP public documentation (wiki "Hybrid functionals:
formalism") states the general form all implemented families fit:

    E_xc = a_SR·E_x^HF,SR(μ) + a_LR·E_x^HF,LR(μ)
         + (1−a_SR)·E_x^SL,SR(μ) + (1−a_LR)·E_x^SL,LR(μ) + E_c^SL

with the exactness requirement that the SR/LR split of both the HF and the
semilocal exchange sums back to the unsplit quantities at every μ. The Fock
exchange energy of the periodic system is

    E_x^HF = −½ Σ_{nkσ, mqσ} w_k w_q f_{nk} f_{mq}
             ∫∫ d³r d³r′ φ*_{nk}(r) φ_{mq}(r) v(μ,|r−r′|)
                                  φ*_{mq}(r′) φ_{nk}(r′)

and the corresponding potential is the nonlocal operator
`V_x(r,r′) = −Σ_{mq} f_{mq} v(μ,|r−r′|) φ_{mq}(r) φ*_{mq}(r′)`. Because the
potential is orbital-dependent, hybrids live in the **generalized** Kohn–Sham
scheme (Seidl, Görling, Vogl, Majewski, Levy, PRB 53, 3764 (1996); named in
the wiki): the energy is minimized over orbitals with a nonlocal operator in
the Hamiltonian, and no local exchange potential is formed. This is the
structural difference from the semilocal XC consumer contract of the
xc-spin-orbital report (§5): the hybrid's "XC potential" is a matrix in the
plane-wave basis per k-point, not a grid field — the grid operators and
pointwise kernels of the semilocal path do not cover it.

**Model choices, declared.** Three independent declared choices hide in any
hybrid selection: the mixing fractions (a_SR, a_LR), the screening parameter
μ, and the kernel family used for the split (erf, Yukawa/exponential,
Thomas–Fermi). PBE0 is a = 1/4 with no split (the ¼ from perturbation theory
on the uniform gas, per the construction in Heyd's thesis Eq. 2.1). HSE keeps
SR Fock exchange only and replaces the LR Fock part by LR PBE: the derivation
(Heyd thesis Eqs. 2.1–2.4) splits all four terms of PBE0's exchange exactly,
then drops the two long-range Fock/PBE contributions as small and
near-cancelling, so that the remaining LR coefficient collects to 1·E_x^PBE,LR.
Limits: HSE → PBE0 as μ → 0 and HSE → PBE as μ → ∞ (both stated on the wiki;
they are the primary consistency checks, test T1 below).

### 2.2 The short-range kernels and their Fourier transforms

The wiki and QE source agree on the kernel set; the reciprocal forms I
re-derived and cross-checked:

- bare: `v = 1/r` ↔ `4π/q²` (singular head at q → 0);
- erf-screened short range: `v_SR = erfc(μr)/r` ↔
  `(4π/q²)(1 − e^{−q²/4μ²})`, with the q → 0 limit `(4π/q²)·q²/4μ² = π/μ²`
  finite — screening removes the singular head entirely (derivation:
  `(4π/q)∫_0^∞ sin(qr)·erfc(μr) dr = (4π/q²)(1 − e^{−q²/4μ²})`; also stated
  in the treatise-level public notes and used in QE's `exx_base` kernel code
  as `fpi/qq·(1 − exp(−qq/4ω²))`);
- the long-range complement `erf(μr)/r` ↔ `(4π/q²)e^{−q²/4μ²}` (QE's
  `erf_scrlen` branch);
- Yukawa/exponential: `e^{−μr}/r` ↔ `4π/(q² + μ²)` (QE's `yukawa` branch;
  Libxc's `LDA_X_YUKAWA` implements its pointwise SR-LDA analog with ω = 0.3
  default);
- Gaussian screening (QE's `gau_scrlen` branch) appears only in QE's kernel
  table;
- Thomas–Fermi screening (VASP `LTHOMAS`): μ = k_TF from the valence density,
  with the wiki documenting that VASP computes it from POTCAR valence counts
  and warns the printed value is informational and often not recommended
  (semicore/d electrons overcount screening).

**The s-rescaling consistency requirement.** The short-range PBE exchange
`E_x^PBE,SR(μ)` is not PBE with a truncated Coulomb kernel bolted on: the
reduced gradient argument of the PBE enhancement must be rescaled in a μ-
dependent way, per Henderson, Izmaylov, Scalmani, Scuseria, JCP 131, 044108
(2009). Libxc's `gga_x_wpbeh.c` names this paper explicitly as explaining
"the whole mess with the rescaling of s", and its generated kernel implements
the analytic SR-PBE expression (piecewise polynomials with `erfcx` evaluation)
that follows Heyd's thesis and QE's `wpbe_analy_erfc_approx_grad`. An
implementation that evaluates ordinary PBE exchange pointwise and merely
attaches it to an SR-Fock term implements a *different* functional. This is a
derivative-order-sensitive statement too: the rescaling lives inside the
enhancement factor and propagates into every functional derivative.

### 2.3 The ω convention record (errata chain for HSE)

This is the cleanest errata chain in the bucket, documented independently in
three places that agree:

1. The HSE 2003 paper claimed ω = 0.15 a₀⁻¹. The 2006 erratum (JCP 124,
   219906; content obtained verbatim through AIP's own search record) states
   the code actually used **two** values: ω^HF = 0.15/√2 ≈ 0.106 and
   ω^PBE = 0.15·2^{1/3} ≈ 0.189, and that this applies to *all* published
   ωPBEh and HSE results to date.
2. Krukau, Vydrov, Izmaylov, Scuseria, JCP 125, 224106 (2006) renamed the
   original parameterization HSE03 and introduced HSE06 with a single
   ω = 0.11.
3. Libxc's `hyb_gga_xc_hse.c` carries the whole story in comments (the ω mess,
   the HSE03/HSE06 split, "codes are just as messy as the papers": QE uses
   ω = 0.106 for HSE06; VASP uses ω = 0.3 Å⁻¹ ≈ 0.1587 a₀⁻¹ for its HSE03 and
   0.2 Å⁻¹ ≈ 0.1058 a₀⁻¹ for its HSE06) and implements HSE with *two*
   omegas (one for the Fock part via `cam_omega`, one for the PBE part via
   the auxiliary `wpbeh` functionals), matching the erratum's structure.
   The VASP wiki documents the single tag `HFSCREEN` with HSE03 = 0.3 and
   HSE06 = 0.2 Å⁻¹.

Consequence: a claim "we implement HSE06" binds four numbers (a_SR, and the
screening used on the Fock side, the screening used on the semilocal side,
and the SR-exchange rescaling convention), and cross-code parity requires
stating which convention is live. The XC expedition's parameter-provenance
rule (its §5.6) applies verbatim.

### 2.4 PAW/USPP augmentation side of exact exchange

The plane-wave part of the Fock operator is the pair-density machinery of
§3; inside the augmentation spheres the exchange must be evaluated with the
same kernel on the reconstructed (all-electron-like) quantities. The
independent implementations expose the needed ingredients:

- **QE `paw_exx.f90`**: a nonlocal radial Fock kernel per type and channel
  (`paw_fockrnl`, allocated per type), a one-center exchange energy from the
  projector-carrier overlap densities (`PAW_xx_energy(becphi, becpsi)`), an
  exchange-force accumulator (`PAW_newdxx` producing `deexx`), and explicit
  kernel build/clean routines (`PAW_init_fock_kernel`).
- **QE `us_exx.f90`**: the USPP analog, in G-space and real-space variants
  (`addusxx_g`, `newdxx_g`), structured like the augmentation parts of
  `addusdens`/`compute_becsum`.
- **GPAW `gpaw/xc/hybrid.py` + `gpaw/hybrids/paw.py`**: the PAW correction is
  delegated to the *underlying semilocal functional's* one-center machinery
  (`calculate_paw_correction` of the wrapped XC), the Fock part uses
  `CachedYukawaInteractions(omega)` — Yukawa-transformed projector
  interactions cached per screening parameter — and a `pawexxvv(M_pp, D_ii)`
  contraction of pair-exchange matrices with the one-center density matrix.
  GPAW's hybrids use **PBE setups regardless of the hybrid** (`get_setup_name`
  returns 'PBE').
- **VASP** (first pass, public documentation): `pawlhf.F`/`pawfock.F` build
  the local one-center exchange with a radial cache keyed by species, angular
  channel, screening and range, and four-index radial integrals over partial
  waves with the screened interaction.

The kernel mathematics on the augmentation side is the spherical-harmonic
expansion of the screened Coulomb kernel. For the Yukawa kernel this expansion
is the classical analytic, multiplicatively separable form
`(e^{−μ|r−r′|}/|r−r′|) = Σ_l (2l+1) μ i_l(μ r_<) k_l(μ r_>) P_l(cosθ)`
with modified spherical Bessel functions — separable, hence one radial
function per l. For the erfc kernel the exact expansion (Ángyán, Gerber,
Marsman, J. Phys. A 39, 8613 (2006); the primary is closed-access; the exact
radial function Φ^k(Ξ,ξ) is reproduced and documented in the open papers by
Zapata et al., arXiv:1903.08369, and Lehtola, arXiv:1908.02528) is **not
separable** in (r_<, r_>): the radial function is two-dimensional, and the
published separable approximation is valid only for the smaller scaled radius
ξ = μ r_< ≲ 1.5, with higher-order expansions oscillating spuriously. The
open literature also records that the exact Φ^k is numerically unstable at
small arguments and needs a Taylor-series branch there, and that one printed
sum lower limit in the original is a typo (Lehtola). This is exactly the class
of hazard the first pass saw around VASP's radial screened-interaction cache
(`pawfock.F`): the augmentation-side kernel is a two-dimensional radial object
with a small-argument branch, not a table of 1D functions.

**Why one-center exchange needs the screened kernel at all:** the Fock term
inside the sphere is built from the one-center density matrix D_ij and pairs
of partial waves; with an SR kernel the radial integrals converge inside the
sphere only if the *same* erfc/Yukawa kernel used in the plane-wave part is
expanded there. Using the bare kernel inside the sphere while the plane-wave
part uses an SR kernel is an inconsistent functional — nothing in the input
deck would reveal it; it is a construction discipline (test T9).

**Dataset side.** The PAW expedition's dataset–consumer contract binds here
unchanged: the XC functional of dataset generation is part of dataset
identity; a `_GW`/`_h` variant is a different dataset, not a suffix. The
hybrid-specific facts to add: (a) there is no "hybrid dataset" in practice —
codes consume semilocal-generated datasets (GPAW hard-codes PBE setups for
EXX; the VASP wiki's hybrid pages say nothing about special POTCARs), so the
generation/consumption mismatch is the *normal* mode for hybrids and must be
an explicit, recorded operator choice; (b) the error structure of that
mismatch is the PAW report's list (compensation-density argument validity,
unscreened-potential discontinuity, overlap positivity) *plus* the fact that
the Fock operator sees the semicore channels through the projectors — shallow
d/semicore treatment, the historical weak point of semilocal datasets, enters
the exchange energy directly (the pseudopotential-for-hybrids literature:
Engel–Schmid line, closed access; Yang–Tan–Rappe PRB 97, 085130 (2018),
acquired, shows hybrid-consistent pseudopotentials change fundamental gaps
relative to GGA-generated ones, i.e. the mismatch is measurable, not
cosmetic).

### 2.5 Dispersion-correction families

All families below add to (or modify) the XC energy with a model of the
long-range correlation. For each: the added model, required inputs, and
derivative status.

**TS (pairwise, density-derived C6).** Model: `E_vdW = ½Σ_{A≠B} f_damp(R_AB)·
C6^AB / R_AB⁶` with `C6^AB` from the London/Casimir combination of effective
atomic C6 coefficients, `C6^eff_AA = (V_eff/V_free)²·C6^free_AA`, the effective
volume from a Hirshfeld partition of the ground-state density (ts-2009
Eqs. 4–9), and a Fermi-type damping with steepness d = 20 and one fitted
range parameter s_R per functional. Inputs: density, free-atom reference
densities (for Hirshfeld weights and volumes), free-atom C6/α0 tables.
Derivatives: the C6 coefficients depend on positions through the Hirshfeld
volumes; analytic forces require differentiating the partition. The paper
itself defers the self-consistent potential to future work. The known rough
edge: the Hirshfeld partition is piecewise-smooth at best and its
position-derivative is discontinuous where weights re-rank; the VASP first
pass saw an iterative atomic-charge/volume partition with its own convergence
loop in `vdwforcefield.F` — a second convergence problem whose convergence is
independent of the SCF's.

**D2/D3 (pairwise + CN interpolation + ATM).** D2: fixed empirical C6 pairs,
Fermi damping, no environment dependence (Grimme JCC 27, 1787 (2006), closed;
named via the D3 manual). D3 (Grimme, Antony, Ehrlich, Krieg, JCP 132, 154104
(2010), closed; the Grimme group's public manual is the readable record):
pairwise C6/C8 with **fractional coordination numbers** interpolating between
reference environments (each element has several reference systems with
reference C6 and cutoff radii), zero-damping `f = 1/(1 + 6(R/(s_r,n R0))^αn)`
or Becke–Johnson rational damping `f = R^n/(R^n + (a1 R0 + a2)^n)` with
`R0 = √(C8/C6)`, plus an Axilrod–Teller–Muto three-body term. The manual
records: s6 = 1 for all GGA/hybrid use (only double hybrids rescale it);
α6 = 14, α8 = α6 + 2 fixed; the D3M/D3M(BJ) variants of Smith, Burns,
Patkowski, Sherrill, JPCL 7, 2197 (2016) refit s8, a1, a2 (and add a β) — a
parameter revision to track, functionally an errata-level event at parameter
granularity. BJ damping's documented advantage: no artificial repulsive
forces at short range (the zero-damped form can push atoms; Grimme–Ehrlich–
Goerigk JCC 32, 1456 (2011), closed, abstract read).

**D4 (charge-dependent model; the source-available reference).** The pinned
dftd4 4.2.0 tree shows the full structure. Model: D3's CN interpolation is
extended with **partial-charge dependence**: each element's reference systems
carry reference charges and polarizabilities (charge-model variants `eeq`,
`gfn2`, `eeqbc` in `reference.f90`); the reference weights depend on both the
computed CN and the computed partial charges; atomic C6 coefficients follow.
Partial charges come from an electronegativity-equilibration model (the
external `multicharge` dependency), not from explicit integer oxidation
states — "oxidation-state dependence" is realized as continuous charge
weighting over reference states. Derivatives: the evaluation driver
(`disp.f90`) computes charges with their position and strain derivatives
(`dqdr`, `dqdL`), C6 with CN/charge derivatives (`dc6dcn`, `dc6dq`), then
assembles energy, gradient and σ (stress/virial) analytically, chain-ruling
the charge and CN derivatives back through to the atoms — plus a
coordination-number derivative accumulation step. The API returns energy,
gradient, sigma, and separately pairwise decomposition and a
**numerical Hessian** entry point (`numdiff.f90`, `get_numerical_hessian_api`)
— the reference implementation ships its own finite-difference oracle for
derivative testing. Two implementation observations from `disp.f90` worth
pinning: the two-body term is evaluated with the EEQ charges and the
three-body ATM term is evaluated after **resetting the charges to zero**
before the reference reweighting — a convention choice I did not find stated
in the (closed) periodic-D4 paper; and the damping interface is an abstract
`damping_param` with deferred two-/three-body routines whose signatures carry
*all* derivative outputs (energy, dEdcn, dEdq, gradient, sigma).

**vdW-DF family (modified functional, nonlocal correlation).** Model: a
nonlocal correlation `E_C^nl = ½∫∫ n(r) Φ(|r−r′|; q0(r), q0(r′)) n(r′) d³r d³r′`
where Φ is a plasmon-pole-inspired interaction between density fluctuations
and q0(r) is a local wave number fixed by matching the local xc energy
density of a chosen semilocal reference (dion2004 Eqs. 6–11); the kernel is
evaluated to second order in the selected response quantity, depends on
(r, r′) only through d = |r−r′|q0(r) and d′, and is tabulated. The kernel's
small-argument behavior is constructed to keep the exchange-correlation hole
normalized (charge conservation) and to recover the correct large-q limit.
vdW-DF2 (vdw-df2-2010) changes two things: semilocal exchange (PW86) and the
large-N-asymptote gradient correction inside q0. The spin extension and the
consistent-exchange variant (vdW-DF-cx) exist (named in the Rep. Prog. Phys.
78, 066501 (2015) review record; texts not acquired). Inputs: density,
gradient, the chosen semilocal reference's energy density. Derivatives: the
potential enters self-consistently (the functional is a modified XC term, not
an add-on), and the FFT factorization (below) provides forces; the stress
needs the kernel's q-magnitude derivative — the first pass saw exactly such a
term in `vdw_nl.F` and left full cell-derivative auditing open.

**The FFT factorization (Román-Pérez–Soler).** The double integral is
evaluated by expanding each auxiliary density field in a sum of Gaussians
(whose Fourier transforms are analytic), turning the kernel interaction into
convolutions evaluated by FFT in O(N log N) (vdwdf-fft-romanperez2009). This
is the scheme VASP's `vdw_nl.F` implements (first pass: auxiliary
interpolation functions, Fourier tables, per-channel convolutions). The
expansion order is a convergence knob with its own error, independent of the
physical functional.

**VV10 / rVV10.** Model: a kernel Φ = −(3e⁴/2m²)·1/(g·g′·(g+g′)) with
`g = ω0(r)R² + κ(r)` (vv10-2010 Eqs. 2–6), ω0 combining the local plasma
frequency with a local "gap" frequency from the reduced gradient (parameter C)
and κ = b·ω0 (parameter b); designed so the R → ∞ limit reproduces the
London tail from the model polarizabilities. Inputs: density, gradient, b and
C. Libxc exposes exactly these as `nlc_b`/`nlc_C` (`xc_nlc_coef`) with an
NLC flag convention — the *double-integral kernel evaluation is the caller's
job*; Libxc provides the parameters and the semilocal part. rVV10
(Sabatini, Gorni, de Gironcoli, PRB 87, 041108(R) (2013); abstract-level)
revises the kernel for plane-wave use via the Román-Pérez–Soler route. VV10
is the NLC term paired with SCAN-family meta-GGAs in practice (SCANL/rVV10
combos appear in Libxc's NLC-flagged functionals).

**MBD (many-body).** Model: atomic polarizabilities from TS, then
self-consistent screening of the dipole–dipole interaction (SCS equation),
then the coupled fluctuating-dipole model: a 3N-dimensional quadratic
Hamiltonian of coupled harmonic oscillators with dipole coupling
`T^0_pq ∝ ∇_rp ⊗ ∇_rq W0(r_pq)`, `W0(r) = β[1 − exp(−r/R_vdw^pq)]/r`,
diagonalized exactly; `E_vdW = ½Σ ħω̄_p − ½Σ ħω^SCS_p` — the zero-point energy
difference between coupled and uncoupled oscillators, derivable from the
ACFDT formula under the stated pole structure (mbd-2012 Eqs. 5–7). One
range-separation parameter β per parent functional (2.56 for PBE, 2.53 for
PBE0 in the paper). Inputs: density (through TS volumes/polarizabilities),
coordinates, cell. Derivatives: the 2012 paper is energy-only and states
"work to derive the self-consistent MBD potential and forces is in progress";
forces/stress are follow-up work (the libmbd wrapper in VASP requests forces
conditionally — first pass). Applicability: finite-gap systems (the SCS/CFDM
construction assumes a gap).

**XDM.** Pairwise (+ higher-order) coefficients from the electron density's
exchange-hole dipole moments (Becke–Johnson line, closed access; named via
the D3 manual's references and code documentation). Not read; recorded as a
family with the same composition shape as TS/D3 (add-on, density inputs,
pairwise damping).

### 2.6 Composition shape: added term vs modified functional

Two structurally different composition contracts exist, and they must not
share one interface:

1. **Add-on correction** (TS, D2/D3/D4, MBD, XDM): `E_total = E_DFT +
   E_disp(n or {R_A}, cell)`. The XC functional is untouched; the correction
   has its own inputs (density-derived quantities, geometry, cell) and its
   own derivative chain. Self-consistency is a *choice*: TS/D3-type terms can
   be evaluated post-hoc or fed into the SCF potential (TS 2009 explicitly
   deferred self-consistency; D4's charge model is self-consistent with the
   geometry by construction through EEQ charges but its density dependence
   enters only through the partition quantities).
2. **Modified functional** (vdW-DF family, VV10/rVV10 as NLC of a parent
   functional): the correlation energy density is nonlocal and enters the SCF
   potential; skipping the potential evaluation is not an option, and the
   exchange functional choice is part of the model (vdW-DF2's PW86 is a
   declared ingredient, not a switch).

Per the design draft's composition rules (product/sum types, unsupported
combinations rejected at construction), a hybrid+dispersion selection is a
record with explicit fields: parent semilocal functional, Fock mixing record
(§4), dispersion model variant (a sum type carrying its own parameters), and
the declared self-consistency mode of the correction. "PBE0 + D4" and "HSE06
+ TS" are different records whose incompatible fields (e.g. D4's BJ damping
keyed to a specific parent functional parameterization) must fail
construction when mismatched, not silently re-key.

## 3. The EXX k-sampling problem

### 3.1 Where the difficulty comes from

Writing the Fock matrix elements in a plane-wave basis (wiki; Sorouri et al.
Eq. 7; GPAW docs):

    V_k(G,G′) = −(4πe²/Ω) Σ_{mq} w_q f_{qm} Σ_{G″}
        C*_{qm}(G′−G″) C_{qm}(G−G″) / |k − q + G″|²

Three structural facts follow and do not depend on implementation:

- **Cost is quadratic in the k-mesh**: each of the N_k Fock evaluations
  sums over N_k q-points, on top of FFT work. A mesh adequate for PBE is
  unaffordable for PBE0 — this is the accepted reason screening matters
  (Paier et al. 2006, closed; the claim is restated in every open source
  above).
- **The kernel has an integrable singularity** at q = k, G″ = 0. A finite
  quadrature converges slowly: the omitted q = 0 head decays like
  O(N_k^{−1/3}) (taxonomy in the 2026 arXiv:2609.00203 preprint's
  introduction, consistent with the WSTC paper's analysis).
- **The pair density is a product of two orbitals**: the overlap density's
  plane-wave extent is twice the orbital cutoff — the exchange evaluation
  needs a double-size FFT grid (the electrostatics report's double-grid rule,
  seen again here).

### 3.2 The regularization taxonomy, with claimed convergence

From the WSTC paper (which proves the statements about its own and compares
the others), the Broqvist paper, the 2609.00203 taxonomy, and the VASP wiki:

| Method | Idea | Claimed asymptotics | Where used (public record) |
| --- | --- | --- | --- |
| Auxiliary function (Gygi–Baldereschi 1986; generalizations by Carrier et al.) | add/subtract a reference term with the same 1/q² head; treat the head's BZ integral analytically | O(N_k^{−1}) — dipole–dipole coupling to artificial images limits it | QE default (`exxdiv_treatment = 'gygi-baldereschi'`, plus `x_gamma_extrapolation` 8/7 head factor); GPAW docs; Sorouri (Gaussian auxiliary `F(k) = Σ_G e^{−α|k−G|²}/|k−G|²`) |
| Probe-charge Ewald | compensate the head with a probe-charge Ewald energy | O(N_k^{−1}) | VASP `HFALPHA` (wiki) |
| Spherical truncation (Spencer–Alavi PRB 77, 193110 (2008)) | truncate `1/r` at R_c: `V(q) = (4π/q²)(1 − cos(qR_c))`, `V(0) = 2πR_c²`, default `R_c = (3N_kΩ/4π)^{1/3}` | rapid for high-symmetry insulators; degrades for low symmetry; not recommended for lower-dimensional systems | VASP `HFRCUT` (wiki); CP2K's TC operator |
| Wigner–Seitz truncation (Sundararaman–Arias) | truncate on the WS cell of the k-sampled superlattice | **exponential** in N_k for all but zero-temperature metals (proved, from Wannier localization); total energy then limited only by orbital tails | GPAW `gpaw/hybrids/wstc.py` (cites the paper); not implemented in VASP per the wiki |
| Screened exchange (HSE-type) | the SR kernel's head is finite by construction | superior k-convergence, documented empirically; no singularity to regularize | all hybrid codes |
| Staggered meshes | evaluate exchange between mutually shifted meshes | named in the 2026 taxonomy; not read further | — |

The WSTC paper's analysis is the one to internalize: at finite k-mesh the
orbitals are periodic on an N_kΩ supercell, the pair densities acquire image
copies, and the exchange error is the spurious interaction of each pair
density with its images through the long-range kernel. Any kernel
regularization is a choice of which images to remove; truncation removes them
all (exponential convergence), while auxiliary-function methods only remove
the leading term (algebraic). In zero-temperature metals all methods converge
equally poorly (L^{−2}) because the orbital tails themselves dominate —
regularization cannot fix that; only electronic temperature (Fermi
smearing — the stationary-electronic report's territory) can.

### 3.3 The sampling conventions codes actually use, and what each claims

- **VASP**: a full k-mesh for bands; for exchange, a possibly reduced q-mesh
  via integer factors `NKRED`/`NKREDX/Y/Z` (C₁C₂C₃-fold cost reduction,
  documented on the wiki with the derivation R_max = 2/μ and the
  supercell↔Γ-only equivalence: an N-cell supercell with Γ-only exchange is
  *exactly* equivalent to a primitive cell with an N-point q-mesh for a
  kernel of range R_max, when the image distance exceeds 2R_max). The wiki
  explicitly claims: the reduction is safe for insulators with range-separated
  functionals; in metals and doped systems it "must be used with great care
  … results might be wrong", and it documents the mechanism (the reduced
  q-sum collapses the exchange to the single-k self-term, which
  under-cancels self-interaction for states with occupancy < 1 and pulls
  occupied states down), with a TiO₂ two-electron numerical example and the
  instruction to always double-check without downsampling. The wiki also
  recommends special few-point meshes (bcc-like 2 points, fcc-like 4 points)
  generated from supercells, for HF-type calculations on doped systems.
- **QE**: a separate EXX q-grid (`nq1,nq2,nq3`, defaulting to the k-mesh
  divisions), a mapping of each k + q onto stored representatives with
  symmetry reconstruction (`exx_base` grid init and `index_sym` bookkeeping —
  composing with the same symmetry machinery the geometry report describes
  for k-meshes), the Gygi–Baldereschi default divergence treatment with
  selectable alternatives, and per-kernel Fourier forms (§2.2).
- **GPAW**: the legacy EXX implementation is Γ-point only (an explicit
  assertion in `hybrid.py`); k-point hybrids live in the separate
  `gpaw/hybrids/` module with Wigner–Seitz truncated Coulomb and its own
  k-point/symmetry handling. The claim structure is the WSTC paper's.
- **ABINIT**: Fock module with an ACE option flag; hybrids only with
  norm-conserving pseudopotentials; hybrid parameters pulled from Libxc.
- **ACE compression** (orthogonal to sampling): the exchange operator is
  compressed to a small subspace built from exchange-applied orbitals
  (Lin's ACE; campaign `ace.pdf`, plus arXiv:1801.09263 and QE's
  `aceinit`/`aceupdate`/`vexxace` family; VASP `fock_ace.F` in the first
  pass). Compression interacts with sampling: the construction subspace is
  built at specific k-points and must be refreshed as orbitals change — the
  first pass's "construction space and lifetime" caveat.

**The brief's "SRH/covariant-interpolation" naming.** I could not locate any
accessible source that uses "covariant interpolation" as a term of art for
the EXX k-sampling, and I will not invent a pedigree for it. The documented
conventions that the phrase plausibly refers to are the ones above: the
k-centered evaluation of the exchange at each band k (the q-sum taken on a
mesh tied to k — the structure the wiki's formulas and QE's k+q mapping
describe), the fixed coarser EXX q-mesh (QE), the integer downsampling (VASP
NKRED), and the compressed operator (ACE). Flag for the parent session to
reconcile the intended referent, as with the XC expedition's "PPF" flag.

### 3.4 What converges and what cannot

Summary of the honest convergence picture (each entry sourced in §3.2–3.3):
for insulators, exchange k-convergence can be made exponential (WS
truncation) or at least as good as semilocal (screened exchange);
auxiliary-function regularization caps hybrids at the semilocal mesh quality
one mesh refinement worse; downsampling changes the *functional* (an
approximation, not a numerical parameter) and has a documented failure mode
on doped systems; metals at T = 0 converge poorly for every method because
the orbital tails, not the kernel, dominate. Any "hybrid converged at Γ-only"
claim must therefore be read as: screened functional + insufficient sampling
tolerated + (possibly) downsampling — three declared approximations stacked.

## 4. Hybrid consumer-contract draft

A proposal to bind our own hybrid evaluation, consistent with the XC
expedition's contract (its §5) and the design draft's composition rules.

1. **The Fock mixing record is part of the declared model.** Fields: kernel
   family (bare | erf-SR | Yukawa | TF), mixing fractions a_SR and a_LR,
   screening parameter(s) — one or two omegas, explicitly (the HSE erratum
   structure) — and the SR-semilocal-exchange convention (with or without
   the Henderson s-rescaling; which one is a different functional). Named
   functionals map onto records with pinned provenance (HSE06 = the
   Krukau parameterization, ω = 0.11 a₀⁻¹; the VASP `HFSCREEN` Å⁻¹
   conventions recorded as the compatibility layer, distinct from the
   Libxc/original definitions).
2. **Generalized-KS declaration.** A hybrid selection declares the nonlocal
   Fock operator as the exchange potential; queries for a "local exchange
   potential" fail explicitly (OEP is a different method, with its own force
   structure — Contant, Hellgren, PRB 110, 125110 (2024), arXiv:2406.01487,
   shows the extra Hellmann–Feynman term that nonlocal pseudopotentials
   require under OEP's constrained optimization).
3. **Derivative deliverables are stated per term.** The Fock term's
   contributions: action on orbitals (the `V_k(G,G′)` application), band
   energy contribution, forces and stress (QE's `exx_stress_std` exists;
   VASP's `fock_frc.F` entry and the one-center derivative accumulators —
   the first pass's eligibility checks are the visible part). The
   WIEN2k-derived open lesson (Tran et al., CPC 179, 784 (2008); read via
   the open hosted PDF): omitting the orbital-dependent term's Pulay-like
   one-center contribution breaks action–reaction *within the same total
   energy* — a red-demonstrable force-consistency requirement (T9).
4. **k-sampling policy is part of the record.** The q-mesh (default: equal
   to the band mesh), regularization method and its parameters (auxiliary/
   truncation radius), any downsampling factors, and the electronic
   temperature if invoked for the metal-tail problem. A calculation that
   downsampled is not the same calculation as one that did not — the wiki's
   TiO₂ numbers are the red demonstration (T7).
5. **Libxc as the semilocal/pointwise backing only.** Libxc 7.1.2 provides:
   family flags for hybrids; `cam_alpha/cam_beta/cam_omega` on the functional
   struct with documented short-range-fraction convention (SR fraction =
   α + β, LR fraction = α); accessors `xc_hyb_exx_coef`, `xc_hyb_cam_coef`;
   NLC parameters `nlc_b`, `nlc_C` via `xc_nlc_coef` with the kernel
   evaluation left to the caller; SR-PBE exchange as an evaluatable GGA
   (`GGA_X_WPBEH`) including its rescaled-s kernel and second derivatives.
   It does *not* provide: the Fock operator, any k-space machinery, the
   VV10 double integral, or noncollinear hybrids. The contract is therefore:
   our Fock machinery consumes Libxc's mixing record and SR-semilocal
   pointwise pieces, and owns everything k-space, everything
   augmentation-side, and everything nonlocal-correlation. ABINIT's
   `m_fock.F90` (reading hybrid parameters back out of Libxc) is the
   independent-implementation confirmation that this split is the
   workable shape.
6. **PAW side binds the dataset contract.** The one-center exchange uses the
   screened-kernel radial expansion (separable for Yukawa; the two-
   dimensional Ángyán Φ^k with a small-argument branch for erfc); the
   dataset's XC-generation identity and `_h`/`_GW` variant status are
   recorded per the PAW report's table; the hybrid-specific statement is
   that semilocal-generated datasets with hybrid consumption is the normal,
   declared mode, and its measurable cost is known from the
   hybrid-pseudopotentials literature (§2.4).
7. **Spin.** The Fock exchange in a noncollinear calculation produces the
   EXX torque naturally (xc-spin-orbital report §4, C5): the Fock operator
   is spinor-valued and no pseudo-collinear shortcut exists for it. Any
   noncollinear hybrid support inherits the spinor machinery question from
   that report's open item 3.

## 5. Dispersion composition contract

1. **Model variant is a sum type.** `DispersionModel = TS | D2 | D3{damping:
   zero|BJ|D3M|D3MBJ} | D4{charge_model: eeq|gfn2|eeqbc|zero, damping:
   rational, params} | MBD{beta} | NLC_VV10{b, C} | XDM | none`, each
   carrying its parameters with provenance. No boolean soup ("D4 on/off") —
   D4 with zero charges (D4S/D4(0)) is a *different model* with different
   reference-weighting semantics, as the dftd4 API itself distinguishes
   (`new_d4_model_api` vs `new_d4s_model_api` vs custom-charge models).
2. **Inputs and ownership.** Every family declares its inputs: geometry and
   cell (all); density and gradient (TS, vdW-DF, VV10, XDM); coordination
   numbers (D3/D4); partial charges (D4 with a charge model); free-atom
   reference tables (TS, D3/D4, XDM). The correction owns no electronic
   state unless declared self-consistent; it consumes either owned density
   handles (ownership handoff per the project's data rules) or geometry
   only.
3. **Derivative contract.** Each model states what it provides analytically:
   D4 — energy, forces, stress, pairwise decomposition, with the
   charge/CN chain-rule terms included and a shipped numerical-Hessian
   oracle; D3 — forces (paper-claimed), ATM variant-dependent; TS — forces
   through the Hirshfeld partition derivative (piecewise-smooth; the
   partition's convergence loop, where present, is part of the derivative
   chain); MBD — energy in the founding paper, forces as follow-up (our
   adapter story must not assume them); vdW-DF/VV10 — self-consistent
   potential, forces, stress through the FFT scheme with the kernel's
   q-derivative in the stress. A model without analytic derivatives fails
   force queries explicitly rather than silently finite-differencing.
4. **Licensing record (exact).** The pinned dftd4 4.2.0 is **LGPL-3.0-or-
   later** — every source file carries the SPDX header, `meson.build`
   declares `license: 'LGPL-3.0-or-later'`, the Python package metadata
   matches, and the tree contains both GPL-3.0 and LGPL-3.0 license texts.
   It is **not** Apache-2.0 (the acquisition prompt's guess is corrected
   here). Consequence for adoption: LGPL is a weaker copyleft than the
   project's Apache-2.0 default tolerates cleanly for *linking*; per the
   workspace rule that library adoption is discussed on merits before
   adoption, the realistic options are (a) an external, process-separated
   comparison oracle (kept inert per the research-bench rules), or (b)
   independent implementation of the model with *parameter data* treated as
   the scientific record (the parameter tables' own licensing is a separate
   question — the dftd4 parameter sets are embedded source, and the Grimme
   group's D3 parameter distribution is published for use with their
   programs; provenance must be recorded either way). Libxc (MPL-2.0) is
   the already-recorded comparison point for the same pattern.
   D4's parameter provenance in the pinned tree: ≈245 functional-keyed
   parameter sets in `param.f90`, several carrying date-stamp comments;
   parameter identity is part of model identity (test T11).
5. **Consistency with the parent functional.** D3/D4 damping parameters are
   fitted per parent functional; TS's s_R likewise; MBD's β likewise. A
   mismatched (parent functional, parameter set) pair must fail
   construction. The VASP first pass's observation that the in-tree
   parameter selector reuses tables by functional identity is the shape of
   this rule; the manual's s6 = 1 rule for GGA/hybrids is a domain
   constraint to encode.

## 6. Implementation and reconstruction hazards

- **Two-omega HSE reconstructed as one-omega.** The 2003/2006 erratum
  structure (§2.3) means several "HSE" implementations in the wild differ;
  a reconstruction must pin which convention it ships and record it (the
  Libxc comment records QE and VASP divergences verbatim).
- **SR-semilocal exchange without the s-rescaling.** Silent implementation
  of a different functional (§2.2). The generated Libxc kernel shows the
  rescaling is inside the enhancement factor and its derivatives — not a
  post-hoc multiplication.
- **Singularity treatment treated as a knob, not a model change.**
  Regularization methods converge differently (§3.2); switching them changes
  the discretization error, not the functional — except downsampling (NKRED),
  which changes the functional. These two must not be conflated in
  interfaces or in parity comparisons.
- **Downsampling in doped/metalled systems.** Documented wrong-answer mode
  with a public numerical example (§3.3); any implementation offering
  reduced q-meshes inherits the hazard and the "double-check unpermuted"
  requirement.
- **Augmentation-side kernel inconsistency.** Bare kernel in the spheres
  with SR kernel outside (or vice versa), or a separable approximation of
  the erfc kernel applied beyond its ξ ≲ 1.5 validity, or the small-argument
  branch omitted (the exact Φ^k is unstable at small arguments and *needs*
  the Taylor branch) — all silent (§2.4).
- **Charge/CN chain-rule omissions in D4 forces.** Freezing charges or CNs
  under displacement (dropping `dqdr`/`dqdL`/`dc6dcn`/`dc6dq` terms) gives
  forces that are *almost* right and wrong in exactly the chemically
  interesting direction (charge transfer responds to geometry). The dftd4
  tree's own numerical Hessian is the red-demonstration tool (T10).
- **ATM-term convention drift.** The pinned implementation evaluates the
  three-body term with zero charges (§2.5); a reconstruction assuming
  charge-weighted ATM will differ; neither choice is "the paper" until
  checked against the (closed) periodic-D4 text (open question).
- **Parameter fallbacks.** Both the VASP first pass (coordination-weight
  interpolation falling back to the closest valid reference below a
  threshold) and the D3 manual (own-parameter files) show fallback paths
  that make a slightly-wrong input run anyway. Parameters must be resolved
  by exact match with recorded provenance; fallback = explicit event.
- **NLC double-integral ownership.** Consuming Libxc's `nlc_b`/`nlc_C` and
  assuming the library evaluates VV10's kernel would produce an energy
  missing the entire nonlocal term; the flag/check convention
  (`XC_FLAGS_NLC`-family, accessor presence) is the guard.
- **Γ-only assumptions inherited from semilocal infrastructure.** GPAW's
  legacy EXX asserts Γ-only; the failure to assert in our own code would
  silently produce Γ-only exchange for a multi-k deck (the wiki's doped-cell
  example is essentially this failure at NKRED limit).
- **Stress conventions in external adapters.** The first pass flagged the
  dispersion adapters' lattice-derivative transformations lacking an
  immediate volume division; the σ-vs-stress convention must be traced per
  adapter before treating outputs as pressure (ties to the forces/stress
  report's nine consistency classes).
- **Version-dependent input semantics.** The wiki records that `BEXX` (the
  long-range mixing) was only introduced in VASP 6.6.0, `HFSCREEN` only
  applies to three semilocal families, and the printed Thomas–Fermi vector
  is informational only — parity work must pin the version, exactly as the
  XC contract's rule 6 requires.

## 7. Proposed discriminating tests

Proposals only; none executed. Red demonstrations name the violation each
catches; teeth come at implementation time.

1. **Screening limits.** HSE(μ) energies → PBE0 as μ → 0 and → PBE as
   μ → ∞ (both limits documented on the wiki; the second is subtle
   numerically — the LR semilocal part must assemble back to full-range PBE
   exchange). Red: an SR/LR assembly that double-counts the (1−a) factors,
   or a "screened PBE" that does not rescale s.
2. **Kernel transform identities.** Numerically Fourier-transform
   `erfc(μr)/r` on a grid; compare against `(4π/q²)(1 − e^{−q²/4μ²})` and
   assert the finite head π/μ² at q = 0 is used. Red: bare `4π/q²` at the
   head (NaN or slowly-converging noise), or a truncation kernel whose
   q = 0 value disagrees with its real-space form.
3. **Henderson-rescaling detection.** Evaluate the SR-PBE exchange kernel
   with and without the rescaling on controlled densities; the difference
   must match the two-variant structure Libxc keeps (`wpbeh` vs plain PBE).
   Red: an implementation whose "HSE" semilocal part equals plain PBE
   exchange pointwise.
4. **Parameter-provenance pins.** For HSE03/HSE06, assert the shipped
   (a_SR, ω^HF, ω^PBE) record against both the Krukau and VASP-wiki
   conventions and fail if the record is ambiguous. Red: swapping
   0.106 ↔ 0.1587 passes any energy-level test at moderate μ — only the
   record check catches it.
5. **One-electron self-interaction.** A one-electron system at full Fock
   mixing must cancel its self-Hartree exactly; the exchange eigenvalue
   behavior follows the exact-exchange structure. Red: occupation-weighted
   Fock sums that double-count orbital pairs (the ½ and weight conventions
   of §3.1).
6. **Energy/operator consistency of the Fock term.** For fixed orbitals,
   δE_x/δc*_{knG} must equal the applied Fock action (the Sorouri/GPAW
   gradient expressions are the contract). Red: mismatched Ω/Ω_s or
   missing w_q factors — invisible in energies, visible in forces.
7. **Downsampling failure reproduction (kept red).** Doped cell + reduced
   q-mesh must reproduce the documented occupancy/level shifts (the wiki's
   TiO₂ example) *if* we offer downsampling; the test then enforces the
   warning path (explicit hazard in output) rather than silence.
8. **Regularization convergence-order audit.** Fixed insulator; E_x vs N_k
   under auxiliary, spherical-truncation and WS kernels; assert the
   documented asymptotics (algebraic vs exponential). Red: a "WS"
   implementation whose kernel lacks the image-removal property (e.g.
   wrong WS-cell construction for skew cells — the geometry report's fold
   rules apply here too).
9. **PAW one-center exchange consistency.** One-center Fock energy from the
   D_ij contraction vs explicit radial integration of the expanded kernel;
   angular triangle/parity restrictions exercised; screened kernel present
   on both sides of the sphere boundary. Red: bare/SR kernel mismatch, or
   l-coupling bookkeeping errors (the first pass's `pawfock.F` cache keyed
   without radial-grid identity is the cautionary shape).
10. **Hybrid force consistency.** Finite-difference of E_x vs analytic
    forces including the one-center Pulay-like term; action–reaction on a
    two-atom cell. Red: the Tran et al. documented omission breaking
    action–reaction.
11. **D4 derivative oracle.** Reproduce the dftd4 pattern: numerical Hessian
    (or force/stress finite differences) vs the analytic chain including
    charge and CN derivatives. Red: a charges-frozen force implementation
    (§6 hazard) — the error appears exactly where charges respond to
    geometry.
12. **D4 parameter-match rejection.** Construct a calculation whose parent
    functional/parameter-set pairing is mismatched (D3(BJ) numbers into a
    D4 record); construction must fail. Red: silent nearest-match fallback
    producing a plausible number.
13. **ATM-charge convention pin.** Evaluate the three-body term with
    zero-charge and charge-weighted weightings; the implementation must
    ship exactly one, recorded, and the test asserts which. Red: a
    refactor that flips the convention silently.
14. **vdW-DF hole constraints.** The kernel's construction constraints
    (charge conservation of the hole, correct large-q behavior) checked on
    tabulated kernels; the uniform-density limit of q0(r) consistent with
    the reference energy-density matching condition. Red: a mis-tabulated
    kernel whose hole integrals drift from normalization.
15. **Nonlocal-correlation potential consistency.** For VV10/vdW-DF via the
    FFT route: δE/δn equals the SCF potential built from the auxiliary
    expansions, at the expansion order claimed. Red: potential/energy
    inconsistency from mismatched expansion orders (the Román-Pérez
    expansion order is a convergence knob on *both*).
16. **MBD gap-applicability guard.** Feed a metallic-like density (zero gap
    in the SCS construction); the model must fail or warn per its declared
    finite-gap domain rather than return a number. Red: silent evaluation
    through an ill-conditioned coupled-oscillator diagonalization.

## 8. Open questions with return triggers

1. **"SRH"/"covariant interpolation" referent.** No accessible source uses
   the term as a named method (§3.3). The documented convention space is
   mapped; if the brief intends a specific paper (e.g. something in the
   closed Paier/Marsman corpus), the parent session should name it and we
   should acquire that text. Trigger: parent reconciliation; hybrid design.
2. **D4 ATM charge convention vs the periodic-D4 paper.** The pinned code
   resets charges before the three-body term; the (closed) 2021 PCCP text
   is the record to check. Trigger: D4 implementation planning.
3. **Two-omega vs one-omega HSE for our product.** Libxc supports the
   two-omega structure; the VASP compatibility layer exposes one
   `HFSCREEN`. Both are recorded conventions; the choice binds parity
   targets. Trigger: hybrid functional design.
4. **PAW dataset policy for hybrids.** Semilocal datasets consumed with
   hybrids is the universal practice; whether to offer hybrid-consistent
   dataset generation (Yang–Tan–Rappe shows the measurable stakes) is a
   product question. Trigger: atomic-data/dataset generation design;
   hybrid implementation planning.
5. **OEP vs generalized-KS scope.** Everything here is generalized-KS
   (nonlocal Fock operator). Local exchange potentials (OEP) have their own
   force structure (Contant–Hellgren's extra pseudopotential term) and are
   a separate capability decision. Trigger: XC potential design; response
   bucket.
6. **MBD forces/stress and libmbd capabilities.** Unverified; the founding
   paper is energy-only. Trigger: many-body dispersion implementation.
7. **vdW-DF stress and spin variants.** The kernel's full strain derivative
   and the spin-polarized kernel (PRL 115, 136402) are unexamined (closed
   text). Trigger: dispersion stress implementation.
8. **Noncollinear hybrids.** The Fock operator is spinor-native (no
   pseudo-collinear shortcut); composition with the C1–C6 taxonomy of the
   XC report is unexplored in the sources read. Trigger: noncollinear
   design (XC report open item 2/3).
9. **XDM and D3 primary texts.** Closed; the families are positioned
   through open records only. Trigger: dispersion-family selection for v1.

## 9. Acquisition record

Full records (URL, SHA-256, bytes, license, provenance) are in
`papers/exvasperated/ground-state/nonlocal-exchange-dispersion-acquisitions.json`.
Acquired this expedition (PDF + pdftotext extract): vdW-DF original (Dion
2004, Chalmers author copy), vdW-DF2 (arXiv), TS 2009 (MPG.PuRe), MBD 2012
(MPG.PuRe, CC-BY), VV10 (arXiv), Román-Pérez–Soler FFT scheme (arXiv), Heyd
thesis (Rice author host), Broqvist 2009 singularity study (arXiv, erratum
recorded), Sundararaman–Arias WSTC (arXiv), Yang–Tan–Rappe hybrid
pseudopotentials (institution-hosted publisher PDF), Lin 2018 fast plane-wave
hybrids (arXiv). One file deleted during acquisition: a guess at
arXiv:1503.03914 turned out to be an unrelated mathematics paper and was
removed; the "vdW-DF made simpler"/spin-extension PRL (115, 136402) remains
unacquired. Sorouri–Foulkes–Hine 2006 was read in full through the
search-served published text; the institutional PDF endpoint resisted
programmatic download, so no local copy is stored (recorded, not bypassed).

Blocked, recorded not bypassed (details in the JSON): HSE 2003 + erratum
(erratum content obtained through AIP's own search record), Paier et al.
2006, Marsman et al. 2008 review, Ángyán–Gerber–Marsman 2006 (exact
expansion obtained through the open papers that reproduce it), Engel–Schmid
2009 and the Engel-line pseudopotential papers, D2/D3 primaries (the Grimme
group's public D3 manual is the parameter record), BJ-damping paper,
MBD@rsSCS, XDM primaries, Spencer–Alavi 2008 (kernel formula obtained via
the VASP wiki's citation of it), Gygi–Baldereschi 1986, the
dielectric-dependent-hybrid papers. One citation-hygiene observation: the
D3 paper's volume is quoted as both 132 and 133 in the literature (the
Grimme group's own pages disagree); the correct record is JCP 132, 154104
(2010) per AIP.

No downloaded program was built or executed; the pinned trees were extracted
read-only to `/private/var/folders/…/T/opencode/exv8lk6/` and not modified.

## 10. Honest limits

- The quantitative core of the k-sampling section rests on a small set of
  fully read papers (WSTC, Broqvist, Sorouri, plus the wiki/GPAW/QE
  records); the O(N_k^{−1/3}) omitted-head scaling and the O(N_k^{−2})
  curvature-improved auxiliary scaling are taken from the 2026 taxonomy
  preprint's framing, not independently re-derived. The WS-exponential
  claim is proved in the WSTC paper itself.
- HSE's derivation is grounded in the Heyd thesis (a thesis, not the
  journal text) plus the erratum's own wording and Libxc's comments; the
  three agree, but the 2003 paper itself was not read.
- The PAW augmentation-side analysis is assembled from four independent
  implementations' public code structure (QE, GPAW, VASP first pass,
  ABINIT) plus open reproductions of the Ángyán expansion; the VASP
  implementation's own augmentation-exchange bodies remain first-pass
  depth only.
- D4 was read structurally and at driver level; the external
  `multicharge` EEQ model, the reference-data generation provenance (which
  calculation produced the tabulated reference C6/α), and the 2019/2021
  papers' statements about the ATM term were not verified.
- Dispersion-family derivative claims are taken from the sources' own
  statements and the dftd4 code; no derivative was numerically checked
  here, and the TS/Hirshfeld nonsmoothness and vdW-DF stress questions are
  carried open.
- Every test in §7 is a proposal; nothing was run anywhere in this
  expedition.
- The composition contract (§5) is drafted from the design draft's rules
  and the observed API shapes; it binds nothing until the subsystem design
  adopts it.

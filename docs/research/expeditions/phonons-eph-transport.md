# Phonons, electron–phonon coupling and transport: focused expedition

Bead `exv-8lk.11`. 2026-11-29. Research only: no code written, no reference
experiment run, no tracked file modified except this report. Perturbo source was
not acquired (individual registration required, per standing decision); the
Perturbo method paper and GPU paper on disk carried that side of the record.

## 1. Scope and reading record

This expedition re-grounds the phonon / electron–phonon / transport subsystem in
its equations, conventions, corrections and reference-implementation contracts,
per the mandate in the campaign report's "Required focused returns" (item 3,
dynamics-response.md).

Read fully or in their relevant sections:

| Source | Scope actually read |
| --- | --- |
| `eph-erratum.pdf` (RMP 91, 019901) | Entire text (it is one page). All four corrections transcribed below. |
| `eph-review.txt` (Giustino, RMP 89, 015003) | Sec. X (carrier dynamics and transport), Eqs. (177)–(184) and surrounding text (Wannier interpolation), Sec. VI.A.3 (polar materials, Eq. 180), Sec. II early Hamiltonian discussion at the erratum's corrected locations. Most other sections remain unread. |
| `polar-vertex.txt` (Verdi & Giustino, PRL 115, 176401 + SM) | Entire text including Supplemental Material. |
| `perturbo-paper.txt` (Perturbo, CPC 2021) | Secs. 2.1–2.3 (BTE, RTA/iterative, polar corrections), 3 (workflow), 4.1–4.3 (coarse-grid matrix elements, Wigner-Seitz interpolation, BZ sampling), 5 (examples). Appendices and parallelization section unread. |
| `perturbo-gpu.pdf` | Held from the campaign pass; re-consulted only for the channel-threshold/atomic-write notes already recorded in dynamics-response.md. |
| `dfpt.txt` (Baroni et al., RMP 73, 515) | Secs. II.C.2–II.D.3: LO-TO splitting, Born charges, non-analytic force constants (Eqs. 89–98), IFC Fourier interpolation (Eqs. 99–100), metallic q→0 neutrality. The full DFPT perturbation-solution derivation belongs to the response/spectroscopy expedition (`exv-8lk.10`, not yet delivered) and is not duplicated here. |
| `phonopy-paper.txt` (Togo & Tanaka, arXiv:1506.08498) | Harmonic expansion, force-constant and dynamical-matrix definitions (Eqs. 1–5), thermal properties. |
| `phonon-lifetime.txt` (Togo, Chaput & Tanaka, PRB 91, 094306 = the phono3py paper) | Secs. I–II (SMRT κ, LBTE, NAC, group velocities), Appendices A–E (displacement solving, NAC + its q-derivative, BZ integration, isotope scattering, direct LBTE collision matrix). |
| Quarantined phonopy @`4f614db8` | `phonopy/harmonic/dynamical_matrix.py` (Gonze-Lee and Wang NAC classes, base matrix construction, Hermitianization, q-direction handling), `phonopy/harmonic/force_constants.py` (ASR/permutation symmetrization, drift reporting), `phonopy/file_IO.py` (public format tokens), `phonopy/structure/symmetry.py` (Born-charge symmetrization and neutrality sum rule), `phonopy/units.py` (unit conversion conventions). |
| Quarantined phono3py @`fece802c` | `phono3py/phonon/solver.py` (signed-sqrt frequency convention), `phono3py/phonon3/interaction.py` (interaction strength interface), `phono3py/conductivity/kappa_solvers.py` and neighbors (RTA/LBTE kernels, cutoff and NaN policy), `phono3py/phonon3/fc3.py`/`real_to_reciprocal.py` sampled, `doc/install.md` (phonors backend contract). |

Acquired during this expedition (see §9) and read at survey depth:
`zhou-2018-soft-modes` (abstract + body around Figs. 2–3, soft-mode scattering),
`togo-2023-implementation-strategies` (transport, grids, tetrahedron appendix),
`sohier-2016-2d-frohlich` + its erratum, `brunin-2020-quadrupoles`,
`jhalani-2020-gan-piezoelectric`, `lee-2022-2d-longrange-eph` + companion,
`royostengel-2021-2d-quadrupole-ifc`, `chaput-2013-lbte`,
`simoncelli-2019-unified` and `simoncelli-2022-wigner` (survey depth: abstracts,
phase-convention sections, transport equations).

Integrated with sibling expeditions:

- `forces-stress.md` (§4–5): force/stress convention traps and the nine
  derivative-consistency classes carry over directly — force constants are the
  second force derivative of the same discrete functional, so every class there
  (basis policy, drift removal, symmetrization as post-hoc operations, FD noise
  floor vs SCF tolerance) applies to the phonon side with the same force.
- `geometry-symmetry.md` (§2): k-reduction policies (Wigner-Seitz fold vs
  parallelepiped fold, tie rules, Σw=1 round-trip identity) are exactly what a
  phonon mesh consumer must honor; the campaign pass's note that phonopy
  averages equivalent shortest-image phases connects to the same report's
  boundary-tie rules.
- `electrostatics-boundaries.md` (§3): the Born-charge/dipole machinery and the
  regime kernels (3D/0D/2D/1D G→0 limits) are the same tensors that drive the
  non-analytic dynamical-matrix term; the report's regime table and
  charged-cell families are the boundary-convention source for 2D polar phonons.
- `motion-sampling.md`: continuation-state patterns only; no direct content
  needed. The occupation-dynamics/electronic-evolution boundary is deferred to
  `exv-8lk.14` (time evolution).
- `response-spectroscopy.md` (`exv-8lk.10`) is **not delivered**; the DFPT
  first-principles perturbation-solution derivation (linear-response equations,
  mixed variables, PAW response) remains that expedition's deliverable. This
  report consumes DFPT results (force constants, Born charges, dielectric
  tensors) as inputs and records only where their conventions bind the phonon
  side.

## 2. Established mathematics with sources

### 2.1 Force constants and the dynamical matrix

Convention (phonopy paper Eqs. 1–4; identical in the Togo-Chaput-Tanaka paper
Eqs. 1–4 and the phonopy docs "Formulations" page): the second-order force
constant is

    Φ^αβ(lκ, l'κ') = ∂²V / ∂u^α(lκ) ∂u^β(l'κ') = −∂F^β(l'κ') / ∂u^α(lκ)

and the dynamical matrix is the mass-weighted Bloch transform

    D^αβ_κκ'(q) = Σ_l' Φ^αβ(0κ, l'κ') e^{iq·[r(l'κ') − r(0κ)]} / √(m_κ m_κ')

whose eigenproblem D(q) e = ω² e gives frequencies ω and eigenvectors e,
normalized Σ_κα |e^α_κ|² = 1. The finite-displacement route builds Φ from a
symmetry-reduced displacement set through a linear fit of supercell forces
(modified Parlinski–Li–Kawazoe; Moore–Penrose pseudoinverse in both phonopy and
the Togo-Chaput-Tanaka Appendix A description). The DFPT route obtains the same
reciprocal-space force constants directly (Baroni RMP §II.C; the campaign's
first-pass vibrations report records VASP's two coexisting paths).

Assumptions to record with the definition:

1. **Supercell folding.** The supercell method yields the *folded* force
   constant Φ^SC(0κ, l'κ') = Σ_{L'} Φ(0κ, L'+l'κ') with l' restricted to the
   supercell (Togo 2023 §4, Eq. 19–20 context). Everything a consumer does
   downstream (Fourier interpolation, NAC subtraction) operates on the folded
   object; the folded/unfolded distinction is invisible in the stored array and
   must be carried by representation, not memory.
2. **Commensurate points.** q-points whose wave is confined in the supercell
   (e^{iq·R_L} = 1 for all supercell vectors) are where the discrete Fourier
   transform of the supercell FC reproduces the exact dynamical matrix. The
   Gonze-Lee NAC subtraction (below) runs exactly on these points; its
   correctness at every other q follows only through interpolation of the
   subtracted remainder.
3. **Phase/images.** For an atom pair with several equivalent shortest images,
   the phase factors must be averaged over the image set (phonopy's
   `DynamicalMatrix` sums `exp(2πi vec·q)` over `svecs`/`multi`; ASE documents
   the same mean-minimum-image rule citing the Togo 2023 equations 47–48). Using
   one arbitrary image silently aliases the result for skew or non-diagonal
   supercell matrices.
4. **Hermiticity.** D(q) is Hermitian for real force constants; phonopy applies
   an explicit Hermitian symmetrization option (default on in the pinned
   snapshot) and the permutation symmetry Φ_ij^ab = Φ_ji^ba is "not necessary
   for the harmonic calculation because it is imposed when making the dynamical
   matrix Hermitian" (phonopy `force_constants.py` docstring). Raw vs
   symmetrized force constants must stay distinguishable (same rule as the
   forces/stress expedition's raw-derivative rule).

### 2.2 Acoustic sum rule and translational invariance

Exact translation invariance requires Σ_j Φ_ij = 0 (each atom-pair row sums to
zero, in both index orders) and the permutation symmetry above. Violating ASR
silently:

- produces nonzero acoustic frequencies at Γ (the Γ-point translational mode
  acquires a spurious finite frequency);
- biases every low-q acoustic branch, hence sound velocities, hence in
  transport both the group velocity prefactor and the tetrahedron-integration
  accuracy (the tetrahedron method's use for three-phonon δ functions *requires*
  the translational-invariance reduction of the double BZ sum —
  Togo-Chaput-Tanaka §II.C and Appendix C: without it the lifetime cost is
  O(n⁶) instead of O(n³/2));
- cancels in some observables and not others, so agreement on total energies or
  Γ frequencies can hide a real ASR error that appears in transport or in the
  imaginary part of self-energies.

phonopy's enforcement is a *post-hoc correction with an identity switch*:
`symmetrize_force_constants` repeats `level` times (i) subtract the uniform
drift per row and per column, (ii) average with the transpose; the drift is
separately reported (`show_drift_force_constants`). The C and Python kernels'
docstring warns their schemes "are slightly different"; large disagreement
signals unreliable raw force constants. VASP's two phonon paths enforce the
constraint differently (on-site block replacement vs iterated row/column +
transpose correction — first-pass vibrations report), which is the same
raw-vs-corrected distinction.

What violating ASR silently does *not* do: it does not fail loudly. A
replacement must treat the reported drift as data (publish it with results) and
give ASR enforcement a named, inspectable identity — the teeth-test target in
§8.

### 2.3 Non-analytic Γ correction (LO-TO)

At Γ the long-range dipole-dipole part of the force constants is non-analytic:
the reciprocal force constants split (Baroni RMP Eqs. 97–98, from Born-Huang /
Cochran-Cowley):

    C^na_st(q→0) = (4π/Ω) (q·Z*^s)_α (q·Z*^t)_β / (q·ε∞·q)

with Z* the Born effective charge tensor and ε∞ the clamped-ion (high
frequency) dielectric tensor. Transverse modes see E = 0 (ω_T = ω₀);
longitudinal modes acquire the macroscopic field, giving the LO-TO splitting
ω_L² = ω₀² + 4π(Z*·q̂)²ω₀²/(Ω q̂·ε∞·q̂) in the cubic case. The term depends only
on the *direction* of q, not its magnitude — it is defined on directions, and a
single Γ result cannot stand for all approach directions (both the review's
discussion and VASP's own Γ polar path with a default direction, recorded in
the first-pass vibrations report, make this explicit).

The interpolation strategy follows the "subtract a known point-charge model,
Fourier-interpolate the analytic remainder, restore the analytic term" pattern
(Baroni RMP §II.D.3, Giannozzi et al. 1991; Gonze-Lee 1994/1997 make it exact).
Both quarantined phonopy NAC classes and Perturbo's dynamical-matrix correction
implement it; the contract is in §6.

### 2.4 Correction families beyond 3D dipole-dipole

The families, each with its regime and its known errata:

**Dipole-dipole (3D).** The Gonze-Lee / mixed-space family above. Regime: bulk
polar insulators; q→0 direction dependence only; the first derivative (needed
for group velocities) requires the derivative of the NAC term — Togo-Chaput-
Tanaka Appendix B gives the explicit ∂Φ^na/∂q_ζ (their Eq. B3/B4), and their
phonopy reference list credits that paper for the first derivative of the Wang
interpolation. A velocity computed from an NAC-corrected matrix *without* the
NAC derivative is wrong near Γ in exactly the same direction-dependent way.

**Dipole-quadrupole / quadrupole-quadrupole (bulk).** Regime: all insulators —
including *nonpolar* ones. Brunin et al. 2020 (PRB 101, 094305 content on
arXiv:2002.00628) show the LR potential beyond Fröhlich decomposes into Born
dipoles, dynamical quadrupoles Q_κα, and the electric-field (local-field)
response; in nonpolar materials the dynamical quadrupole is the leading LR
contribution (decaying as |R|⁻³ — the review's Eq. (177) decay bound), it
dominates LR scattering for TO and acoustic modes, and neglecting it yields
10–30% mobility errors in Si, GaAs, GaP; interpolating the dynamical matrix
without the dipole-quadrupole and quadrupole-quadrupole terms can leave
residual nonanalyticities that produce *artificial vibrational instabilities*
at small q in piezoelectrics. This is a family the 2019-2020 literature added
to the standard dipole-only NAC contract; our representation must leave room
for it even if v1 implements only the dipole term, and must make the
implemented family explicit (a silent dipole-only matrix in a quadrupole-
dominated material is a real physics error, not an approximation detail).

**2D polar (Fröhlich with truncated out-of-plane interaction).** Regime: mono-
layers with vacuum. Sohier 2016 (PRB 94, 085415) derives the 2D Fröhlich
vertex: with Coulomb truncation in DFPT, the small-q polar-optical coupling is
g_Fr^2D ∝ C_Z^2D/(ε(q) |q|) with a crossover between environment screening
(g ∝ 1/q) at small q and monolayer screening at finite q; the effective 2D
charge C_Z^2D is a material-dependent constant (the paper's Appendix gives the
full slab-dielectric model with mismatch parameters α). The 2D dynamical
matrix polar term similarly has no LO-TO *splitting*: the 2D correction gives a
linear-in-q nonanalyticity rather than a direction-dependent step (Sohier PRB
96, 075448 App.; also the geometry-expedition's regime table). **Erratum:
Sohier PRB 96, 159904 (2017)** — a QE bug in Born effective charges with
nonlinear core corrections changed their tabulated Z* values by a few percent
and moved the bare Fröhlich interaction into agreement with the direct fit.
Lesson recorded for our pipeline: the 2D polar constants are only as good as
the Born-charge computation behind them, and NLCC is exactly the case where a
silently wrong Born charge propagates into a plausible-looking polar vertex.

**Gauge-covariant quadrupolar e-ph (2D + Wannier).** Lee et al. 2022
(arXiv:2207.10190, PRB/NPJ line) derive the general long-range e-ph matrix
element to quadrupolar order in 2D, including the monopole-dipole (eD) and
monopole-quadrupole (eQ) terms, and identify a previously overlooked Berry-
connection term: the long-range e-ph element expressed in a Wannier gauge is
*gaue-dependent at quadrupolar order*, and adding the Wannier-basis position
operator (Berry connection A^W) restores gauge covariance. Their companion
(arXiv:2207.10187) quantifies the missing quadrupoles as 23% (electron) / 76%
(hole) Hall-mobility errors in MoS₂. The implementation contract that follows:
a Wannier-gauge interpolation of long-range e-ph elements that keeps only
U·U† smooth-phase brackets (Perturbo's Eq. 30) is gauge-consistent only at
dipolar order; quadrupolar order requires the Berry-connection term or an
explicit statement of the gauge in which the stored matrix elements are valid.

**Supercell long-range IFCs in anharmonic supercell calculations.**
Zhou-Hellman-Bernardi 2018 (PRL 121, 226603) developed a method to include the
long-range dipole contribution in supercell (finite-displacement) IFCs,
companion to TDEP renormalized phonons; their Supplemental Material outlines it
("will be detailed elsewhere"). The campaign's vibrations-pass concern about
VASP's imported-FC polar path connects here: the long-range term must be
consistent with the same cell/phase/normalization conventions on both sides of
interpolation.

## 3. The e-ph matrix element and the 2019 erratum

### 3.1 The matrix element and its normalization

Definition (review Eq. 38; Verdi-Giustino abstract): g_{mnν}(k,q) =
⟨ψ_{m k+q} | ∂^{qν}V | ψ_{nk}⟩, the first-order Kohn-Sham potential variation
for a phonon of wavevector q and branch ν. The e-ph Hamiltonian (Eq. 37) is
built from these elements with the vibrational amplitude u^κν,q =
√(ħ/2M_κω_{qν}) e^κν(q). The Wannier real-space element g_{mnκα}(R_p, R_p')
(review Eq. 177) has dimensions of energy/length and differs from the 2007
definition by a factor N_p (footnote 5 of the review records this and calls it
inconsequential — *provided* the forward/inverse transforms Eqs. 178–179 are
used as a matched pair).

### 3.2 The erratum, item by item (RMP 91, 019901, in full)

1. **Fig. 1(d) diagram:** the coupling function g belongs on the left of the
   vertex Γ (a diagram-level fix; no numerical content for us, but it settles
   which leg the coupling leg is on when reading derived expressions).
2. **N_p^{-1/2} factor removed** from Eqs. (2), (57), (58), (61) and (180). The
   factor is already inside the definition of the e-ph Hamiltonian (Eq. 37).
   Eq. (180) is precisely the long-range polar term below, so any
   implementation that transcribes the review's Eq. (180) *including* the
   1/√N_p factor double-counts the supercell normalization. Verdi-Giustino's
   own Eq. (4) (PRL 115, 176401) carries √(ħ/2N M_κω) with N the number of
   supercell unit cells — consistent with the corrected convention. Consequence
   for our representation: the amplitude normalization must be defined once
   (in the Hamiltonian/vertex contract) and never re-inserted per equation;
   any stored g must carry which normalization it uses.
3. **Current density volume factor.** The p. 46 expression lacked Ω:
       J = −(2e/Ω) Σ_n ∫_{Ω_BZ} dk/Ω_BZ v_{nk} f_{nk}.
   The review text as printed carries J = −2e Ω_BZ^{-1} Σ_n ∫ dk v f (I read
   this in the uncorrected body); the corrected form divides by the unit-cell
   volume Ω. This is the density normalization of every conductivity formula
   downstream — σ from Eq. (202) inherits it.
4. **Eq. (202), the linearized BTE:** the collision-side sum must run over the
   final band index m, and the two bracketed occupation differences must be
   divided by f'_{nk}(1−f'_{nk}) and f'_{mk+q}(1−f'_{mk+q}) respectively, where
   f' is the equilibrium Fermi-Dirac occupation and the primes in those
   denominators denote derivatives (the linearization factors). The corrected
   equation (as printed in the erratum):
       ∂f'_{nk}/∂ε_{nk} v_{nk}·(−e)E
         = −Σ_{mν} ∫ dq/Ω_BZ Γ_{mnν}(k,q)
           [ (f_{nk}−f'_{nk})/(f'_{nk}(1−f'_{nk}))
             − (f_{mk+q}−f'_{mk+q})/(f'_{mk+q}(1−f'_{mk+q})) ]
   with Γ (Eq. 203) = (2π/ħ) Σ_{s=±1} |g|² f'_{nk}(1−f'_{mk+q})
   (n_{qν}+1/2−s/2) δ(ε_{nk}+sħω_{qν}−ε_{mk+q}).

Which published results it changed: the erratum itself identifies no
recalculated figures; it corrects the *equations* future work must use. The
practical consequences recorded above are (i) the N_p normalization of
interpolated polar matrix elements, (ii) the conductivity/mobility absolute
scale through the J volume factor, and (iii) the linearized-BTE structure —
without the m-sum and the linearization denominators, Eq. (202) is not
equivalent to the iterative BTE in its low-field limit, and any "iterative vs
RTA" comparison built on the uncorrected kernel is built on the wrong operator.

Which convention our representation must adopt: the corrected one. Concretely:
(a) define the vertex normalization once, anchored to the e-ph Hamiltonian
definition; (b) define the BZ-measure convention (dk/Ω_BZ with explicit Ω in
densities) in the same place as the current operator; (c) treat the published
review pages as one valid source and the erratum as a mandatory overlay —
record the pair, never the review alone.

### 3.3 Long-range polar e-ph (Fröhlich generalized)

Verdi-Giustino (fully read, including SM): separate
g = g^S + g^L (their Eq. 2). The long-range part is the potential of Born
dipoles screened by ε∞, in an anisotropic medium (their SM derives Eq. 3 from
the anisotropic Poisson equation with a compensating background):

    g^L_{mnν}(k,q) = i (4πe²/Ω) (1/√(4πε₀)) Σ_κ √(ħ/2N M_κω_{qν})
        Σ_{G≠−q} [(q+G)·Z*^κ·e^κν(q)] / [(q+G)·ε∞·(q+G)]
        ⟨ψ_{m k+q} | e^{i(q+G)·(r−τ_κ)} | ψ_{nk}⟩

(their Eq. 4/S5; the review's Eq. 180 is the same with the N_p^{1/2} the
erratum removes). Properties and requirements, each tied to a source:

- It reduces to the Fröhlich vertex g_q (their Eq. 1) in the isotropic
  single-LO limit via the Born-charge/dielectric and Lyddane-Sachs-Teller
  relations — so the model's q→0 limit is fixed by exact electrostatics, and
  "any choice of the polar coupling which did not have exactly the same limit
  would yield a phonon self-energy without the correct LO-TO splitting" (their
  text). This pins the required Γ-limit for any competing long-range model.
- **Known erratum of the 2015 paper** (recorded in the review's footnote 7):
  Eq. (4) of Verdi-Giustino misses the factor e^{−i(q+G)·τ_κ}; it must be
  retained to describe acoustic modes correctly near q = 0. A long-range
  implementation that omits the atomic-phase factor is wrong for acoustic
  branches even when optical-branch tests pass.
- The G-sum is truncated with a smooth cutoff e^{−a|q+G|²} (results
  independent of a); retaining only the nearest-shell/residue pole instead
  produces a vertex with discontinuous q-derivatives at BZ boundaries (their
  SM) — the same class of nonanalyticity trap as the interpolation it is
  meant to fix.
- Perturbo's implementation (their Eq. 29–30) adds an Ewald-type decay factor
  e^{−(q+G)·ε·(q+G)/4Λ} with convergence parameter Λ and evaluates the bracket
  in the Wannier gauge via the smooth-phase approximation ⟨u_{m k+q}|u_{nk}⟩
  ≈ δ_{mn} giving the U(k+q)U†(k) form. This is an equivalent rearrangement of
  the same analytic object, with a *different* regularization family (Ewald
  shell + Gaussian-like damping vs Gaussian cutoff on the direct sum).

## 4. Transport formalisms and conventions

### 4.1 Electronic transport (phonon-limited)

Perturbo paper §2.1: the semiclassical BTE for occupations f_{nk}; collision
integral (their Eq. 2) with emission/absorption terms F_em/F_abs (Eq. 3)
carrying the exact occupation factors f(1−f') and Bose factors; RTA as I[f] ≈
−δf/τ; the linearized BTE as Eq. (7), F_{nk} = τ_{nk} v_{nk} +
(τ_{nk}/N_q) Σ F_{mk+q} W (the "in-scattering" term); the scattering rate
(Eq. 8–9) with the |g|² golden-rule structure; the iterative solution
(Eq. 10) until |F^{i+1}−F^i| < threshold; conductivity (Eq. 11) as
σ_{αβ} = (e²/N_k Ω) Σ v^α F^β − e v (∂f'/∂ε) ...; TDF (Eq. 13) and Seebeck
(Eq. 14) via tetrahedron integration.

Conventions and their provenance:

- The RTA / (1−cosθ) transport-time / full-iterative ladder is one formalism at
  three approximation levels; the campaign's caution holds: RTA and iterative
  answers are not expected to agree (Perturbo's own GaAs example shows ITA
  higher than RTA with a growing temperature gap, and attributes the
  experimental agreement of RTA to compensation — accurate effective masses and
  two-phonon processes both needed for ITA to match experiment).
- The phonon bath is held fixed at equilibrium in Perturbo's current release,
  both in dynamics and transport — an explicit bath assumption that must
  survive any shared implementation (the campaign recorded this; it remains
  true in the current paper).
- Energy broadening replaces the δ function (5 meV Gaussian in their GaAs
  example; Cauchy importance sampling for small-q dominated scattering); grid
  and broadening converge *jointly*, never separately.
- Conserving properties: the linearized BTE with the corrected kernel (§3.2) is
  the momentum/energy-conserving version; the RTA does not conserve crystal
  momentum in the collision term and is not expected to. Any conservation test
  (§8) must therefore distinguish which formulation is under test.

### 4.2 Phonon transport (thermal conductivity)

Togo-Chaput-Tanaka (fully at the needed depth): SMRT κ (their Eq. 14):
κ = (1/NV₀) Σ_λ C_λ v_λ⊗v_λ τ^SMRT_λ with C_λ the mode heat capacity (Eq. 15)
and group velocity from the dynamical-matrix derivative (Eq. 17); lifetime
τ = 1/2Γ from the three-phonon imaginary self-energy (Eqs. 11–13) with the
double-BZ sum reduced by translational invariance and by triplet symmetry to
O(n³/2); the direct LBTE (Chaput PRL 110, 265506; their Eq. E1–E2): κ from the
Moore-Penrose pseudoinverse Ω̃⁻¹ of the collision matrix Ω_{λλ'}, with κ_{αβ}
= (ħ²/(4k_BT²NV₀)) Σ ω v /(sinh)² (Ω̃⁻¹) ω v — the variational/momentum-
conserving solution; isotope scattering (Appendix D) as a Rayleigh δ(ω−ω')
second-order perturbation with the mass-variance parameter g_κ, combined with
phonon-phonon rates by 1/τ_total = 1/τ + 1/τ^iso (their Eq. D3 — Matthiessen
addition, an explicit assumption).

LBTE numerics contract from phono3py (doc page read): the collision matrix is
symmetrized, degenerate phonon pairs averaged, diagonalized (dsyev), and the
pseudoinverse uses a cutoff (default 1e-8) — the cutoff is the explicit
pseudo-inverse control that stands in for the zero-eigenvalue modes (the null
space of Ω, i.e., the conserved quantities). Memory scales as
(N_irr × n_bands × 3)². This is a solver control, not physics; a replacement
must name its own cutoff and its effect, not inherit it silently.

Wigner transport (survey depth, Simoncelli-Marzari-Mauri PRX 12, 041011 and
Nat. Phys. 15, 809): the LWTE unifies Peierls-Boltzmann (particle) and
Allen-Feldman (wave/tunneling) transport; its decisive convention finding for
us is the **phase convention of the dynamical matrix in the reciprocal Bloch
representation**: the smooth/"Wallace" phase convention (phases continuous
through the cell choice) is the only one for which the resulting conductivity
is invariant under the non-unique choice of unit cell and size-consistent; the
common "step-like" convention yields cell-dependent (possibly ill-defined)
off-diagonal velocity elements. phono3py exposes this as the experimental
`--tt` family (njc23 / ibdb19 / smm19 / external `phono3py-wte` plugin), with
the in-tree `smm19` explicitly documented as *not identical* to the published
Wigner formulation (it swaps the velocity-operator definition for the shared
velocity matrix). The survey-level conclusion for our design: off-diagonal
(inter-band) heat-flux contributions are a distinct transport question with
their own phase-convention contract, not an optional correction term bolted
onto the diagonal BTE.

### 4.3 Sign/normalization conventions on record

| Quantity | Convention | Source |
| --- | --- | --- |
| Force constant | Φ = ∂²V/∂u∂u = −∂F/∂u | phonopy paper Eq. 2; Togo-Chaput-Tanaka Eq. A3-A4 |
| Dynamical matrix phase | e^{+iq·[r(l'κ')−r(0κ)]} | phonopy paper Eq. 4 |
| Frequency units | angular frequency; phonopy converts to THz (cyclic) via √(eV/AMU)/2π (VaspToTHz = 15.633302 THz); cm⁻¹ and THz are both cyclic — a π mixing between angular and cyclic conventions is the classic factor-2π defect | phonopy `units.py`/`physical_units` |
| Unstable modes | signed sqrt of eigenvalues: negative eigenvalue → negative (imaginary) frequency, reported not repaired | phono3py `phonon/solver.py` (both Rust faer and numpy paths) |
| κ Voigt packing | κ_mode = C_v (v⊗v)τ/2 summed over modes then /N_mesh, tensor stored as 6 components — the /2 is the tensor-to-Voigt convention, matching the forces/stress expedition's "Voigt shear factors" trap | phono3py `kappa_solvers.py` |
| e-ph δ-function broadening | Gaussian or tetrahedron; tetrahedron is parameter-free and *requires* the translational-invariance-reduced triplet sum | Togo-Chaput-Tanaka App. C |
| Isotope combination | 1/τ_total = 1/τ + 1/τ^iso (Matthiessen) | Togo-Chaput-Tanaka Eq. D3 |

## 5. Instability and zero-scattering limits

**Imaginary frequencies / soft modes.** Established reporting conventions:
phonopy and phono3py both emit the signed square root (negative eigenvalue →
negative frequency). phono3py's conductivity path *ignores* modes with
frequency below the user-set cutoff and modes with γ_eff < 0 (counted in
`num_ignored_phonon_modes`, not silently dropped) — an explicit,
reported exclusion. The `np.nan_to_num` call on the mode-κ array is the one
silent-repair policy found in the inspected kernels: NaN contributions become
zero without a diagnostic. Under the project's no-silent-repair rule this is a
consumer-facing hazard to record, not a pattern to adopt: an undefined
contribution (NaN from an unstable mode) must surface as undefined, or the
exclusion must be counted and reported like the cutoff path does.

What a transport calculation does at a phase boundary: with harmonic (DFPT)
phonons a ferroelectric soft mode's small frequency makes 1/ω and the Bose
factor large while the harmonic model is inapplicable in principle; the
established first-principles answer is temperature-dependent (anharmonically
renormalized) phonons — Zhou-Hellman-Bernardi compute e-ph scattering with TDEP
renormalized phonons and show the ferroelectric soft mode takes over the
SrTiO₃ mobility below ~200 K, with the roughly T⁻³ trend emerging from
mode-resolved rates. The zero-frequency limit itself is an explicit
undefined-state in any harmonic transport formula (both C_λ and τ diverge as
ω→0 in the SMRT expression); a replacement must fail explicitly there (their
SrTiO₃ workflow works because the *renormalized* frequency stays finite at the
temperatures studied).

**Zero-scattering / residual resistivity.** The RTA conductivity of an
insulator's band extremum below the phonon-emission threshold: τ → ∞ (Verdi-
Giustino Fig. 2: lifetimes "essentially infinite below the phonon emission
threshold"); the corresponding mobility is unbounded in the phonon-limited
model, and any finite answer is coming from elsewhere (defects, e-e, e-h).
Established handling: report the phonon-limited lifetime, not a capped one.
VASP's transport path leaves lifetimes at zero below its threshold rather than
assigning a divergent value (first-pass vibrations report) — that is a
*representation* choice (0 as "not computed") that must not be conflated with
"infinitely long-lived"; the two mean different things and a replacement must
distinguish them in the data layout, not in prose.

At T = 0 the e-ph resistivity of a metal: only phonon emission survives
(Bose n→0, absorption vanishes), but a Fermi-surface metal still scatters (the
residual is zero for e-ph alone — Bloch-Grüneisen); the review's Eq. (170)
linewidth and the Eq. (202)/(203) kernel with n_{qν}+1/2−s/2 encode this
exactly. A test at T=0 with a metal that returns a nonzero e-ph resistivity is
a real red flag, and a semiconductor conduction-band minimum returning a finite
phonon-limited mobility below threshold is the same class of error.

## 6. Reference-implementation contracts (phonopy / phono3py)

What their structure implies a consumer must honor. Public tokens only; no
source text copied.

### 6.1 phonopy

- **File tokens** (public format, documented): `FORCE_CONSTANTS` (text, header
  "n_satom n_satom" or compact "n_patom n_satom" + p2s map; 3×3 blocks per
  pair), `force_constants.hdf5`, `BORN` (9-number dielectric row, then one
  9-number row per independent atom, with a comment line listing the atom
  indices; convention: epsilon first, then Z* per atom in symmetry-reduced
  order), `phonopy_disp.yaml` / `phonopy.yaml` (displacement dataset and cell
  definitions), `QPOINTS`, `DISP`. Dataset fields are the documented public
  interface (calculator interfaces in `phonopy/interface/`), and the per-code
  frequency conversion factors (`VaspToTHz` etc.) are public constants with the
  explicit √(energy/mass)/2π structure — the consumer must pick the factor
  matching the *force-constant producer's* unit system, and the (2π) placement
  is where angular-vs-cyclic mixing hides.
- **Mass handling:** the dynamical matrix normalizes by √(m_κ m_κ') with an
  additional primitive-replica correction in the base class (the
  `normalization_masses` machinery handles supercell↔primitive multiplicity).
  A consumer reading FCs written for a different cell choice must re-derive
  mass weighting, not reuse it.
- **NAC contract:** `nac_params` = born + dielectric (+ optional factor,
  method ∈ {"gonze" (default), "wang"}, G_cutoff, Lambda). Two families:
  Gonze-Lee (subtract dipole-dipole at commensurate points, re-add the
  reciprocal-space analytic term at arbitrary q with an Ewald-like Λ damping;
  optional "full terms" adds real-space and limiting pieces with an explicit
  drift correction at q=0; commensurate points are *brought into the first BZ*
  before subtraction because the dipole-dipole term is not periodic in G) and
  Wang (mixed space: add the charge-sum nac_q/N to the supercell FCs at
  equivalent images, per the 2010 paper). The Γ direction problem is handled by
  an explicit `q_direction` argument used only when q→0; the default Γ
  evaluation without a direction is a defined-but-unphysical choice (the
  first-pass vibrations report's VASP finding is the same shape).
- **Born-charge symmetrization:** writing `BORN` symmetrizes the dielectric
  tensor over the point group and averages Born charges over site symmetry,
  then subtracts the mean tensor over atoms (the neutrality sum rule Σ_a Z*_a =
  0), with a warning when input deviates from symmetry by >0.1. Raw and
  symmetrized tensors are distinct data; consumers comparing DFPT output to a
  phonopy-written BORN are comparing symmetrized values.
- **Backend:** C extension or the external Rust `phonors` package (public
  dependency; also used by phono3py), with Python fallbacks in some kernels and
  an explicit failure where none exists (`symmetrize_compact_force_constants`
  raises if the backend is missing). The docstring records that C and Rust
  symmetrization schemes differ slightly. For us this is license-relevant
  (BSD-3-Clause) and trust-relevant: an external binary in the numeric path is
  part of the trust boundary regardless of language.

### 6.2 phono3py

- **fc3 conventions:** third-order force constants stored per supercell-image
  structure with nonzero-element indices (`fc3_nonzero_indices`); interaction
  strength assembled per grid point with triplet lists, shortest-image flags
  (`all_shortest`), and optional `r0` averaging and fc3-q symmetrization flags
  — i.e., the same shortest-image phase machinery as phonopy's dynamical
  matrix, one order higher.
- **Solver contract:** two-stage LBTE (per-grid-point collision pieces →
  global matrix assembly → symmetric diagonalization → pseudo-inverse with a
  named cutoff); RTA as the diagonal path; inter-band transport behind
  experimental `--tt` flags; Wigner solution external (`phono3py-wte`).
  Frequency factors: `frequency_factor_to_THz` and `unit_conversion_factor` are
  explicit constructor inputs — the code does not guess units.
- **Cutoff/exclusion:** `cutoff_frequency` excludes modes from all transport
  accumulations and is counted; γ_eff < 0 likewise counted. NaNs → 0 via
  `nan_to_num` (hazard recorded in §5).
- **Version migration is a contract event:** v4 introduced breaking changes
  (CLI split, `primitive_matrix="auto"` default, compact FC default, removal of
  `--nac`), documented in `doc/migration-v4.md`. Our representation should
  expect to interoperate with specific versions, not the project's timeline.

### 6.3 What the phonors dependency means for reconstruction

phonopy and phono3py both treat the dynamical-matrix kernels, symmetrization
and self-energy kernels as replaceable backends behind stable Python interfaces
(`phonors.recip_dipole_dipole`, `phonors.charge_sum`,
`phonors.perm_trans_symmetrize_fc`, `phono3c.interaction` analogues). The
interface names and array layouts are public; that is the interoperability
surface. Agreement between the C and Rust backends is *not* independent
verification of the mathematics (same project, same conventions) — the
phonopy/phono3py pairing shares authors and code, so our discriminating tests
must be against independent mathematics (ASR identities, exact limits,
conservation), per the campaign's independence caveat.

## 7. Implementation and reconstruction hazards

1. **N_p normalization double-count** (erratum item 2): re-inserting the
   supercell normalization that the vertex definition already contains. Any
   imported e-ph data must carry its normalization provenance.
2. **Missing atomic phase in the long-range term** (Verdi-Giustino footnote 7
   erratum): acoustic modes fail while optical-mode tests pass.
3. **J volume factor** (erratum item 3): conductivities off by Ω; invisible in
   ratios, fatal in absolutes. Same class as the campaign's quadrature-weight
   pre-absorption hazard.
4. **Linearized BTE without the linearization denominators or m-sum** (erratum
   item 4): an operator that is neither RTA nor conserving iterative BTE.
5. **Dipole-only long-range term in quadrupole-dominated materials**: 10–30%
   mobility errors (Brunin et al.) and possible spurious small-q instabilities
   in piezoelectrics; the correct statement is a declared correction family,
   not a silent omission.
6. **Gauge-inconsistent Wannier interpolation at quadrupolar order** (Lee et
   al.): missing Berry-connection term makes interpolated matrix elements
   gauge-dependent; the EPW spinor-scaling defect recorded in the Perturbo
   paper (wavefunctions rotated as scalars under SOC) is the adjacent, already
   documented instance of gauge/rotation handling silently breaking under
   symmetry operations.
7. **Direction-less Γ**: evaluating the non-analytic term at Γ without an
   approach direction (or with an undocumented default) — defined numerically,
   meaningless physically; the LO-TO limit is direction-valued.
8. **NAC without its derivative in group velocities**: velocities near Γ wrong
   in exactly the split directions (Togo-Chaput-Tanaka App. B).
9. **Shortest-image phase aliasing** for skew supercells (single image instead
   of the equivalent-image average).
10. **Folded vs unfolded FC confusion** when consuming supercell FCs written by
    different producers (Togo 2023 §4: the stored array is the folded sum).
11. **Unit-system mixing across the producer boundary** (VASP forces + phonopy
    conversion factor; QE Ry/Bohr conventions in `PwscfToTHz`); the 2π between
    angular and cyclic frequencies is the recurring defect.
12. **Silent NaN→0** in transport kernels masking an unstable-mode
    contribution.
13. **Pseudo-inverse cutoff** in LBTE standing in for the conserved null space
    without a named policy.
14. **ASR enforcement identity**: corrected and raw force constants must not
    be presented as the same object (phonopy drift reporting is the reference
    practice; the forces/stress expedition's raw-vs-sum-rule rule is the same
    requirement).
15. **NLCC-corrupted Born charges** feeding polar constants (Sohier erratum):
    the upstream perturbation code's Born-charge path is part of the phonon
    subsystem's trust surface.

## 8. Proposed discriminating tests

Each names what it can catch and how red would be demonstrated. These are
proposals for future bounded work, not results (per the campaign's table
conventions).

| # | Test | Red demonstration | Green contract |
| --- | --- | --- | --- |
| T1 | **ASR violation detection.** Build a force-constant set with a known uniform row-drift (e.g., add ε to every on-site block). The consumer must report the drift magnitude and, under an explicit symmetrize operation, remove it; with symmetrization off, the Γ translational eigenvalue must be nonzero and reported as such. | Feed drifted FCs with symmetrization disabled: Γ acoustic frequency ≠ 0 and no drift diagnostic = the test fails the implementation. | Drift reported in the result object; Γ mode exactly (machine-precision) zero after named symmetrization; regression catch: any future change that silently re-enables the correction flips the test. |
| T2 | **LO-TO directional limit.** Polar reference (e.g., analytic model material with known Z*, ε∞): evaluate the dynamical matrix at Γ with approach directions along each Cartesian axis and along a skew direction. | A single stored Γ matrix claimed to serve all directions, or direction-dependent results not surfaced as direction-valued data, fails. | Γ results keyed by approach direction; the analytic LO-TO splitting reproduced to stated tolerance from the correction term alone. |
| T3 | **e-ph erratum detection.** Encode review Eq. (202) as printed (no m-sum, no linearization denominators) alongside the corrected kernel; apply both to a two-band analytic model with known in-scattering solution. | The uncorrected kernel's solution deviates in a measurable, monotone way as the in-scattering coupling grows; if the implementation cannot distinguish them, it fails. | The stored/used kernel matches the corrected form; the test keeps both forms available to catch regression toward the printed version. |
| T4 | **Normalization round-trip.** Forward/inverse Fourier transforms of g (review Eqs. 178–179 with the corrected normalization) on an analytic localized vertex; also a N_p-shifted variant. | The shifted variant reproduces round-trip identically (self-consistent) but disagrees with the unshifted one in a derived rate — demonstrating the double-count hazard is catchable only through the provenance contract. | Vertex normalization is part of the data; the test rejects a consumer that assumes one canonical normalization. |
| T5 | **Transport conservation.** On an analytic model with known momentum-conserving collision operator: iterative BTE conserves the drifted momentum budget; RTA does not (known). | An implementation claiming "iterative" whose solution violates the model's conserved quantity fails; likewise an RTA labeled as conserving. | The formulation identity (RTA/iterative/Wigner) is explicit in results, with the conservation property that follows from the chosen equations only. |
| T6 | **Imaginary-frequency explicit failure.** Construct a dynamically unstable harmonic model (negative eigenvalue at Γ). Transport and self-energy paths must refuse or exclude-with-count, never silently substitute. | A finite conductivity or linewidth returned from an unstable-mode input without an exclusion record fails; NaN replaced by 0 without diagnostic fails. | Signed-sqrt reporting; exclusion counted (the phono3py `num_ignored_phonon_modes` pattern); NaN propagates or is a reported undefined-state. |
| T7 | **Zero-scattering limit.** Semiconductor conduction minimum below emission threshold at T→0; metal at T=0 (Bloch-Grüneisen → zero e-ph resistivity). | A finite phonon-limited mobility below threshold, or a nonzero metal T=0 e-ph resistivity, fails. | τ = ∞ represented as "not finite / not computed" distinctly from 0; the T=0 metal case returns zero resistivity from the kernel structure itself. |
| T8 | **Mesh-reduction round-trip.** Irreducible q-mesh with weights (geometry report's Σw=1 identity) applied to a smooth function of q and to the NAC direction-dependence. | A reduced-mesh integral that disagrees with the full-mesh sum, or a boundary point resolved to two different representatives by two components, fails. | Round-trip identity to stated tolerance; tie rule stated and enforced. |
| T9 | **Long-range interpolation smoothness.** Interpolate the long-range polar vertex with (a) the Gaussian-cutoff direct sum and (b) an Ewald-shell rearrangement, on the same analytic model; compare on a path crossing the BZ boundary. | Discontinuous q-derivatives at the boundary from the residue-only truncation (Verdi-Giustino SM) — a smoothness failure is a real error, catchable by finite differences of the interpolated element. | Both regularizations agree in the interior to tolerance; no boundary discontinuity above tolerance. |
| T10 | **Quadrupole-family presence check.** Nonpolar analytic model with a nonzero dynamical quadrupole: interpolate the LR potential with and without the quadrupole term. | Dipole-only interpolation shows the unphysical Gibbs-type oscillations Brunin et al. document; an implementation that cannot represent the family fails the representation test regardless of numerics. | The correction family is a declared property of the long-range term, with the dipole-only configuration a labeled approximation. |

## 9. Acquisition record

All files written to `papers/exvasperated/dynamics-response/` (git-ignored).
Each: URL, SHA-256, bytes, license as recorded at download time. No tracked
file was modified by acquisitions. No downloaded program was executed; PDFs
were text-extracted locally as reading aids (the .txt files are ignored).

| File | Source URL | SHA-256 (first 16) | Bytes | License / terms |
| --- | --- | --- | --- | --- |
| `zhou-2018-soft-modes.pdf` | arxiv.org/pdf/1806.05775v3 (PRL 121, 226603) | `7033a4d0668208f4` | 2,976,642 | arXiv non-exclusive license 1.0; © APS |
| `togo-2023-implementation-strategies.pdf` | arxiv.org/pdf/2301.05784 (JPCM 35, 353001, open access) | `f757d9f7811e67fc` | 1,499,859 | CC BY 4.0 (IOP); arXiv deposit |
| `simoncelli-2022-wigner.pdf` | arxiv.org/pdf/2112.06897v2 (PRX 12, 041011) | `0ef09327cc9bd230` | 8,208,930 | arXiv CC BY-NC-ND 4.0; PRX published version CC BY 4.0 |
| `simoncelli-2019-unified.pdf` | arxiv.org/pdf/1901.01964 (Nat. Phys. 15, 809) | `035536d507237526` | 3,554,653 | arXiv non-exclusive license; © Springer Nature |
| `sohier-2016-2d-frohlich.pdf` | arxiv.org/pdf/1605.08207v2 (PRB 94, 085415) | `8875adfa97b16911` | 404,716 | arXiv non-exclusive license 1.0; © APS |
| `sohier-2017-2d-frohlich-erratum.pdf` | iris.unitn.it/retrieve/e3835196-.../PhysRevB.96.159904.pdf (PRB 96, 159904(E)) | `1c1a7252596fb5dd` | 42,549 | publisher/IR copy for research reading; © APS |
| `brunin-2020-quadrupoles.pdf` | arxiv.org/pdf/2002.00628v2 (PRB 2020 quadrupoles beyond Fröhlich; first author Brunin) | `b2f7e09b57943f4d` | 14,121,847 | arXiv non-exclusive license; © APS |
| `jhalani-2020-gan-piezoelectric.pdf` | arxiv.org/pdf/2002.08351 (PE e-ph, dynamical quadrupoles, GaN) | `9c9ebd4086155547` | 961,608 | arXiv non-exclusive license; © APS |
| `lee-2022-2d-longrange-eph.pdf` | arxiv.org/pdf/2207.10190 (long-range e-ph 2D+bulk, gauge-covariant quadrupolar) | `f20ade25717e1839` | 3,510,216 | arXiv license per paper page |
| `lee-2022-gauge-quadrupole-hall.pdf` | arxiv.org/pdf/2207.10187 (Hall mobilities, quadrupolar contributions) | `e55edd6843522061` | 1,120,758 | arXiv license per paper page |
| `royostengel-2021-2d-quadrupole-ifc.pdf` | arxiv.org/pdf/2012.07961v2 (exact long-range dielectric screening quasi-2D; IFCs to quadrupolar order) | `bca4610f291b63c4` | 2,584,004 | arXiv license per paper page |
| `chaput-2013-lbte.pdf` | arxiv.org/pdf/1303.4062 (PRL 110, 265506, direct LBTE solution) | `2ccac2b26a875998` | 292,195 | arXiv non-exclusive license; © APS |

Errata checks performed (recorded, not bypassed):

- PRB 91, 094306 (phono3py paper): no erratum found in APS listing or search as
  of 2026-11-29; arXiv v3 matches the published version. Re-check trigger: any
  future adoption of its explicit LBTE algebra in design.
- PRB 94, 085415 (Sohier 2D Fröhlich): erratum PRB 96, 159904 (2017)
  **acquired** (QE Born-charge/NLCC bug; a few-percent Z* changes).
- PRX 12, 041011: correction notice of 21 Nov 2022 (abstract sentence
  duplication, editorial); noted, no scientific content.
- Verdi-Giustino PRL 115, 176401: the known Eq.-4 phase-factor correction is
  recorded in the Giustino review's footnote 7 (already in our holdings); no
  formal erratum found.
- RMP 89, 015003: 2019 erratum in hand and fully incorporated above.

Access gaps, recorded and not bypassed:

- **Wang et al., JPCM 22, 202201 (2010)** (mixed-space polar interpolation —
  phonopy's `wang` NAC method): IOP paywalled; no open copy located. The method
  is second-hand documented through phonopy's implementation notes, phonopy's
  reference page, and the Togo-Chaput-Tanaka velocity-derivative treatment.
- **Lindsay, "First-principles Peierls–Boltzmann phonon thermal transport: a
  topical review" (2016)**: paywalled, no arXiv copy found; transport-methodology
  coverage supplied by the open Togo 2023 review instead.
- **Simoncelli Nat. Phys. 15, 809 published version**: paywalled; arXiv v1
  acquired and read (the physics content of the published version).
- **Perturbo source**: individual registration required; not registered, per
  standing decision. The method paper + GPU paper carry the implementation
  record; any future Perturbo inspection needs operator-initiated registration.
- **FHI-aims phonon conventions**: no standalone methods paper exists —
  FHI-aims routes phonons through FHI-vibes/phonopy (manual §4.6.4 read via
  search results); the conventions contract therefore resolves to phonopy's
  documented conventions (§6.1), which is itself a finding.

## 10. Open questions with return triggers

1. **DFPT-side derivation ownership.** The linear-response solution
   (perturbed orbitals/density/potential, mixed variables, metallic q→0
   neutrality — Baroni Eqs. 71–79) belongs to `exv-8lk.10` (response/
   spectroscopy, not yet delivered). Trigger: that report's delivery; the Born
   charge and dielectric tensor definitions consumed here must be reconciled
   with its PAW-response derivations then.
2. **Phonon-phonon self-energy algebra at design depth.** The imaginary
   self-energy (Eq. 11) is recorded at equation level; its full derivation,
   degenerate-mode averaging policy, and the first-pass vibrations report's
   suspect VASP accumulation path are untested. Trigger: phono3py-tranche
   design; a bounded comparison between phono3py's tetrahedron kernel and an
   independent derivation is the natural experiment.
3. **Quadrupolar implementation depth.** The correction family is established
   and its necessity quantified (mobility errors, spurious instabilities), but
   the dynamical quadrupole *computation* (DFPT response, ABINIT-only
   implementation, NLCC limitations) is second-hand. Trigger: decision to
   support quadrupolar corrections in v1; requires the response expedition
   first.
4. **Wigner/inter-band transport.** Survey depth only. The phase-convention
   contract (Wallace convention, size consistency) is recorded; the LWTE
   derivation, its scattering kernel, and the phono3py `--tt` variants' exact
   definitions are unread at design depth. Trigger: any design that touches
   off-diagonal heat flux or glass-like regimes.
5. **Anharmonic/renormalized phonons in transport.** TDEP/self-consistent
   phonon renormalization enters the soft-mode transport story but its
   machinery is outside this expedition's scope. Trigger: a subsystem design
   for temperature-dependent force constants (also connects to the ML/force-
   constant regression machinery in `exv-8lk.15`).
6. **PAW-specific e-ph terms.** The first-pass vibrations report's inspected
   PAW augmentation contributions to g (projector-derivative and
   band-energy-overlap terms) are VASP-specific reconstruction questions; no
   independent derivation of the generalized-metric e-ph terms was performed
   here. Trigger: our own e-ph matrix-element design for the PAW
   representation; independent-literature anchors are sparse and may require
   bounded VASP-source study within the quarantine rules.
7. **Wang NAC method details.** Paywalled. phonopy's implementation and the
   velocity-derivative paper (held) describe it; the 2010 paper's own
   derivation remains unread. Trigger: need to interoperate with `wang`-method
   FCs or to adjudicate Gonze-vs-Wang discrepancies in a real comparison.
8. **EPW (versioned) as a second Wannier e-ph reference.** Named repeatedly in
   the sources (including the spinor-rotation defect), not acquired. Trigger:
   Wannier-gauge e-ph design, where a second independent implementation record
   would sharpen the gauge contracts.
9. **Phonon BTE for electrons vs coupled e-ph/phonon self-consistency**
   (phonon occupation dynamics, two-temperature models): out of scope here;
   connects to `exv-8lk.14`.

## 11. Honest limits

- This is a partial pass. The Giustino review is read in the transport,
  interpolation and polar sections only; its field-theoretic chapters
  (Migdal-Eliashberg detail, non-adiabatic §VII, superconductivity §XI) are
  unread beyond what the erratum touches.
- The quadrupole papers were read at abstract/key-equation depth, not full
  derivations; the 2D long-range e-ph formulas (Lee et al. Eqs. 43–47) are
  recorded as the contract location, not re-derived here.
- Source inspection of phonopy/phono3py was targeted (the files listed in §1);
  the bulk of both codebases (io, cli, symmetry machinery, C/Rust kernels
  themselves) is uninspected, and the Rust `phonors` package source was not
  acquired (only its interface usage from the Python side).
- No equation was re-derived numerically; every "established" statement above
  traces to a source read, and the discriminating tests (§8) are proposals with
  red-demonstration plans, not executed checks. Per project rules, none of the
  "shall" statements here is enforced until teeth exist.
- Provenance for the newly acquired PDFs is recorded from the download
  session; publisher-license statements were taken from the landing pages as
  seen that day and should be re-verified before any redistribution decision
  (none is authorized by this pass).
- The WINTERMUTE intake note (`WINTERMUTE-INTAKE-2026-11-24.md`) records that
  several papers in this directory have been moved to an archive host with
  rsync restore commands; the file hashes above refer to the local copies as
  of this expedition.

# Expedition: geometry, symmetry and representations

Focused expedition for bead `exv-8lk.2`, bucket 2 of the
[core outline](../core-program-outline.md). 2026-11-29. This is research:
no reference experiment was run, no code was written, and no design was
drafted. Findings below are re-derived or checked against the sources named;
source locations are given in our own words. No VASP source text is quoted.

## 1. Scope and reading record

Deep-read (full or section-complete):

- `papers/exvasperated/ground-state/magnetic-symmetry.txt` — Shinohara, Togo,
  Tanaka, arXiv:2211.15008v2. All sections including both appendices.
- Spglib source (quarantined tarball, commit `a6b561fb60cd`), extracted to a
  temporary directory outside the repository: `src/symmetry.c` (operation
  search, translation search, tolerance plumbing), `src/spin.c` (complete),
  `src/kpoint.c` (irreducible-mesh reduction, BZ relocation, tolerances),
  `src/kgrid.c` (grid-point convention).
- DFTK source (quarantined tarball, commit `5a94a1407fa6`): `src/Model.jl`
  coordinate-convention documentation block, `src/Kpoint.jl` (G-vector
  selection), `src/terms/kinetic.jl`, `src/fft.jl` (FFT-size selection),
  `src/bzmesh.jl` (k-grid normalization).
- Quantum ESPRESSO source (quarantined tarball, commit `61569eb48023`):
  `Modules/recvec.f90` and the `gcutm` assignments in `PW/src/setup.f90` /
  `read_file_new.f90` for cutoff and unit conventions.
- First-pass reports: `first-pass/representation.md`, `first-pass/geometry.md`,
  and the unit-convention section of `first-pass/foundations.md`. The first
  pass already established the VASP-internal facts (stored reciprocal basis
  without 2π, mixed current/initial basis membership in `wave.F`, spinor
  rotation construction in `spinsym.F`, tolerance multiplicity in
  `symmetry.F`, sampling-record contents in `mkpoints_struct.F`). This
  expedition goes below those observations to the underlying mathematics and
  cross-implementation comparison, rather than re-walking the source.
- Design draft `docs/design/calculation-model.md` §2 (representation
  identifiers) and §4 (cell/basis change table).

Skimmed with a reason:

- `gpaw-paw.txt` (GPAW real-space PAW paper): checked for noncollinear/spinor
  content; it treats the spin-paired collinear case only, so it contributed
  nothing to the spinor questions here. Its grid/translation content belongs
  to the PAW expedition (bucket 3).
- `libxc-paper.txt` plus the pinned Libxc tree's `src/gga.c` and
  `src/gga_x_pbe.c`: confirms the collinear GGA argument convention
  (ρ(2) = (↑,↓), σ(3) = (|∇ρ↑|², ∇ρ↑·∇ρ↓, |∇ρ↓|²)). The pinned tree contains
  no noncollinear interface, which is itself a finding (below).

Unread, deliberately:

- Spglib `niggli.c`, `delaunay.c`, `refinement.c`, `site_symmetry.c`:
  lattice-reduction and standardization mathematics; needed for the moving-cell
  and standardization work, not for this report's questions.
- Spglib `magnetic_spacegroup.c`/`msg_database.c` internals beyond what the
  paper describes: the paper is the specification; the database tables are
  data.
- Bradley–Cracknell-style double-group representation theory: no such text is
  in the library (see open questions). The spinor mathematics below is derived
  from standard SU(2) identities and cross-checked against the spinor-rotation
  behavior recorded for `spinsym.F` in the geometry first pass.
- The four originals (below): unobtainable in this pass; see the acquisition
  record.

## 2. Reciprocal-space conventions

Throughout, A = (a₁,a₂,a₃) is the matrix of direct basis vectors as columns,
B = A⁻ᵀ, and n ∈ ℤ³ indexes reciprocal lattice vectors.

**Physical plane wave and kinetic energy.** The plane wave is
exp(iG·r) with G = 2π B n (dimensions 1/length). In atomic units the kinetic
energy of that component is ½|k+G|² for a wave reduced to crystal momentum k
in the first zone. Every implementation agrees on the physics but splits the
2π differently:

- VASP stores the reciprocal basis *without* the factor: B = A⁻ᵀ, and the
  angular factor is applied at use sites, G = 2π B n (geometry first pass,
  `lattice.F` 22–73). A factor or transpose error therefore survives visually
  reasonable structures and only appears in energies and phases.
- DFTK folds the factor into a `recip_lattice` matrix: q_cart = 2π A⁻ᵀ q_red,
  with an explicit, documented distinction between vectors, covectors
  (forces) and reciprocal vectors (DFTK `src/Model.jl`, convention block
  around lines 380–408).
- QE keeps Cartesian G-vectors in units of tpiba = 2π/a and kinetic energies
  in Rydberg: G-squared quantities are tabulated in units of tpiba²
  (`Modules/recvec.f90` header documentation). QE's Rydberg convention means
  its numerical cutoffs differ from Hartree-based codes by a factor 2 even at
  identical basis sets.

**Cutoff membership (sphere definition).** All plane-wave codes define the
basis by a kinetic-energy ball, but the boundary rule differs:

- DFTK: membership is ½|k+G|²_cart ≤ Ecut, non-strict, applied per k-point
  when `variational` is set (`src/Kpoint.jl`, line ~31); the FFT grid is
  sized by rectangular bounds derived from the cutoff, with a fast
  (supersampling × √(2Ecut)) and a precise per-k variant (`src/fft.jl`
  `compute_Glims_*`).
- QE: strict inequality, |G|² < ecutwfc/tpiba² for wavefunctions, and the
  density/potential basis extends to ecutrho = dual·ecutwfc, i.e. the
  standard 4× wavefunction cutoff in |G|² (`PW/src/setup.f90`, line ~490).
- VASP: a strict energy inequality too, but with the twist recorded in the
  representation first pass (`wave.F` 3434–3575): kinetic energies are
  computed from the *current* reciprocal basis while cutoff membership is
  tested against the *initial* basis. The boundary is therefore not a pure
  function of the current cell and cutoff.

Two consequences a replacement must decide explicitly:

1. Whether membership at |k+G|² = Ecut exactly is included, excluded or
   round-off-dependent. All three references differ (≤, <, and current/initial
   mixture). The choice is parity-visible: it changes the basis size and the
   total energy discontinuously at fixed input.
2. Wavefunction ball vs density ball are separate cutoffs in every reference;
   a design that has only one cutoff parameter is wrong by construction.

**FFT grid ↔ G mapping.** The FFT grid is a rectangular box of admissible
dimensions containing the union of G-sets over k-points, plus headroom for
density grids. The mapping from a stored coefficient list to grid positions is
an explicit index table (DFTK `Kpoint.mapping`; VASP's packed placement and
conjugate-pair handling in `fft_base.F` per the representation first pass).
Reduced storage keeps only one of each (G, −G) pair for real-valued fields and
reconstructs the partner by conjugation with a coefficient-scaling factor; the
grid's integration weights and the placement/extraction factors are related
but distinct normalizations, and the inspected host FFT calls apply no global
normalization (representation first pass, `fftw.F`). So the physical volume
factor lives in consumers, not in the transform library.

**k-point grids.** The Monkhorst–Pack family is k = (2n + s)/(2N) in reduced
coordinates with integer nᵢ ∈ {0..Nᵢ−1} and shift sᵢ ∈ {0,1} (or rational
half-shifts). Spglib implements this in *doubled integer* arithmetic:
address×2 + is_shift is rotated as integers, eliminating floating-point
rotation of grid points entirely (`src/kpoint.c`
`kpt_get_dense_grid_points_by_rotations`, `src/kgrid.c`). The doubling exists
precisely so that half-shifted grids stay in integer arithmetic. Overflow of
these integers is the corresponding implementation hazard for very large
meshes (spglib uses plain `int`).

**Reduction to the first Brillouin zone.** Three independent policies are in
actual use, and they disagree:

- Spglib performs a genuine Wigner–Seitz-style reduction: among the 125
  candidate cells (search space −2..+2 per axis, hardcoded in
  `KPT_NUM_BZ_SEARCH_SPACE`), it keeps every candidate whose squared distance
  is within a tolerance of the minimum; tolerance is 1% of the largest
  squared per-axis grid spacing in Cartesian measure
  (`get_tolerance_for_BZ_reduction`). Points near a zone boundary are thus
  *duplicated* into extra stored representatives rather than resolved to one
  winner, with a mapping table keeping bookkeeping consistent.
- DFTK normalizes reduced coordinates to [−0.5, 0.5) (a parallelepiped fold,
  ties resolved by a documented rounding mode), which is not Wigner–Seitz and
  disagrees with it precisely for skew cells near zone boundaries
  (`src/bzmesh.jl` `normalize_kpoint_coordinate`).
- A correct implementation must pick one reduction as canonical, must state
  the tie rule at boundaries (a grid point equidistant from two zone
  boundaries), and must never let two components disagree about which
  representative a folded point is (weight bookkeeping Σw = 1 with
  representative mappings).

The 125-cell search neighborhood is itself a premise: for sufficiently skew
cells a grid point's nearest image can lie further than two cells away. Spglib
bounds the risk by scaling tolerances with mesh size; an implementation
targeting arbitrary skew cells should not inherit the bound silently.

**Integration weights.** For an irreducible mesh, each representative carries
the weight of its orbit; explicit k-list readers normalize weights and reject
zero total weight (geometry first pass, `mkpoints.F` 498–515). The
established identity a replacement must satisfy is that a Brillouin-zone
integral computed from the reduced mesh equals the full-mesh sum: 
Σ_w wᵢ f(kᵢ) = (1/N_grid) Σ_grid f(k), which is also the cheapest
discriminating test of weight and mapping correctness.

## 3. Spinors and noncollinear magnetism

**Representation.** A noncollinear wavefunction is a two-component spinor
ψ(r) = (ψ↑(r), ψ↓(r))ᵀ. The density carries four real fields: n = |ψ↑|² +
|ψ↓|² and the magnetization vector m with components m_x = 2 Re(ψ↑ψ↓*),
m_y = 2 Im(ψ↑ψ↓*), m_z = |ψ↑|² − |ψ↓|² (sign conventions vary; the invariant
statement is that n and m are the Pauli decomposition of the 2×2 density
matrix ψψ†: P = ½(n I + m·σ)). The collinear/noncollinear conversion
conventions in VASP (total/difference with the ½ factor placed on opposite
sides for density vs potential, the fixed sign of the imaginary off-diagonal
component) are exactly this Pauli pairing, as the representation first pass
noted (`mgrid.F` 1208–1295); the potential conversion factor placement
preserves the energy pairing ⟨potential, density⟩.

**Spin quantization axis.** The split of a spinor into "up" and "down" is a
global unitary gauge choice: a global axis n defining which Pauli component is
diagonal. Rotating the axis is conjugation of the spinor by a constant SU(2)
matrix; physical observables are invariant, but *stored collinear quantities*
(eigenvalue ordering per spin channel, magnetic moments per component) are
gauge-dependent. VASP exposes this as an input axis (SAXIS in public
documentation); the replacement must record the axis as part of the declared
model state, because the same numeric wavefunction file read under a different
axis is a different prepared state.

**Rotations in spin space.** A proper spatial rotation R ∈ SO(3) acts on
spinors through the double cover SU(2) → SO(3):
U(R) = exp(−i θ n·σ/2) for rotation by θ about unit axis n. The essential
facts, all derivable in two lines from the Pauli algebra and used as tests
below:

- U(σ·v)U† = σ·(Rv): spinors transform so that the vector of Pauli
  matrices tracks the rotated vector.
- U is double-valued: U and −U give the same R. A 2π rotation gives −1;
  a 4π rotation returns the sign. This is the double-group phenomenon.
- Improper operations: spin is an axial vector, transforming as
  det(R)·R. For R = −I (inversion), det(R)R = I, so spin is unchanged —
  inversion acts trivially on spin degrees of freedom (up to the ± phase of
  the double cover). For a mirror, det(R)R is a proper rotation by π, and the
  spinor transform is (up to phase) exp(−i(π/2) n̂·σ) with n̂ the mirror
  normal. A pure "rotation matrix applied to spin components" without the
  det factor is wrong for every improper operation.

Vasp's internal construction builds spinor rotations through a small
eigenproblem and applies them by adjoint action on paired spin components
(geometry first pass, `spinsym.F` 228–276, 312–375); the det-factor rule above
is the mathematics that construction must reproduce. Time reversal is the
antiunitary operator T = −iσ_y K (K complex conjugation); T² = −1 on spinors,
which is the origin of Kramers degeneracy.

**How symmetry operations act on spinors.** A space-group operation (W, w)
acts on a spinor wavefunction as
ψ(r) → U_W ψ(W⁻¹(r − w)), with U_W any SU(2) representative of the axial
rotation det(W)W, defined up to sign. That sign is a per-operation gauge
choice; the *relative* signs within a degenerate multiplet are physics (they
are what representation theory labels), and inconsistent sign choices across
operations are a real reconstruction hazard when transferring wavefunctions or
building Hamiltonians from symmetry.

**Exchange–correlation in noncollinear form.** The pinned Libxc tree exposes
only the collinear decomposition (nspin = 1/2; σ(3) arguments above). The
established noncollinear construction evaluates the functional on scalar
arguments derived from n and |m| (and, for gradients, on |∇n|², ∇n·∇m, |∇m|²
plus the paramagnetic κ = |∇m|² / n-type invariants), i.e. the functional
itself is applied to a local "spin magnitude", and the potential is pulled
back through the chain rule to the vector m. Two distinct constructions exist
in the literature (evaluate on (n+m, n−m)/2 as pseudo-collinear spins, versus
direct invariants), and they differ in derivatives near m → 0. This is
deliberately left as a bucket-5 question (below), because the choice changes
force/energy derivatives and belongs with the XC expedition.

## 4. Magnetic symmetry

Deep-read result from magnetic-symmetry.pdf (Shinohara–Togo–Tanaka). All
equation numbers below are the paper's.

**Group structure.** A magnetic space group M ⊂ E(3) × {1, 1′} with
operations (W, w)θ, θ the time-reversal part. Three derived groups: the
translation subgroup T(M) (Eq. 1), the family space group FSG F(M) obtained
by dropping θ (Eq. 3), and the maximal space subgroup XSG D(M) obtained by
keeping only θ = 1 (Eq. 4). The four construct types (I–IV) are classified by
the index and nature of D(M) in F(M): type I has no antisymmetry; type II adds
pure time reversal 1′ as a standalone operation (M = F(M) × {1,1′}); type III
has D(M) a translationengleiche index-2 subgroup of F(M); type IV a
klassengleiche one (anti-translation (E, t)₁′ with t ≠ 0 mod lattice). The
rutile AFM example is P_c 4′/mn′m (BNS 136.498, type III); bcc AFM is
P_I m3̄m (BNS 221.97, type IV).

**Action on moments.** A magnetic moment is an axial vector; the action is
(det W)·A W A⁻¹ m in Cartesian coordinates, times −1 under time reversal
(Eq. 7). The det factor is the axial-vector bookkeeping: it coincides with
spglib's `is_axial` path multiplying by det(rot_cart) (`src/spin.c`
`apply_symmetry_to_site_vector`). Getting this factor wrong flips the
classification of every improper operation in a magnetic structure.

**Search algorithm.** Restrict candidates to the geometry-only space group
S(A, X, T) — time reversal does not move atoms, so no candidate outside the
nonmagnetic group exists (Eq. 10; the nontrivial group-inclusion statement is
that M ⊄ S in general but the magnetic operations' spatial parts are exactly
S's elements — Fig. 2 of the paper). Then per spatial operation, determine the
time-reversal sign from one site with nonzero moment (Eq. 11), and check
consistency over all sites. Spglib implements exactly this, with two subtlety
points visible in `src/spin.c`:

- Sites with (near-)zero moments are skipped for sign determination, and the
  zero test uses ½·mag_symprec so that a moment m and its negative −m remain
  distinguishable (comment block at `spin.c` ~line 377). The factor ½ is not
  cosmetic: with the plain tolerance, a moment smaller than
  mag_symprec/2... more precisely the pair m, −m with |2m| < mag_symprec would
  make both signs admissible and the MSG type ill-defined.
- The time-reversal sign is one global bit per operation (correct, because 1′
  is central in E(3) × {1,1′}); if all moments are zero the operation is taken
  with *both* signs, which is precisely the type-II construction.

**Type identification and standardization.** Types are read off group orders:
|P(F)|/|P(D)| = 1 → type I/II, further split by |P(M)|/|P(F)|; = 2 → III/IV,
split by whether the coset representative (W₀, w₀)₁′ can be an
anti-translation (E, t)₁′. Identification against the 1651 tabulated types and
transformation to the BNS setting uses the fact that two MSGs of the same
construct type are identical iff their FSG *and* XSG match (Appendix A), plus
affine normalizers of the relevant derived group: N(F) for type III, N(D) for
type IV, with coset representatives enumerable by {−1,0,1} unit-determinant
integer matrices and origin shifts in {0, 1/4, 1/3, 1/2, 2/3, 3/4}
(§4.2.2). Triclinic/monoclinic type IV needs the explicit seven
anti-translation tables of Appendix B — a completeness argument that is
tabulated, not derivable in code.

**Symmetrization.** Projection operators average over coset representatives
modulo the translation group: positions via Eq. 25 (with the mod-1 correction
per operation), moments via Eq. 26. These are the same operators a replacement
needs for imposing a declared symmetry on inputs.

**What the paper does not cover.** Little groups of k-vectors *with spin*,
double-group irreps, and degeneracy rules at k are band-representation theory
(Bradley–Cracknell and the band-representation literature), not MSG
identification. VASP's corresponding internal machinery (operations
preserving a selected wavevector, preparation of gradient transformations) was
mapped in the geometry first pass (`sym_grad.F` 42–177) without the
representation-theory derivation. That derivation remains open (below).

## 5. Degeneracies and tolerance boundaries

**The tolerance inventory is larger than it looks.** Independent tolerances
actually used by the two studied implementations:

| Tolerance | Applies to | Semantics | Source |
| --- | --- | --- | --- |
| symprec | atomic positions | Cartesian distance after mod-1 fold into [−0.5, 0.5) | spglib Eq. 12; VASP separate shared symmetry tolerance (geometry first pass, `symlib.F`) |
| angle tolerance | lattice metric | separate angle-based check for the lattice point group | spglib `get_lattice_symmetry(..., angle_symprec)` |
| mag_symprec | magnetic moments | Cartesian vector difference; zero test at ½ factor | spglib Eq. 13 + `spin.c` |
| BZ tolerance | k-point folding | 1% of largest squared grid spacing | `kpoint.c` |
| mesh-stabilization tolerance | q-point compatibility | 0.01/(Σ mesh) | `kpoint.c` `kpt_get_dense_stabilized_reciprocal_mesh` |
| degeneracy/eigenvalue threshold | occupied/eigenstate identification | solver-convergence coupled | not established in any studied source |

VASP similarly uses distinct tolerances for positions, mesh-integer relations,
and the shared symmetry state (geometry first pass). A design that has one
"symmetry tolerance" is already known to be wrong.

**Where tolerance choices change results discontinuously.** All of these are
classification decisions with hard boundaries:

1. Symmetry-operation acceptance (a rotation is in or out) → number of
   irreducible k-points, symmetrized positions, degenerate-subspace
   identification jump. The behavior at the boundary is *legitimately*
   discontinuous (the user chose a threshold); what must be preserved is that
   the classification is a deterministic, documented function of the inputs,
   and that downstream state is rebuilt consistently with the classification
   (geometry first pass: the sensitivity helper rebuilds at three levels and
   the final initialization re-runs — internal consistency, not smoothing, is
   the requirement).
2. Cutoff membership at |k+G|² = Ecut (strict vs non-strict vs current/initial
   mixture; §2 above).
3. Zone-boundary ties in k-folding: spglib duplicates boundary points into
   multiple representatives; a single-winner fold needs a documented tie rule.
4. Minimum-image ties: coincident images within tolerance receive equal
   weights, and distinct images contribute distinct phases (VASP
   `symmetry.F` 133–190 per the geometry first pass). Degenerate images are
   not an error; silently dropping all but one is.
5. Magnetic zero-moment detection (½ mag_symprec factor): straddling changes
   whether (g)₁ and (g)₁′ are both admissible, i.e. the MSG type.
6. Degenerate-state identification (for symmetrization, occupations,
   response): the threshold interacts with eigensolver convergence error; no
   studied source defines it. This is explicit undefined behavior that the
   design must own rather than paper over (the project's standing preference
   for preserved undefined states applies: a source-defined threshold and an
   unspecified one are different things).

The design requirement these generate: every tolerance is a named input with
documented units, comparison direction (< vs ≤), and boundary rule; a
classification change is reported, not smoothed; and no routine silently
re-runs classification at a different tolerance than the one the state was
built with (VASP's debug-only sensitivity rebuild is the cautionary pattern —
it mutates shared symmetry state mid-run, benign at its call site only because
the final initialization re-runs).

## 6. Moving cells: basis policies

What the first pass established and this expedition's reading confirms:

- VASP's sampled indexing computes kinetic energies from the current
  reciprocal basis but tests cutoff membership against the *initial* basis,
  with spin spirals shifting the two spinor kinetic components oppositely
  (`wave.F` 3434–3575). So during a cell-changing workflow the effective
  basis policy is "membership frozen at the initial cell, kinetic evaluation
  live". This is a deliberate continuity choice: keeping the basis fixed
  across an ionic step keeps wavefunction coefficients meaningful for reuse
  and keeps the variational chain intact, at the price of the basis no longer
  being the cutoff-ball of the current cell.
- Sampling changes use saved pointer sets and descriptor regeneration;
  geometry changes invalidate grids, plans, projector blocks and structure
  factors, with device synchronization obligations per consumer (geometry
  first pass, `mkpoints_change.F`, `supercell.F`, `stufak.F`).
- The design draft already commits the replacement-side structure:
  representation identifiers issued at construction, never reused across
  reconstructions or recycled after a basis change, with the focused studies
  defining what reconstruction does to identity
  (`calculation-model.md` §2); cell/basis change rebuilds dependent storage
  and preserves old state during transfer (§4 table). The bead's phrase
  "NdBasis-style" does not appear anywhere in the current repository
  documents; the matching concept here is the named family-representation
  object with construction-issued identity in `calculation-model.md`. I
  flag the vocabulary mismatch so the parent session can reconcile it.

**What stays continuous and what jumps.** Established from the physics and
the references:

- Continuous under a small cell change, if orbital transfer is selected:
  the occupied subspace (as a geometric object), eigenvalues (smoothly),
  occupations, the density (smoothly), and mixer/extrapolation history —
  modulo the method's declared transfer policy.
- Jumps, by construction: basis-set membership (a set, not a field —
  coefficients enter/leave the ball discontinuously), the k-point reduction
  (symmetry classification can change), the FFT grid dimensions (integer
  sizing rules), projector/augmentation state tied to the geometry, and any
  representation identifier. Symmetry classification is also a jump: a cell
  perturbation across symprec changes the operation list discretely.
- Consequence for identity rules: the representation identifier cannot be a
  function of (cell, cutoff) alone — the VASP behavior shows the effective
  membership depends on the initial cell too, and two equal-shape bases are
  not the same basis (`calculation-model.md` §2 already states the general
  form). Identity must be issued at construction from the *procedure* that
  built the basis, not inferred from a shape comparison. Conversely, an
  identifier comparison is a guard against mismatched arrays, not a claim
  that two same-identifier bases are physically equivalent under an
  unrecorded gauge.

A remaining design question (not settled here): whether the replacement's
cell-change operation family (`at_geometry`, `change_basis` in
`calculation-model.md` §4) should support the frozen-membership policy at all,
or only the re-derived one, and which policy each method family assumes. That
choice affects restart compatibility with VASP workflows and belongs in the
ions/derivative expeditions.

## 7. Convention disagreements table

| Question | VASP (via first pass) | DFTK | QE | Spglib | Consequence |
| --- | --- | --- | --- | --- | --- |
| 2π placement | stored basis A⁻ᵀ without 2π; G = 2πA⁻ᵀn | folded into recip_lattice | Cartesian G in units tpiba = 2π/a | n/a (works in reduced/integer coordinates) | a missing/applied-twice 2π is invisible in geometry; shows up in energies/phases |
| Energy units for cutoffs | eV (kinetic energies in eV) | Hartree (½|k+G|² ≤ Ecut) | Rydberg; G² in tpiba² | n/a | same basis, different numbers; factor 2 between Ry and Ha conventions |
| Cutoff boundary | strict inequality, membership vs initial basis | non-strict ≤, per-k variational | strict < | n/a | basis size discontinuously different at fixed Ecut |
| Wavefunction vs density cutoff | separate (double grid) | supersampling²·Ecut (default 4×) | ecutrho = dual·ecutwfc (default 4×) | n/a | single-cutoff designs are wrong |
| k-fold to first zone | (uses its own BZ machinery, unread) | parallelepiped [−0.5, 0.5) | (unread in this pass) | Wigner–Seitz distance minimization, 125-cell search, boundary points duplicated | different representatives and degeneracy grouping for skew cells near boundaries |
| k-grid shift convention | integer mesh transformations, shift flags | rational kshift (e.g. ±½) | documented flag convention | doubled integers address×2+is_shift | off-by-half errors produce valid-looking but wrong sampling |
| Moment as axial vector | axis transformations in noncollinear branch | n/a (not implemented) | n/a (collinear focus) | det factor explicit in axial path | missing det factor flips improper-operation classification |
| Position tolerance | Cartesian, multiple distinct tolerances | n/a | n/a | Cartesian after mod-1 fold, plus separate angle tolerance | one-number tolerance designs conflate independent classifications |

## 8. Implementation and reconstruction hazards

Hazards for *our* implementation (from the mathematics above):

- The SU(2) half-angle: a rotation by θ about n must use θ/2 in the spinor
  exponential. Tests must include the 2π → −1 case, not just rotations that
  coincide with SO(3) behavior.
- Improper operations need det(R)·R before mapping to SU(2); inversion acts
  trivially on spin, mirrors act as π-rotations. A "just apply the rotation
  matrix to spin components" shortcut is wrong for exactly the operations
  that distinguish magnetic types III/IV behavior at improper elements.
- Antiunitary operations: complex conjugation must compose in the right
  order with the spatial part (ψ → θ U ψ∘g⁻¹). Conjugation commutes with
  real rotation matrices but not with the projector constructions built on
  them; time reversal vs spatial inversion are distinct flags forever
  (mkpoints_struct observation, geometry first pass) and must remain distinct
  types.
- Zero-moment handling in magnetic search needs the ½-tolerance asymmetry;
  copying the "skip if zero" idea without the factor makes MSG type
  ill-defined near vanishing moments.
- Doubled-integer k-grid arithmetic is exact and worth copying as an idea,
  but integer width bounds the mesh; the bound should be explicit, not
  inherited from C `int`.
- Spglib's 125-cell BZ search and its mesh-scaled tolerances embed a
  fine-mesh premise; inheriting them for coarse or skew meshes imports an
  undocumented restriction.

Reconstruction hazards (reading other implementations):

- VASP's mixed current/initial basis membership means a parity comparison
  against VASP must reproduce the *policy*, not just the cutoff value. Any
  experiment comparing basis sizes across codes must first normalize this
  policy difference.
- The stored-vs-physical 2π split in VASP means structure factors, densities
  and forces each carry their own volume/normalization factor; a failed
  round-trip test localizes the error, but visual inspection of intermediate
  arrays cannot.
- The Libxc pinned tree is collinear-only; porting its argument conventions
  to noncollinear code without acquiring the noncollinear interface (or
  deriving the invariants from first principles) would silently substitute a
  collinear approximation for the declared model.
- Degeneracy identification thresholds are nowhere defined in the studied
  sources; reconstructing "the same" degeneracy handling as any reference is
  therefore not currently possible from literature alone — it needs the
  source studies (bucket 7) or bounded experiments.

## 9. Proposed discriminating tests

Proposals only; none has run. Each names the oracle idea and the error it
catches. Red demonstrations for teeth come at implementation time.

1. **Reciprocal normalization.** Build G both as 2πA⁻ᵀn and via a stored
   basis; check ½|G|² against the kinetic operator applied to the plane wave
   on the FFT grid. Oracle: FFT-applied −½∇². Catches: 2π placement, transpose
   vs inverse transpose confusion, volume factors. (Red: drop the 2π → energy
   off by (2π)².)
2. **Density normalization chain.** For a stored wavefunction block, check
   Σ_grid w |ψ|² = 1 and ∫n = N_e via the FFT weights. Catches: packing
   factor vs integration weight substitution (the distinct-normalizations
   hazard from §2).
3. **Cutoff boundary policy.** Construct a cell where some |k+G|² hits Ecut
   at round-off; assert membership follows the declared comparison rule and
   the resulting basis is a deterministic function of declared inputs.
   Catches: silent basis-size run-to-run variation; policy drift between
   current and initial cell.
4. **First-zone fold with skew cells.** Triclinic cell, coarse mesh: verify
   every folded k minimizes |k+G| over translations, ties have the documented
   rule, Σw = 1, and the representative mapping is a bijection. Catches:
   zone-boundary tie instability, weight bookkeeping, the 125-cell premise.
5. **Monkhorst–Pack shift identity.** For a cubic cell, the shifted 2×2×2
   grid equals the four body-centered points and their partners; check
   against analytically known special points. Catches: half-shift sign and
   doubling conventions.
6. **Spinor rotation group law.** Apply U(n, θ) to a spinor polarized along
   x: the Bloch vector must rotate by θ about n; U(2π) = −1 must be
   observable as a sign flip of the spinor (and no flip of the density).
   Catches: half-angle errors, treating spinors as ordinary vectors.
7. **Improper-operation spin action.** Mirror and inversion on a
   noncollinear state: inversion must leave m unchanged; a mirror must act
   as a π-rotation. Catches: missing det factor.
8. **Magnetic classification oracles.** The paper's own examples: rutile
   AFM → type III, BNS 136.498; bcc AFM → type IV, BNS 221.97; plus a
   synthetic type-II (pure 1′ added). Oracle: the paper's tables. Catches:
   axial det factor, time-reversal sign determination, type identification.
9. **Degenerate-image minimum distance.** Cell with coincident minimum
   images within tolerance: equal weights, distinct phases tracked, no
   silent deduplication. Catches: weight loss and phase bookkeeping.
10. **Kramers consistency.** Nonmagnetic noncollinear state at a TRIM:
    every eigenvalue at k has a partner at −k (and at TRIM, pairwise
    degenerate with SOC in the model). Oracle: T² = −1 structure of the
    Hamiltonian. Catches: mesh reduction that silently drops time reversal
    or mislabels it as inversion.
11. **Tolerance boundary consistency.** Perturb a symmetric structure across
    symprec in both directions: assert the classification changes are the
    declared discrete ones, reported, and that k-reduction, symmetrization
    and degeneracy identification are rebuilt from the same classification
    (no stale mixture). Catches: partial re-classification, stale shared
    symmetry state.
12. **Cell-change identity.** Relaxation step that changes the cell: assert
    representation identifier changes, cached projector/structure-factor
    blocks are not reused, and (if the frozen-membership policy is selected)
    membership matches the initial-cell ball, not the current-cell ball.
    Catches: stale-basis reuse; identity-as-shape-comparison regressions.

## 10. Open questions with return triggers

1. **Double-group irreps and k-point little groups with spin.** Needed for
   degeneracy rules, band sticking at nonsymmorphic operations and band
   labeling. Not in the current library; Bradley–Cracknell (in the paper's
   bibliography) is the canonical text. Return trigger: designing
   degeneracy handling or band labeling (bucket 2 continuation, bucket 10
   response).
2. **Noncollinear XC argument conventions.** Two constructions exist
   (pseudo-collinear evaluation on (n±|m|)/2 versus direct invariants);
   derivatives at m → 0 differ. The pinned Libxc has no noncollinear
   interface. Return trigger: bucket 5 expedition; acquire a Libxc version
   with the noncollinear interface or derive the invariants and their chain
   rules.
3. **The four originals** (Blöchl 1994; Kresse–Joubert 1999;
   Monkhorst–Pack 1976; Nielsen–Martin stress) remain closed-access; the MP
   paper's orthogonality assumptions and the NM stress theorem statement
   should eventually be read from primary text. Return trigger: full-text
   availability (institutional access, author copies); MP matters most for
   this bucket.
4. **Spglib lattice reduction internals** (Delaunay/Niggli) and their
   interaction with symmetry search on odd/skew cells; relevant to
   standardization and to moving-cell policies. Return trigger: moving-cell
   work in the ions expedition.
5. **VASP's spinor-rotation axis construction** (small eigenproblem in
   `spinsym.F`) — which physical axis it diagonalizes and how it interacts
   with the declared quantization axis. Return trigger: electronic-solution
   expedition (noncollinear initialization).
6. **Tetrahedron integration and its orientation/weight conventions.**
   Bucket 7 (integration), untouched here.
7. **Degeneracy-threshold specification.** No studied source defines how
   degenerate states are identified numerically. Return trigger: bucket 7
   solver studies, where eigensolver error can be quantified; the design
   must otherwise keep this an explicit, owned undefined behavior.
8. **Terminology reconciliation:** the bead's "NdBasis-style" does not match
   any current repository document; the design draft's representation
   identifiers and named family representations are the operative concepts.
   Parent session should confirm intended referent.

## 11. Acquisition record

All four originals were attempted and remain unacquired; this is an access
null result, recorded per the expedition instructions. No PDF was added to
the papers directory.

| Paper | Attempt | Result |
| --- | --- | --- |
| Blöchl 1994, PRB 50, 17953 (DOI 10.1103/PhysRevB.50.17953) | OpenAlex, Semantic Scholar, targeted web search | Closed access; no repository fulltext (OpenAlex `is_oa=false`, no best_oa_location). Semantic Scholar's "openAccessPdf" URL points to the 2002 arXiv review (already on disk as `paw-review.pdf`), not the original. Only slide decks and course notes found; not substituted. |
| Kresse–Joubert 1999, PRB 59, 1758 | Semantic Scholar (status CLOSED), OpenAlex (closed), targeted `site:edu` search | Closed access; no legal open copy found. Scribd/mirror hits were unauthorized copies and were not used. |
| Monkhorst–Pack 1976, PRB 13, 5188 | Semantic Scholar (CLOSED), OpenAlex (closed), search for author/university copies | Closed access; pre-arXiv, no green copy located. |
| Nielsen–Martin stress paper | Semantic Scholar, OpenAlex, Crossref | Closed access (PRL 50, 697, 1983). Note: the bead text cites "Nielsen–Martin 1985, PRL 55, 2552"; that DOI does not resolve in Crossref or Semantic Scholar, and PRL volume 55 contains no Nielsen–Martin paper. The campaign catalog's record (PRL 50, 697, "First-Principles Calculation of Stress") is the consistent citation. Correction from the forces/stress expedition: only PRB 32, 3792 (1985) is the Nielsen–Martin companion — PRB 32, 3806 is Shum et al. (photoluminescence), not Nielsen–Martin. |

Access note: no subscription barrier was bypassed. The ground-state campaign
already records the intended acquisition names implicitly through catalog
record IDs (`ground-blochl-1994`, `ground-kresse-joubert`,
`ground-monkhorst-pack`, `ground-nielsen-martin`); when acquired, PDFs should
follow the existing slug pattern (e.g. `blochl-paw-1994.pdf`) and catalog
entries updated with URL, SHA-256, bytes and license status as the campaign
requires.

Local inspection extracts used where relevant: the Libxc extract (collinear
argument conventions, §3 above) and the QE/DFTK/spglib archives (reciprocal
conventions, §2); all already in quarantine with recorded hashes.

## 12. Honest remainder

Not reached in this pass: spglib's lattice-reduction and refinement
internals; the tetrahedron method; any quantitative study of tolerance
*values* (only their structure); the representation-theory derivation of
double-group degeneracy rules (open question 1); all primary texts behind
paywalls. The mathematics in §2–§4 is checked across at least two independent
sources each except where a single source is named; the discriminating tests
of §9 are unexecuted proposals. This is a useful partial pass: the reciprocal
and magnetic-symmetry foundations are now grounded well enough to inform the
subsystem's detailed design, and the open questions above bound what must
return before that design is final.

# Expedition: numerical primitives

Focused expedition for bead `exv-8lk.1`, bucket 1 of the
[core outline](../core-program-outline.md). 2026-11-29. This is research only:
no benchmark was run, no library was built or executed, no code was written,
and no design was drafted. Library-selection *case definitions* below feed
`exv-9lz`; nothing here selects a backend. Source findings are in our own
words with file locations; no VASP source text (and no quarantined-source
text) is quoted.

## 1. Scope and reading record

The expedition covers the primitives layer beneath every calculation family:
FFT normalization and layout, generalized Hermitian eigensolver conditioning
and metrics, floating-point reductions, radial quadrature and interpolation,
special functions, root finding, and random-number streams.

Deep-read (section-complete):

- `papers/exvasperated/computation/fftw3.txt` — Frigo & Johnson, FFTW3 paper
  (IEEE Proc. 93(2)). Read for the plan-adaptation architecture; the
  normalization question is absent by design (§2.1 below).
- `papers/exvasperated/computation/heffte-paper.txt` — Ayala et al., heFFTe
  (IJHPCA). §2 (pencil/slab algorithm, Algorithm 1) and the communication
  discussion.
- `papers/exvasperated/computation/elpa2-paper.txt` — Marek et al., ELPA2
  paper (arXiv:2002.10991). §1 (the generalized problem as the DFT core
  operation) and §2.1 (Cholesky reduction to standard form, two-stage
  tridiagonalization).
- `papers/exvasperated/computation/reproblas-paper.txt` — Ahrens, Demmel,
  Nguyen, ReproBLAS (ARITH). §1–§3 (reproducibility definitions, error
  sources, binning accumulator design); the full accumulator proofs remain
  unread, as already recorded in computation.md.

Independent implementations, extracted to a temporary directory outside the
repository (quarantined tarballs, no program executed):

- **Quantum ESPRESSO** (`q-e-61569eb48023…`): `FFTXlib/src/fft_scalar.FFTW.f90`
  (per-stage normalization factors), `LAXlib/cdiaghg.f90` (generalized
  Hermitian solve and failure semantics), `PW/src/efermig.f90`,
  `PW/src/gweights.f90`, `PW/src/two_chem.f90` (chemical-potential root
  finding), `Modules/random_numbers.f90` (generator structure),
  `upflib/radial_grids.f90` (log-grid construction and the log-grid Poisson
  solver).
- **ABINIT** (`abinit-edbeb660…`): `src/52_fft_mpi_noabirule/m_fftcore.F90`
  (caller-controlled transform scaling, sphere insert/extract),
  `src/45_xgTools/m_xg_ortho_RR.F90` (B-orthonormalization failure policy).
- **GPAW** (`gpaw-2c0c735…`): `gpaw/fftw.py` (transform normalization
  convention), `gpaw/atom/radialgd.py` (radial-grid families, spline
  machinery), `gpaw/core/plane_waves.py` (randomized orbital initialization
  and per-rank seeding).
- **DFTK** (`DFTK.jl-5a94a140…`): `src/fft.jl` (explicit normalization
  constants tied to the cell volume), `src/eigen/diag.jl`.
- **ATOMPAW** (`atompaw-4.2.0.6`): `src/globalmath.F90` (spherical-Bessel
  recurrences, Kummer/confluent-hypergeometric evaluation, safeguarded log/exp
  helpers, spline solver), as the concrete survey of what an atomic-data
  generator needs from a special-function layer.

Background reports integrated (their observations are consumed, not re-walked):
[geometry-symmetry.md](geometry-symmetry.md) §2 (FFT grid ↔ G mapping, packed
placement, conjugate pairs, no global normalization in host FFT calls);
[atomic-data-paw.md](atomic-data-paw.md) §6 (radial grids, pre-absorbed
quadrature-weight hazard) and §9 (proposed tests);
[stationary-electronic.md](stationary-electronic.md) §2.4–2.6 (eigensolver
structure, two residuals, non-monotone N(μ)); first-pass
[../first-pass/numerics.md](../first-pass/numerics.md) (VASP's own
quadrature, root, SVD and LAPACK-wrapper observations) and
[../first-pass/representation.md](../first-pass/representation.md) (the
`fftw.F` no-normalization and `fft_base.F` packing observations).

Documentation snapshots acquired this pass: FFTW manual pages on the 1-D/2-D
real-data conventions and the unnormalized-transform statement; LAPACK Users'
Guide pages on generalized symmetric-definite eigenproblems and drivers;
cuFFT documentation was already local (`quarantine/references/computation/cufft.txt`).

## 2. Established mathematics

### 2.1 FFT normalization algebra: the full chain

Let the cell have volume Ω and the FFT grid have N = n₁n₂n₃ points at
r_j = A(j₁/n₁, j₂/n₂, j₃/n₃) + offset. The discrete transform pair on the grid
is, up to normalization,

  F̂(G) = Σ_j f(r_j) e^{−iG·r_j},   f(r_j) = (1/N) Σ_G F̂(G) e^{iG·r_j}.

Because r_j samples the cell uniformly, ∫_Ω f e^{−iGr} d³r = (Ω/N)·Σ_j f(r_j)
e^{−iGr} = (Ω/N)·F̂(G). The physical Fourier coefficient of the expansion
f(r) = Σ_G f_G e^{iGr} is f_G = (1/Ω)∫ f e^{−iGr} d³r = F̂(G)/N. Three
conventions appear in the references, all equivalent up to where the factors sit:

1. **Unnormalized both ways** (FFTW, cuFFT, RustFFT): forward·backward
   multiplies by N; every consumer applies its own factor. The FFTW manual
   states there is no coefficient in front of the summation and that the
   round trip multiplies by n (fftw3-doc snapshot §4.8.1). The VASP first
   pass found the host FFT calls apply no global normalization
   (`fftw.F` 95–265), so the physical factors live entirely in consumers —
   the same architecture computation.md inferred for the replacement.
2. **Forward carries 1/N** (QE: forward R→G applies tscale = 1/nz per stick
   and 1/(nx·ny) for the 2-D stage, `fft_scalar.FFTW.f90`; backward
   unnormalized; GPAW: `norm='forward'` on its scipy calls, `gpaw/fftw.py`).
   Output values are then directly the physical coefficients f_G = F̂(G)/N,
   and the backward transform reconstructs f without any factor. ABINIT
   generalizes this: an explicit `iscale` argument decides per call whether
   the forward transform is scaled by 1/(n₁n₂n₃) (`m_fftcore.F90`, the
   FFTW-wrapper branches and the `xnorm = one/dble(n1*n2*n3)` placements),
   i.e. the normalization is part of the *interface contract with the
   caller*, not of the library.
3. **Unitary split tied to volume** (DFTK): with the convention
   ψ(r) = Σ_G c_G e^{iGr}/√Ω, the backward transform is scaled by 1/√Ω and
   the forward by √Ω/N, both stored as explicit constants on the FFT grid
   object (`src/fft.jl` FFTGrid fields and the FFTGrid constructor comment).
   This keeps round-trip and Parseval exactly balanced, at the price of
   mixing a physical quantity (Ω) into transform bookkeeping.

The physics only constrains the *products*: whichever convention is chosen,
(a) the density expansion ρ(r) = Σ_G ρ_G e^{iGr} with ρ_G = ρ̂(G)/N; (b) the
kinetic energy Σ_G |c_G|²|k+G|²/2 uses the same c_G as the backward transform;
(c) any real-space integral ∫ n d³r = Ω/N Σ_j n_j = Ω·n̄ (mean of the grid).
A convention change is safe only if *all* consumers move together — there is
no local test that catches a factor moved in one consumer (see test T1/T2).
The geometry report's test 1 (G built as 2πA⁻ᵀn, FFT-applied −½∇² oracle)
and test 2 (Σ_grid w|ψ|² = 1 and ∫n = Nₑ) are the discriminating pair; this
expedition adds the reason they must be paired: a round-trip test alone
cannot see a factor at all (unnormalized round trip is off by N), and a
normalized-round-trip test alone cannot see a swapped packing-vs-weight
factor (both are 2-class constants in the wrong place).

### 2.2 Real-to-complex packing: the half-spectrum and the conjugate-pair factor

For real fields, F̂(−G) = F̂(G)*, so only roughly half the coefficients are
stored. FFTW's r2c/c2r interface stores n/2+1 complex values along the
transformed last dimension, requires padding for in-place c2r, and documents
that c2r overwrites its input by default (fftw3-doc snapshots §2.3–2.4);
cuFFT behaves the same way (cufft.txt: works only on the first half of the
Hermitian vector; unnormalized transforms; scaling left to the user).

The reconstruction identity for any real quadratic functional is:

  Σ_G |f_G|² = |f_0|² + 2·Σ_{G in half-spectrum, G ≠ self-conjugate} |f_G|²,

where the factor 2 applies to every stored coefficient whose −G partner is
*not* also stored, and the self-conjugate modes (G = 0, and the Nyquist mode
when a dimension is even) are counted once. This factor 2 is a **packing
convention**, not an integration weight. The geometry report recorded that
VASP keeps one of each (G,−G) pair with a coefficient-scaling factor, and
that the grid's integration weights and the placement/extraction factors are
distinct normalizations (`fft_base.F` 108–312). The algebra above is the
sharp form of that distinction: substituting the grid cell weight (Ω/N) for
the pair factor (2), or vice versa, produces results that are off by a
factor 2 on exactly half the modes — a plausible-looking, grid-consistent
density with wrong normalization (test T2). Three additional packing facts
every consumer must honor:

- The Nyquist mode of an even-length dimension is self-conjugate (k = −k
  modulo n); treating it as a doubled pair double-counts it. Whether the
  imaginary part of a Nyquist coefficient is meaningful is convention; for a
  real input it must be zero, and ABINIT explicitly zeroes the imaginary
  part of the G=0 component before orthonormalization for stability
  (`m_xg_ortho_RR.F90`, the zero-im-g0 calls) — the same discipline applies
  to Nyquist rows.
- In-place c2r destroys the packed spectrum; any code that reuses the packed
  buffer after the backward transform needs an explicit copy. This is a
  buffer-lifetime contract, not a numerical one, and it is documented
  library behavior, not an implementation quirk.
- Padding for in-place transforms means the *physical* leading dimension
  (the row stride) and the transform dimension (the logical n) differ; the
  plan must be built for the padded layout and consumers must index through
  the same stride. Equal-size/different-shape plan reuse was already flagged
  by the first pass (`fftw.F` 118–177); the padded-layout contract is the
  concrete hazard behind it.

### 2.3 Distributed FFT structure (survey only; measurement is exv-9lz)

heFFTe's algorithm (heffte-paper §2, Algorithm 1) computes a 3-D FFT as
three 1-D passes, reshaping data between them: input brick → reshape to
pencils along axis 1 → 1-D FFTs → all-to-all reshape → pencils along axis 2
→ … → output brick; the slab variant does a 2-D pass then a 1-D pass and
spends one all-to-all instead of two, at the cost of a wider pencil.
Reshaping, packing and communication are separate cost centers from the local
1-D transforms — the same separation the computation.md survey recorded. For
this expedition the structural consequence is: a distributed layout is a
*set of ownership intervals per axis*, the packed half-spectrum interacts
with pencil ownership (the r2c Nyquist row lives on one specific rank), and
any normalization constant can be applied exactly once globally or factored
into the local transforms — a placement decision that must be fixed by
contract, because a factor applied per-local-slab in a different partial
order than the consumers expect is a silent error class. Real-to-complex
distributed packing semantics of heFFTe specifically were surveyed from the
paper only; the header-level API check is left to the selection cases
(exv-9lz), as the bead's note requires.

### 2.4 Generalized Hermitian eigensolvers: conditioning and metrics

The subspace problem in every reference is H·C = S·C·Σ with H Hermitian and
S Hermitian positive definite (elpa2-paper Eq. 1, and identical problem
shapes in QE's `cdiaghg` docstring block). The textbook reduction is
Cholesky S = LL*, H̃ = L⁻¹H(L*)⁻¹, solve the standard problem, back-transform
C = (L*)⁻¹C̃ (elpa2-paper §2.1, Eqs. 2–5). LAPACK's drivers implement three
problem forms (B×⁻¹AX=…, Z^H B Z = I after solve) and the Users' Guide
distinguishes simple, expert and divide-and-conquer drivers (lapack-lug
snapshots). The conditioning story, with assumptions:

- **Eigenvalue sensitivity.** For the generalized problem with S-inner
  product ⟨x,y⟩_B = x^H S y, a simple eigenpair (λ, v) with unit B-norm has
  first-order eigenvalue perturbation δλ = |r|_B where r = Hv − λSv is the
  residual (standard Rayleigh–Ritz theory; the B-metric version is what
  makes the bound hold exactly for the generalized problem). Eigenvector
  sensitivity is governed by the gap: sin θ_B ≤ ‖r‖_B / gap to the nearest
  other eigenvalue. Consequences: (a) eigenvalue accuracy degrades only
  linearly with residual, regardless of S's conditioning; (b) eigenvector
  accuracy degrades with cluster width — degenerate subspaces are only
  defined as subspaces, and any rotation within a degenerate block is
  arbitrary; consumers of degenerate subspaces (response functions over
  band pairs) must not rely on individual vectors inside a cluster.
- **Where S's conditioning enters.** The Cholesky route's backward stability
  is in the transformed problem; the computed H̃ inherits an error of order
  κ(S)·u relative to the unperturbed reduction (the transformation squares
  the effective condition in the worst case). With the PAW overlap operator
  Ô (the metric of the PAW report §2.2 and §5), the spectrum of Ô is
  1 + singular values of the projector cross-Gram; its condition number is
  a dataset property (projector near-incompleteness pushes small eigenvalues
  of Ô toward zero). A near-singular Ô therefore hurts the *reduction*
  (Cholesky of Ô) before it hurts the eigenvalues themselves — matching the
  observed failure modes: QE's `cdiaghg` reports the LAPACK info>n branch
  as "overlap not positive definite" and aborts (`cdiaghg.f90` info checks),
  while ABINIT's B-orthonormalization computes X^H·BX, factorizes by
  Cholesky, and on factorization failure **skips the orthonormalization and
  continues** with only a comment (`m_xg_ortho_RR.F90`, the info≠0 branch
  returning without normalizing). Neither is a *numerical* answer to a
  near-singular metric; one fails loudly, the other silently proceeds with
  an unnormalized subspace. The design decision a replacement must make —
  and represent, not improvise — is the third option: treat loss of metric
  positivity as a scientific condition (basis too small, projectors
  under-resolved), report the metric spectrum, and refuse or repair
  explicitly. The PAW report's §5 overlap-positivity checks are exactly
  this, seen from the dataset side.
- **Subspace iteration vs direct dense solves.** Plane-wave codes never form
  the dense H; they use block Davidson/LOBPCG/RMM-DIIS on the operator
  (stationary-electronic §2.4), where the projected subspace problems are
  small generalized Hermitian problems (the same conditioning question, in
  miniature, every iteration). Dense direct solves appear for LCAO and for
  the final subspace rotation. The stopping-criterion consequence established
  by the stationary report carries over to the primitive level: the
  occupation-weighted residual summary can conceal a weakly weighted state;
  a primitives-level eigensolver interface should expose per-pair residuals,
  not only a weighted scalar, because the weighting policy belongs to the
  caller (SCF), not to the solver.
- **Observable-error link.** For the total energy and its derivatives, the
  variational principle makes the energy error second order in orbital
  error: E[ψ+δψ] − E[ψ] = O(‖δψ‖²/gap-ish), while forces inherit first-order
  sensitivity to the orbital error via the Pulay terms (forces report).
  Practical translation: an eigen-residual tolerance τ yields energy error
  O(τ²·window) but observable errors in individual bands of O(τ/gap) —
  which is why per-band residual exposure (above) is the right primitive
  contract, and why a single global tolerance cannot serve both energy and
  force consumers.

### 2.5 Reductions: associativity, reproducibility as an offered property

Floating-point addition is non-associative; any reduction whose order varies
(run-time scheduling, MPI tree Allreduce, GPU atomics, tiling) can produce
bitwise-different sums from identical inputs. ReproBLAS defines
reproducibility as bitwise-identical results across runs regardless of
summation order, achieved with a small binned accumulator (6 words in the
headline algorithm), at a modest constant-factor cost (reproblas-paper §1–§3);
it also treats overflow/underflow handling as part of the reproducibility
contract. cuBLAS documents reproducibility only under stated conditions
(toolkit, device, run-to-run stream behavior; computation.md recorded the
qualification). For the design draft's stance — no system determinism
promise — the primitives-level translation is:

- Reproducibility is a property *offered by specific operations* (an
  explicitly ordered or binned reduction), not a global system claim.
- The offering must be explicit in the operation's contract: "this reduction
  returns the same bits for the same inputs on the same build, at cost X" —
  which is exactly ReproBLAS's scope statement, not a broader promise.
- Debugging and continuation are the two concrete consumers of such offered
  reproducibility: a recorded-point continuation that must not change
  trajectory for reasons *other than* declared physics needs deterministic
  reductions along the recorded path; the history design already accepts
  that replay beyond that is not a project goal (INERTIA.md, persistence
  commitment).

### 2.6 Radial quadrature on logarithmic grids

The generator-standard log grid is r_i = a·(exp(d·i) − 1) or the pure
exponential r_i = exp(x_min + (i−1)·d)/z (the two forms differ by the
r = 0 endpoint treatment; QE's UPF library implements the exponential form
with rab_i = r_i·d as the integration element and stores r, r², √r, 1/r,
1/r², 1/r³ as grid attributes, `upflib/radial_grids.f90`; the
a·(exp(d·i)−1) form is the ABINIT-style variant GPAW also accepts,
`gpaw/atom/radialgd.py`). Integration is the transformed-coordinate
trapezoid: ∫₀^∞ f(r) r² dr = Σ_i f(r_i) r_i² · rab_i. Because the map
x = ln r makes the integrand analytic and decaying on a uniform grid, the
trapezoid rule on the log grid converges **exponentially** for analytic
integands — the same mechanism as Gauss–Laguerre and the infinite-interval
trapezoid theory (DLMF §3.5, trapezoidal rules with the Euler–Maclaurin
correction; the cusp at r = 0 is handled by the grid's geometric spacing
rather than by an endpoint correction). Practical accuracy claims must
still be tested per integrand class: radial functions behave like r^l near
zero and like gaussians/exponentials at large r, and the effective
smoothness in x depends on l (test T5).

Two structural findings from the sources:

- **The log grid also *linearizes the radial Poisson operator*.** QE's
  `hartree` routine solves the radial Poisson equation by substituting the
  x = ln r coordinate, factoring out the r^{k+3/2}-type behavior, and
  solving a constant-coefficient tridiagonal system in x, with the small-r
  behavior supplied by a power series (`radial_grids.f90`, the hartree
  subroutine and its series helper). The same structure is what makes
  Gauss–Laguerre-type quadratures natural on these grids. A replacement can
  either own this tridiagonal-solve (recommended: it is ~30 lines and its
  error behavior is fully analyzable) or transform to the FFT grid — the
  former is what every inspected implementation does at the atom level.
- **Weight pre-absorption is a data convention, not a numerics choice.** The
  PAW report (§6, first-pass `radial.F` observation) recorded that tabulated
  potentials may already contain quadrature weights. The hazard is sharp at
  the primitive level: a radial integral routine must declare whether its
  input is f(r) or f(r)·w(r); the two classes of table cannot be mixed, and
  a double-count shifts one-center energies by a visible amount (test T4).
  GPAW's grid objects carry the weight separately (`dv_g = 4π r² dr_g`,
  `radialgd.py`) — the cleaner convention, and the one our own formats
  should adopt (PAW report §8 already lists the quadrature-inclusion
  convention as a pinned attribute).

### 2.7 Interpolation on radial grids and derivative continuity

Spline interpolation of degree k has continuous derivatives through order
k−1 between knots (standard B-spline theory; de Boor's texts are the
canonical reference, acquisition blocked this pass — §9). The
primitives-level consequences for PAW/pseudopotential consumption:

- The rc-boundary smoothness requirement (PAW report §6: the AE−PS
  difference must vanish smoothly at rc; both recorded generator errata are
  rc-boundary failures) is a *derivative-continuity* requirement, which is
  exactly the property interpolation order controls. Linear interpolation of
  tabulated projectors destroys C¹ continuity at every knot; cubic splines
  restore it; the order needed depends on which consumer touches the
  derivative (forces need one order higher than energies).
- GPAW's setup machinery uses scipy B-splines over ~25-point default
  stencils on the radial grid (`radialgd.py`, `make_interp_spline` /
  `splder` usage and `default_spline_points = 25`), and treats radial
  resolution as a dataset attribute (PAW report §6: JTH v2 moved 33 elements
  to 1500/2000-point grids). Re-interpolation error is therefore a
  first-class error source with a budget: treat grid density like a cutoff,
  as the PAW report concludes.
- The Thévenaz–Blu–Unser survey (acquired, §9) formalizes the degree/quality
  trade-off: approximation order grows with spline degree, and derivative
  continuity is bounded by degree − 1 — the quantitative backing for
  choosing interpolation order per consumer rather than globally.

### 2.8 Special functions needed by atomic-data generators

From the generator survey (ATOMPAW `globalmath.F90`, cross-checked against
GPAW's generator layout): spherical-Bessel functions and derivatives
(upward recurrences in the generator; DLMF §10.54 gives the reference
definitions and the stability caveat that upward recurrence of j_l loses
accuracy for small argument/large order — the classical hazard testable by
T9), Kummer/confluent-hypergeometric functions (for local exchange kernels),
factorial/log-gamma helpers with explicit overflow guards (the generator
clamps log/exp arguments to finite ranges — a reminder that range
management is part of the special-function contract, not decoration),
and the spherical harmonics enter through Gaunt-coefficient algebra rather
than per-point evaluation in the generator. Node/weight generation for the
radial and angular quadratures uses the Golub–Welsch characterization —
Gauss-quadrature nodes/weights are eigenpairs of a symmetric tridiagonal
Jacobi matrix (DLMF §3.5(vi)) — which is the reference-quality route, and
the context for the first-pass observation that VASP's own generator
routines have heterogeneous failure behavior (some abort, some continue
after iteration exhaustion; `gauss_quad.F` 90–338). A replacement should
generate nodes/weights once via the symmetric-tridiagonal eigensolver with
checked convergence, and treat the classical recurrence tables as reference
values (test T9 pairs the two).

### 2.9 Root finding: the chemical-potential problem as a primitive

The first pass recorded VASP's root utilities: an expanding/enumeral
bracketing search that detects strict sign changes, bisection without local
bracket validation, and a Brent routine with explicit sign checks and
position-scaled stopping (`root_find.F`, `brent.F`); the stationary report
established that N(μ) is non-monotone for Methfessel–Paxton and cold
smearings, with up to three non-equivalent roots (dos Santos & Marzari), and
that bisection can converge to a documented-wrong root. This expedition adds
the cross-implementation state of the art at the primitive level:

- QE's current `efermig` (credited in-file to F. J. dos Santos, the same
  author) implements the two-stage protocol: a preliminary bisection with
  Gaussian broadening (which is monotone), then Newton minimization of the
  squared electron-counting error for MP/cold smearings, falling back to
  plain bisection with the actual smearing only if the Newton phase fails
  (`PW/src/efermig.f90`; the `eps_cold_MP` tolerance and the commented
  fallback branch). QE's older two-chem variant (`two_chem.f90`) is the
  plain-bisection pattern: fixed bracket from min/max eigenvalues widened
  by 5σ, error out if the bracket cannot contain the target. The comparison
  is a live demonstration that the *protocol*, not the bisection core, is
  where correctness for non-monotone N(μ) is decided.
- Bracketing discipline is a caller obligation in every inspected
  implementation, and the primitive contract should say so: the finder
  receives a bracket (or an enumeration mesh), reports which root it
  converged to (bracket, residual, iteration count), and never silently
  picks among multiple roots. The stationary report's test 4 (bisection-only
  μ-finder returns the wrong root on the synthetic non-monotone spectrum;
  the two-stage protocol finds the right one) is the discriminating test at
  the primitives level (test T7 below is its concrete definition).
- The physical tie-in: which root is reported changes the free energy, the
  forces and the branch selection (stationary-electronic §2.6); the
  primitive-level contract is therefore part of the SCF's branch semantics,
  not an isolated numerical utility.

### 2.10 Random streams: role, semantics and resume state

Where RNG enters VASP-class observables: initial orbital guesses (GPAW
`randomize` fills plane-wave coefficients with uniform noise, seeded per
rank), thermostats and MC-style ionic sampling (thermal-velocity
generation with mass/temperature-dependent width was recorded in the first
pass, `mymath.F` 1163–1199), plus/uniform initialization noise and
stochastic response samplers. The semantics that matter at the primitive
level:

- **Single-stream stateful generators** (QE's `randy`: a small-modulus LCG
  with a Bays–Durham shuffle table held in module SAVE state, reseedable by
  argument, `Modules/random_numbers.f90`) have restart state = the full
  table plus indices; the stream is coupled to call order and, in parallel,
  to whichever rank draws. Its statistical period (~10⁶) is far below modern
  practice; the design relevance is the *state-scope* lesson, not the
  generator.
- **Per-rank derived seeds** (GPAW: seed = rank + comm-rank·size, each rank
  an independent `default_rng`, `plane_waves.py` `randomize`) make the
  stream depend on the rank layout: changing process count changes every
  rank's stream. Resume-exactness therefore requires recording both the
  generator states and the layout that produced them — or decoupling the
  stream from layout.
- **Counter-based generators** (Random123, Salmon et al., acquired) key the
  stream on a counter plus an arbitrary key tuple: no carried state, resume
  is exact by construction, streams per (rank, step, application) are
  independent, and GPU-friendly. **PCG** (O'Neill, acquired; both the
  technical report and the TOMS paper) provides seeded substreams with
  jump-ahead and compact state (2×64-bit for the standard variants).
- **What must be saved to resume a stream exactly** follows from the
  generator class: full internal state (and for LCG-shuffle designs the
  table), the draw position for counter-based designs (trivially the
  counter), and the stream-key derivation rule. For the history design's
  recorded-state commitment this means: RNG state is part of the recorded
  payload *iff* a bit-exact continuation of a stochastic consumer is
  declared part of the continuation contract — a per-consumer scientific
  question (a thermostat draw affects the trajectory; an initial-guess draw
  does not affect a converged result except through branch selection). The
  design's no-determinism-promise stance is unchanged: the *capability* to
  resume exactly is an offered property of the recorded payload, testable
  where offered (test T10), not a system-wide claim.

## 3. The normalization-chain and packing-convention story (summary)

Collecting §2.1–2.3 as the architecture statement this expedition defends:

1. The transform library does **no** normalization (FFTW/cuFFT/RustFFT
   documented behavior; VASP host calls per the first pass). This is the
   right architecture to keep: normalization is physics, the library is not.
2. There are exactly three physical factors to place, and they are distinct:
   the **1/N** of the discrete-vs-continuum coefficient relation; the
   **volume/measure factor** Ω (or 1/Ω) mapping grid sums to integrals; and
   the **conjugate-pair packing factor** 2 (1 on self-conjugate modes) for
   real-field half-spectra. Substituting any one for another is a
   plausible-looking silent error (tests T1–T3).
3. The three placement policies observed (unnormalized library; 1/N at
   forward; unitary 1/√Ω split tied to Ω) are all defensible; DFTK's unitary
   variant is the most self-checking (Parseval holds exactly between its two
   constants), QE/GPAW's forward-1/N is the most consumer-convenient (grid
   values are physical coefficients directly), ABINIT's per-call `iscale` is
   the most explicit contract. The replacement must pick one, document it in
   the transform interface contract, and never let a consumer "helpfully"
   re-apply a factor.
4. In distributed layouts the factor placement decision interacts with
   ownership: apply the global factor exactly once (on one designated rank
   or factored identically across slabs), and pin that choice in the same
   contract.

## 4. Conditioning and metrics analysis (summary)

- The PAW overlap Ô is the metric; its condition number is a dataset
  property (PAW report §5), and the Cholesky-based reduction transfers the
  difficulty from the metric into the transformed problem. Solver choice
  must be judged on the generalized problem with the *actual* metric
  conditioning, not on standard-problem benchmarks (selection case NP-2).
- Failure semantics on metric factorization failure are divergent across
  references (hard error in QE's dense path; silent skip in ABINIT's
  orthonormalization; suppressed-eigenvalue spectral inverse with a warning
  in the first-pass VASP observation, `scala.F` 6056–6128). This is a
  scientific-policy decision for the design: preserve declared physics —
  a non-positive metric is refused or reported, never silently absorbed.
- Stopping criteria belong to the caller and need per-pair residuals;
  observable error is second-order in orbital error for energies but
  first-order for individual bands/response consumers (§2.4).
- Degenerate clusters: eigenvector accuracy is gap-limited; consumers must
  treat clusters as subspaces. This connects to the response report's
  eventual requirements and bounds what "converged" can promise.

## 5. Implementation and reconstruction hazards

1. **Factor substitution** (packing factor vs integration weight vs volume
   factor) — silent, grid-consistent, wrong. Tests T1–T3.
2. **c2r input destruction and in-place padding** — buffer-lifetime and
   stride contracts; plan reuse across equal-size/different-shape grids
   (first pass) compounds this.
3. **Nyquist/G=0 mode handling** — self-conjugate modes counted once;
   imaginary parts must be zero by construction for real fields; ABINIT's
   explicit zeroing shows the pattern.
4. **Distributed factor placement** — a global factor applied per-slab
   inconsistently with ownership; r2c Nyquist row ownership.
5. **Quadrature-weight pre-absorption** (PAW report §6) — a table-convention
   error class, not a numerics error.
6. **Interpolation order at rc** — derivative-continuity loss at spline
   knots feeds forces directly (PAW report §6 rc-boundary failures).
7. **Metric factorization failure policy** — silent skip (ABINIT pattern)
   vs loud abort (QE pattern) vs explicit scientific refusal (the design
   requirement).
8. **Root choice among multiple μ roots** — protocol decides; silent choice
   is forbidden by project direction.
9. **RNG stream/layout coupling** — per-rank seeds tie streams to process
   counts; resume-exactness needs state+layout+derivation-rule recorded.
10. **Bundled-library lineages** — the first pass's caution about VASP's
    bundled LAPACK copies applies equally to any library we adopt: pin
    versions, read the actual release notes (computation.md's cuSOLVER
    deprecation note is the standing example).

## 6. Proposed discriminating tests

All proposals, none implemented; each names the claim, the red demonstration
and the error class caught, per the teeth-test standard. None needs VASP.

- **T1 — Normalization round trip with packed storage.** Build a real field
  through a half-spectrum representation (r2c), apply forward+backward with
  a chosen convention, and check the round trip *and* the physically
  normalized density ∫n = Nₑ. Red: omitting the pair factor in the density
  assembly yields ∫n off by a non-integer-ish factor concentrated on
  half-spectrum modes (detectable by mode-resolved norm check, not by
  round trip). Catches: packing/weight factor substitution.
- **T2 — Hermiticity packing factor vs integration weight.** Compute
  Σ_G |c_G|² two ways: full complex grid vs half-spectrum with pair factor,
  and the real-space grid sum. Red: substituting the cell weight Ω/N for
  the pair factor (or vice versa) fails the identity by a factor 2 on
  non-self-conjugate modes. Catches: the exact distinct-normalizations
  hazard the geometry report flagged.
- **T3 — Volume-factor placement.** Kinetic energy of a known plane wave via
  G-space operator vs real-space finite-difference on the grid, across the
  three normalization policies. Red: any 2π/transpose/volume misplacement
  survives a plausible-looking density but breaks the energy comparison at
  a known factor. Catches: consumer-side factor errors (extends geometry
  report test 1 with the convention-swap dimension).
- **T4 — Quadrature-weight double-count.** Integrate a known analytic radial
  integrand with weights-on and weights-off table conventions. Red: the
  mixed convention shifts the integral by the weight profile itself
  (measurable, e.g. in one-center energy equivalents). Catches:
  pre-absorption convention mixing (PAW report §9's test, formalized here).
- **T5 — Log-grid interpolation order vs derivative continuity.** Interpolate
  a smooth radial profile with C⁰, C¹, C² splines across rc; evaluate
  derivatives and a force-like functional. Red: order-k spline shows
  derivative discontinuity of order k−1 at knots, visible as oscillation in
  ∂E/∂r-class quantities; higher order removes it. Catches: spline-order
  under-specification for force consumers.
- **T6 — Generalized-metric solver on ill-conditioned Ô.** Synthetic
  Hermitian H and metric S with controlled κ(S) ∈ {1, 10⁶, 10¹²} and a
  controlled near-singular spectrum. Red: a solver path that ignores S
  returns wrong eigenvalues within claimed tolerance; Cholesky-failure
  detection must trigger at the known threshold; the whitened path recovers
  accuracy up to the documented κ-dependent bound. Catches: solver-route
  selection and failure-semantics defects.
- **T7 — Non-monotone μ root finder on synthetic N(μ).** Analytic DOS with
  two peaks; MP-style occupation function; compare plain bisection,
  bracket-and-bisect, and the two-stage (Gaussian pre-pass + Newton on
  squared counting error) protocol. Red: bisection converges to a
  documented-wrong root (known from dos Santos & Marzari Fig. 5-class
  spectra); two-stage finds the correct one. Catches: root-protocol
  defects; implements stationary report test 4 at primitive level.
- **T8 — Reduction reproducibility as an opt-in property.** Sum many partial
  sums in several orders (simulated tree/linear/atomic orders). Red: naive
  summation differs bitwise across orders (easy at 10⁷-term scale);
  green: the binned/order-fixed variant matches bitwise, with its cost
  measured. Catches: unintended reproducibility claims and unintended
  order dependence alike.
- **T9 — Special-function recurrences vs reference values.** Spherical
  Bessel j_l and associated Legendre up to generator-relevant (l, x)
  ranges against DLMF reference implementations/values. Red: upward
  recurrence for j_l at small x/large l loses the documented digits;
  a stable route (backward recurrence or integral representation) holds.
  Catches: recurrence-range bugs in generator-critical functions.
- **T10 — RNG resume exactness where offered.** Run a stochastic consumer
  (thermostat-style draws) with a checkpoint mid-stream; resume from
  recorded state vs re-seeded state. Red: re-seeded resume diverges from
  uninterrupted execution on the same problem in the declared fields;
  green: recorded-state resume matches bit-for-bit. Catches: incomplete
  recorded RNG payloads; ties to the history design's recorded-state
  commitment (offered property, not a promise).

## 7. Library-selection case sketches (definitions only, for `exv-9lz`)

Definitions of the operation-level experiments; none run here. Each is a
bounded experiment with a named correct-behavior oracle, per the bead's
note that selection requires actual operation-level experiments.

- **NP-1 — FFT normalization/layout operation table.** For fixed grid sets
  (typical PW sizes, odd/even, batched, r2c), exercise each candidate
  (FFTW3, RustFFT, cuFFT; heFFTe for distributed) through the three
  normalization policies and the packing-factor assembly; oracle: T1–T3
  identities hold exactly. Record: API semantics (plan reuse, c2r input
  destruction, r2c distributed Nyquist ownership), not performance.
- **NP-2 — Generalized Hermitian solve vs metric conditioning.** Candidates:
  LAPACK (zhegv*d/zhegvx), ELPA (1-stage/2-stage), ScaLAPACK drivers, faer,
  cuSOLVERMp. Synthetic S with κ ∈ {1, 10⁶, 10¹²}; oracle: B-norm
  residuals, orthogonality Z^H S Z = I, Cholesky-failure detection at the
  documented threshold; record failure semantics per route.
- **NP-3 — Reduction determinism knobs.** Native BLAS/binary-tree vs
  explicitly ordered vs binned (ReproBLAS-style) reductions on
  cancellation-sensitive sums; oracle: T8 bitwise behavior; record cost.
- **NP-4 — Radial quadrature and interpolation stack.** Log-grid trapezoid
  vs Gauss–Laguerre vs tanh-sinh-class alternatives on generator-relevant
  integrand classes; spline orders C⁰–C³; oracle: T4/T5 identities and
  derivative-continuity checks; record accuracy per (integrand class,
  grid size, order).
- **NP-5 — Special-function routes.** Recurrence vs integral-representation
  vs generated-table routes for j_l, associated Legendre, Kummer; oracle:
  T9 against DLMF reference values; record accuracy ranges and failure
  thresholds.
- **NP-6 — μ root protocol.** Bracket-and-bisect vs two-stage
  Gaussian+Newton on synthetic non-monotone N(μ) spectra (T7 oracle);
  record root-identification behavior, not just convergence.
- **NP-7 — RNG stream semantics.** PCG seeded-substream vs counter-based
  Random123 vs per-rank derived seeds; oracle: T10 resume exactness,
  stream independence across (rank, step) keys, state size; record
  statistical-quality references rather than re-running test suites.

## 8. Open questions, with return triggers

- **VASP's own normalization consumers.** The first pass located the
  no-normalization host calls and the packing machinery, but not every
  physical factor's consumer-side placement. Trigger: the FFT/layout
  design tranche — trace each consumer (density assembly, one-center
  products, electrostatics) against T1–T3 before fixing our convention.
- **heFFTe r2c distributed semantics at API level.** Surveyed from the
  paper only. Trigger: selection case NP-1.
- **ELPA's metric-factorization details beyond paper §2.1** (their
  production Cholesky-failure handling and elpa_solve_hermitian... error
  paths). Trigger: selection case NP-2.
- **L'Ecuyer's stream/substream formalism** (partitioning guarantees
  beyond PCG's). Acquisition blocked this pass (§9). Trigger: if a design
  needs documented substream-independence guarantees for parallel
  thermostats; Random123/PCG may suffice, decide at the motion/sampling
  expedition (`exv-8lk.9`).
- **Quadrature error for non-analytic radial integrands** (r^l cusps,
  screened Coulomb tails) on log grids — the analytic picture covers
  smooth/decaying classes cleanly, cusp classes less sharply. Trigger:
  generator workloads in the atomic-data line return here with concrete
  integrands.
- **Whether VASP's current μ-finder has a non-uniqueness guard** (the
  stationary report's open question, unchanged here). Trigger: compatibility
  work on occupations; QE's current protocol is the documented independent
  counterexample pattern.
- **DFTK's metric treatment in LOBPCG** (overlap enters via the inner
  product rather than an explicit reduction in the inspected files).
  Trigger: only if LOBPCG becomes a selection candidate in NP-2.

## 9. Acquisition record

Placed in `papers/exvasperated/computation/numerics/` (a new subdirectory;
cleaner than mixing with the bucket-1 library papers). Each entry: URL,
SHA-256, bytes, license/access terms as recorded at acquisition
(2026-11-29).

| File | Source URL | SHA-256 (first 16) | Bytes | License/access |
| --- | --- | --- | --- | --- |
| `pcg-family-technical-report.pdf` | https://www.pcg-random.org/pdf/hmc-cs-2014-0905.pdf | `7e516ebe5de1a2c6` | 2 326 958 | Freely distributed by the author (HMC CS-2014-0905); code Apache-2.0; paper copyright M. E. O'Neill |
| `pcg-family-toms-v1.02.pdf` | https://www.pcg-random.org/pdf/toms-oneill-pcg-family-v1.02.pdf | `9108321965a69ca5` | 3 155 621 | Freely distributed by the author (TOMS submission v1.02) |
| `random123-sc11.pdf` | http://www.thesalmons.org/john/random123/papers/random123sc11.pdf | `841f68114b052f43` | 280 039 | Freely downloadable from co-author's site (SC11 paper; ACM copyright, free copy with permission noted on the hosting page) |
| `thevenaz00-tmi-full.pdf` | https://bigwww.epfl.ch/publications/thevenaz0002.pdf | `025866147ffec26b` | 1 123 262 | Author-copy open access (EPFL BigWWW page); IEEE copyright |
| `dlmf-3.5.html` | https://dlmf.nist.gov/3.5 | `1032a0f964eacede` | 751 454 | NIST work, public domain |
| `dlmf-10.54.html` | https://dlmf.nist.gov/10.54 | `b8834f0545ffc486` | 76 389 | NIST work, public domain |
| `dlmf-18.2.html` | https://dlmf.nist.gov/18.2 | `3ca153a31fe36beff` | 686 176 | NIST work, public domain |
| `fftw3-doc-dft-definition.html` | https://fftw.org/fftw3_doc/The-1d-Discrete-Fourier-Transform-_0028DFT_0029.html | `afc2c47aa62ed491` | 4 620 | GNU FDL (FFTW manual) |
| `fftw3-doc-real-one-d.html` | https://fftw.org/fftw3_doc/One_002dDimensional-DFTs-of-Real-Data.html | `86663b1d773a1f05` | 9 675 | GNU FDL |
| `fftw3-doc-real-multi.html` | https://fftw.org/fftw3_doc/Multi_002dDimensional-DFTs-of-Real-Data.html | `3358350994841e17` | 8 719 | GNU FDL |
| `lapack-lug-generalized.html` | https://www.netlib.org/lapack/lug/node34.html | `a7f86e4af75c116c` | 6 860 | Freely available (netlib LAPACK Users' Guide) |
| `lapack-lug-driver-table.html` | https://www.netlib.org/lapack/lug/node35.html | `5fd702c3d19ac51b` | 15 571 | Freely available (netlib) |

A full DLMF chapter-18 PDF was not obtainable via the documented PDF
endpoints (they return the HTML page); section snapshots were taken instead.
The DLMF version in force is 1.2.8, release 2026-09-15, per the fetched page
footer.

**Blocked, recorded not bypassed:**

- L'Ecuyer, *Efficient and portable combined random number generators*
  (CACM 1988) and the streams/substreams papers: `iro.umontreal.ca` was
  unreachable from this network (connection timeout) at acquisition time;
  ACM DL is paywalled. PCG + Random123 partially cover the need; the gap is
  stream-partitioning theory (§8 trigger).
- de Boor, *B(asic)-Spline Basics* and the SIAM B-spline papers:
  `stat.wisc.edu` served empty responses for the author-hosted PDFs; SIAM
  epubs paywalled (403). Thévenaz–Blu–Unser covers the interpolation-order
  mathematics used here; de Boor remains the canonical B-spline reference
  to acquire later.
- Treutler–Ahlrichs (JCP 1995, adaptive radial grids) and
  Murray–Handy–Laming (JCP 1993, DFT quadrature grids): JCP paywalled; the
  log-grid mathematics is covered by DLMF §3.5 and by the implementations
  surveyed (QE `radial_grids.f90`, GPAW `radialgd.py`).

## 10. Honest limits

- This was a reading pass. No transform, solve, quadrature or RNG code was
  executed; every numerical statement above is derived mathematics plus
  documented library behavior, and the discriminating tests are unproven
  proposals until run (the bead's note reserves operation-level experiments
  for `exv-9lz`).
- VASP's own FFT/eigensolver/RNG bodies were consumed through the first
  passes and delivered reports, not re-read here; claims about VASP are
  those reports' claims, with their line references.
- The generator-side survey (ATOMPAW) is one generator, read for its
  special-function surface; GPAW's generator was checked at the layout
  level only. The full generator-to-consumer special-function inventory
  belongs with the atomic-data line when it resumes.
- Performance, communication costs and GPU behavior were deliberately
  out of scope (survey only); nothing here measures any backend.
- The ABINIT B-orthonormalization silent-skip observation is a code-path
  reading, not a demonstrated runtime failure; no claim is made about how
  often that branch is reached in practice.
- The reduction analysis covers summation-order reproducibility; exception
  handling (overflow propagation) was read at the ReproBLAS survey level,
  not proof-by-proof.

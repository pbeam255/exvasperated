# Deep expedition: electronic time evolution

Bead `exv-8lk.14`, VASP bucket 14. 2026-11-29. Focused scientific re-grounding
for the electronic time-propagation subsystem (TDKS structure, propagators,
self-consistent propagation, moving basis, feedback, restart; coherent versus
kinetic versus electron–hole evolution) before its detailed design. Research
only: no code was written, no reference experiment was run, and no tracked file
other than this report was modified. Quarantined source was read in place; the
one extraction this pass needed (none, as it turned out — the TD files were read
directly from the quarantined tree) stayed outside the repository. Findings are
in my own words with source locations; no VASP source text is quoted. Statements
are tagged **[FH]** first-hand (I read the text or code this pass) or **[SH]**
second-hand (established through another report, documentation, or an
implementation I did not read at that depth).

## 1. Scope and reading record

Background read in order:

- `INERTIA.md`, "Scientific routines and composition" (physical path dependence
  and numerical history as substantive scientific questions; the narrower
  persistence commitment — a recorded point recovers the state actually
  recorded there, including retained history; restoration does not establish
  physical reversibility) and the focused-expedition mandate.
- `docs/research/reference-campaign/dynamics-response.md`, bucket-14 sections:
  the propagation holdings (Gómez Pueyo et al. 2018, Octopus 2020), finding 6
  (physical and numerical memory as independent choices; a good matrix
  exponential is not by itself a correct self-consistent propagator), and the
  required-return text for electronic time evolution (derive the selected
  equation including initial state, XC memory assumption, fields,
  moving metric/basis and feedback; distinguish coherent TDKS, electron–hole
  amplitude evolution and kinetic occupation dynamics).
- `docs/research/first-pass/response.md` (perturbed-state preparation,
  occupation response, the PAW projector/overlap derivative terms in the
  differentiated operator) and `docs/research/first-pass/many-body.md`
  (`time_propagation.F` and `bse_te.F` navigation: "distinct BSE
  time-evolution and electronic time-propagation files"; a time-evolution name
  does not imply a common integrator).
- Delivered expeditions integrated with: `expeditions/motion-sampling.md`
  (the continuation-state table pattern and the stage-vs-time discipline;
  integrator staging plugs into `docs/design/calculation-time.md`),
  `expeditions/stationary-electronic.md` (SCF structure, occupations,
  smearing entropy, mixer history as method state — the machinery any
  in-propagation SCF would reuse), `expeditions/response-spectroscopy.md`
  (the linear-response handshake; the small-amplitude limit is the check that
  ties propagation spectra to DFPT), `expeditions/geometry-symmetry.md` §6
  (moving-cell basis policies: membership frozen at the initial cell, kinetic
  evaluation live), `expeditions/atomic-data-paw.md` (the generalized overlap
  operator Ô, its positivity hazards, reconstruction tests).
- `docs/design/calculation-history.md` vocabulary (restore / continue /
  initialize-from) via the reports above.

Papers deep-read this pass (under `papers/exvasperated/dynamics-response/`;
`.txt` files are local text extractions):

- **propagators-2018** — Gómez Pueyo, Marques, Rubio, Castro, "Propagators for
  the time-dependent Kohn-Sham equations: multistep, Runge-Kutta, exponential
  Runge-Kutta, and commutator free Magnus methods", JCTC 14, 3040 (2018);
  the held copy is the arXiv v1 preprint (arXiv:1803.02113v1). Read in full:
  the TDKS formulation and memory remarks (§1), exact properties and the
  symplecticity proof (§2), all four propagator families and their
  linearized variants (§3), conclusions (§4).
- **octopus-paper** — Tancogne-Dejean et al., "Octopus, a computational
  framework…", J. Chem. Phys. 152, 084110 (2020) (doi:10.1063/1.5142502).
  Section XIII (new propagators for real-time TDDFT: state definition,
  delay-differential remark, symplecticity recap, CFM4 construction and
  benchmark), plus the coupled electron–Maxwell propagation sections
  (self-consistent forward–backward coupling, predictor–corrector,
  frozen-current multi-scale shortcut) and the ETRS usage in the worked
  spectroscopy example.
- **Quarantined VASP 6.5.1**, one bounded dispatch-level read of
  `src/time_propagation.F` (entry conditions 67–374; the `PROPAGATE` body
  384–874; the timestep helper `CALC_TIMESTEPS_TE` 1887–1964), confirming and
  extending the first pass's account: this is the electron–hole amplitude
  propagation route, not a full TDKS orbital propagator (§7.3 here). Public
  tokens on the VASP wiki were not needed for this read.

Not read, deliberately: the Octopus source tree beyond the two files the
campaign report pinned and quoted (its propagator and restart bodies are a
named gap; see §10); `bse_te.F` in depth (the first pass covered its
time-grid fragments; the BSE side belongs with the correlated-electron
expedition); RDMFT, t-SURFF and the other Octopus 2020 sections out of scope;
Ullrich's TDDFT book (paywalled, not attempted — see §11).

## 2. Established mathematics with sources

### 2.1 The TDKS equations and what kind of object they are

Real-time TDDFT rests on the Runge–Gross theorem: for a v-representable
density, the time-dependent potential mapping to that density is unique up to
a purely time-dependent function, and the interacting density can be
reproduced by a noninteracting system moving in an effective potential
[SH — Runge & Gross, PRL 52, 997 (1984); closed access this pass, abstract
read from the publisher record; content established through the propagators
paper's introduction and the standard presentation]. The consequence used
everywhere below is the time-dependent Kohn–Sham system [FH, propagators-2018
Eqs. 1–2]:

  φ̇ₘ = −i Ĥ[n(t)](t) φₘ ,  n(r,t) = Σ_σ Σ_m |φₘ(rσ,t)|²,

with Ĥ = T̂ + V̂ + V̂_Hxc[n(t)]. Three structural facts matter for design:

1. **The system is nonlinear.** The Hamiltonian depends on the orbitals
   through the density, so Eqs. (1) are a nonlinear first-order ODE system
   once a basis is chosen [FH, propagators-2018 §1 and Eqs. 3–4, 22–23].
2. **With exact XC memory it is not an ODE at all.** The exact
   exchange–correlation potential depends on the density at all past times,
   which makes the TDKS system a delay differential (time-delay) system; both
   papers state this explicitly and attribute the near-universal use of the
   *adiabatic* approximation (potential depends only on the instantaneous
   density) to the absence of practical memory-including functionals [FH,
   propagators-2018 §1; octopus-paper §XIII note (3)].
3. **There is no linear evolution operator.** For the nonlinear system the
   object connecting φ(t−Δt) to φ(t) is a *flow* (a nonlinear map), not a
   linear operator; "unitarity" is therefore not strictly the right property
   to demand of a propagator — what remains exactly meaningful is
   orthogonality preservation among the KS orbitals [FH, propagators-2018 §2.1
   and its discussion citing Andrade et al.'s modified-Ehrenfest paper; their
   Eqs. 7–8]. The paper's Eq. (9) — the time-reversal symmetry relation
   Û(t, t−Δt) = Û⁻¹(t−Δt, t) for Hermitian Hamiltonians without magnetic
   fields or spin–orbit terms — is presented as the relation whose violation
   by explicit methods is a common instability mechanism [FH, same section].

### 2.2 Symplecticity: the structural property that survives nonlinearity

The 2018 paper proves (their §2.2–2.3; restated as the Octopus paper's
Eqs. 63–66) that the TDKS system *in the adiabatic approximation* is a
Hamiltonian system in the classical sense [FH]:

- Split each orbital coefficient into real and imaginary parts,
  cₘᵢ = (qₘᵢ + i pₘᵢ)/√2. With Ĥ Hermitian, the equations for (q, p) close
  into Hamilton's form.
- The required scalar Hamiltonian function is *not* the noninteracting KS
  energy (the paper says explicitly that this choice fails); it is the
  ground-state energy functional E[φ] = T_S + V + E_Hxc, evaluated
  adiabatically on the time-dependent orbitals [FH, propagators-2018 Eqs. 27–29
  and the remark preceding them]. The proof then checks each term's partial
  derivatives against the required structure, using the density derivative
  with respect to (q, p) and the chain rule through v_Hxc = δE_Hxc/δn
  [their Eqs. 30–38].
- Consequences: the flow is symplectic; symplectic numerical flows give
  long-term stability of the energy, which oscillates around its true value
  instead of drifting; and "Hamiltonian + even-dimensional" is also the
  precondition for the symplecticity *definition* to apply at all [FH,
  propagators-2018 §2.2–2.3; octopus-paper §XIII].

The design-bearing conclusion the authors draw, which I adopt: among
propagators of equal cost, ones that preserve the symplectic structure are
preferred, and multistep schemes are structurally excluded from this (§4.3
here) [FH, propagators-2018 §4].

### 2.3 What each exact property obliges

- **Orbital orthonormality.** A propagator that severely violates it forces
  periodic re-orthogonalization, an O(N³) operation the paper cites as the
  practical cost of sloppy schemes [FH, propagators-2018 §2.1].
- **Time-reversal symmetry.** For systems without magnetic field or spin–orbit
  couplings, the propagation can be required to commute with time reversal
  (complex conjugation of the orbitals). The ETRS family below is built
  exactly to enforce this; the property is a *design invariant* for the
  nonmagnetic case and must be recorded as conditional on the Hamiltonian
  being genuinely TRS [FH, propagators-2018 Eqs. 9, 46].
- **Stability is not unitarity.** The paper's stability notion for
  propagators is boundedness of the iterated map, with contractivity
  (‖Û‖ ≤ 1) as the practical sufficient condition and unitarity the ideal
  case; approximately-unitary schemes that are only asymptotically unitary
  should at least be contractive [FH, propagators-2018 §2.1]. This matters for
  Taylor-truncated exponentials, which are not norm-conserving at any finite
  truncation order.

## 3. The two-histories question

The bead's central distinction, now anchored to the sources. There are two
independent "memories" in an electronic time-propagation code:

1. **Physical memory** — the XC functional's dependence on the density
   history. This is a *property of the chosen functional*: the exact functional
   has it; adiabatic functionals drop it by construction. Its presence changes
   the mathematical class of the problem (ODE → delay differential equation)
   [FH, propagators-2018 §1; octopus-paper §XIII note (3)]. Physical
   consequences are real (the paper cites double excitations as the canonical
   case where adiabatic functionals fail) [FH, propagators-2018 §1].
2. **Numerical multistep history** — the propagator's retained previous
   states: the s previous orbital vectors of a linear multistep method, the p
   previous Hamiltonians used for extrapolation in the explicit variants of
   otherwise-implicit schemes (AETRS, linearized Adams–Moulton, explicit
   CFM4), or the two previous amplitude vectors of VASP's electron–hole
   recursion (§7.3). This history exists for *discretization* reasons and
   would vanish in the Δt → 0 limit of a one-step scheme [FH, propagators-2018
   §1, §3.1; octopus-paper §XIII].

The campaign report's finding 6 — that these are independent choices —
follows directly: one can run an adiabatic functional with a multistep
integrator (both histories minus physical memory), or a memory functional with
a one-step integrator (physical memory only). Neither determines the other,
and the failure modes are different: dropping the adiabatic approximation's
physical memory changes the physics; dropping a multistep scheme's numerical
history changes the discretization and, at restart, silently changes *which
method is being continued* [FH, this pass's reading; SH, campaign finding 6].

**Continuation consequence (the substantive one for storage design).** Under
the adiabatic approximation, the state needed to continue a coherent
propagation is instantaneous: orbitals, potential state, and the numerical
history the *chosen propagator* carries. Under a (future) memory-including
functional, the density history over the XC functional's memory window becomes
part of the physical state itself — a recorded point that stores only the
final orbitals cannot continue the same physics, because the evolution law
itself needs the past density. This is the restart problem of delay
differential equations (a history *function* on an interval, not a final
state) [FH — the DDE classification is from the two papers; the continuation
inference is mine and is flagged as design-relevant, not as a derived theorem].
If memory functionals ever enter the design, the recorded-payload question is
therefore not an implementation detail but part of the functional's
definition. A related, subtler confound: in the explicit extrapolated schemes,
the extrapolation window of Hamiltonians is a *numerical* history built from
past densities — but each past Hamiltonian is itself an instantaneous state,
so the recorded state must include those p Hamiltonians (or the orbitals that
regenerate them) for a faithful `continue` (§7.2, rows H-window and multistep
vectors).

## 4. Propagator families with invariants

The 2018 paper's taxonomy, with each family's exact properties and observed
behavior. The benchmark in both papers: benzene, delta-kick perturbation
(k = 0.1 a.u.), free evolution over a fixed interval, error in wavefunction
and total energy against a small-step RK4 reference, plotted against Δt and
against wall-clock cost [FH, propagators-2018 §3 intro and Eqs. 39–41;
octopus-paper Fig. 14].

### 4.1 One-step exponential schemes (the reference family)

- **Exponential midpoint rule (EMR).** φ(t) = exp[−iΔt Ĥ(φ̄)(t−Δt/2)] φ(t−Δt)
  with φ̄ the average wavefunction. Second order, symplectic, time-reversal
  preserving — *as an implicit scheme*: Ĥ must be evaluated at the average
  state, so a nonlinear equation must be iterated to self-consistency. The
  first iteration can be seeded with an extrapolated Hamiltonian; in practice
  one usually does not iterate, and the resulting explicit scheme "no longer
  fulfills the exact properties" [FH, propagators-2018 §3.1, Eqs. 42–45 and
  the sentence after Eq. 45]. Observed: order two asymptotically but
  *apparently* fourth order at large Δt (curves steepen; the asymptotic slope
  is the real order); breaks down (missing data points) at the largest Δt,
  which the authors attribute to instability [FH, propagators-2018 §3.1
  discussion of Fig. 1].
- **Enforced time-reversal symmetry (ETRS).** φ(t) = exp[−i(Δt/2)Ĥ(t)] ·
  exp[−i(Δt/2)Ĥ(t−Δt)] φ(t−Δt), implicit; designed for time-reversal
  preservation. The approximate variant (AETRS) replaces Ĥ(t) by an
  extrapolated Hamiltonian built from p previous ones [FH, propagators-2018
  Eq. 46 and §3.1]. Same observed large-Δt apparent-order behavior as EMR;
  ETRS/AETRS stay stable where EMR breaks down [FH, Fig. 1 discussion]. The
  Octopus 2020 paper's worked spectroscopy example uses ETRS as the default
  propagator [FH, octopus-paper worked example §"pump-probe"].
- **Split-operator** (kinetic/potential Strang-type splittings): listed as an
  established Octopus option [FH, octopus-paper §XIII list]; the 2018 paper
  treats it as a matrix-exponential engine choice (§4.5 below) and as a
  propagator family with higher-order variants [FH, propagators-2018 §1].

### 4.2 Commutator-free Magnus (CFM4) — the paper's recommendation

Magnus expansions write the evolution operator as exp(Ω̂); higher orders need
commutators of Ĥ at different times, which are expensive. The commutator-free
variants replace the single exponential with products of exponentials of
linear combinations of Ĥ at intermediate times [FH, propagators-2018 §3.2,
Eqs. 47–49; octopus-paper Eq. 65]. The implemented fourth-order scheme (CFM4;
Blanes–Moan "method 4") applies two exponentials [FH, propagators-2018 Eq. 50;
octopus-paper Eqs. 66–68]:

  φ(t) = exp[−iΔt(α₁Ĥ(t₁) + α₂Ĥ(t₂))] · exp[−iΔt(α₂Ĥ(t₁) + α₁Ĥ(t₂))] φ(t−Δt),

with intermediate times t₁,₂ = t + (1/2 ∓ √3/6)Δt and, as printed in the
Octopus paper, α₁ = (3−2√3)/12, α₂ = (3+2√3)/12 (note α₁+α₂ = 1/2, the
normalization each exponential needs; conventions differ between papers, so
transcription against the primary is a recorded hazard). Because Ĥ(t₁), Ĥ(t₂)
depend on the unknown end-state density, this is again implicit; the
implemented version extrapolates both Hamiltonians from previous steps, and
the fourth order survives *only if the extrapolation is also fourth order*
[FH, propagators-2018 §3.2; octopus-paper §XIII, sentence at "The fourth
order accuracy is preserved as long as…"]. Observed: fourth order across the
whole Δt range (the only scheme whose asymptotic slope is four), best
cost-versus-accuracy overall; the authors' conclusion names CFM4 the
recommended method for TDDFT [FH, propagators-2018 Figs. 1–2 and §4].

### 4.3 Linear multistep (Adams/BDF) — the cautionary family

Adams–Bashforth (explicit), Adams–Moulton (implicit, order s+1 for s steps),
the Adams–Bashforth–Moulton predictor–corrector, their "linearized" variants
(one self-consistency iteration with extrapolated Hamiltonian), and BDF
[FH, propagators-2018 §3.3, Eqs. 51–57]. Findings with design weight:

- **Cost is flat in s** — adding previous steps adds precision without adding
  per-step cost, because the state is just more stored vectors [FH, their
  Fig. 5 left panel].
- **Stability shrinks with s**: for BDF at s ≥ 3 the admissible timestep
  collapses (their number: a factor 16 relative to s ≤ 2), and BDF is
  provably unstable for s ≥ 7 (their citation of Hairer–Wanner §III.3) [FH,
  same section].
- **Multistep schemes cannot be symplectic** — the definition does not even
  apply, since the method is a map from *several* previous steps, not a flow;
  long-term stability is correspondingly disappointing [FH, same section].
- Observed: EMR more stable than any multistep method at large Δt; multistep
  methods more precise at fixed (small) Δt; the best multistep candidates beat
  EMR in cost only below error ≈ 10⁻⁷ [FH, Figs. 3–4].

The restart reading of this family: an s-step method's state *is* the s
previous orbital vectors (plus the startup convention). VASP's e-h propagator
(§7.3) is a two-step member of this class and shows the startup machinery
explicitly.

### 4.4 Runge–Kutta and exponential Runge–Kutta

- Standard RK: explicit RK4 is the common reference ("the" RK method) but is
  not symplectic (no explicit RK is, by the symplectic-condition argument on
  the Butcher matrix [FH, propagators-2018 Eq. 62]); Gauss-collocation implicit
  RK methods of s stages have order 2s and *are* symplectic and symmetric —
  the paper benchmarks the second-order implicit midpoint (imRK2, conjugate
  to Crank–Nicolson; the paper notes the two names are used interchangeably in
  the literature and that this is a documented approximation, their Eq. 65
  remark) and the fourth-order Gauss method (imRK4) [FH, §3.4.1]. Linearized
  variants (one iteration with extrapolated Hamiltonian) behave like their
  full versions for the wavefunction error but differ measurably in the
  *energy* error [FH, Fig. 6 discussion].
- Exponential RK: treats the kinetic (stiff) part exactly through e^{−iΔtT}
  and approximates the nonlinear potential part by quadrature, using the
  φₖ functions; explicit ERK is not symplectic, implicit ERK can be under
  stated coefficient conditions [FH, propagators-2018 §3.4.2, Eqs. 67–76].
  Observed: no clear advantage over regular RK except for stiff problems or
  when strong conservation is required [FH, §4].

### 4.5 Matrix-exponential engines and basis-propagation alternatives

Applying exp(−iΔtĤ) to orbitals is a subproblem with its own literature: the
2018 paper lists truncated Taylor (what Octopus used in these benchmarks,
fourth order), Chebyshev and Krylov polynomial expansions, Leja and Padé
interpolations, and the semi-global Chebyshev approach [FH, propagators-2018
§1]. Two independent lines reduce propagation to a small time-dependent
subspace (adiabatic/spectral eigenbasis updated by diagonalization, Houston
states): attractive for cost, but the burden moves to maintaining the basis in
time, and the authors note the speedup claims are problem-dependent [FH, same
section]. Norm conservation of the *engine* is distinct from conservation of
the *propagator*: a symplectic implicit propagator fed by a truncated-Taylor
engine inherits the engine's norm error [FH — reasoning from §2.1's
contractivity discussion; flagged as a composition hazard in §8].

## 5. Self-consistent propagation, occupations and feedback

### 5.1 Propagation versus re-minimization

The TDKS update is *propagation*: the density at t+Δt is computed from the
propagated orbitals via Eq. (2); it is never re-minimized. The self-consistent
content lives *inside* the step for the implicit schemes: EMR, ETRS and the
implicit RK family each require solving a nonlinear equation whose unknown is
the end-of-step state, and the paper's implementation iterates "until
self-consistence is achieved", seeded by an extrapolated Hamiltonian [FH,
propagators-2018 §3.1 Eq. 42 recipe; §3.4.1 for imRK]. The distinction from
ground-state SCF is exact: an in-step iteration solves for the self-consistent
state at a *time*, with no mixing history across steps in the benchmarked
schemes, whereas the SCF mixer's history is a stationary-state device [SH,
stationary-electronic §2.1–2.3]. The sampled Octopus ETRS source contains an
inner self-consistent variant that retains a half-step state — a concrete code
path, recorded by the campaign as unverified reference material [SH,
dynamics-response.md finding 6 and its pinned `propagator_etrs.F90` link].

The scientific hazard the 2018 paper makes explicit is the *linearized*
shortcut: one iteration with an extrapolated Hamiltonian is what every
"explicit" variant in the paper actually does, and the exact properties
(symplecticity, TRS, norm) belong only to the converged implicit version [FH,
propagators-2018 §3.1 and the linearized-variant remarks in §3.3–3.4]. A
propagator's claimed invariants are therefore conditional on the in-step
self-consistency convergence being real, not nominal — the same
"iteration-limit versus tolerance" contract class the motion report found in
VASP's legacy integrator [SH, motion-sampling §2.1].

### 5.2 Occupations during propagation

In the coherent formulation the occupation pattern is frozen into the density
formula: n is a sum over exactly the propagated orbitals with implicit
occupations (the papers' Eq. 2 sums m = 1…N with weight one per spin channel)
[FH, propagators-2018 Eq. 2; octopus-paper Eq. 62]. Nothing in the benchmarked
machinery updates occupations, a chemical potential, or a smearing entropy
during propagation: an open-shell or fractionally-occupied *initial* state
propagates as the same fractional pattern, and electron number is conserved by
construction of the flow. This is a declared modeling choice, not a
derived necessity: the metallic occupation response that DFPT requires
(response-spectroscopy's handshake; the first pass's occupation-differentiation
loop) has no analogue inside a standard coherent propagation — the analogous
physics is carried by the distinct kinetic-occupation dynamics of §7.2 instead
[SH, first-pass response.md; dynamics-response.md finding 5]. The stationary
side of electronic temperature (Mermin free energy, smearing families, entropy
conventions) is the stationary expedition's material and enters propagation
only through the initial state's occupations and potential [SH,
stationary-electronic §2.6].

### 5.3 Feedback: nuclei, fields, and other subsystems

Two feedback structures appear in the held sources, both relevant to how a
propagation step composes with other drivers:

- **Ehrenfest (nuclear feedback).** Propagating nuclei alongside electrons
  adds their positions/momenta to the state and their equations of motion to
  the system [FH, octopus-paper §XIII note (1)]. The Octopus 2020 paper's
  coupled electron–Maxwell–Pauli–Kohn–Sham demonstration is an Ehrenfest-type
  self-consistent coupling where matter and fields propagate side by side and
  couple in each timestep [FH, octopus-paper §II–III, Fig. 1 and the worked
  example]. Survey-depth note for later dynamics work: Ehrenfest is the
  mean-field member of nonadiabatic dynamics; surface hopping and the
  few-state wavefunction methods it needs are a different formal family, and
  *no surface-hopping reference is held* (recorded in §11). The modified
  Ehrenfest formalism cited by the propagators paper is the source of the
  orthogonality-preserving statement of §2.1 [SH, propagators-2018 ref. 57].
- **Maxwell feedback.** The Octopus paper distinguishes forward-only coupling
  (fields drive matter) from self-consistent forward–backward coupling, the
  latter implemented as a predictor–corrector iterated until self-consistency
  within the step, with a multi-scale shortcut that propagates fields with
  frozen electronic current over many field steps [FH, octopus-paper Fig. 1
  and surrounding text]. This is a second concrete instance of the
  "feedback = inner nonlinear solve at a time boundary" pattern of §5.1, and
  its frozen-current shortcut is the same class of approximation as the
  linearized propagator shortcuts: cheaper, explicit, and no longer in
  possession of the fully-coupled scheme's exact properties.

## 6. Moving overlap and basis under time evolution

What happens to an auxiliary (PAW-like) representation while the state is
propagated is the least-settled area this pass touched. What is established:

- **The overlap operator is part of the Hamiltonian structure.** In PAW,
  orthonormality is generalized: ⟨ψ̃ₙ|Ô|ψ̃ₘ⟩ = δₙₘ with Ô = 1 + Σ|p̃ᵢ⟩(⟨φᵢ|φⱼ⟩ −
  ⟨φ̃ᵢ|φ̃ⱼ⟩)⟨p̃ⱼ|, and Ô must be positive definite for the associated
  constrained minimization to be well-posed [SH, atomic-data-paw §on Ô and its
  positivity hazards]. Any propagator in this representation must preserve
  *this* inner product, not the Euclidean one — a norm test against the wrong
  metric is green for the wrong reason (a teeth-test trap recorded in §9, T8).
- **Moving atoms make the metric time-dependent.** Projectors, augmentation
  charges and Ô depend on atomic positions; when atoms move (Ehrenfest
  dynamics, or any propagation on a moving lattice), Ô = Ô(t) enters the
  generalized eigenproblem the propagator sees. The static-perturbation analog
  is established in the first pass: the differentiated operator includes PAW
  projector derivatives, changes in atomic matrices and overlap terms [SH,
  first-pass response.md, `hamil_lr.F` 655–714]. The *derivation of the
  moving-metric propagator itself* (the Ô(t) time-derivative term and the
  frame in which the evolution stays a flow) is not in any source read this
  pass; it is recorded as an open question (§10.2), not as established.
- **Basis membership policies carry over unchanged.** The geometry report's
  moving-cell finding — VASP tests plane-wave cutoff membership against the
  *initial* basis while evaluating kinetic energies in the *current* basis —
  is a continuity policy for coefficients that matters more under propagation
  than under SCF, because a propagator's invariants are defined relative to a
  fixed Hilbert-space structure: if membership jumps mid-propagation, the
  state is projected onto a different space and every norm/energy invariant is
  measured across a seam [SH, geometry-symmetry §6]. The report's open
  question (which cell defines membership at a continued branch) gains a
  second consumer here: the propagation's recorded state must carry whatever
  the membership policy needs, or the continued trajectory's basis is
  silently different.
- **Representation identity.** Consistent with the design draft and the
  geometry report: representation identifiers are issued at construction from
  the procedure that built the basis and never reused across reconstructions;
  a propagation step that rebuilds its projector/augmentation state after an
  atomic update is the same operation class the cell-change family already
  handles [SH, geometry-symmetry §6; calculation-model §2].

## 7. The three evolution types and their continuation state

The bead requires distinguishing three evolutions that are easy to conflate
because they share grids, band indices and the word "time":

### 7.1 Coherent TDKS propagation

Unitary (orthogonality-preserving) nonlinear flow of the full complex
orbitals; all phase information retained; observables are expectation values
and Fourier transforms of time series (dipole, current). Requires: initial
self-consistent state with declared occupations, a propagator with declared
invariants, fields (delta kick, pulse) as declared external potentials.
Conservation tests apply only where the equations conserve the quantity
[SH, dynamics-response.md discriminating-calculations table, "Coherent time
evolution" row]. Neither VASP 6.5.1 nor the held sources indicate a VASP
real-time TDKS orbital propagator: the file named `time_propagation.F` is
*not* that (§7.3) — so coherent propagation is a capability our design would
add, with Octopus as the reference implementation family [FH, dispatch read;
SH, first-pass many-body.md].

### 7.2 Kinetic / electronic-temperature (occupation) dynamics

Occupations evolve; orbital phases are not retained. The held instance is
Perturbo's occupation equation over a fixed phonon bath — a Boltzmann-type
collision dynamics for level populations, explicitly distinct from coherent
orbital propagation ("an occupation equation does not retain the same phase
information") [SH, dynamics-response.md finding 5 and its Perturbo citation].
The stationary anchor is Mermin finite-temperature DFT and the smearing
machinery (occupations and entropy as part of the minimized functional) [SH,
stationary-electronic §2.6]. Continuation weight: occupation state and any
collision/dynamics state (e.g. the phonon bath assumption, chemical-potential
tracking) are the trajectory here; an orbital restart does not determine it.

### 7.3 Electron–hole amplitude dynamics (and what VASP's file actually is)

The bounded VASP read established, in my own words with locations [FH,
`time_propagation.F` 384–874 unless noted]:

- **What propagates.** Not orbitals: coefficients C_OCC_UNOCC in the
  occupied/unoccupied *transition basis* of size `BSE_INDEX%NCV`, built by
  projecting the Hamiltonian action on perturbed orbitals back onto the
  ground-state occ/unocc space (`PROJECT_ORBITALS_GROUNDSTATE`;
  `DETERMINE_ORBITALS` maps coefficients back to perturbed orbitals built
  from first-order orbitals with a fixed small mixing parameter
  `DELTA = 0.5×10⁻²`). This is linear-response electron–hole amplitude
  dynamics in the transition basis — the machinery behind BSE spectra by time
  propagation (the header of the `NELMGW` argument calls it "number of
  timesteps in solving the BSE equation using time propagation", entry region
  449–459).
- **The integrator.** An explicit two-step (three-term) recursion: the
  amplitude at step n+1 is formed from the two previous amplitude vectors and
  2·(Δt/iħ) times the projected Hamiltonian action (the update and the
  comment "v(2) = v(0) + dt/(iħ) H v(0)" appear at 612–616; the main loop
  applies the two-step form at 775–800). A two-step method of the multistep
  family of §4.3, with all that implies: two history vectors are method state,
  the scheme is not symplectic, and stability is timestep-limited by design
  (the OMEGAMAX-based timestep below).
- **Initial condition.** The initial amplitude vector is set from transition
  matrix elements for one field direction (`INIT_OSCILLATOR` call at 606–613;
  the comment calls the stored quantity the oscillator strength used as the
  start vector). The start is re-derived per direction; there is one
  propagation per IDIR.
- **Feedback switches.** `UPDATE_CHARGE` decides whether charge and potential
  are updated from the perturbed orbitals at each step (`SET_CHARGE` →
  `UPDATE_POTENTIAL` at 625–649 and every loop body); `UPDATE_EXX` controls
  the exact-exchange contribution's update. With updates off, this is a
  frozen-potential (linear) propagation; with updates on, the potential
  follows the *propagated first-order density* — there is no inner SCF or
  re-minimization anywhere in the routine.
- **Timestep schedule.** `CALC_TIMESTEPS_TE` (1887–1964): Δt =
  1/(OMEGAMAX·factor) with factor 2, total time 5/CSHIFT from the complex
  broadening shift; the in-source comment states the relative frequency error
  at OMEGAMAX for factor 2 is about 4% and is "removed a posteriori", while a
  second comment (a TODO) concedes intensity errors are not entirely removed.
  An observable warning ("Too many timesteps. — I bet there is something
  wrong") prints and the run continues anyway (1944–1950) — an
  iteration-limit-versus-tolerance contract of the class the motion report
  catalogued.
- **Startup.** `INITIAL_STEPS = 10` sub-steps at Δt/10 bootstrap the two-step
  history (737–752), with a compile-time second-order Taylor start as an
  alternative (680–735). Multistep startup machinery is method state, not an
  implementation detail.
- **No persistent amplitude history.** All propagation arrays are allocated
  and zeroed inside `PROPAGATE` on each call (534–545); only the accumulated
  spectrum array `SCALAR` persists across calls (guarded by
  `.NOT. ALLOCATED` at 549–552). Nothing resembling a restart payload for the
  amplitudes exists on this route: every continuation re-runs from the initial
  kick.

For carrier relaxation (the physical process behind electron–hole dynamics in
spectroscopy): the held sources carry it only as the occupation-dynamics
contrast of §7.2 and the BSE-side pointers; the correlated-electron
expedition owns the BSE/carrier material. Recorded as a deliberate boundary,
not a finding [SH, dynamics-response.md required-return 4].

### 7.4 Continuation-state table

The deliverable patterned on the motion report's §3 table: everything whose
omission changes the subsequent evolution or the sampled measure, per
evolution type. "State" means what a faithful `continue` from a recorded
point must own (`calculation-history.md` semantics; thinner resumption is
`initialize_from`).

| Row (applies to) | State that must be owned | Hazard if dropped |
| --- | --- | --- |
| Orbitals (coherent) | Full complex orbital set, both spinor components, current gauge/phase convention | Phase loss changes every subsequent time-correlation observable even when densities look identical; complex conjugation is the time-reversal operation, so real-part-only storage is a different ensemble member |
| Density/potential state (all types) | All mixed channels: grid density, PAW one-center state (LMAXMIX-class truncation), kinetic density where the functional needs it, mixed/potential validity flags | A potential rebuilt from a lossy density restart starts the next step from a different Hamiltonian; TAUCAR-class gaps are documented silent differences (stationary report §5) |
| Occupations and µ (all types) | Occupation pattern, smearing family/σ, µ, electron count; for kinetic dynamics: occupation vector and its equation's parameters | Changing the occupation pattern mid-propagation is a different procedure, not a restart; the density formula of §5.2 assumes it frozen |
| Propagator identity + invariants claims (coherent) | Which scheme (name, order, implicit/linearized variant), its declared properties, in-step self-consistency convergence state | Continuing under a different scheme is silently a different integrator; "the same run" with EMR vs AETRS differs in both error and exact properties |
| In-step iteration state (implicit schemes) | Converged vs one-iteration state; the half-step state of an inner-SCF ETRS variant; iteration counters | A nominal-converged implicit step resumed mid-iteration loses the exact properties the scheme is chosen for (§5.1) |
| Hamiltonian extrapolation window (AETRS, explicit CFM4, linearized variants) | The p previous Hamiltonians (or the orbitals/potentials that regenerate them), extrapolation order | Order is preserved only if extrapolation order matches the scheme (CFM4's fourth order requires fourth-order extrapolation); a shortened window silently lowers the method's order |
| Multistep history vectors (s-step methods; VASP e-h route) | The s previous state vectors, startup convention, sub-step schedule | A two-step recursion resumed with one vector is a different method (implicit Euler-class behavior); VASP's route has *no* persisted history — every "continuation" is a fresh kick, which must be reported as such |
| Timestep schedule (VASP e-h route; any adaptive Δt) | Precomputed Δt array, OMEGAMAX, CSHIFT, the a-posteriori frequency correction convention | The frequency correction is applied downstream; dropping the recorded schedule changes the reported spectrum, not just the trajectory |
| External field state (coherent) | Pulse/kick definition, envelope phase, current time within the pulse, polarization direction | A restarted run mid-pulse without the field phase applies a different perturbation from that instant on |
| Nuclear + moving-basis state (Ehrenfest; moving lattice) | Positions, momenta, cell + velocities per the motion report, projector/augmentation rebuild state, Ô positivity indicators, basis-membership policy inputs | Norm measured in a stale Ô drifts; membership policy inputs (initial cell) determine which space the state lives in (§6) |
| Polarization field (solids, coherent) | The polarization vector field the formalism requires as part of the propagated state | The Octopus paper lists it as part of the system definition for solids (§XIII note (2)); a gas-phase-style restart loses a state variable |
| XC memory buffer (only if a memory functional is selected) | Density history over the functional's memory window (a function on an interval) | Under exact memory the evolution law itself needs the past; a final-state-only record cannot continue the same physics (§3) |
| Observables accumulators (coherent) | Dipole/current time series written so far, spectrum accumulation arrays, per-direction counters | Fourier observables lose the pre-restart segment; VASP's `SCALAR` shows the accumulate-across-calls pattern |
| Generator state (any stochastic element: thermostatted electrons, stochastic sampling of observables) | Full RNG state per stream including cached Gaussian (motion report §3) | Any stochastic consumer diverges immediately at the seam |

## 8. Implementation and reconstruction hazards

- **"Explicit" usually means "linearized implicit".** Every explicit variant
  in the 2018 paper (AETRS, lAM, lRK, explicit CFM4) is an implicit method
  truncated to one iteration with an extrapolated Hamiltonian. The exact
  properties are the implicit version's; quoting them for the linearized
  version is a documentation error the papers explicitly warn against [FH,
  propagators-2018 §3.1, §3.3, §3.4].
- **Apparent order is not order.** EMR/ETRS/AETRS behave fourth-order at
  large Δt and second-order asymptotically; a convergence-rate test sampled at
  the wrong Δt reports the wrong order for a correct implementation [FH,
  propagators-2018 Fig. 1 discussion]. This directly shapes test T3 (§9).
- **Engine and propagator compose.** The matrix-exponential engine's own
  error and norm behavior sits under the propagator's; a symplectic scheme on
  a non-norm-conserving engine is not norm-conserving. Both must be declared
  and tested separately [FH — composition of §2.1's contractivity discussion
  with §4.5's engine list; flagged as inference].
- **Coefficient conventions differ between papers.** The CFM4 coefficients as
  printed in the Octopus 2020 paper satisfy α₁+α₂ = 1/2 under that paper's
  normalization; the primary Blanes–Moan source was not read this pass.
  Transcribing coefficients without checking the normalization against the
  primary is a recorded hazard [FH, octopus-paper Eqs. 66–68; §11 for what was
  not acquired].
- **Frozen-potential versus following-potential is a declared switch.**
  VASP's e-h route makes `UPDATE_CHARGE`/`UPDATE_EXX` explicit run-time
  choices; the two choices answer different physical questions (strict
  linear response vs self-consistent following) and their outputs must not be
  compared as if they were the same method [FH, dispatch read; §7.3].
- **A-posteriori corrections are part of the method.** VASP's e-h route
  applies a frequency correction downstream of the raw propagation and its own
  comments concede residual intensity error; the correction convention is
  method state, not output decoration [FH, `CALC_TIMESTEPS_TE` comments].
- **Warning-and-continue failure semantics.** The e-h timestep helper prints
  a complaint about too many timesteps and continues; the first pass found
  the same pattern class in response drivers' stagnation exits. A
  reconstruction must reproduce or explicitly supersede each such contract
  [FH, 1944–1950; SH, first-pass response.md].
- **Every continuation of the e-h route is a fresh kick.** Given §7.3's last
  finding, any workflow that presents "continue the BSE time propagation" as
  a resumable operation is misdescribing the route; the honest contract is
  re-initialization from the declared kick [FH].
- **Restart equivalence must distinguish state-equivalence from
  ensemble-equivalence.** The narrow persistence commitment makes "recover the
  recorded state" the requirement; whether that state suffices for a given
  continuation is the table's per-row question, exactly as in the motion
  report's closing hazard [SH, motion-sampling §5].

## 9. Proposed discriminating tests (with red demonstrations)

Proposals only; none implemented. Each names the claim and a red
demonstration that fails for a real violation, per the teeth-test standard.

1. **T1 — Norm and orthonormality in the declared metric.** Claim: the
   propagator preserves orbital orthonormality (Euclidean for
   norm-conserving schemes; ⟨Ô(t)⟩-metric in PAW). Instrument: harmonic-
   oscillator and two-level analytic systems plus a small self-consistent
   case. Red: a Taylor-engine variant whose norm drifts at the engine's
   truncation order while the wrapper claims unitarity; a PAW test that
   passes Euclidean norm while ⟨ψ|Ô|ψ⟩ drifts (the wrong-metric trap).
2. **T2 — Time-reversal closure.** Claim: for a TRS Hamiltonian, an
   ETRS-class propagator closes the loop forward + complex-conjugate +
   forward back to the initial state at its declared order. Red: the same
   closure on an explicit scheme with a magnetic-field term present must
   *fail* (the property is conditional); a TRS-claiming implementation that
   fails closure without such a term is broken. Cheap on analytic systems.
3. **T3 — Order convergence sampled asymptotically.** Claim: measured
   error-vs-Δt slope equals the scheme's order in the small-Δt regime. Red:
   a suite tuned only at large Δt "verifies" EMR as fourth order (the
   paper's apparent-order phenomenon); the corrected test must reproduce the
   crossover and the asymptotic slopes of Fig. 1's patterns.
4. **T4 — Long-time energy behavior per structural class.** Claim:
   symplectic schemes oscillate around the true energy; multistep schemes
   carry disappointingly different long-time behavior. Red: on an analytically
   solvable driven system, an implementation whose energy drift is attributed
   to "timestep too large" while the scheme is multistep (the drift is
   structural, §4.3) — and an implicit Gauss scheme sold as unconditionally
   stable that diverges in the nonlinear in-step solve at large Δt.
5. **T5 — Extrapolation-order coupling.** Claim: explicit CFM4's fourth
   order requires fourth-order Hamiltonian extrapolation. Red: run the same
   propagator with second-order extrapolation and observe the measured order
   drop; an implementation that keeps the "CFM4" name for the degraded
   variant without a distinct declared identity is red (method identity, not
   just accuracy).
6. **T6 — In-step self-consistency is real or declared.** Claim: implicit
   schemes' properties hold to the achieved in-step convergence. Red: a
   one-iteration "implicit" run mislabeled as converged — its TRS closure
   (T2) and norm (T1) errors scale with the un-iterated residual; the
   iteration-limit contract (limit reached, proceed) must be observable
   exactly as in the motion report's integrator findings.
7. **T7 — Restart equivalence from recorded state.** Claim: `continue`
   from a recorded point reproduces the uninterrupted trajectory within
   declared generator state, for every row of the §7.4 table that applies to
   the active method; `initialize_from` is distinguishable; native resume
   fails loudly on missing payload. Red: split a CFM4 run — dropping the
   Hamiltonian window changes the trajectory measurably beyond the
   uninterrupted run's own Δt error; a resume that silently re-derives the
   window from the final state is the red case (it is a different method).
8. **T8 — Moving-basis continuity.** Claim: under slow atomic motion,
   propagation preserves ⟨ψ|Ô(t)|ψ⟩ and the occupied subspace continuously.
   Red: a norm evaluated with the initial-step Ô drifts by a per-step
   O(δ) that the corrected metric does not show; a projector rebuild that
   reuses a stale representation identifier is red by the
   `calculation-model` §2 identity rules.
9. **T9 — Linear-response limit against DFPT.** Claim: a small-amplitude
   delta kick propagated coherently and Fourier-transformed reproduces the
   response expedition's DFPT/optical quantities on the same reference state,
   branch and declared accuracies (the response report's handshake). Red:
   the two disagree beyond combined discretization error on an analytic
   model or a small insulator; mismatch traced to occupations or empty-state
   accuracy must trip the declared-accuracy fields, not be absorbed.
10. **T10 — Evolution-type separation.** Claim: coherent, kinetic-occupation
    and e-h amplitude outputs are typed distinctly; phase-sensitive
    observables are rejected from occupation-dynamics state and
    phase-insensitive spectra are not presented as coherent time correlations.
    Red: a harness that accepts VASP-e-h-style amplitudes as input to a
    coherent-phase observable (or vice versa) — the type system or the test
    must reject it; the campaign's "an occupation equation does not retain
    the same phase information" made executable.
11. **T11 — Frozen versus following potential.** Claim: frozen-potential and
    potential-updating runs are distinct declared procedures. Red: on a model
    nonlinear system, the two runs' spectra differ measurably; an
    implementation whose switch is present but whose recorded procedure
    identity does not distinguish them is red.

## 10. Open questions with return triggers

1. **Octopus propagator and restart source at depth.** The campaign pinned
   `propagator_etrs.F90`; the rest of the TD directory (propagator dispatch,
   restart payload, half-step inner-SCF variant, occupation handling during
   propagation) was not read this pass. Trigger: any coherent-propagation
   implementation tranche; the restart-payload design for the §7.4 table.
2. **The moving-PAW propagator derivation.** The Ô(t) time-derivative term
   and the correct frame for propagation under moving atoms were not derived
   from any source in hand (§6). Trigger: Ehrenfest or moving-ion coherent
   propagation design; joint with the PAW and geometry expeditions' open
   questions.
3. **Memory-including functionals and the DDE restart problem.** Which (if
   any) memory functionals to support, and what a recorded point must carry
   for them (§3). Trigger: any nonadiabatic-XC design work; also any
   researcher request for double-excitation physics.
4. **Metals under coherent propagation.** Occupations are frozen by the
   coherent formulation (§5.2); what practitioners do for metals (finely
   sampled k-meshes, fractional initial occupations) and what the
   field-driven population dynamics literature says was outside this pass's
   sources. Trigger: any metallic pump-probe workload; joint with the
   response expedition's occupation-response material.
5. **VASP e-h route's complete contract.** `bse_te.F`'s integrator, the
   spectrum construction, and the a-posteriori correction's exact formula
   remain unread (the first pass's `bse_te.F` fragments are the extent).
   Trigger: BSE compatibility work; the correlated-electron expedition.
6. **Acquisition of the named 2004 paper** (blocked, §11). Trigger: any
   library/publisher access; or the propagator implementation tranche, where
   its split-operator and Chebyshev/Krylov engine comparisons become directly
   load-bearing.
7. **Nonadiabatic nuclear dynamics family choice.** Ehrenfest vs surface
   hopping vs beyond: no surface-hopping reference is held and this pass
   stayed at survey depth (§5.3). Trigger: any excited-state nuclear
   dynamics capability work.

## 11. Acquisition record

Acquired this pass: **none**. Nothing was added to
`papers/exvasperated/dynamics-response/` (or anywhere else); no download was
accepted through a channel that failed verification.

**The bead's named target — identified, attempted, blocked.** The
"older Castro propagator paper" is identified with confidence, not guessed:
the campaign report itself links the DOI in its sentence "The older Castro,
Marques & Rubio propagator paper…" — Castro, Marques, Rubio, "Propagators for
the time-dependent Kohn–Sham equations", J. Chem. Phys. 121, 3425–3433
(2004), doi:10.1063/1.1774980 — and its content matches the bead's intent
(a comparison of TDKS propagator families; the direct predecessor of the held
2018 paper, which cites it as its ref. 13 and describes it as "some of us
presented in 2003 a performance analysis of various propagation methods").
The brief's alternative candidates ("…without the adiabatic connection";
Castro, Soriano, Marques 2012) do not match the campaign's link and were not
pursued; one guessed arXiv identifier tried blind (physics/0405062) turned
out to be an unrelated paper and was discarded before use — recorded as a
demonstration of why the invented-referent pattern is dangerous. Attempts:

- AIP (bronze OA per OpenAlex): `article-pdf` URLs return 403 (Cloudflare) to
  scripted fetch, with and without browser headers.
- CSIC digital repository (green OA, `hdl.handle.net/10261/98129`, the
  Unpaywall/Semantic Scholar best location): bitstream downloads are gated
  behind an Anubis "not a bot" JavaScript challenge; not bypassed.
- Author-hosted copy at `nano-bio.ehu.eus` (the campaign's recorded failure):
  still serves the PDF, but the TLS certificate expired 2024-06-01
  (verified with `openssl s_client`); the download was not accepted into the
  holdings because it cannot be authenticated. (The content was rendered and
  confirmed to be the right paper — title page matches the JCP volume/issue —
  but confirmation-of-identity is not provenance; recorded here and discarded.)
- scholar.archive.org search (no results returned), fatcat API (defunct —
  connection refused), APS Harvest full-text endpoint (401 not authorized).

Also blocked: **Runge–Gross, PRL 52, 997 (1984)** — Unpaywall: closed, no OA
locations; APS Harvest 401; abstract and theorem content established through
publisher records and secondary sources this pass. **Ullrich's TDDFT book**
and the Springer LNP 706 chapter version of the propagator material:
paywalled, not attempted beyond confirming the access pattern.

Held and used: `propagators-2018.pdf/txt` (arXiv v1 preprint; the published
JCTC version is not held — a version-difference caveat on everything cited
from it) and `octopus-paper.pdf/txt` (JCP 152, 084110 (2020)). Provenance for
both is in the campaign catalog; hashes were verified in the campaign's
intake (the WINTERMUTE intake note records both PDFs verified on
2026-11-24).

Ehrenfest/surface-hopping survey: held sources give Ehrenfest mean-field
coupling (Octopus 2020; the modified-Ehrenfest reference in the 2018 paper)
and nothing on surface hopping; recorded as a holdings gap (§10.7), not
silently covered from memory.

## 12. Honest limits

- No VASP execution, no Octopus execution, no numerical experiment of any
  kind; every quantitative performance statement (CFM4's win, stability
  breakdowns, the 4% frequency error) is quoted to its source's own benchmark
  or in-source comments, not reproduced.
- The 2004 propagator paper and the Runge–Gross original were not read in
  first hand; the 2004 paper's specific content enters this report only
  through the 2018 paper's self-description of its predecessor and the
  published abstract. Claims attributed to it are correspondingly second-hand.
- The 2018 paper is the arXiv v1 preprint; the JCTC published version may
  differ (the coefficient-convention hazard in §8 is one place this could
  bite).
- The VASP-side picture is one bounded read of `time_propagation.F` plus the
  first passes; `bse_te.F`, the calling context in the BSE driver, and the
  restart/serialization paths for any TD state remain unread.
- The moving-PAW propagator (§6) and the memory-functional restart question
  (§3) are identified and bounded, not solved; both are flagged as
  derivations owed before detailed design touches them.
- The continuation-state table is a *requirements analysis* from the sources
  read, not a verified payload specification; its rows say what must be
  recorded, not what any existing format records. Whether the recorded state
  suffices for a particular continuation remains, per the governing
  direction, a method-specific scientific question to be answered per
  implementation with teeth (T7's pattern), not certified here.

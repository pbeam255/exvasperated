# Deep expedition: atomic motion, sampling and paths

Bead `exv-8lk.9`, VASP bucket 9. 2026-11-29. Focused scientific re-grounding for
the motion/sampling subsystem (integrators, thermostats, barostats, constraints,
path methods, enhanced sampling) before its detailed design. Research pass only:
no code was written, no reference experiment was run, and no tracked file other
than this report was modified. Findings are in my own words; source locations are
given instead of quotations. No VASP source text is quoted. Statements are tagged
**[FH]** first-hand (I read the text or code this pass) or **[SH]** second-hand
(established through another report, documentation or an implementation I did not
read at that depth).

## 1. Scope and reading record

Background read in order:

- `INERTIA.md`, "Scientific routines and composition" (hysteresis, physical path
  dependence and numerical history as substantive scientific questions; the
  narrower persistence commitment — selecting a recorded point recovers the
  state actually recorded there, including retained history; continuation
  appends a branch; restoration does not establish physical reversibility) and
  the focused-expedition mandate.
- `docs/research/reference-campaign/dynamics-response.md` — the bucket-9
  holdings (Bussi stochastic velocity rescaling, Leimkuhler–Matthews, i-PI 3.0,
  PLUMED 2, CI-NEB, Bernetti–Bussi cell rescaling, well-tempered metadynamics)
  and the declared gaps (SHAKE/RATTLE originals, Nosé–Hoover chains, flexible
  cells, constrained measures, random-stream continuation).
- `docs/research/first-pass/ions.md` — the VASP-side evidence this report
  builds on: `stepver.F` integrator body, `dynconstr.F` thermostat dispatch and
  constraint machinery, `npt_dynamics.F` pressure/cell reconstruction,
  `chain.F` image-chain forces and replica-temperature exchange,
  `dimer_heyden.F` dimer state machine, `dvvtrajectory.F` damped trajectory,
  `random.F` generator state, and the force driver's state mutations.
- Delivered expeditions integrated with:
  `expeditions/stationary-electronic.md` (incomplete stationarity, smearing
  entropy, branch selection and the recorded-payload analysis), and
  `expeditions/forces-stress.md` (force-error classes: CBH correction, SCF
  noise floor, per-term conventions; force evaluation mutates electronic
  state). Both constrain what a trajectory's force inputs mean.
- `docs/design/calculation-time.md` — the velocity-Verlet half-step example,
  the stage-vs-time table, and the proposed teeth tests this report plugs into
  (§6 here supplies the method-specific state each staging test needs). The
  moving-cell basis policy comes from `expeditions/geometry-symmetry.md` §6
  (membership frozen at the initial cell, kinetic evaluation live) and is
  flagged, not resolved, in §2.4.
- `docs/design/calculation-history.md` for the restore/continue/
  initialize-from vocabulary used in §5–§6.

Papers deep-read this pass (all under `papers/exvasperated/dynamics-response/`;
`.txt` files are local text extractions):

- **velocity-rescaling** — Bussi, Donadio, Parrinello, JCP 126, 014101 (2007)
  [arXiv:0803.4060]: full text. The stochastic-thermostat construction
  (Eqs. 3–7), the Nosé–Hoover recast (Eqs. 8–10), the effective conserved
  quantity H̃ (Eqs. 12–15), constraints and center-of-mass conservation, and
  the ergodicity comparison with Nosé–Hoover (their Fig. 3).
- **langevin-sampling** — Leimkuhler, Matthews, JCP 138, 174102 (2013)
  [arXiv:2006.09250 deposit]: full text through §IV. The splitting calculus
  (A/B/O pieces, BAOAB/ABOBA/OBABO), the associated-density expansion
  (Eq. 1), the exact harmonic-oscillator results (their Table I), the step
  threshold δt_max = √2·√(M/K) shared by the second-order schemes, and the
  rejection recommendation for first-order methods.
- **cell-rescaling** — Bernetti, Bussi, JCP 153, 194106 (2020): the volume
  SDE (Eqs. 2–5), the strain form, the kinetic-contribution convention
  (K at fixed *scaled* momenta), the unscaled-momenta variant, and the
  thermostat-noise coupling estimate (their Eq. 6).
- **well-tempered** — Barducci, Bussi, Parrinello, PRL 100, 020603 (2008):
  the bias equation (Eq. 2), the deposition-rate property (Eq. 3), the
  limiting distribution (Eqs. 4–5), the estimator (Eq. 6), and the singular
  ΔT→∞ limit.
- **neb** (Henkelman, Uberuaga, Jónsson, JCP 113, 9901 (2000), CI-NEB):
  full text. Force projection (Eqs. 2–4), climbing-image force (Eq. 5),
  variable spring constants (Eq. 6), and the interpolation-uncertainty
  motivation.
- **neb-improved-tangent** — Henkelman, Jónsson, JCP 113, 9978 (2000)
  (acquired this pass): the original-tangent kink analysis and the
  energy-weighted tangent (Eqs. 8–12).
- **jonsson-1998-neb-chapter** — Jónsson, Mills, Jacobsen, "Nudged elastic
  band method for finding minimum energy paths of transitions" (World
  Scientific, 1998) (acquired this pass): the original NEB formulation,
  including the projected velocity-Verlet optimization and endpoint
  anchoring.
- **dimer-method** — Henkelman, Jónsson, JCP 111, 7010 (1999) (acquired this
  pass): the dimer construction, rotational force and finite-difference
  curvature, modified-Newton rotation step, and the translation step.
- **nose-hoover-chains** — Martyna, Klein, Tuckerman, JCP 97, 2635 (1992)
  (acquired this pass): the canonical proof conditional on ergodicity, the
  conserved extended quantity, the free-particle and harmonic-oscillator
  non-ergodicity demonstrations, and the chain remedy.
- **shake-1977** — Ryckaert, Ciccotti, Berendsen, J. Comput. Phys. 23, 327
  (1977) (acquired this pass): the undetermined-multipliers formulation and
  the sequential SHAKE iteration.
- **rattle-1983** — Andersen, J. Comput. Phys. 52, 24 (1983) (acquired this
  pass): the velocity form, the two multiplier sets, and the stated
  advantages (precision; direct velocities for thermostats/barostats; time
  step changes).
- **lm-geodesic-constraints** — Leimkuhler, Matthews, Proc. R. Soc. A 472,
  20160138 (2016) (acquired this pass): geodesic flow on the constraint
  manifold, the g-BAOAB constrained splitting, and coupled constraint-force
  formulas.
- **gle-pimd** — Ceriotti, Parrinello, Markland, Manolopoulos, JCP 133,
  124104 (2010) (acquired this pass): PILE and GLE thermostats, the NHC
  multiple-time-step requirement.
- **gle-a-la-carte** — Ceriotti, Bussi, Parrinello, arXiv:1204.0822
  (acquired this pass): the auxiliary-variable GLE implementation, detailed
  balance for canonical sampling, and the NHC orientation-dependence
  artefact.
- **ipi-paper** — i-PI 3.0, JCP 160 (2024): selected sections — the
  server/client architecture, the no-temporal-continuity caveat, the SMotion
  class, restart handling.
- **plumed-paper** — Tribello et al., Comput. Phys. Commun. 185, 604 (2014):
  §3.3 (the three-call-point interface, what crosses the boundary) and the
  driver mode.

Quarantined implementation trees (read only; no build, no run):

- **i-PI** (`i-pi-main`, extracted to the session temp directory from
  `quarantine/references/computation/ipi-2026-11-29-main.tar.gz`; MIT/GPL
  dual license per the campaign report): `ipi/engine/motion/dynamics.py`
  (integrator classes and the OBABO/BAOAB splittings, MTS recursion),
  `ipi/engine/motion/constrained_dynamics.py` (the M-RATTLE solver,
  geodesic steps, constrained NVE/NVT integrators),
  `ipi/engine/thermostats.py` (Langevin exact OU step, GLE auxiliary
  variables, PILE, stochastic velocity rescaling),
  `ipi/engine/barostats.py` (SCR, BZP, MTK, RGB flexible-cell classes and
  their conserved-quantity bookkeeping), `ipi/engine/motion/neb.py`
  (plain/improved tangents, perpendicular projection, spring force,
  climbing mapper), `ipi/engine/forcefields.py` (the ForceRequest queue and
  FFSocket polling), `ipi/utils/prng.py` (MT19937 per-thread generators and
  full state save/restore).
- **VASP 6.5.1** (`quarantine/vasp.6.5.1`): one bounded dispatch-level read
  of `src/dynconstr.F` around the motion selector, confirming the first
  pass's account of the thermostat family dispatch (Langevin, Nosé–Hoover
  chains, stochastic velocity rescaling, single/multiple Andersen variants,
  legacy integrator, and the metadynamics-fictitious-variable variants).
  Public MDALGO tokens are documented on the VASP wiki. Everything else
  about the VASP side rests on `first-pass/ions.md`, read again this pass.

Not read, deliberately: the PLUMED pinned `MetaD.cpp` continuation path (the
campaign report read it; re-reading its LGPL source was out of this pass's
budget and its finding is cited second-hand); Octopus/QE/GPAW motion-side
codes (bucket 9's cross-checks here are i-PI plus the literature); the
instanton, planetary-atom, and alchemy motions in the i-PI tree (out of
scope); the phonons mode of the i-PI `neb.py` neighbors.

## 2. Established mathematics with sources

### 2.1 Integrators: splittings, invariants, and what "a stage" is

Velocity Verlet is one member of a family of operator splittings of Newtonian
dynamics into a position drift **A** (`q̇ = M⁻¹p`), a momentum kick **B**
(`ṗ = −∇U`), and (stochastic extensions) an Ornstein–Uhlenbeck piece **O**.
Naming a method by its sequence of pieces — BAOAB, ABOBA, OBABO — makes the
staging explicit and lets results be proven per scheme rather than per
"thermostat" [FH, langevin-sampling §II; i-PI `dynamics.py` implements
exactly the OBABO/BAOAB pair as named splittings, with thermostat half-steps
of dt/2 for OBABO and a full central O step for BAOAB].

The properties that matter for design, established in the sources:

- **Symplecticity and shadow-Hamiltonian behavior.** Verlet is symmetric and
  volume-preserving; over bounded times its trajectory samples a *modified*
  (shadow) Hamiltonian with error O(dt²). The Langevin generalization is the
  "associated density" of a scheme: ρ̂(q,p) ∝ exp[−β(H + dt²f₂(q,p) +
  dt⁴f₄(q,p) + …)] — i.e. the invariant measure of the discrete method
  differs from the canonical one by computable corrections [FH,
  langevin-sampling Eq. 1 and §I]. This is the correct theoretical object for
  judging a thermostat/integrator pair: not energy conservation, but *which*
  distribution is stationary.
- **Scheme-dependent sampling error is real and quantified.** For the 1D
  harmonic oscillator the long-time configurational average of the discrete
  schemes is known exactly [FH, langevin-sampling Table I]: BAOAB and ABOBA
  give ⟨q²⟩ exactly (the dt² term cancels — "superconvergence"); the
  Bussi/Parrinello (OBABO) and BBK schemes carry a relative O(dt²·K/M) bias;
  BBK additionally has a first-order, friction-dependent error in ⟨p²⟩; the
  Ermak-style methods are first order in the configurational average. All
  second-order schemes share the stability threshold δt_max = √(2M/K) [FH,
  same paper §III]. Consequence: two integrators of equal cost and equal
  "stability" can be qualitatively different oracles for the same
  configurational question, and accuracy for a configurational average does
  not establish accuracy for a time correlation (the campaign report's
  finding 1, now anchored to explicit formulas).
- **What "the integrator stage" means.** The design draft's half-step example
  (`calculation-time.md` §2) generalizes as: at any point between operator
  applications, the fields are in a state that belongs to *no single
  physical instant*. i-PI's staging makes each substep's ownership visible
  [FH, `dynamics.py`]: the momentum propagator applies the force at the
  current level of a recursive multiple-time-step scheme for a half step
  (`pstep`, dt/2 divided over MTS levels), the position propagator advances
  normal-mode coordinates at the center of the scheme (`qcstep`), and the
  thermostat step consumes the *current* momenta at its scheduled position
  in the splitting (half step at each end for OBABO; a central full step for
  BAOAB, wrapped by half-MTS pieces). The recursion in i-PI splits an MTS
  cycle into ba/ab halves (`mtsprop_ba`/`mtsprop_ab`) so the outer thermostat
  can be inserted exactly at the center — a concrete answer to "where does
  the O piece sit inside nested time stepping". A checkpoint must therefore
  record *which* pieces of the current cycle are complete, not just (R, P, t)
  — this is the plug-in point for the design draft's stage test.

The VASP side, from the first pass [SH]: the legacy `stepver.F` integrator
stores velocities as scaled fractional displacements and iterates a
velocity/thermostat correction at most eleven times, proceeding regardless of
which condition ended the loop — an iteration-limit vs tolerance contract that
must be represented explicitly in any compatible reconstruction; the main
driver dispatches the thermostat family (Langevin, NHC, CSVR, Andersen
variants, legacy) through one selector [FH, this pass's bounded dispatch read;
public MDALGO wiki tokens].

### 2.2 Thermostats: what each one guarantees exactly

All claims below are about the *continuum* dynamics unless stated;
discretization effects are §2.1's business.

- **Stochastic velocity rescaling (CSVR).** The kinetic energy K obeys the
  one-dimensional diffusion dK = (K̄ − K)/τ dt + √(2KK̄/(N_f τ)) dW, with K̄ =
  N_f k_BT/2 and N_f the degrees of freedom; this is the zero-current (Fokker–
  Planck stationary) choice preserving the canonical kinetic-energy
  distribution, which is a gamma law with exponent N_f/2 [FH,
  velocity-rescaling Eqs. 3–7]. What is guaranteed *exactly*: the canonical
  distribution is invariant under both the Hamiltonian evolution and the
  global rescaling, so the joint scheme samples the canonical ensemble *if
  the Hamiltonian dynamics is ergodic on its energy surface* (their §II A,
  citing the standard argument); velocities are all scaled by one factor, so
  rigid constraints and the center of mass are untouched — no constraint
  self-consistency is needed [FH, their §II C]. Berendsen's thermostat is the
  zero-noise limit; τ→0 is the instantaneous stochastic rescaling; τ→∞ is
  free dynamics [FH, Eq. 7 discussion]. A conserved "effective energy" H̃
  exists even though the dynamics is stochastic: accumulate the Verlet-step
  energy changes plus the analytic integral of the auxiliary equation along
  the rescaling steps (their Eq. 15); with the exact finite-dt solution of
  the auxiliary dynamics the rescaling step satisfies detailed balance and
  leaves H̃ unchanged. H̃ drift measures *sampling inaccuracy* (not
  instability), and can even be used for reweighting or HMC acceptance
  [FH, their §II C, Fig. 1]. This is a ready-made teeth-test oracle (§6, T3).
  Ergodicity: the paper's own data show Nosé–Hoover failing on their LJ
  *solid* while CSVR stays correct over the whole τ range — the stochastic
  noise is the mechanism that rescues poorly-ergodic Hamiltonian dynamics
  [FH, their Fig. 3].
- **Nosé–Hoover chains (NHC).** Deterministic extended-system dynamics; the
  canonical distribution is the invariant measure *conditional on the
  dynamics being ergodic*, and the paper states explicitly that this is
  necessary but not sufficient [FH, nose-hoover-chains §I and their Eq. (3)
  discussion]. The known edge cases, from the same paper: a single harmonic
  oscillator or a free particle under single-Nosé–Hoover dynamics is
  non-ergodic and produces visibly wrong velocity distributions; chains of M
  thermostat variables restore correct-looking distributions for those cases,
  with the free-particle distributions shown for M = 1, 2, 3 [FH, their Figs.
  and §III]. A further subtlety acquired this pass: because the NHC equations
  are *nonlinear and quadratic in the momenta*, the thermostatting efficiency
  for a multidimensional harmonic system depends on the orientation of the
  eigenmodes relative to the Cartesian axes — an artefact absent for linear
  stochastic dynamics [FH, gle-a-la-carte §II C discussion]. The conserved
  extended quantity (physical Hamiltonian + chain kinetic/potential terms)
  is the NHC analog of energy conservation [FH, nose-hoover-chains Eq. (4)
  region]. Implementation cost note from the GLE paper: a multiple-time-step
  inner solve is mandatory for NHC or its conserved quantity drifts [FH,
  gle-pimd §"note on timing"; the VASP `stepver.F` eleven-iteration loop is
  the same class of inner correction, one generation older].
- **Langevin and its splittings.** The Langevin equation with σ² = 2γ/β has
  the canonical density as its unique stationary distribution [FH,
  langevin-sampling Eqs. 2–4]. The O piece (Ornstein–Uhlenbeck) has an exact
  solution, so splitting schemes apply it exactly; ordering O in the middle
  (BAOAB) gives the exact configurational harmonic result above. Friction
  choice trades configurational accuracy against dynamical fidelity; large
  friction slows diffusion, and the scheme/friction/timestep interaction is
  method-specific [FH, same paper §I and §V]. i-PI's Langevin step is the
  exact finite-dt OU map in mass-scaled coordinates, with an explicit
  `ethermo` accumulator of the work exchanged with the bath (which must be
  initialized non-zero on restart) [FH, `thermostats.py` ThermoLangevin].
- **Generalized Langevin (GLE).** Colored noise realized by auxiliary
  variables s with matrix propagators T(A, dt) and noise matrix S(C, dt);
  the canonical distribution is targeted with a detailed-balance condition on
  the kernel matrices [FH, gle-a-la-carte §II–III; `thermostats.py`
  ThermoGLE]. The auxiliary variables are additional state with real
  continuation weight: i-PI initializes them at the free-particle limit or
  from checkpoint input, and warns and reinitializes on a size mismatch at
  restart [FH, ThermoGLE.bind]. GLE can also be *designed* to mimic quantum
  statistics in the configuration distribution (the "à la carte" fitting
  machinery) — a different claim from canonical sampling and one that must
  not silently substitute for it.
- **Andersen and Berendsen.** Andersen's thermostat samples the canonical
  ensemble through Poisson random velocity re-draws but destroys trajectories;
  Berendsen's has no canonical invariant distribution and no conserved
  quantity [FH, velocity-rescaling §I]. The VASP tree keeps both families
  alive (Andersen including a multiple-thermostat subsystem variant and a
  "hidden" fictitious-variable metadynamics coupling) [FH, dispatch read;
  first pass]. A modern reconstruction should treat Berendsen as a declared
  equilibration tool with no production claim — exactly the role the cell-
  rescaling paper assigns it on the barostat side.

**Thermostat × integrator × SCF force-error composition.** The forces
entering any of the above are the bucket-8 subject: an SCF stopped at EDIFF
leaves a force error with systematic and random parts (CBH correction; noise
floor) [SH, forces-stress §2.5, §5]. Composition consequences established
across the sources: (i) the thermostat's energy accounting (`ethermo`, H̃)
is *defined* against the forces it is given; a force inaccuracy does not
average out of a thermostat's invariant measure — the associated-density
corrections f₂, f₄ are computed with the true force field of the numerical
method, so a biased force biases the sampled measure, not just the
observable [FH, langevin-sampling Eq. 1 reasoning]; (ii) in Born–Oppenheimer
dynamics the force is evaluated at a different electronic state at every
step, and the i-PI paper's explicit caveat — successive force requests are
*not guaranteed to be nearby configurations* [FH, ipi-paper §I] — means any
electronic-extrapolation or neighbor-list-style continuity assumption inside
our force engine must be a declared policy, not an ambient property of the
driver; (iii) smearing entropy enters the free energy whose derivatives are
the forces [SH, stationary-electronic §2.6], so the thermostat's target
temperature and the electronic smearing temperature are independent declared
choices that appear in the same trajectory.

### 2.3 Barostats and flexible cells

Lineage (originals blocked this pass, §8; the working content is
established through the acquired secondary sources and i-PI):

- **Andersen (1980)** introduced the volume as a dynamical variable with
  scaled coordinates and an optional momentum scaling; **Parrinello–Rahman
  (1980/81)** extended the volume degree of freedom to the full cell matrix,
  allowing arbitrary shape changes, as a second-order equation with an
  assigned inertia; **Nosé–Klein (1983)** and **Hoover (1985)** thermostatted
  it; **Martyna–Tobias–Klein (1994)** put the barostat piston in a Nosé–
  Hoover chain and fixed the measure corrections for finite systems [SH —
  cell-rescaling §I's lineage paragraph, i-PI `BaroMTK` docstring, and the
  velocity-rescaling introduction; originals paywalled].
- **The two consistent forms.** Bernetti–Bussi derive the volume equation
  with the potential contribution at fixed *scaled coordinates* and the
  kinetic contribution at fixed *scaled momenta* (K = V^(−2/3)·Σπ²/2m), and
  show different but individually consistent forms exist depending on which
  momenta are held fixed [FH, cell-rescaling §II A and its unscaled-momenta
  §II B]. Mixing pieces of the two forms changes the stochastic evolution —
  the campaign report's finding 1, now anchored to the actual derivation.
  The same paper connects its first-order scheme to the *high-friction limit
  of a Langevin piston with an extra drift* [FH, their §II A end] — useful
  for relating our barostat family to the MTK second-order one.
- **Stochastic cell rescaling (SCR).** The most general first-order SDE for
  V preserving the isobaric distribution has diffusion coefficient D(V);
  choosing D = β_T·V·k_BT/τ_P recovers Berendsen's deterministic relaxation
  plus a noise term that yields correct NPT volume fluctuations; in the
  strain variable ε = ln(V/V₀) the equation is dε = −(β_T/τ_P)(P₀ − P_int)dt
  + √(2k_BT·β_T/(V τ_P)) dW [FH, cell-rescaling Eqs. 2–5]. Isotropic and
  semi-isotropic variants are derived; the thermostat's own fluctuations
  couple into the volume noise at order √(τ_K/τ_P) and can be approximated
  as extra white noise [FH, their Eq. 6 and supplement summary]. The paper's
  stated selling point: one scheme for equilibration *and* production,
  replacing the traditional Berendsen-then-pipeline.
- **Second-order flexible-cell families in i-PI** [FH, `barostats.py`]:
  `BaroBZP` (Bussi–Zykova–Parrinello, JCP 130, 074101 (2009)) — stochastic
  isotropic barostat with piston momentum and mass; `BaroMTK` — the
  Martyna–Tobias–Klein flexible cell with a 6-component strain
  representation and MTS levels; `BaroRGB` — a flexible-cell variant with
  its own 3×3↔6 Voigt bookkeeping; `BaroSCR`/`BaroSCBZP` — the semi-
  isotropic/scalar combinations. Each carries a barostat conserved quantity
  `ebaro` explicitly seeded from checkpoints.

**Cell as dynamical variable — continuation implications.** A moving cell
adds to the trajectory state: the cell matrix, its velocity (VASP keeps a
lattice-velocity flag; i-PI a piston momentum), the piston's thermostat
state, and the pressure/stress *convention* that drives it. The first pass
established for VASP that the printed pressure, the electronic stress, and
the integrator's driving tensor are three distinct quantities (the MD
reporting helper adds a kinetic contribution for printing without feeding it
back; the variable-cell driver composes kinetic, lattice and constraint
stresses into its own metric-based pressure) [SH, first-pass ions.md]. A
continuation that resumes from a recorded point must recover the *driving*
convention's state, not the printed one.

**Interaction with the moving-cell basis policy (flagged, not resolved).**
The geometry expedition established VASP's effective policy during
cell-changing workflows: plane-wave membership tested against the *initial*
cell, kinetic evaluation in the *current* basis (its §6). A barostat
trajectory changes the cell every step, so over a long MD run the
membership test drifts arbitrarily far from the current basis — and for a
*continued* run, "the initial cell" is whichever recorded point the branch
starts from. What the recorded state must carry for the frozen-membership
policy to be recoverable (the original cell? the membership set itself?) is
a genuine open interaction between the bucket-9 state table (§5) and the
geometry report's representation-identity requirements. It interacts with
forces-stress §2.2's fixed-N_PW Pulay analysis: the stress driving the cell
in a fixed-N_PW branch is the derivative of that policy's functional, not of
the complete-basis energy. Neither question is settled here; both are
recorded in §7.

### 2.4 The sampling question in ab initio workflows: time and space

The design draft's table (`calculation-time.md` §3) distinguishes physical
time, solver iterations, integrator stages and archive entries. What bucket 9
adds: *the ensemble is defined by the state, not the trajectory*. For NVE and
correct thermostats, observables are phase-space averages; a recorded point's
value for reconstruction is its *state*, while its value for statistics is
its *position along a correlated trajectory*. These are different claims with
different storage requirements: statistics need autocorrelation times and
deposition cadence recorded with the sample; reconstruction needs the exact
state fields of §5. The campaign report's sampling-vs-stability program (its
discriminating-calculations table) is the test plan; the forces-stress
report's force-error classes are the input-noise model; neither substitutes
for the other.

## 3. Integrator/thermostat/barostat inventory with continuation state

The table is the deliverable the task names: what state each method must own
for a faithful continuation (the `continue` semantic of
`calculation-history.md`; deliberately thinner resumption is
`initialize_from`). "State" means everything whose omission changes the
subsequent trajectory or the sampled measure.

| Method (family) | Evolution it drives | State that must be owned for continuation | Hazards if dropped |
| --- | --- | --- | --- |
| Velocity Verlet (NVE) | Symplectic split dynamics | R, P, current stage of the kick/drift cycle, forces at current R | Half-step P paired with completed R silently advances the kick twice or not at once (design draft's stage test) |
| Langevin (OBABO/BAOAB) | Stochastic, canonical | + RNG state *including cached Gaussian*, `ethermo` accumulator, splitting name, dt | Cached Gaussian loss shifts every subsequent draw; ethermo loss corrupts the thermostat energy ledger at the seam |
| CSVR (stochastic velocity rescaling) | Canonical kinetic-energy SDE | + τ, N_f bookkeeping, H̃ effective-energy accumulator, RNG state | H̃ drift becomes unusable as a sampling diagnostic across the seam; N_f change (constraints fixed/released) changes the target gamma law |
| Nosé–Hoover chains | Deterministic extended system | + chain positions/momenta (length M), chain masses, inner-correction loop state | Chain reset injects an impulsive thermostat event; conserved quantity jumps |
| GLE | Non-Markovian colored noise | + auxiliary s matrix (ns+1 × 3N), A/C matrices, RNG state | i-PI warns and reinitializes s to the free-particle limit on size mismatch — a *declared* degradation, not a faithful continue |
| Andersen | Poisson collisions | + collision rate, RNG state, (VASP: subsystem thermostat assignments) | Collision stream loss changes the trajectory immediately; subsystem partition must match |
| Berendsen (thermostat or barostat) | First-order relaxation, no ensemble | + relaxation time; declared "equilibration-only" status | Treating its output as production sampling is a scientific error, not a bookkeeping one |
| SCR barostat | Volume SDE, NPT | + V or ε, P_int convention (which momenta fixed), β_T estimate, τ_P, RNG, thermostat state | Momentum-scaling convention change silently switches between the paper's two consistent forms |
| BZP / MTK / RGB flexible cell | Second-order cell dynamics | + cell matrix h, cell velocity/piston momentum, piston mass, piston thermostat/chain, ebaro accumulator, strain-Voigt convention | Piston momentum loss is an impulsive cell event; Voigt ordering loss corrupts anisotropic response |
| SHAKE/RATTLE constrained NVE/NVT | Split dynamics on a manifold | + constraint topology and parameters, constraint positions qprev, Gram factorizations, tolerances, iteration counters | Topology mismatch invalidates multipliers; qprev loss breaks the RATTLE velocity projection |
| Well-tempered metadynamics | History-dependent bias | + full deposited-hill list (centers, widths, heights), hill interval/ω/ΔT, CV definitions, PLUMED's accumulated-acceleration state | Bias is *not* a function of the current configuration; a positions-only restart deposits hills as if the basin were unexplored — a different procedure, not a continuation |
| Umbrella sampling | Static harmonic bias | + CV definitions, restraint centers/force constants, histogram state | Restraint center change is a new procedure (needs its own declared reweighting) |
| NEB / CI-NEB | Path optimization (no physical time) | + all image geometries, per-image energies (tangent input), spring constants (possibly variable), tangent mode, climbing-image designation, optimizer history per image, electronic states | Energies are *inputs to the tangent*, so geometry-only restart recomputes tangents from stale or missing energies; climbing-image designation loss restarts the CI phase |
| Dimer | Min-mode following | + dimer midpoint, axis vector, separation, rotation state, curvature estimates, optimizer history | Axis loss forces a fresh rotation phase (cost) and can land on a different curvature mode (outcome) |
| Replica/temperature exchange (VASP `chain.F` family) | Coupled ensembles | + all replica states, exchange history, acceptance counters, per-replica thermostats | Partial restart breaks the exchange statistics and the pairing |

Three cross-cutting notes: (1) every stochastic row also owns the *draw
sequence* question — i-PI saves the full MT19937 state (624-word array,
position, and the one cached Gaussian variate) per generator stream [FH,
`prng.py`], while VASP's ionic wrapper can reconstruct state from a seed plus
a draw count [SH, first-pass `random.F`], which is only equivalent if the
draw-count accounting covers every consumer — the first pass explicitly left
that account incomplete. (2) The thermostat/barostat energy accumulators
(`ethermo`, `ebaro`, H̃) are small, easy state whose absence shows up exactly
at a restart seam — a natural teeth-test target (T8). (3) The ensemble's
degree-of-freedom count N_f is shared state between thermostat, constraints
and fixed atoms; a continuation that changes constraints changes N_f and
thereby the target distribution of CSVR/NHC without any code noticing unless
the change is declared.

## 4. Constraint and path methods

### 4.1 Constraints: SHAKE/RATTLE and their descendants

- **SHAKE** couples the undetermined-multipliers form of constrained
  Newtonian dynamics to a specific integration scheme, then corrects the
  unconstrained positions by an iterative sequential solve: for each
  constraint in turn, a closed quadratic gives the multiplier, positions are
  corrected immediately, and the next constraint consumes the updated
  positions — exact constraint satisfaction at every step up to a relative
  tolerance on the displacement corrections [FH, shake-1977 §3, §5]. The
  original form works on positions; velocities satisfy constraints only
  indirectly.
- **RATTLE** is the velocity form: two separate multiplier sets, one applied
  during the position update and one after the force step, so that positions
  *and* velocities satisfy the constraints to desired accuracy at each step;
  stated advantages: higher precision at fixed word size, direct velocity
  access for thermostats/barostats, no dependence on earlier history (so
  time-step changes and continuations are clean) [FH, rattle-1983 §I–III,
  Appendix C].
- **Derivatives under constraints.** Constraint forces are multipliers times
  constraint gradients; they project dynamics onto the constraint manifold
  and momenta onto the cotangent space. The geodesic-integrator view
  formalizes this: an "A" step followed by projection onto the manifold and
  cotangent space is geodesic flow on the manifold to O(dt⁴) per step, and
  Langevin splits compose with the projections (g-BAOAB) [FH,
  lm-geodesic-constraints §3–§4; the solvent–solute splitting shows the same
  machinery serving enhanced sampling].
- **Implementation shape, i-PI** [FH, `constrained_dynamics.py`]: a
  `ConstraintSolver` does M-RATTLE-style momentum projection
  (`proj_cotangent`: per-block Gram-matrix Cholesky solves, sparse over
  independent constraint groups) and quasi-Newton position projection
  (`proj_manifold`: iterate Lagrange multipliers against the constraint
  residual until a norm tolerance or `maxit`, *warning* without error on
  exhaustion); the constrained integrators interleave `step_Bc` (kick then
  cotangent projection) with geodesic `step_Ag` sub-steps (drift, manifold
  projection, cotangent projection), with the note that the O piece does not
  commute with the constraint — the thermostat must be applied to projected
  momenta. This file cites exactly Andersen 1983 and the Leimkuhler–Matthews
  2016 paper acquired here.
- **The constrained measure.** Sampling with constraints has a known
  subtlety: the correct configurational measure on the constraint manifold
  carries Jacobian-type corrections, and thermostatting constrained systems
  canonically needs care (the campaign report's "constrained measure"
  required return). Sources in hand establish the machinery
  (cotangent projection, geodesic flow) but *not* the measure correction for
  the general case; the 2019 unified-thermostat literature (referenced in
  this pass's searches only) and the original RATTLE-era ensemble papers
  remain to be worked through. Recorded as open (§7.1). What is established
  now: CSVR's global rescaling automatically preserves rigid constraints
  [FH, velocity-rescaling §II C], which is why it composes safely with
  constrained molecules where Andersen-style per-atom re-draws do not.
- **VASP side** [SH, first-pass ions.md]: constraints live in several
  coordinate systems — selective dynamics zeros components in *fractional*
  coordinates (a skew-cell trap if read as Cartesian masks), internal-
  coordinate constraints (distances/angles/torsions) have clamped
  inverse-cosine arguments and a Gram-matrix rank threshold with retained
  singular directions, a separate helper zeroes rows/columns of the cell
  update for fixed axes, and the empty cell-constraint hook is not the whole
  story. The constraint/integrator interleaving for the stochastic path
  iterates friction *with* a velocity constraint solve under an explicit
  iteration-limit error path. Any reconstruction must declare, per constraint
  kind, which coordinate representation it constrains.

### 4.2 Paths: NEB, CI-NEB, dimer

- **NEB structure.** N+1 images between fixed endpoints; each intermediate
  image feels the sum of the spring force *along* the local tangent and the
  true force *perpendicular* to it (nudging); without the projection, spring
  forces cause corner-cutting on curved paths and true forces cause
  image-sliding toward the minima [FH, jonsson-1998-neb-chapter; neb Eqs.
  2–4]. The band is optimized, not propagated: the 1998 chapter uses a
  projected velocity-Verlet *optimizer* — physical time plays no role, and
  the design draft's "index is not elapsed time" row applies verbatim.
- **The tangent is a discrete estimate, and its continuity is the method's
  numerical heart.** The plain tangent (normalized central difference of
  neighbor displacements) produces kinks when the parallel force is large;
  the improved tangent switches between the forward and backward secants by
  neighbor-energy ordering, and at images that are local extrema of the
  energy uses an energy-weighted average of the two secants — smoothly
  switching between the two possible tangents [FH, neb-improved-tangent
  Eqs. 8–12; i-PI `neb.py` implements both modes, including the weighted
  extrema branch]. The tangent must be re-estimated every iteration; the
  spring force uses image *distances* along the tangent [FH,
  jonsson-1998-neb-chapter Eqs.; i-PI Eq. 12 form].
- **CI-NEB.** After some plain iterations, the highest-energy image's force
  is replaced by the full force with its along-path component *inverted*
  (−∇E + 2∇E·τ̂ τ̂), no spring force on it; it converges to the highest
  saddle between its neighbors at the cost of the regular NEB [FH, neb Eq.
  5]. Variable spring constants concentrate images near the barrier
  (energy-scaled springs, their Eq. 6). The paper's own example shows the
  regular-NEB cubic interpolation underestimating a narrow barrier that
  CI-NEB resolves exactly — the discrete-continuum gap is measurable, not
  anecdotal [FH, neb Fig. 1 discussion].
- **Saddle identification is separate from small force.** The first pass
  already flagged that VASP's dimer early exit can occur before any
  curvature check [SH]. The sources agree: a converged saddle is a minimum
  in 3N−1 directions and a maximum in one; verifying it needs the mode's
  curvature (dimer) or a Hessian index (frequency calculation). Neither NEB
  nor dimer output is "the transition state" until that check passes.
- **Dimer method.** Two images separated by a fixed small distance; the
  dimer is rotated to minimize the energy along the rotation arc —
  equivalent to finding the lowest-curvature mode — using the rotational
  force (net force on one endpoint projected into the rotation plane) and a
  finite-difference curvature from two off-axis energy evaluations; a
  modified-Newton step gives the rotation angle analytically [FH,
  dimer-method §II]. Translation moves the dimer uphill along its axis and
  downhill in the perpendicular plane. Only first derivatives are consumed,
  which is the method's reason to exist in plane-wave DFT [FH, same §I].
- **Metadynamics as a biased-dynamics contract.** The bias is a
  history-dependent potential built from Gaussians deposited along the
  trajectory in CV space; well-tempered metadynamics deposits with height
  decreasing as V(s,t) = ΔT·ln(1 + ωN(s,t)/ΔT), the deposition rate
  V̇ ∝ exp(−V/ΔT)δ(s − s(t)), the limiting CV distribution is P(s,∞) ∝
  exp[−F(s)/(T+ΔT)], and the free-energy estimator is F̃ = (T+ΔT)/ΔT · V
  [FH, well-tempered Eqs. 2–6]. The ΔT→∞ limit recovers ordinary
  metadynamics but is *singular*: the convergence argument does not go
  through it [FH, their §I–II]. The contract: the bias is part of the
  procedure's state; restarting positions alone does not continue the same
  procedure — the campaign report's finding (including PLUMED's explicit
  continuation handling for accumulated acceleration estimates) [SH,
  dynamics-response.md finding 1].
- **PLUMED's interface semantics** [FH, plumed-paper §3.3]: a single
  standard interface called at exactly three points in the MD driver
  (initialization; after each force evaluation; end), passing data through a
  string/pointer channel that both reads engine data and *modifies engine
  variables* (forces). PLUMED owns CV definitions and bias state; it assumes
  the driver gives it the current geometry (and optionally velocities) at
  the scheduled point and applies the returned bias force within the same
  step. A `driver` mode replays the same interface over a stored trajectory
  for post-processing. For our design, the interface boundary is the natural
  specification surface: what crosses it (positions, cell, energies, bias
  force) and when (the three call points) is the whole contract.

## 5. Implementation and reconstruction hazards

Consolidated from this pass; each is a place where a correct-looking
reconstruction silently differs.

- **Stage/ensemble conflation.** A saved (R, P, t) is not a full-step state
  mid-cycle; the half-step staging test in `calculation-time.md` §4 needs
  the method's *stage record* (which operator pieces completed) — the §3
  table's first row generalizes to every family.
- **RNG state is wider than "the seed".** Cached Gaussian variates
  (i-PI stores it explicitly), per-stream state (VASP's wave/ion split),
  draw-count replay assumptions [FH, `prng.py`; SH, first-pass `random.F`].
- **Energy accumulators.** `ethermo`, `ebaro`, H̃: losing them changes the
  thermostat/barostat bookkeeping at the seam; keeping them without
  documenting their convention changes cross-code comparisons.
- **N_f accounting.** Constraints, fixed atoms, center-of-mass removal and
  thermostat bindings all modify the degrees of freedom; the CSVR gamma law
  and NHC target depend on it. i-PI binds thermostats to explicit DOF lists
  with a `fixdof` argument [FH, `thermostats.py` bind signatures]; a
  reconstruction must make the count a consequence of declared state, not a
  global constant.
- **Momentum-scaling conventions in barostats.** Scaled vs unscaled momenta
  give different (each consistent) volume equations [FH, cell-rescaling
  §II A/§II B]; the kinetic pressure term must be computed with the
  convention's momenta. Mixing conventions is exactly the "consistent pieces
  of inconsistent forms" error the campaign flagged.
- **Thermostat/force-engine composition.** The i-PI no-continuity caveat
  [FH, ipi-paper] plus the force driver's state mutations (save/mix/restore;
  operator rebuilds) [SH, first-pass ions.md] mean a force request inside MD
  must carry the electronic initialization policy with it; the sampled
  checkpoint machinery stores generator state, but *which* state belongs to
  a trajectory/replica is ours to define [SH, dynamics-response.md finding 2].
- **Constraint iteration limits are observable behavior.** i-PI warns and
  continues on Newton exhaustion; VASP's stochastic path errors on its
  iteration limit while the legacy integrator proceeds silently after
  eleven corrections [FH/SH]. Both are part of the method's contract and
  must be reproduced or explicitly superseded — a tolerance/limit with
  different continuation semantics is a different integrator.
- **Tangent/spring coupling in NEB.** Energies feed tangents; geometries
  feed distances; spring constants may be variable; the climbing image
  changes the force definition for one image. A restart file that carries
  geometries without energies cannot reproduce the tangent estimate [FH,
  `neb.py` data flow].
- **Bias histories are procedure identity.** Two metadynamics runs meeting
  at the same configuration with different hill lists are different
  procedures; an append-only history that branches must keep the bias state
  on the branch that produced it (INERTIA's hysteresis/numerical-history
  boundary, instantiated).
- **Wrapping and displacement bounds.** VASP's position update wraps by at
  most one cell per component [SH, first-pass `stepver.F` observation]; NEB
  image distances and tangent vectors inherit whatever unwrapped
  representation the caller holds — periodic-image conventions are part of
  the path's state (first pass flagged coincident-image and skew-cell image
  choices as open; still open here).
- **Ensemble-equivalent ≠ state-equivalent.** The narrow persistence
  commitment makes "recover the recorded state" the requirement; whether the
  recorded state suffices for a *particular* continuation is per-method
  (§3's last column) and must be reported as such, not certified generically.

## 6. Proposed discriminating tests (with red demonstrations)

Executable-check proposals only; none implemented. Each names the claim and
a red demonstration that fails for a real violation, per the teeth-test
standard. T2, T8 pair directly with `calculation-time.md` §4's and
`verification.md` §2's proposed tests.

1. **T1 — Thermostat distribution oracle.** Claim: an NVT implementation
   samples its declared measure. Instrument: harmonic oscillator and a
   two-basin potential; compare configurational and kinetic distributions
   against the analytic anchors (canonical gamma law for K; Langevin
   Table I's exact ⟨q²⟩ per scheme). Red: a BAOAB implementation whose
   ⟨q²⟩ disagrees beyond sampling error at any δt below the stability
   threshold; a BBK-style scheme whose friction-dependent ⟨p²⟩ error is
   misreported as a timestep issue. Catches: wrong noise coefficient, wrong
   splitting order, thermostat applied at the wrong stage.
2. **T2 — Half-step staging and resume.** Claim: checkpoints identify
   integrator stages; resuming completes the remaining pieces. Red: a
   synthetic 1D problem with analytic force, saved mid-cycle and resumed —
   a skipped or duplicated kick shows as an O(dt·ΔF) energy discontinuity
   far above the shadow-Hamiltonian O(dt²) drift; compare against an
   uninterrupted run *and* an independently derived reference trajectory.
3. **T3 — H̃ conservation as a sampling diagnostic.** Claim: CSVR's
   effective energy is conserved for accurate dt and drifts for inaccurate
   dt (the paper's Fig. 1 pattern). Red: an implementation that "fixes" a
   drifting H̃ by velocity rescaling — the drift moves but the kinetic-energy
   fluctuation test (T1's gamma law) fails; and an H̃ ledger that does not
   survive restart.
4. **T4 — NHC ergodicity edge cases.** Claim: NHC's canonical sampling is
   conditional; edge cases exist and are detectable. Red: a validation that
   passes NHC on ⟨K⟩ alone for a single stiff oscillator (average right,
   velocity distribution wrong — the 1992 paper's own demonstration);
   a correct implementation's test suite includes the M-dependence of the
   free-particle distribution.
5. **T5 — Constraint drift and projection bounds.** Claim: position
   constraints hold to tolerance; velocities stay in the cotangent space;
   iteration exhaustion is observable. Red: a SHAKE-only position solve
   whose bond lengths satisfy tolerance while velocity components along
   constraint gradients accumulate energy (the failure RATTLE exists to
   prevent); a `maxit` exhaustion treated as success; thermostat noise
   injected into unprojected momenta (the O-does-not-commute error).
6. **T6 — NEB tangent continuity and saddle index.** Claim: the improved
   tangent removes kinks under large parallel forces; CI-NEB converges to
   the saddle; saddle identity is verified by curvature. Red: a
   narrow-barrier analytic surface where regular-NEB interpolation
   underestimates the barrier (the paper's Fig. 1 pattern) while CI-NEB
   nails it; a "converged" image with small force but wrong Hessian index
   accepted as the transition state; a geometry-only restart whose tangent
   estimates differ from the uninterrupted run.
7. **T7 — Metadynamics restart equivalence.** Claim: continuing with the
   recorded bias state reproduces the uninterrupted procedure (within
   generator state); a positions-only restart is a different procedure and
   must be labeled as one. Red: split a well-tempered run at a deposition
   boundary — the bias-faithful branch deposits hills whose heights match
   the uninterrupted run, the bias-reset branch deposits at full initial
   height and its F̃ estimate jumps. The red demonstration is the *test
   harness* detecting the difference, not requiring the two runs to agree.
8. **T8 — Trajectory continuation from recorded state.** Claim: `continue`
   from a recorded point resumes with §3's state row for the active method;
   `initialize_from` with selected quantities is distinguishable. Red: a
   Langevin run split and resumed with the cached-Gaussian state dropped or
   `ethermo` zeroed produces a seam artifact in the thermostat energy
   history; the native resume must fail loudly on a missing payload (the
   history design's missing-history rule), not silently reinitialize.
9. **T9 — Barostat ensemble measure.** Claim: production barostats sample
   NPT volume fluctuations. Red: on a model system with an analytic
   compressibility, a Berendsen-style first-order update without noise
   passes energy and mean-volume checks but its volume-fluctuation variance
   is wrong; SCR with the noise term matches. Also: mixing the
   scaled/unscaled-momentum kinetic contributions produces a detectably
   wrong fluctuation ratio.
10. **T10 — Driving-stress vs printed pressure.** Claim: the cell evolves
    under the integrator's driving tensor, not the reported scalar. Red: a
    model problem where the printed pressure (with its reporting-only
    kinetic addition) is fed back into the volume equation and the volume
    trajectory diverges from the one driven by the composed tensor — the
    first pass's three-distinct-quantities finding made executable.
11. **T11 — Force-noise composition.** Claim: an SCF force error floor
    enters the trajectory as declared. Red: add a synthetic force bias/noise
    of controlled magnitude to an analytic-force trajectory; the H̃/ethermo
    ledgers and the sampled distributions must respond in a way the
    associated-density reasoning predicts; a thermostat whose sampling is
    insensitive to a systematic force bias is mis-implemented (the bias is
    part of the Hamiltonian it samples).

## 7. Open questions with return triggers

1. **The constrained configurational measure.** The general measure
   correction for canonically-sampled constrained systems (and its
   interaction with thermostats) is not established from the sources in
   hand. Trigger: any constrained-MD implementation tranche; or acquiring
   the ensemble-constrained-dynamics literature (Ryckaert–Ciccotti 1983
   Andersen-with-constraints line; the 2019 unified-thermostat paper
   surfaced in searches).
2. **Originals still blocked: Parrinello–Rahman (1980/81), Nosé (1984),
   Hoover (1985), Martyna–Tobias–Klein (1994), Andersen 1980.** The
   flexible-cell story above rests on secondary statements and i-PI's
   implementation. Trigger: library/publisher access or the barostat design
   tranche (the MTK finite-dt propagators in `barostats.py` are a partial
   anchor).
3. **Moving-cell basis policy × barostat restart** (§2.3): which cell
   defines plane-wave membership at a continued branch under the
   frozen-membership policy, and what the recorded state must carry.
   Trigger: the ions/motion implementation tranche; joint with the geometry
   report's open question on `at_geometry`/`change_basis` policies.
4. **Fixed-N_PW Pulay stress under MD.** The stress driving a flexible cell
   is the derivative of the fixed-N_PW functional (forces-stress §2.2); its
   systematic volume bias under long MD is recorded as folklore in the wiki
   pages but not quantified here. Trigger: first NPT implementation;
   compare with forces-stress test 3.
5. **Time-correlation accuracy under stochastic thermostats.** T1 covers
   configurational measures; physical diffusion/vibrational spectra under
   CSVR/GLE need their own discriminating design (the sources rank schemes
   for dynamics qualitatively: velocity-rescaling's "performance largely
   independent of τ" claim, Langevin's friction/diffusion trade-off). No
   quantified ab initio anchor in hand. Trigger: any MD property workflow.
6. **i-PI force-request semantics for our socket/force-provider design.**
   The `ForceRequest` queue, batched evaluation and message consolidation
   (batch_size > 1 requiring consolidation) were located but not traced
   [FH, `forcefields.py` class structure only]. Trigger: the force-provider
   interface design; joint with the execution/compatibility report's
   protocol extraction.
7. **PLUMED restart file semantics at source level.** The campaign report's
   pinned-source reading is integrated second-hand [SH]; the exact fields
   (hills file, accumulated acceleration) need a first-hand trace before
   any compatibility adapter. Trigger: bucket-9 adapter design.
8. **Replica-exchange state.** VASP's temperature-exchange body was read
   only in fragments in the first pass [SH]; exchange acceptance, velocity
   rescaling and per-replica thermostat state as a coupled continuation
   problem is open. Trigger: any enhanced-sampling or replica tranche.
9. **Umbrella/WHAM/MBAR machinery** — only the bias contract is covered
   here; the free-energy reconstruction estimators and their error
   analysis are unexamined. Trigger: free-energy workflow design.
10. **VASP-side deep pass.** `dynconstr.F` remains mostly unread (first
    pass: 6,373 lines, driver fragments and one stochastic path only);
    `npt_dynamics.F` extended-system equations, `chain.F` setup and cell
    coupling, `dimer_heyden.F` full rotation/recovery, and the
    metadynamics fictitious-variable paths are unread. Trigger: the
    source-side bucket-9 pass when designing our motion engine; it will
    settle VASP's exact thermostat splittings, constraint solves and
    restart serialization by observation.

## 8. Acquisition record

Acquired this pass into `papers/exvasperated/dynamics-response/` (PDF plus
local text extraction where noted). SHA-256 in full, byte counts as recorded
by the filesystem. All are study copies under their own terms; none is
approved for incorporation; the scanned legacy copies carry the publishers'
copyright notices.

| Slug | Source | URL | SHA-256 | Bytes | License/access |
| --- | --- | --- | --- | --- | --- |
| dimer-method | Henkelman, Jónsson, JCP 111, 7010 (1999), author-hosted | https://henkelmanlab.org/pubs/henkelman99_7010.pdf | 81141a763fdb093225a8f89a03d6659dac86a6297b92c34b92177624ae3b8436 | 862,385 | AIP-copyright scan on the author's lab site; study copy |
| neb-improved-tangent | Henkelman, Jónsson, JCP 113, 9978 (2000), author-hosted | https://henkelmanlab.org/pubs/henkelman00_9978.pdf | aaaf11605d2293f1d2a4b15d2ad67139bb0ad8065e81a769204ff65d75390244 | 403,733 | same |
| jonsson-1998-neb-chapter | Jónsson, Mills, Jacobsen, World Scientific chapter (1998), author-hosted | https://henkelmanlab.org/pubs/jonsson98_385.pdf | 7bebfec839b76a07e2b511498e61c35205ef1a3ce221aeda85c92fa811ffabd9 | 335,505 | same |
| nose-hoover-chains | Martyna, Klein, Tuckerman, JCP 97, 2635 (1992), course-hosted scan | https://www2.stat.duke.edu/~scs/Projects/REMD/NoseHooverChains1992.pdf | e1606e2ef9bbb270d365430f3f4f75725311e03a83a801b5bc47fe19bb63d373 | 1,040,843 | AIP-copyright scan on a university course page; study copy |
| shake-1977 | Ryckaert, Ciccotti, Berendsen, J. Comput. Phys. 23, 327 (1977), course-hosted scan | http://www2.stat.duke.edu/~scs/Courses/Stat376/Papers/Constraints/Shake1977.pdf | 2a24df1012bf2b64ddb0cb45c0db3fc5e68092fa1219401db8fd5639c0b85f79 | 821,039 | same |
| rattle-1983 | Andersen, J. Comput. Phys. 52, 24 (1983), forum-hosted scan | https://matsci.org/uploads/short-url/nKcViXGFFSVgEDvCfYhFnR0C2kS.pdf | f23ee145ad7c126f35c4752c020b1f437e24a7627a68ee7af70ee2e6e19c7dcc | 627,713 | same; provenance weaker (forum mirror), noted honestly |
| lm-geodesic-constraints | Leimkuhler, Matthews, Proc. R. Soc. A 472, 20160138 (2016), author-hosted | https://webhomes.maths.ed.ac.uk/~bleimkuh/papers/paper-078.pdf | ab15d3768a6f16bea708b4ca0a797854bbec5ee29c53af13fc4776088866860b | 845,412 | RSPA open-access article; author's own copy |
| gle-pimd | Ceriotti, Parrinello, Markland, Manolopoulos, JCP 133, 124104 (2010) | https://arxiv.org/pdf/1009.1045 | 4d1c5efd4d581d6bc70e7611a07bfb5d5338841e5e8934f284dfa520bb04402f | 818,765 | arXiv non-exclusive distribution license |
| gle-a-la-carte | Ceriotti, Bussi, Parrinello, arXiv:1204.0822 (2012) | https://arxiv.org/pdf/1204.0822 | 5780e6eb2825842994bf9f953a9c84fa4bc4f869b0bec9d419619f694ab1616a | 413,182 | arXiv non-exclusive distribution license |

Attempted and blocked this pass (recorded, not bypassed):

- Laio, Parrinello, "Escaping free-energy minima", PNAS 99, 12562 (2002),
  DOI 10.1073/pnas.202427399 — publisher serves a Cloudflare challenge page
  to non-browser fetches; an alternate institutional mirror returned an HTML
  error page. The well-tempered paper (held) plus the PLUMED paper carry the
  needed metadynamics content for this pass.
- Laio, Gervasio, "Metadynamics: a method to simulate rare events…", Chem.
  Soc. Rev. (2008) — no open full text located in this pass's searches (an
  arXiv ID guess returned an unrelated paper and was discarded).

Not attempted after confirming the access pattern (same publishers/era as
the verified paywalls; recorded by analogy, not silently assumed
available): Nosé, JCP 81, 511 (1984); Hoover, Phys. Rev. A 31, 1695 (1985);
Parrinello–Rahman, "Polymorphic transitions in single crystals…", J. Appl.
Phys. 52, 7182 (1981); Andersen's 1980 constant-pressure paper, JCP 76,
2530 (1980); Martyna, Tobias, Klein, JCP 101, 4177 (1994); Brünger–Brooks–
Karplus (BBK), PNAS 79, 2714 (1984). Volume/year pairings for the
Parrinello–Rahman corpus vary across secondary sources, so this report
quotes that corpus only second-hand — flagged rather than asserted.

No quarantined material, dataset or fixture entered the repository; the i-PI
tree was extracted only into the session temp directory. Public tokens
(MDALGO, POTIM, SMASS and friends) are documented on the VASP wiki and were
used only as interface names.

## 9. Honest limits

- No VASP execution, no reference-code execution, no numerical experiment of
  any kind ran; every quantitative behavioral claim is quoted to its source's
  own derivations/figures (e.g. the Langevin Table I analytic results, the
  CSVR paper's fluctuation plots), not reproduced.
- The VASP-side picture rests on the first pass's bounded reads plus one
  dispatch-level confirmation this pass; the thermostat splittings'
  actual discrete equations in `dynconstr.F`, the NPT extended-system
  integration, and the serialization of thermostat/barostat/bias state are
  unread (§7.10). Claims about what VASP records for continuation are
  correspondingly open.
- The RATTLE PDF's provenance (a forum mirror) is weaker than the rest of
  the collection; the text matches the published abstract and pagination,
  and the file carries the journal's own notice, but it is not an
  author/publisher-hosted copy.
- The constrained-measure question (§7.1) is explicitly not closed: sources
  in hand establish the projection machinery, not the measure. No
  statement in this report should be read as sampling-theoretic approval of
  a constrained thermostat design.
- The i-PI and PLUMED implementation reads were structural, not line-complete;
  batched socket semantics, message consolidation and PLUMED's restart
  fields remain second-hand or untouched (§7.6–§7.7).
- The physics claims concern the mathematical structure and documented
  behavior of the methods; whether any particular trajectory or path search
  found the state a researcher wants remains, per the governing warnings,
  the researcher's declared question — a converged NEB band, a stable
  thermostat and a conserved H̃ establish agreement with the declared
  procedure, not physical truth.

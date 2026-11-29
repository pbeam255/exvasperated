# Focused subsystem expeditions

Bead epic `exv-8lk`. Each report is a focused deep expedition and scientific
re-grounding for one subsystem before its detailed design. Every report is a
partial pass by design: open questions carry explicit return triggers, and
re-grounding is iterative. Acquisition records cite URL, provenance, SHA-256,
bytes and license; access blocks are recorded, never bypassed.

## Delivered

| Report | Bead | Bucket | Headline |
| --- | --- | --- | --- |
| [geometry-symmetry.md](geometry-symmetry.md) | `exv-8lk.2` | 2 | Reciprocal conventions across 3 implementations; spinor/double-group math; MSG deep-read; tolerance discontinuities; moving-cell policies |
| [atomic-data-paw.md](atomic-data-paw.md) | `exv-8lk.3` | 3 | PAW re-derivation; 2010/2019 corrections; dataset-consumer contract; potpaw non-redistributable; ATOMPAW quarantined |
| [xc-spin-orbital.md](xc-spin-orbital.md) | `exv-8lk.5` | 5 | Noncollinear XC taxonomy judged against exact gradient expansion; Libxc noncollinear absent through 7.1.2; errata chains |
| [electrostatics-boundaries.md](electrostatics-boundaries.md) | `exv-8lk.4` | 4 | Ewald assembly proved η-invariant; scope map; boundary regimes; charged-cell/field families |
| [stationary-electronic.md](stationary-electronic.md) | `exv-8lk.7` | 7 | SCF fixed-point/unified-mixer mathematics; two-residual structure; smearing non-monotonicity and non-unique μ; branch/continuation semantics |
| [forces-stress.md](forces-stress.md) | `exv-8lk.8` | 8 | HF/Pulay inventory with fixed-N_PW basis policy; NM stress second-hand with ABINIT erratum + citation fix; nine consistency classes; FD/AD oracle analysis; RPA/MP2 forces separate class |
| [execution-compatibility.md](execution-compatibility.md) | `exv-8lk.16` | 1 | Consumer inventory with documented-vs-folklore boundary (WAVECAR byte layout non-public); design-claims-vs-reality findings; HDF5 parallel/thread-safe exclusivity; cuda-oxide evidence structured for exv-x34 |
| [numerical-primitives.md](numerical-primitives.md) | `exv-8lk.1` | 1 | Full FFT normalization-chain algebra (three factors never to substitute); Ô as solver metric with failure-semantics divergence; QE's live two-stage μ protocol as independent counterexample; 10 tests (T1–T10) and 7 library-case sketches (NP-1…NP-7) for exv-9lz |
| [motion-sampling.md](motion-sampling.md) | `exv-8lk.9` | 9 | Integrator/thermostat/barostat math with per-scheme guarantees; the continuation-state table mapping every method's owned state onto the history design; NEB tangent-energies and metadynamics hill-list as state |
| [nonlocal-exchange-dispersion.md](nonlocal-exchange-dispersion.md) | `exv-8lk.6` | 6 | EXX k-sampling taxonomy with per-code conventions; four-number Fock mixing record (HSE erratum two-omega structure); PAW erfc non-separability vs Yukawa; dispersion composition contract; dftd4 license corrected to LGPL-3.0-or-later |
| [phonons-eph-transport.md](phonons-eph-transport.md) | `exv-8lk.11` | 11 | 2019 e-ph BTE erratum fully transcribed with downstream bindings; correction families with regimes and errata; transport ladder (RTA/iterative/LBTE/Wigner); zero-scattering and instability limits incl. the phono3py silent-repair hazard; phonopy/phono3py contracts |
| [response-spectroscopy.md](response-spectroscopy.md) | `exv-8lk.10` | 10 | DFPT structure and metallic/generalized-overlap extension verified across 3 implementations; PAW response reconstruction (SCF vs Pulay augmentation pair); polarization/finite-field first-hand; GIPAW in full; the response-composition handshake with explicit field lists |
| [screening-correlation.md](screening-correlation.md) | `exv-8lk.13` | 13 | Screening chain with seven frequency families and the W-vs-Σ asymmetry; cRPA trilemma and spectral method; QP root policies pinned in code as teeth targets; BSE four-route comparison; 10 tests with red designs |
| [localized-embedding.md](localized-embedding.md) | `exv-8lk.12` | 12 | Spread-functional mathematics with the gauge/minimum landscape; disentanglement and frozen-window algebra; interpolation through analytic second derivatives; populations as declared models with PAW reconstruction; DMET Schmidt bath; 13 tests |
| [electronic-time-evolution.md](electronic-time-evolution.md) | `exv-8lk.14` | 14 | The two-histories question (XC memory makes TDKS a DDE); propagator families with invariants; VASP's TD machinery identified as BSE-amplitude propagation with no persisted history — coherent TDKS propagation is a capability gap; 14-row continuation-state table |
| [learned-models.md](learned-models.md) | `exv-8lk.15` | 15 | Descriptor algebra unified via the design-space paper; cutoff smoothness per family with the cosine Hessian-discontinuity property; uncertainty calibration with three convergent studies; learned-provider continuation row; per-model licensing table |

## Cross-report integration notes

- The geometry report defers noncollinear XC conventions to bucket 5; the XC
  report resolves them (its §4). The XC report's dataset-side SOC content
  returns to bucket 3 (trigger recorded in both).
- The PAW report's compensation multipole condition and sphere-boundary
  behavior are consumed by the electrostatics report (§3.3); the electrostatics
  report's cutoff-factor strain derivative and α(ε) hazard feed the
  forces/stress expedition (`exv-8lk.8`).
- XC-domain guard (negative density undefined; silent zero is a defect) is a
  shared consumer rule from the PAW 2019 finding, restated as XC report test
  material.

## In flight

None.

## Remaining

None. All 16 expeditions under `exv-8lk` are delivered; re-grounding is
iterative — each report's open questions carry return triggers, and the
design draft (0.3, pending a 0.4 revision absorbing the last six reports)
is the continuing target.

## Cross-report errata propagated

- The forces/stress expedition corrected the citation "PRB 32 pair (3792,
  3806)": only PRB 32, 3792 (1985) is the Nielsen–Martin companion; PRB 32,
  3806 is Shum et al. Corrected in the geometry report's acquisition record
  (this README's earlier "pair" phrasing likewise superseded).
- The response expedition adds a third element to the NM stress corpus:
  PRB 32, **3780** (1985), per the acquired Resta–Vanderbilt chapter's
  reference list. Resta's RMP is 66, 899.

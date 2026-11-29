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

- `exv-8lk.8` forces, stress and derivatives → `forces-stress.md` (expected)

## Remaining

`exv-8lk.1` numerics, `.6` nonlocal exchange/dispersion, `.9` motion/sampling,
`.10` response/spectroscopy, `.11` phonons/e-ph/transport, `.12` localized/embedding,
`.13` screening/correlation/excitations, `.14` time evolution, `.15` learned models,
`.16` execution/compatibility interfaces.

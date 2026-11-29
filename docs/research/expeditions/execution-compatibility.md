# Execution and compatibility interfaces

Focused deep expedition for bead `exv-8lk.16` (child of `exv-8lk`), 2026-11-29.
Research only: no engine code, no executed experiments, no detailed design. This
report tests the design draft's own claims about downstream consumers, formats,
restart history, units, external callbacks and the CPU/NVIDIA toolchain against
what real consumers, public format documentation and upstream projects actually
require. cuda-oxide evaluation on its merits remains bead `exv-x34`; this report
only assembles evidence. Backend experiments were not run.

Reading record, in order: `INERTIA.md` (execution targets, quarantine boundary,
focused-expedition mandate); the full design draft —
[README](../../design/README.md),
[interfaces-and-compatibility](../../design/interfaces-and-compatibility.md),
[execution](../../design/execution.md),
[core-structure](../../design/core-structure.md),
[results-and-continuation](../../design/results-and-continuation.md),
[calculation-history](../../design/calculation-history.md);
[reference-campaign/computation.md](../reference-campaign/computation.md);
[first-pass/io.md](../first-pass/io.md) and
[first-pass/execution.md](../first-pass/execution.md);
[core-design-study.md](../core-design-study.md);
[geometry-symmetry.md](geometry-symmetry.md) §7 conventions table. Quarantined
trees inspected in a temp workspace: cuda-oxide archive, py4vasp archive,
i-PI snapshot, and the acquisitions listed in the acquisition record below. No
VASP source text is reproduced; publicly documented interface names and format
tokens appear with their public documentation cited.

## 1. Consumer inventory and the documented-vs-folklore boundary

The working definition: a **documented surface** is one an independent
implementer could write against using public documentation alone. Everything
else is **folklore** — behavior that exists only because specific consumer
programs happen to parse specific producer output, and which we can only
establish by reading those consumers and probing an oracle.

### The consumers, and what each actually reads

| Consumer | Version/terms | Reads | How |
| --- | --- | --- | --- |
| ASE `Vasp` calculator | 3.30.0, LGPL-2.1-or-later | `OUTCAR`, `CONTCAR`, `vasprun.xml` (all three required to exist, else `ReadError`), plus `INCAR`, `KPOINTS`/`KPOINTS_OPT`, `POTCAR` | `vasprun.xml` for results; OUTCAR text scraping for Fermi level (`'E-fermi'` substring, last match wins), spin polarization, version string, band count, LDAU flags; atom order via its own `ase-sort.dat` sidecar and a `resort` list applied to XML forces |
| py4vasp | pinned `35a29126`, Apache-2.0 | `vaspout.h5` (default) and `vaspwave.h5` | HDF5 datasets mapped by a schema module (`_raw/schema.py`); each quantity carries a required in-file VASP version (major/minor/patch datasets); a file without version datasets is treated as outdated and optional quantities degrade to absent, required ones error |
| aiida-vasp (AiiDA plugin) | 5.1.0, MIT | `INCAR`, `KPOINTS`, `POSCAR`, `POTCAR`, `OUTCAR`, `vasprun.xml`, `CHGCAR`, `DOSCAR`, `EIGENVAL`, job-stream text | OUTCAR parsing is a whitespace-sensitive substring state machine: `'TOTAL-FORCE (eV/Angst)'`, `'NIONS'`, `'VTST: version'`, `'NEB: Tangent'`, `'energy(sigma->0)'`, `'free  energy   TOTEN'`, `'direct lattice vectors'`, `'FORCES: max atom'`, and more |
| pymatgen | 2026.10.24 sdist, MIT | (structure/entries portions verified; the sdist acquired contains no `io/vasp` subpackage — acquisition partial, see §9) | known in the community as the main `vasprun.xml`/`CHGCAR`/`WAVECAR` reader, but its VASP IO was not re-verified here |
| AiiDA core | 2.9.4, MIT | nothing VASP-specific | process/store/provenance model; VASP specifics live entirely in the plugin |
| i-PI (external force protocol) | snapshot 2026-11-29, dual GPL/MIT | n/a (protocol peer) | 12-byte space-padded uppercase header tokens (`STATUS`, `POSDATA`, `GETFORCE`, `FORCEREADY`, `INIT`, `NEEDINIT`, `HAVEDATA`, `READY`, `EXIT`); `POSDATA` payload is cell then inverse cell then atom count then positions, all `float64`/`int32`; force reply is potential, force array, virial, free-form extra. Client state is a status bitmask; timeouts mutate a module-global timeout value |
| VESTA / Jmol / OVITO | not acquired | POSCAR | cited by the POSCAR wiki page as the visualization consumers |

### Where the documented surface ends

The wiki pages (GFDL-1.2; captured snapshots in
`quarantine/references/computation/wiki-format-pages/`) document, with real
content:

- **POSCAR/CONTCAR**: comment line; universal scaling factor (negative means
  target volume); Direct vs Cartesian interpretation; species order must match
  `POTCAR`; optional velocity block; CONTCAR's predictor-corrector block for
  MD; a documented position-rebase dependence on `MDALGO` ("for historical
  reasons") and a documented crash when switching ensembles without deleting
  the predictor-corrector block.
- **CHGCAR**: full block layout for spin-polarized and noncollinear cases;
  Fortran nested-loop grid ordering (NX fastest); normalization
  (`data/V_cell`, values in 1/Å³ *not* e/Å³, with the potential-in-eV rationale
  spelled out); augmentation occupancies only up to `LMAXMIX`, with a documented
  restart information-loss warning; pointer to the restart cheat sheet.
- **CHG**: cadence `MOD(NSTEP,10)==1`, fewer digits, no one-center occupancies;
  explicitly not read back.
- **STOPCAR**: `LSTOP` stops at the next ionic step; `LABORT` stops at the next
  electronic step, with the documented consequence that `WAVECAR`/`CHGCAR` may
  then hold unconverged results.
- **ISTART**: full semantics of 0/1/2/3, the documented automatic fallback to
  `ISTART=0` when `WAVECAR` is missing or inconsistent, the basis policy
  difference between constant-cutoff and constant-basis restarts (Pulay stress
  rationale), and `TMPCAR` for `ISTART=3`.
- **vasprun.xml**: the four XML primitives (`<i>`, `<v>`, `<varray>`,
  `<array>`/`<set>`/`<r>`), the `<modeling>` layout skeleton, per-method blocks
  documented on their tags, and the statement that `vaspout.h5` is preferred
  for large data.
- **Restart cheat sheet**: which restart files exist (`WAVECAR`, `CHGCAR`,
  `TAUCAR`, `POT`), the restart-files vs analysis-output distinction, the
  `LH5`/`LCHARGH5` switches and the `vaspwave.h5` group names `/wave`,
  `/charge`, `/kinetic_energy_density`, `/potential`.

The wiki does **not** document:

- **WAVECAR's byte layout.** The page lists logical contents (`NBAND`,
  `ENCUTI`, `AX`, `CELEN`, `FERWE`, `CPTWFP`) and nothing else: no record
  structure, record-length discovery, precision variants, or Γ-point variant
  pinning. Every WAVECAR reader/writer in existence encodes folklore. The
  first-pass io study independently found, in 6.5.1 source, record-length
  discovery, several precision/record variants, a compile-time coefficient
  precision choice, and header-disagreement fallbacks — none of which is
  publicly documented.
- **OUTCAR's text grammar.** The page describes content categories, not lines.
  The de facto grammar is whatever ASE, aiida-vasp and a handful of other
  programs match, down to specific double spaces.
- **OSZICAR/DOSCAR/EIGENVAL/IBZKPT/PCDAT**: wiki pages exist but are thin
  (captured; e.g. XDATCAR's page is one sentence about `NBLOCK` cadence).
- **The HDF5 output schemas** (`vaspout.h5`, `vaspwave.h5`): no public dataset
  dictionary from the vendor. The operative public reference is py4vasp's
  schema code (Apache-2.0), which maps quantities to dataset paths and encodes
  version requirements. That code is the best available format documentation —
  and it is a consumer's view.

**Compatibility risk register** (consumers as de facto format law): our
compatibility writers must (a) create all three of ASE's required files even
when the data originates elsewhere; (b) reproduce whitespace-sensitive text
patterns such as `'free  energy   TOTEN'` exactly; (c) honor atom-order resort
conventions including ASE's `ase-sort.dat` sidecar; (d) write in-file version
datasets or py4vasp will report quantities unavailable; (e) match the POSCAR
species-order/POTCAR contract. Each of these is a concrete, testable consumer
contract — see §7. Any consumer depending on a proprietary string we cannot
support is a recorded gap, not a silently claimed workflow (the
[interfaces draft](../../design/interfaces-and-compatibility.md) §3 already
states this rule; the inventory above is the concrete list to test against).

## 2. Format-by-format public-definition status

| Format token | Public definition | Byte-level spec | De facto contract holders |
| --- | --- | --- | --- |
| POSCAR / CONTCAR | vasp.at wiki (POSCAR page; GFDL-1.2) | text format; adequately documented incl. scaling and MD trailer | ASE, pymatgen, VESTA/OVITO, aiida-vasp |
| OUTCAR | wiki page: content categories only | none | ASE (`E-fermi`, version, spin, NBANDS, LDAU), aiida-vasp (force/stress/energy patterns) |
| vasprun.xml | wiki page: four primitives + layout skeleton | XML schema documented structurally, not by DTD/XSD | ASE, pymatgen, aiida-vasp |
| vaspout.h5 / vaspwave.h5 | no vendor dataset dictionary; cheat sheet names top-level groups | none | py4vasp `schema.py` (the operative public reference) |
| WAVECAR | wiki page: logical contents only | none (record layout, precision, Γ-variant all folklore) | pymatgen-class readers; 6.5.1 source (quarantined, not citable as public doc) |
| CHGCAR / CHG | wiki page: genuinely thorough (ordering, units, augmentation, spin blocks) | text; documented well enough to write independently | ASE test fixtures, aiida-vasp, visualization tools |
| XDATCAR | one-sentence wiki page | none | MD trajectory consumers |
| STOPCAR | wiki page: `LSTOP`/`LABORT` semantics | text; sufficient | job scripts, schedulers |
| DOSCAR / EIGENVAL / OSZICAR / IBZKPT / PCDAT | thin wiki pages | none | postprocessing tools |
| i-PI socket protocol | no formal public spec document; protocol tokens and structure are public in the GPL/MIT source and the i-PI papers | header/payload layout visible in source (12-byte headers, float64 payloads) | i-PI drivers (f90, C, Python), VASP's plugin interface |

What our own native format must document to be consumable "at the same level or
better": everything the CHGCAR page documents (ordering, units, normalization,
content gating), everything the restart cheat sheet documents (which file
carries which state, and what is *not* saved), plus what VASP never documented
publicly: a byte-level array layout, checksums, schema versioning, and explicit
absence. The [inspection-view contract](../../design/results-and-continuation.md)
in results §5 — named quantities, units, conventions, stage, schema versions,
explicit absence — is the right candidate surface, and py4vasp's in-file
version gating shows consumers do check versions per quantity. The one thing
the inspection-view contract should learn from py4vasp: version/absence
checking must be resolvable **from the file itself**, not only from sidecar
metadata, because a consumer holding only the file must be able to decide what
it can read.

## 3. Design claims versus reality

### 3.1 Confirmed, with sharpening

- **Restart files vs analysis output.**
  [results-and-continuation §3](../../design/results-and-continuation.md) says
  VASP's public docs describe electronic continuation through WAVECAR/CHGCAR,
  structural state in CONTCAR, stopping through STOPCAR, and that these do not
  establish a universal replay guarantee. The cheat sheet confirms this and
  makes the same distinction the design makes in
  [calculation-history §1](../../design/calculation-history.md): restart files
  store reusable state; analysis output stores derived/reduced quantities and
  is not read back. Public VASP documentation and the design draft agree on the
  saved-state/observation split. The design can cite the cheat sheet as the
  public precedent.
- **Restart is adaptation with possible fallback.** The first-pass io study
  derived three continuation outcomes from source (accepted state, transformed
  state, changed initialization request). The public ISTART page confirms all
  three *in public documentation*: missing/inconsistent WAVECAR reverts to
  ISTART=0 (changed initialization); constant-basis vs constant-cutoff restarts
  redefine the plane-wave set (transformation); ISTART=2 with unchanged cell
  equals ISTART=1 (accepted state). The
  [interfaces draft §3](../../design/interfaces-and-compatibility.md) proposal
  to implement documented fallbacks only in the compatibility profile, visible
  in effective settings, is thus not speculation — the fallbacks are public
  documented behavior that a profile can legitimately reproduce and expose.
- **CONTCAR does not carry the whole MD state.** results §3 warns that CONTCAR
  is written each ionic step but restart files are not refreshed at the same
  cadence, and that restart is more than positions. The CONTCAR page makes the
  MD state explicit: structure + velocities + predictor-corrector coordinates,
  with the MDALGO rebase caveat and the ensemble-switch crash warning. A
  compatibility export that carries only positions silently drops restart
  capability — exactly the "exported restart files may carry less history;
  document that specific limit" case in
  [calculation-history §6](../../design/calculation-history.md).
- **Sole writer.** results §2's rule that the run's output owner writes
  `progress.jsonl`, `run-summary.json` and files under a single-writer
  protocol is consistent with the first-pass io finding that VASP's own HDF5
  layer gates output creation on write ownership, and with HDF5's parallel
  etiquette that all metadata-modifying operations are collective and must run
  in matching order on all ranks (captured `hdf5-collective-calls.html`).
- **SWMR caution.** results §2 treats SWMR as an optional mode that does not
  implement a multi-file checkpoint transaction. HDF5's own documentation
  supports every restriction cited: SWMR requires POSIX write semantics
  (NFSv3 excluded), the latest file format (v110; files then unreadable by
  pre-1.10 libraries — a consumer-compatibility cost), a single writer, and
  reader polling with `H5Drefresh`. The VFD SWMR RFC (2022) confirms the
  original SWMR gives no maximum write-to-read latency guarantee. The design's
  decision to publish immutable completed files as the baseline and treat
  live-reading as a separately qualified mode is the right one.
- **Exit codes vs scientific outcomes.** interfaces §1's proposed native
  outcome mapping (0/2–7) is an improvement over the reference, whose own
  severity-controlled stopping and MPI termination behavior is build- and
  path-dependent (first-pass execution study). The design already requires
  compatibility profiles to map legacy behavior separately; this expedition
  found nothing in consumer behavior that contradicts it, and ASE's
  `read()`-based contract (file existence, not exit codes) suggests consumers
  largely ignore process exit codes anyway.

### 3.2 Claims the real formats strain

- **"Compatibility writers use publicly established field names and format
  syntax"** (interfaces §3) is achievable for POSCAR/CONTCAR/CHGCAR/vasprun.xml
  and **not achievable today for WAVECAR**: no public byte-level definition
  exists. A WAVECAR writer built only from public documentation cannot exist;
  it requires numeric legacy-binary format research (the interfaces draft
  already demands "their own format/variant research and independently
  implemented tests" — this expedition confirms that requirement is real, not
  boilerplate) and oracle probes. Until that research runs, WAVECAR
  compatibility is a recorded gap, and restart workflows that need
  wavefunction transfer (ASE restart tests, workflow resubmission) are equally
  blocked.
- **The same for OUTCAR**: "publicly established" is actually
  "established by three OSS parsers we can read". That is a workable basis
  (public OSS consumers are an approved evidence source under the design's
  independent-implementation rule), but the report must name it honestly:
  the contract source is consumer source, not vendor documentation.
- **Native branch model vs overwrite-in-place files.** The design's append-only
  history with branching
  ([calculation-history §3](../../design/calculation-history.md)) has no
  counterpart in any VASP format: CONTCAR/WAVECAR/CHGCAR are single overwrite
  files. The design already handles this correctly (compatibility files are
  exports; legacy append rules cannot mutate native history), but the
  expedition adds a concrete detail: VASP's own restart path is
  file-existence-driven (ISTART defaults by whether WAVECAR exists), i.e. the
  filesystem *is* the state machine in compatibility mode. Our run-directory
  ownership protocol
  ([interfaces §6](../../design/interfaces-and-compatibility.md)) must therefore
  ensure that in compatibility mode, file discovery sees what the profile's
  restart semantics expect — a fresh run's leftover files change documented
  behavior, which the profile must either reproduce (documented fallback) or
  reject explicitly. This is the sharpest semantic difference between native
  and compatibility modes in the whole draft, and it deserves a dedicated
  profile test (§7, T5).
- **Units.** The design's "explicit units at serialization boundaries" rule
  (results §1) is vindicated by the ecosystem: CHGCAR densities are in 1/Å³
  (deliberately not e/Å³, because potentials are in eV — documented);
  DFTK uses Hartree and QE Rydberg for the *same* physical cutoffs (geometry
  report §7 table, factor 2 between Ry/Ha conventions); ASE's OUTCAR scraping
  assumes eV/Å. A single internal convention with explicit adapters remains
  right; the adapters must also convert the *implied* conventions (2π
  placement, cutoff boundary inclusivity, k-shift conventions) that the
  geometry report tabulates, because those silently change physics while
  looking like ordinary numbers.

### 3.3 New findings the draft does not yet reflect

1. **Two restart format families, not one.** Since the cheat sheet documents
   `LH5`/`LCHARGH5` and the `vaspwave.h5` groups, the 6.5.1-era compatibility
   surface includes an HDF5 restart path. The design draft never mentions
   `vaspwave.h5`/`vaspout.h5` as restart carriers. A compatibility profile
   aiming at "VASP 6.5.1" must decide whether the HDF5 restart path is in
   scope; py4vasp gives us a public consumer reference for it, which lowers
   the cost of including it.
2. **py4vasp's version gating is per-quantity and in-file.** The design's
   result views carry schema versions, but the compat lesson is sharper:
   consumers make per-quantity availability decisions from version datasets
   inside the payload file, and *treat a missing version as fatal for required
   quantities and silently absent for optional ones*. Our compat writers must
   emit the version datasets; our native inspection views could adopt the same
   in-file, per-quantity availability pattern.
3. **ASE's atom-order sidecar is part of the contract.** `ase-sort.dat` and the
   resort conventions are not VASP formats at all, but an ASE-specific
   filesystem contract in the run directory. Compatibility testing with ASE
   must cover it (a missing sidecar changes ASE's resort behavior). No design
   document mentions sidecars beyond ASE; the consumer-driven test list
   (interfaces §4) should name it.
4. **HDF5 parallel/thread-safe build exclusivity.** HDF5's own build
   documentation states that parallel HDF5 (`HDF5_ENABLE_PARALLEL`) is
   incompatible with the thread-safe and concurrency builds (and the C++
   wrappers) unless unsupported combinations are forced. Additionally, HDF5
   2.3's `H5TSset_internal_threads` explicitly forbids MPI-based file drivers.
   This strengthens the design's FUNNELED/initializing-thread rule
   ([execution §2](../../design/execution.md),
   [calculation-history §4](../../design/calculation-history.md)): parallel
   HDF5 calls belong on the initializing thread not only as an MPI-threading
   discipline, but because the library builds available for parallel IO are
   not thread-safe at all. The asynchronous-serialization-sliced-across-
   -driver-boundaries plan is the only mode consistent with this; a
   background-thread parallel-HDF5 checkpoint writer is not implementable on
   supported builds. Cost: checkpoint IO throughput is bounded by one thread
   — an explicit measurement item (§8).
5. **The producer identity question has a live precedent.** interfaces §4
   requires exposing the real producer/version without polluting fixed
   grammars. py4vasp shows the failure mode it prevents: a file without version
   datasets cannot declare what produced it, and py4vasp degrades. The design's
   "define the exact placement in the format expedition" instruction is
   answered concretely: in-file version/producer datasets, checked per
   quantity, separate from any emulated-schema fields.

## 4. Toolchain and execution survey

### 4.1 MPI/HDF5/threading interactions that consumers and sites actually hit

- **Collective etiquette.** All metadata-modifying HDF5 operations are
  collective; property lists (chunking, filters, alignment, `libver`) must be
  identical on all ranks; raw data may be collective or independent. HDF5 may
  silently fall back from requested collective to independent IO;
  `H5Pget_mpio_actual_io_mode`/`_actual_chunk_opt_mode` expose what actually
  happened. Any compatibility story for parallel HDF5 output must report the
  actual mode, not the requested one — same philosophy as the design's
  effective-configuration reporting.
- **Atomicity.** `H5Fset_mpi_atomicity` (MPI_File_set_atomicity underneath)
  exists, is collective, may be unsupported, and carries a documented large
  performance cost; even then, some `H5Dwrite` calls decompose into multiple
  MPI file operations and are not strictly atomic. Checkpoint publication must
  not lean on MPI-IO atomicity — consistent with the design's manifest/
  generation protocol rather than file-level transactions.
- **Parallel compression** requires collective filtered writes, gated by
  `H5_HAVE_PARALLEL_FILTERED_WRITES`; the low-level IO can still be independent
  via `H5Pset_dxpl_mpio_collective_opt`. If our checkpoint payloads are
  compressed, the collective-write requirement applies per dataset write —
  a constraint on the storage adapter's chunking design.
- **Threading.** Parallel builds are not thread-safe (mutually exclusive build
  options, §3.3 item 4); the global-lock thread-safe build serializes the
  entire library and excludes parallel support, Fortran/HL/C++ wrappers. HDF5
  2.x adds an internal concurrency build ("does not yet allow multiple
  concurrent application threads inside the library") and internal-thread
  helper that forbids MPI drivers. Conclusion for the design: one HDF5 usage
  discipline — all MPI-touching HDF5 on the initializing thread; if we ever
  want concurrent serial HDF5 from CPU workers, that is a second, separately
  built library, which is a packaging cost the build/distribution section
  should anticipate.

### 4.2 cuda-oxide: structured evidence for `exv-x34` (no verdict, no execution)

Provenance: the campaign archive pins commit `ec4aa47` with toolchain
`nightly-2026-08-28`. Upstream state as of this expedition: the repository has
moved to **NVIDIA/cuda-rust** (rename recorded; canonical URLs in the catalog
should gain the new location), with release **v0.4.0 (2026-11-11)**, Apache-2.0,
active (pushed 2026-11-29). Release highlights: tile-to-SIMT interoperability
(`#[tile_export]`, `.tilelib`, linkage providers), `cute-rs-preview`/Blackwell
workloads, `sm_103a` target, DWARF/debug improvements.

What the pinned tree establishes:

- **Compiler path.** A custom rustc codegen backend compiles `#[kernel]`
  functions through Rust MIR → a Pliron-based IR → LLVM IR → PTX (`llc`), with
  an alternative NVVM IR output verified by libNVVM (LLVM 7 typed-pointer
  syntax pre-Blackwell, opaque pointers on Blackwell). Inline PTX exists as
  `ptx_asm!` (Rust `asm!` is not lowered). Device FFI to LTOIR (CUB/CCCL,
  cuFFTDx/cuBLASDx examples) is documented as full support in the in-tree
  appendix.
- **FP64 support is real at the device-math level.** The in-tree feature
  appendix documents f32/f64 libdevice math (`__nv_*`), f64 warp shuffles, and
  f64 atomics at device/block/system scope. Gaps: `redux.sync` warp reduction
  has no f64 form and the provided warp/block reduce/scan primitives cover only
  u32/i32/f32 — FP64 reductions must be composed from f64 shuffles by the
  application. No FP64 MMA/tensor-core path is listed (none of the MMA shapes
  are FP64), consistent with the hardware.
- **Device runtime limits.** No device-side `#[global_allocator]` (Box/Vec
  unavailable; slices and shared arrays are the way); no unwinding (panics
  trap, `gpu_assert!` is the mechanism); `std` forbidden on device; texture
  memory not implemented.
- **Host runtime is not in this repository.** `cuda-core`/`cuda-async` are
  crates.io dependencies (the cutile-rs shared crate, pinned `0.3.1` in the
  workspace manifests) providing `CudaContext`, `DeviceBuffer`, stream pools,
  events and a lazy `DeviceOperation` model with scheduling policies. The
  campaign archive therefore does not contain the host-side ownership/completion
  machinery the design's adapter rules would rely on. **This is the single
  biggest reading gap for `exv-x34`** — the ownership/completion evaluation
  (design [core-structure §3](../../design/core-structure.md)) must be done on
  those crates, pinned, not on the compiler workspace alone.
- **Toolchain coupling.** Requirements: Linux only (Ubuntu 24.04 tested),
  Ampere+ (sm_80+), driver 580+, CUDA toolkit 13.0+ (nvcc, cuda.h, curand.h),
  LLVM 21+ with NVPTX backend, Clang 21 for bindgen, a pinned Rust nightly
  (`nightly-2026-08-28` in the archive). libNVVM/nvJitLink are dlopen'd at
  runtime, not linked at build time. A nightly-pinned rustc codegen backend
  means our toolchain strategy must absorb their nightly pin (or build from
  source); this is a real adoption cost to weigh in `exv-x34`, distinct from
  scientific capability.
- **Library interop.** cuda-oxide provides no FFT/GEMM of its own beyond
  demonstrated LTOIR FFI to small cuFFTDx/cuBLASDx blocks; substantial vendor
  numerics would still arrive through cudarc-style driver/library bindings or
  standard CUDA libraries. The two candidates are complements, not substitutes,
  on current evidence.

Structured evidence list for `exv-x34` (survey items, not run):

1. Pin and read `cuda-core`/`cuda-async` 0.3.x (external host runtime):
   stream pools, event ownership, `DeviceOperation` completion, pinned-host
   transfers — against the design's `submit/finish` ownership rules.
2. Verify complex FP64 arithmetic codegen quality (the campaign's open
   question) and FP64 reduction composition from shuffles.
3. Establish the NVVM-vs-PTX path selection rules and the failure mode when
   libNVVM rejects an operation (compile error, per the appendix).
4. Measure the cost of the nightly pin: our build must either track their
   toolchain or compile the backend from source against our rustc.
5. Confirm multi-stream lifetime behavior through the *external* runtime,
   including the design's "dropped host handle cannot make an in-flight
   allocation reusable" rule.
6. Decide whether cudarc (driver + vendor libraries, v0.19.10, active,
   Apache-2.0) plus cuda-oxide-as-compiler, or one of them alone, is the
   integration shape; CubeCL (v0.11.3, active, Apache-2.0) remains the
   portability comparison for the AMD second wave.
7. Record the upstream rename (cuda-oxide → NVIDIA/cuda-rust) in the catalog's
   canonical URLs and re-pin the current release for any future evaluation.

### 4.3 External callbacks and ownership in practice

The i-PI protocol (public source, dual GPL/MIT) is the concrete case study for
the design's extension-boundary rules
([interfaces §5](../../design/interfaces-and-compatibility.md),
[results §6](../../design/results-and-continuation.md)):

- The protocol is a strict state machine of 12-byte header tokens with typed
  binary payloads; the *driver* (i-PI) owns the state machine and the *client*
  (force provider) answers. There is no exactly-once or idempotency mechanism:
  a crashed client cannot be distinguished from a slow one except by timeouts,
  and i-PI's own socket code mutates a module-global timeout on
  `sendall` failure — external-coupling code carries hidden mutable state in
  practice, which is why the design requires each extension's failure,
  disconnect and stop outcomes to be specified in its interface rather than
  discovered at runtime.
- The `POSDATA` payload (cell, inverse cell, natoms, positions) implies the
  client receives no velocity or stage information by default; extra state
  travels through the free-form `extra` block on force reply. This matches the
  design's requirement that an extension interface specify exactly which state
  it sees, and the results §6 rule that callbacks which change external systems
  make rollback harder.
- ASE callbacks (the calculator's own `read`/`read_results` cycle) show the
  opposite coupling style: no protocol at all, just a filesystem contract plus
  file existence. Both styles are real; the design's separation between
  protocol-based extensions and file-based compatibility is the correct frame.
- VASP's own plugin interface was not re-examined here (first-pass plugins
  study and the embedding expedition `exv-8lk.12` own that surface); the i-PI
  evidence stands on its own as the protocol-structure record requested.

## 5. Implementation and reconstruction hazards

For our implementation and independent reconstruction, in rough priority:

1. **Whitespace-exact text contracts.** Any compat writer emitting OUTCAR-like
   or OSZICAR-like text must treat specific line patterns (including multiple
   spaces) as a contract. A normalizing pretty-printer is a compatibility bug.
2. **WAVECAR is folklore.** Independent implementation requires numeric
   legacy-binary format research with oracle probes; do not claim restart-file
   compatibility until that study exists.
3. **In-file versioning.** Compat HDF5 files need version datasets or consumers
   degrade; native files need self-describing schema versions for the same
   reason.
4. **`LMAXMIX` truncation.** CHGCAR restart loses PAW one-center occupancies
   above `LMAXMIX` — VASP documents the loss itself. Our exports must state
   their augmentation content; our native format must record the full
   occupancy l-range explicitly.
5. **MDALGO-dependent position rebasing** in CONTCAR: the same file bytes mean
   different physical positions depending on the dynamics mode — an export
   adapter must convert and document, never copy bytes.
6. **File-existence-driven restart** in compatibility mode vs explicit selection
   in native mode: run-directory ownership must keep stale files from changing
   compatibility restart behavior unintentionally, while profiles that
   reproduce documented fallbacks must report the fallback.
7. **ASE sort sidecars** (`ase-sort.dat`) and atom-order resort: consumers
   repermute arrays; a producer that assumes its own order round-trips will
   corrupt forces silently.
8. **HDF5 mode consistency**: collective metadata agreement across ranks, actual
   vs requested IO mode reporting, no reliance on MPI-IO atomicity, parallel
   compression only with collective writes.
9. **Single-threaded parallel IO**: checkpoint throughput bounded by the
   initializing-thread rule; snapshot-freezing (calculation-history §4) must
   not be designed as if a background writer thread could use pHDF5.
10. **Upstream provenance drift**: cuda-oxide is now NVIDIA/cuda-rust; catalogs
    and reports must record renames or future acquisitions will fragment.

## 6. Proposed discriminating tests

Teeth-style checks derivable from this expedition (proposals; none executed):

- **T1 Consumer-contract fixtures (red first).** Construct minimal fake
  producer outputs; run ASE's `Vasp.read()`, py4vasp's raw access and
  aiida-vasp's parsers against them. Red demonstrations: remove
  `ase-sort.dat` or any of the three required files (ASE fails); drop the
  version datasets (py4vasp reports quantities unavailable); change
  `'free  energy   TOTEN'` to single spaces (aiida-vasp misses the energy).
  Green: our writer output passes all three consumers unmodified.
- **T2 CHGCAR normalization probe.** On oracle output, verify
  `sum(data)/(NGXF·NGYF·NGZF) = NELECT` using the wiki's documented relation.
  Red: a writer that omits the grid-volume factor. Green: ours matches, and
  the augmentation block extends to `LMAXMIX` as documented.
- **T3 Restart equivalence probe.** Pair an uninterrupted oracle run with an
  ISTART=1 and an ISTART=2 restart; classify outcomes as accepted/transformed/
  changed-initialization and compare energies/forces at the documented
  tolerances. This operationalizes the first-pass io study's three-outcome
  model and the public ISTART semantics.
- **T4 Documented-fallback visibility.** In compatibility mode, delete
  WAVECAR before restart; the profile must report the effective initialization
  change (matching ISTART's documented fallback). Red: any silent fallback.
  Native mode must instead reject missing required state (already the design
  rule).
- **T5 Stale-file discovery hazard.** In compatibility mode, leave a foreign
  WAVECAR/CHGCAR in the run directory; verify the profile either documents the
  file-discovery behavior change or refuses; in native mode, verify stale
  files cannot alter initialization.
- **T6 FUNNELED/pHDF5 teeth.** Attempt a parallel-HDF5 write from a
  non-initializing thread under MPI_THREAD_FUNNELED; the adapter must fail
  explicitly (design rule), and the test keeps the violation from returning.
- **T7 Inspection-view in-file self-description.** A native segment reader
  with only the payload files (no sidecar index) must still report schema
  versions and per-quantity availability; red: quantities silently reported
  as zero.
- **T8 External-callback crash semantics.** Against a scripted i-PI-style
  client, kill the client between GETFORCE and FORCEREADY; the driver must
  map the disconnect to a specified stop/failure outcome, never retry an
  ambiguous request silently (results §6 rule).

T1–T5 are also the compatibility profile's core demonstration set from
interfaces §3's table, now with concrete red cases.

## 7. Open questions and return triggers

| Question | Return trigger |
| --- | --- |
| WAVECAR byte layout, precision/record variants, Γ-version pinning | Start of any compat profile that writes restart files; requires the numeric legacy-binary format study plus oracle probes |
| Full `vaspout.h5`/`vaspwave.h5` dataset dictionary | When the compat profile targets HDF5 output; extract systematically from py4vasp `schema.py` (public, Apache-2.0) and cross-check against oracle files |
| pymatgen `io/vasp` acquisition (sdist lacked it) | Retry from the GitHub release archive before any pymatgen-based consumer test |
| cuda-core/cuda-async host-runtime reading | Prerequisite to unblocking `exv-x34`; acquire pinned crates from crates.io |
| OUTCAR grammar breadth beyond the three OSS parsers | When a named workflow needs a quantity none of them reads; otherwise keep the parser-set contract |
| VASP's own plugin/socket interface details | Embedding/localized-methods expedition `exv-8lk.12` |
| HPC filesystem durability qualification (fsync/rename/NFS) | Release-target qualification; the calculation-history §5 protocol already names the Linux-specific hazards, including the NFS rename ambiguity |
| Checkpoint IO throughput under the initializing-thread rule | Storage experiments (`exv-0ex`/`exv-w0s`/`exv-mqh` family); measure whether sliced synchronous pHDF5 meets cadence requirements |
| AMD/portability shape (CubeCL vs native) | Second-wave planning; CubeCL upstream is active (v0.11.3, 2026-10-22) |

## 8. Acquisition record

All items quarantined under `quarantine/references/computation/` (git-ignored).
URL, SHA-256 and bytes verified at acquisition; licenses recorded per item and
reinspected where source was read.

| Item | Version | Source | SHA-256 (leading 12) / bytes | License |
| --- | --- | --- | --- | --- |
| `ase-3.30.0.tar.gz` | 3.30.0 | PyPI sdist, `files.pythonhosted.org` | `59e1b1e5aa20` / 2 504 858 | LGPL-2.1-or-later (LICENSE read in archive) |
| `aiida-core-v2.9.4.tar.gz` | v2.9.4 | GitHub release tarball | `b0b0be0950f8` / 19 274 162 | MIT (LICENSE read) |
| `aiida-vasp-5.1.0.tar.gz` | v5.1.0 | GitHub release tarball | `5bba49604d13` / 14 793 038 | MIT (LICENSE.txt read) |
| `pymatgen-2026.10.24-partial.tar.gz` | 2026.10.24 | PyPI sdist | `4a150905fe12` / 782 589 | MIT; **partial**: sdist contains no `io/vasp` subpackage |
| `ipi-2026-11-29-main.tar.gz` | main snapshot | GitHub codeload | `fd3308b5adb4` / 15 417 361 | dual GPL/MIT (licenses/LICENSE.md read) |
| `hdf5-docs/hdf5-swmr-users-guide.pdf` | — | support.hdfgroup.org | `f7c18ee7005c` / 679 853 | HDF5 docs terms (part of HDF5 distribution) |
| `hdf5-docs/hdf5-parallel-intro.html` | — | portal.hdfgroup.org | `31d1f90a2fd3` / 26 686 | public docs snapshot |
| `hdf5-docs/hdf5-collective-calls.html` | — | portal.hdfgroup.org | `a64aa4d84e46` / 52 567 | public docs snapshot |
| `hdf5-docs/hdf5-swmr-tn.html` | — | hdfgroup.github.io | `83e70f7aeef9` / 26 868 | public docs snapshot |
| `wiki-format-pages/wiki-*.wikitext` (17 pages) | current revisions, 2026-11-29 | vasp.at wiki `action=raw` | per-file hashes recorded in the session; directory of 17 files | GFDL-1.2 per wiki footer |

Wiki pages captured: POSCAR, CONTCAR, OUTCAR, WAVECAR, CHGCAR, CHG, XDATCAR,
EIGENVAL, DOSCAR, OSZICAR, vasprun.xml, IBZKPT, PCDAT, STOPCAR, ISTART, ICHARG,
and the Restart-and-output-files cheat sheet. Each is the public record cited
for the compatibility contracts in §2. Pre-existing campaign acquisitions
reused without change: cuda-oxide/cudarc/CubeCL archives, py4vasp archive,
vasp.at file-category snapshots, HDF5 SWMR/H5F snapshots, MPI 4.1/5.0 section
snapshots (see the campaign catalog and `core-design-sources.json`).

Blocked/not-bypassed items: pymatgen's VASP IO module (partial acquisition,
recorded above); a formal i-PI protocol specification document (none exists
beyond papers and source; the source is the record); vendor documentation for
WAVECAR's binary layout (does not exist publicly).

## 9. Honest limits

- This was a documentation-and-consumer-source expedition. No consumer was
  executed, no oracle run was made, no byte-level format claim was verified
  against actual files. The consumer contracts in §1 are read from consumer
  source, which shows what they *would* accept — not that they accept our
  output today.
- WAVECAR, OUTCAR and the HDF5 output schemas remain folklore-bounded; claims
  about them are claims about specific consumer implementations, versioned
  above.
- The cuda-oxide material is upstream documentation plus the pinned archive;
  nothing was compiled or run, and the host-runtime crates were not in the
  archive, so ownership/completion behavior is unevaluated — that is `exv-x34`
  work, deliberately untouched.
- pymatgen, one of the largest consumers by usage, is only partially verified
  here.
- The design-claims assessment covers the five design documents read in full;
  verification.md's open-decision list was consulted only via its references
  elsewhere (the inspection-view interface decision remains open there, and
  §2 above proposes rather than settles it).
- Bounded protocol exploration in calculation-history §7 was not extended
  here; T7/T8 would need it as their harness.

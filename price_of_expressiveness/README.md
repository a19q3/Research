# The Price of Expressiveness

[Paper](paper.pdf) · [中文版](zh/paper.pdf) · [English source](paper.tex) · [中文源码](zh/paper.tex) · [Version bounds](certificates.tex) · [References](additional_references.tex)

[Ledger model · SVG](figures/ledger-model.svg) · [账本模型 · SVG](zh/figures/ledger-model.svg)

The opening example follows four owners after a new rule takes effect.
Figure 2 in Section 2 tracks output replacement, read-only references and a persistent rule.
Both proposed transfers conserve the total. Only the transfer of three units passes the bound.
Sections 3 and 4 distinguish preservation of visible steps from independent
commit. Sections 5 and 6 count discovery probes and the edits that must
refresh auxiliary state. Section 7 counts the version checks needed before
the rule's scope is known and derives the minimum exponential rate with
a fractional false-invalidation budget. Section 8 solves a weighted choice
of cached bindings. Section 10 includes a signed replay and a CKB equality
microbenchmark as well as the paired manifest cases.

## Reproduction

The vector figures are included. Tectonic can build the paper directly.
The checks below use Python 3.10 or later with the standard library, and
Lean 4.19.0 with `Std`. Run from the paper directory with assertions enabled.

```sh
tectonic paper.tex
(cd zh && tectonic paper.tex)
python3 -B evidence/evaluate.py
(cd formal && lean LedgerSemantics.lean && lean CertificateBounds.lean)
python3 -B evidence/cover.py
python3 -B evidence/certification.py
python3 -B evidence/certificate_meter.py --debugger /path/to/ckb-debugger
```

The [evaluator](evidence/evaluate.py) reports the finite check counts,
the two fixture disagreements, signed cost differences and exact break-even
fractions. [Version checks](evidence/versions.py) enumerates all distinct
reader families through four endpoints, tests balanced constructions
through ten, and computes the finite bounds using integer arithmetic.
The [Lean development](formal/LedgerSemantics.lean) includes the exact
reader-cover equivalence and the private and universal rule example.
The general transition results are in `commuting_square`, `Bisim.symm` and
`Bisim.lift_run`. The latter matches infinite executions using classical
choice. `ProbeTree.all_true_reads` and `ProbeTree.refresh_of_unread_edit`
cover conjunction and the unread edit implication.

[CertificateBounds.lean](formal/CertificateBounds.lean) proves the
all-scopes and fixed-layer inequalities using write and deletion masks,
the incidence sum bound and membership in a block cover. The arguments
for subset-size ranking, real-valued asymptotics, covering-code existence,
weighted optimisation and conditional dynamic queries are in the paper.

The [signed replay](evidence/certification.py) uses Ed25519 via OpenSSL
and records all experimental cases in [its JSON output](evidence/certification-results.json).
The [CKB cycle measurement](evidence/certificate_meter.py) compiles a
small equality loop with Clang and LLD to RISC-V and runs it under the
standalone debugger. The [archived results](evidence/certificate-cycles.json)
include tool versions. The dependency positions in these fixtures are
fixed. They measure an equality kernel and do not implement a deployable
certificate protocol.

[Maintenance checks](evidence/maintenance.py) test 256 advice functions on
one three-bit row and 11 cache layouts on a four-bit row. These are finite
operation counts with direct access to the advice. The 54 ownership cases
compare inline and separately referenced rules using fixed signer identities.
Elan reads the checker version from `formal/lean-toolchain`.

## Figures

Figures 2 through 7 are editable SVGs with text labels in both languages.
Both editions include their vector PDF exports. The Chinese edition uses the SC versions of
the Noto CJK serif and sans-serif fonts. To rebuild both sets of diagrams and
the English plots, run these commands from the paper directory.
The renderer for the data plots was tested with Matplotlib 3.11.2.

```sh
rsvg-convert -f pdf1.5 -o figures/ledger-model.pdf figures/ledger-model.svg
rsvg-convert -f pdf1.5 -o zh/figures/ledger-model.pdf zh/figures/ledger-model.svg
python3 -B evidence/diagrams.py
python3 -B evidence/figures.py
tectonic paper.tex
(cd zh && tectonic paper.tex)
```

| Figure | Source and interpretation |
| --- | --- |
| [1. Scope](figures/scope.pdf) | A schematic of the equality tests on four signed transfers. The shaded version changes. |
| [2. Ledger transition](figures/ledger-model.svg) | Two outputs are replaced, one supplies the read-only bound, and one is untouched. |
| [3. Attachments](figures/representations.svg) · [中文](zh/figures/representations.svg) | Object, resource and relation scopes can be combined. |
| [4. Encoding](figures/semantic-preservation.svg) · [中文](zh/figures/semantic-preservation.svg) | A legal deterministic transition commutes with encoding. |
| [5. Decomposition](figures/decomposition.svg) · [中文](zh/figures/decomposition.svg) | A shared limit excludes the state in which both claims succeed. |
| [6. Execution](figures/execution.svg) · [中文](zh/figures/execution.svg) | One job per replacement. The packed layout requires a chain. |
| [7. Discovery](figures/discovery.svg) · [中文](zh/figures/discovery.svg) | Testing three incidences and using a maintained list return the same two obligations. |
| [8. Versions](figures/versions.pdf) | Exact partition counts and bounds from [versions.py](evidence/versions.py). The construction and the lower bounds can differ. |
| [9. Type cycles](figures/cycles.pdf) | [Paired cases](evidence/paired.py) from the archived CKB fixture. Panel b interpolates the two measured charges by workload share. |

The width analysis uses admitted cases whose actual and requested numbers
of groups coincide. Issuance remains at one group for four larger requested
widths. Those rows stay in the raw data. The cycle difference is shared
minus inline for the same CKB case. Both charges cover the resolved Type
group and exclude signature verification by the Lock.

## Measurement records

[Single-asset cases](evidence/fungible-conformance.json) ·
[Dual-asset cases](evidence/fungible-vector-conformance.json)

The archived fixture revision is `b52ee75b384878f6d3362c7528db45f8189f9efb`.
The first file records the executable hashes, requested widths and observed
group counts. The second records outcomes under two different quantity
domains. The evaluator rechecks the saved records. The archived charges
can be analysed without rebuilding a runtime.

# Collar

**Keeps RABIES on a leash.** Collar turns the output tree of a
[RABIES](https://github.com/CoBrALab/RABIES) rodent fMRI preprocessing run into
a reviewer-ready QC report, a cross-strategy confound diagnostic, and a fixed
group figure set. Collar reads RABIES outputs; it never runs or modifies RABIES,
and RABIES is not a dependency.

Built for the PI or grad student who ran RABIES (or inherited outputs) and now
has to convince reviewers the preprocessing was sound.

## Install

```bash
pip install collar-qc
```

## Quickstart

```bash
# Reviewer-ready, self-contained HTML QC report for one dataset
collar report /path/to/rabies_outputs/<dataset> -o report.html

# Which confound strategy actually controls motion, and at what cost
collar diagnose /path/to/rabies_outputs/<dataset> -o diagnostics/

# Fixed group figure set comparing datasets on the same footing
collar compare runs/dataset_A runs/dataset_B runs/dataset_C -o group_figures/
```

```python
import collar

run = collar.load("/path/to/rabies_outputs/<dataset>")
collar.qc_report(run, out="report.html")
result = collar.diagnose(run)          # summary table + figures + flags
figs = collar.group_figures([run_a, run_b, run_c])
```

## What it checks

- **Retention per confound strategy**: how many scans survive group QC under
  each strategy (FD censoring, motion regression, AROMA, aCompCor, ...).
- **Residual confound coupling**: how correlated the network maps remain with
  motion confounds after each strategy.
- **Cost of cleaning**: temporal degrees of freedom left after censoring.
- **Failure-mode findings**: majority-excluded datasets, motion-heavy samples,
  over-cleaned scans, missing QC stages, single-strategy runs that cannot be
  cross-validated.
- **Per-scan figure cards**: RABIES's own diagnosis and registration QC figures,
  collected into one report instead of scattered across folders.

## Demonstrated on public data

Collar was developed and validated against the published RABIES outputs of
Desrosiers-Gregoire et al. 2024 (Nature Communications,
[doi:10.1038/s41467-024-50826-8](https://doi.org/10.1038/s41467-024-50826-8);
outputs: [OSF gt7ex](https://osf.io/gt7ex/)), spanning 19 confound strategies
across multi-site rat rs-fMRI acquisition protocols. Every figure in the
companion paper regenerates from those public outputs.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

CI configuration lives at `docs/ci.yml.example`; add it as
`.github/workflows/ci.yml` from the GitHub web UI (pushing workflow files
needs a token with the `workflow` scope).

## License

MIT. RABIES itself is licensed separately by CoBrALab (academic/educational;
commercial use requires a CoBrALab license). Collar contains no RABIES code and
places no additional restrictions on RABIES outputs.

---
title: "Collar: reviewer-ready quality control for RABIES rodent fMRI preprocessing outputs"
tags:
  - Python
  - fMRI
  - rodent neuroimaging
  - quality control
  - resting-state
  - reproducibility
authors:
  - name: Logan Beharry
    orcid: 0000-0000-0000-0000
    affiliation: 1
affiliations:
  - name: Artemis Biolabs
    index: 1
date: 13 December 2026
bibliography: paper.bib
---

# Summary

Rodent resting-state fMRI studies live or die on preprocessing quality, and the
Rodent Automated Bold Improvement of EPI Sequences (RABIES) pipeline
[@desrosiersgregoire2024rabies] has become the standard for producing
reproducible rodent fMRI derivatives. RABIES runs its diagnosis stage once per
confound-correction strategy and scatters the evidence a reviewer asks for --
per-scan quality metrics, outlier tables, diagnosis figures, registration
checks -- across a deep output tree. Collar is a Python package that reads a
RABIES output tree and turns it into a single reviewer-ready HTML quality
control report, a cross-strategy confound diagnostic, and a fixed group figure
set for comparing datasets on the same footing. Collar reads RABIES outputs
only; it neither runs nor modifies RABIES, and RABIES is not a dependency.

# Statement of need

Reviewers of rodent fMRI work increasingly ask the same questions: how much
motion was in the data, which confound strategy was applied and why, how many
scans survived quality control, and what the cleaning cost in temporal degrees
of freedom. Answering these questions from a RABIES run today means hand-picking
numbers and figures out of per-strategy folders, per-scan SVG reports, and
spread across CSV tables, a process that is slow, error-prone, and different in
every lab. Existing QC tools in the fMRI ecosystem target human data
[@esteban2017mriqc] and do not parse RABIES outputs. Collar fills the gap on the
rodent side: one command produces the standardized report, and one command puts
confound strategies side by side so the choice of strategy is argued from
evidence rather than habit. Because the package reads outputs rather than
wrapping the pipeline, it works equally on outputs a collaborator or client
produced elsewhere, which is the situation contract research and reanalysis
work actually presents.

# Software description

`collar.load()` parses a RABIES output tree into a `RabiesRun`, tolerating
partial trees: per-strategy `analysis_QC` tables, per-scan diagnosis figures,
preprocessing QC images, and, in native runs, per-scan confound and framewise
displacement series. `collar.qc_report()` renders a self-contained HTML report:
data-quality findings, motion distributions, per-scan QC tables, cross-strategy
diagnostics, and per-scan figure cards. `collar.diagnose()` compares confound
strategies on retention, residual confound correlation, and temporal degrees of
freedom, and flags strategies that exclude most of the sample or leave maps
correlated with motion. `collar.group_figures()` emits a fixed figure set
comparing datasets, including a retention heatmap over datasets and strategies.
A command line interface (`collar report`, `collar diagnose`, `collar compare`)
mirrors the Python API.

# Research usage

Collar was developed and validated against the published RABIES outputs of the
multi-site rat rs-fMRI study accompanying the RABIES platform paper
[@desrosiersgregoire2024rabies], publicly shared on OSF [@rabies_outputs_osf].
Applied to three acquisition protocols spanning 4.7T, 7T and 9.4T systems and
awake, isoflurane and medetomidine sedation, Collar reproduced the study's
quality picture without any manual curation: the 4.7T isoflurane protocol fails
group QC retention under every one of 19 confound strategies (13--20% of scans
retained), while the 7T awake and 9.4T medetomidine protocols retain 80--100%
under the standard strategies, and residual dual-regression confound correlation
is lowest under AROMA-based and aCompCor-based cleaning. The complete
demonstration regenerates from the public outputs with one script
(`examples/run_public_data.py`).

# Acknowledgements

The RABIES developers at CoBrALab, and the authors of the multi-site rat study
for sharing complete pipeline outputs publicly.

# References

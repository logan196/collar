# Collar: publish plan

Status: v0.1.0 built and validated on public RABIES outputs (2026-12-13).
Owner decision points are marked **[Logan]**.

## The one constraint that shapes everything

JOSS pre-review now requires the repository to be public for **more than 6
months** before submission, with iterative development spread across that
period and evidence of real research use (automated checks reject repo dumps
and burst development). Source: https://joss.readthedocs.io/en/latest/submitting.html

So the play is: public from day one (done, repo created 2026-12-13), develop in
the open, use Collar in real Artemis reanalysis/client work as the use
evidence, submit around month 6-7 (repo public 2026-12-13, so the gate clears
2027-06-13; target July 2027).

## Timeline

- **2026-12-13 (done):** public repo logan196/collar, MIT, v0.1.0,
  validated on 3 public protocols from the RABIES platform paper outputs.
  CI config staged at docs/ci.yml.example (add via web UI; the push token
  lacks the `workflow` scope) **[Logan: one click, or a workflow-scoped token]**.
- **Weeks 1-4:** PyPI release of collar-qc 0.1.0 (steps below). Tag v0.1.0 on
  GitHub, create a GitHub Release, mint a Zenodo DOI (link GitHub repo to
  Zenodo first, then the release auto-archives).
- **Months 1-3:** small public iterations, each a tagged release: native-run
  parser hardening against fresh local RABIES versions, docs site
  (mkdocs-material), example gallery. Use Collar in Artemis reanalysis work and
  say so in the README/paper (this is the demonstrated-use evidence).
- **Months 2-4:** contribute the RABIES upstream fixes as PRs to CoBrALab/RABIES
  [Logan: confirm the patch list]. Collar itself ships detection/warning shims
  only, never patched RABIES code (RABIES license is academic/educational;
  commercial use needs a CoBrALab license).
- **Month 5-6:** polish paper/paper.md (draft in repo), finalize author list and
  ORCID [Logan: ORCID placeholder 0000-0000-0000-0000 needs his real ORCID],
  confirm scope statement with 1-2 external users if available.
- **~Month 6-7 (July 2027):** submit to JOSS. Expect reviewer asks for more
  demonstrated use; keep the public iteration cadence through review.
- **Fallback:** pyOpenSci software review accepts younger repos and its review
  is accepted by JOSS for fast-track publication; if the 6-month gate is a
  problem at submission time, route through pyOpenSci first.

## PyPI release steps (collar-qc)

1. `pip install build twine`
2. `python -m build` (produces sdist + wheel in dist/)
3. `twine check dist/*`
4. `twine upload dist/*` with the PyPI API token [Logan: needs a PyPI account
   + token; name collar-qc confirmed available 2026-12-13]
5. Verify: `pip install collar-qc` in a clean venv, then `collar --version`.

## Release cadence rules (what JOSS's automated checks look for)

- Commits spread over weeks, not bursts; every feature lands as its own PR.
- Semantic-versioned tags (v0.1.0, v0.2.0, ...), each with a GitHub Release.
- Issues/PRs from outside the author are the strongest use evidence; seed by
  announcing in rodent fMRI channels once PyPI is live.

## Paper

Draft at paper/paper.md (JOSS format) + paper/paper.bib, citations verified
against Crossref. Compile check before submission with the JOSS paper preview
GitHub Action (openjournals-draft-action).

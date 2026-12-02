# Chemoinformatics

A Biorouter extension for RDKit, PubChem and ChEMBL.

Compute molecular descriptors, fingerprint similarity, substructure matches and standardised structures locally with RDKit, and look up compounds in PubChem and ChEMBL. No key needed.

Current version: **0.2.2**

The extension computes with RDKit locally (`chem_descriptors`, `chem_similarity`, `chem_substructure`, `chem_standardize`: no network call, read only) and reads PubChem and ChEMBL through the kit's `chem_get`. It holds no credential and runs no local command; the 0.1.0 command runner is gone.

This is a Biorouter extension (a `.brxt` bundle) built on the BRXT adapter kit
1.1.0. Install it from BAAM in Biorouter, or from a file:

```bash
biorouter extension install dist/chemoinformaticsagent.brxt
```

## Tools

- `chem_status`: shows which targets are configured, their routes and which settings are present. It never shows a value and makes no network call.
- `chem_get`: reads from a target. It sends `GET`, or `POST` on routes declared as reads, and is marked read only, so Biorouter's Smart approval runs it without asking.

## Targets

| Target | Base URL | Credential | Reads | Writes |
| --- | --- | --- | --- | --- |
| `pubchem` | `https://pubchem.ncbi.nlm.nih.gov/rest/pug` | none | GET `/**` | none |
| `pubchem_view` | `https://pubchem.ncbi.nlm.nih.gov/rest/pug_view` | none | GET `/**` | none |
| `chembl` | `https://www.ebi.ac.uk/chembl/api/data` | none | GET `/**` | none |

## Settings

| Variable | Required | Secret | Purpose |
| --- | --- | --- | --- |
| `CHEMOINFORMATICS_LOG_LEVEL` | no | no | Logging level |

## How it protects your credentials

- Each credential is attached only to requests for its own target's host. A full URL
  that names another host, a path starting with `//`, plain `http` and a redirect to
  another host are all refused, so a prompt that names a URL cannot move a key off
  the service it belongs to.
- Reads use `GET`, or `POST` on the routes declared as reads. Writes go through a
  separate tool that Biorouter asks you to approve every time, and only to declared
  routes.
- The extension never runs a local command. Use Biorouter's Developer shell for that.
- Credential values never appear in tool results, error messages or logs.

## Develop and release

```bash
uv sync
uv run python -m unittest discover -s tests -v   # contract tests and leak suite
uv run python scripts/build_brxt.py               # writes dist/chemoinformaticsagent.brxt and SHA256SUMS
uv run python scripts/version.py X.Y.Z            # moves every version string together
```

Push a tag `vX.Y.Z` equal to the manifest version to publish a release. The release
workflow refuses any other tag. Do not edit `src/chemoinformaticsagent/_kit/` or `tests/kit_testing/`:
they are vendored from the kit in the Biorouter repository
(`scripts/brxt-adapter-kit/`, documented in `docs/extensions/brxt-adapter-kit.md`).

## Provenance and credits

<!-- Generated from provenance.json by the Biorouter BRXT adapter kit. Do not edit by hand: scripts/build_brxt.py refuses a section that differs (PV17). -->

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Original work of the Baranzini Lab.

### Sources

| Source | Version or commit | Licence | Credit and people | Use and what |
| --- | --- | --- | --- | --- |
| [RDKit](https://github.com/rdkit/rdkit) | version 2026.09.2 | BSD-3-Clause | Rational Discovery LLC, Greg Landrum, and Julie Penzotti and others | installed as a dependency: Python dependency: rdkit 2026.9.2, or 2025.9.3 on Intel Macs, where 2026.9.2 publishes no wheel; the local chem_descriptors, chem_similarity, chem_substructure and chem_standardize tools compute with it |
| [FastMCP](https://github.com/PrefectHQ/fastmcp) | version 4.2.4 | Apache-2.0 | Prefect | installed as a dependency: Python dependency: the MCP server framework the adapter runs on |
| [HTTPX](https://github.com/encode/httpx) | version 0.28.1 | BSD-3-Clause | Encode OSS Ltd | installed as a dependency: Python dependency: the HTTP client the kit's safe_http sends every request with |
| [Pydantic](https://github.com/pydantic/pydantic) | version 2.13.4 | MIT | Pydantic Services Inc. and individual contributors | installed as a dependency: Python dependency: the schemas of the tools' arguments |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) | version 2.3.0 | MIT | Anthropic, PBC | installed as a dependency: Python dependency: the MCP types (mcp.types) the kit's tools return and annotate; FastMCP installs it |

### Data and services

| Data or service | Kind | Provider | Terms | How it is used | Citation |
| --- | --- | --- | --- | --- | --- |
| [PubChem PUG REST (pubchem.ncbi.nlm.nih.gov/rest/pug)](https://pubchem.ncbi.nlm.nih.gov/rest/pug) | service | National Center for Biotechnology Information, US National Library of Medicine | NCBI names PubChem among its resources that hold material contributed or licensed by others and possibly under copyright, whose holders' terms apply to reproduction, redistribution and commercial use; NCBI itself places no restrictions on the molecular data it holds (NCBI policies page, https://www.ncbi.nlm.nih.gov/home/about/policies/, read 2026-11-27). PubChem's own usage policy page renders only in a browser and was not read | read at run time |  |
| [PubChem PUG View (pubchem.ncbi.nlm.nih.gov/rest/pug_view)](https://pubchem.ncbi.nlm.nih.gov/rest/pug_view) | service | National Center for Biotechnology Information, US National Library of Medicine | NCBI names PubChem among its resources that hold material contributed or licensed by others and possibly under copyright, whose holders' terms apply to reproduction, redistribution and commercial use; NCBI itself places no restrictions on the molecular data it holds (NCBI policies page, https://www.ncbi.nlm.nih.gov/home/about/policies/, read 2026-11-27). PubChem's own usage policy page renders only in a browser and was not read | read at run time |  |
| [ChEMBL API (www.ebi.ac.uk/chembl/api/data)](https://www.ebi.ac.uk/chembl/api/data) | service | EMBL-EBI | ChEMBL data is provided under Creative Commons Attribution-ShareAlike 3.0 (CC BY-SA 3.0); attribution is required and share-alike applies to adaptations; terms: https://www.ebi.ac.uk/chembl/ (as BioMCP 0.9.3's source inventory records it, reviewed 2026-09-27) | read at run time |  |

### Contributors

- Wanjun Gu, Baranzini Lab, UCSF: author

The copyright lines and licences of the components above are in `NOTICE`.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

## License

Apache-2.0. See `LICENSE` and `NOTICE`.

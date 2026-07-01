# ChemoinformaticsAgent

MCP helper for RDKit, datamol, DeepChem, molecule hygiene, descriptors, ADMET planning, and guarded local chemoinformatics command execution.

This repository is a BioRouter `.brxt` extension following the same root-manifest, Python-package, and bundled-skill convention used by `SPOKEAgent` and `UCSFOMOPAgent`.

## Tools

- `get_chemoinformaticsagent_status`: show configured environment, API targets, and local command availability without revealing secrets.
- `list_chemoinformaticsagent_api_targets`: list named external API bases.
- `call_chemoinformaticsagent_api`: call a guarded API endpoint; write-capable HTTP methods require `allow_mutation=true`.
- `plan_chemoinformaticsagent_command`: inspect whether a local command is allowlisted and what approval is needed.
- `run_chemoinformaticsagent_command`: run an allowlisted command without shell expansion after explicit `allow_execute=true` approval.
- `summarize_chemoinformaticsagent_resource`: summarize a JSON payload or export while preserving provenance fields.

## Configuration

| Variable | Required | Secret | Purpose |
|---|---:|---:|---|
| `CHEMOINFORMATICS_LOG_LEVEL` | false | false | Logging level |


## Build

```bash
uv sync
scripts/build_brxt.sh
```

The bundle is written to `dist/chemoinformaticsagent.brxt`.

## Install in BioRouter

```bash
biorouter extension install dist/chemoinformaticsagent.brxt
```

## License

Apache-2.0. See `LICENSE`.

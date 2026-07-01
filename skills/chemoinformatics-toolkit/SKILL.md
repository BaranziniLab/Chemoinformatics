---
name: chemoinformatics-toolkit
description: Use ChemoinformaticsAgent when working with chemoinformatics tooling data, APIs, local tools, provenance, or reproducibility checks from inside BioRouter.
license: Apache-2.0
user-invocable: false
---

# ChemoinformaticsAgent Skill

Use this extension for compound lookup, descriptor planning, molecule standardization checks, and explicitly approved local cheminformatics scripts.

## Operating rules

- Start with `get_chemoinformaticsagent_status` to confirm configured API targets, optional credentials, and command availability.
- Use `list_chemoinformaticsagent_api_targets` before constructing API paths.
- Prefer read-only `GET` API calls while exploring.
- Do not use mutation-capable API methods unless the user explicitly approves the exact platform, resource, and expected side effect.
- Use `plan_chemoinformaticsagent_command` before local or remote execution.
- Do not run `run_chemoinformaticsagent_command` unless the user has approved the exact command, arguments, working directory, and side effects.
- Preserve accession IDs, DOIs, PMIDs, PMCID, versions, timestamps, file paths, command lines, and URLs in final reports.
- Never print API tokens, passwords, bearer headers, cookies, SSH keys, or session secrets.

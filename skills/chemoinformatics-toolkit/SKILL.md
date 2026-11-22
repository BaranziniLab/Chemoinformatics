---
name: chemoinformatics-toolkit
description: "How to call ChemoinformaticsAgent's tools: RDKit descriptors, similarity, substructure and standardisation computed locally, and PubChem and ChEMBL lookups."
---

# Calling ChemoinformaticsAgent

This skill says how to call the ChemoinformaticsAgent extension's tools. For the method itself
(descriptor choice, ADMET reasoning, virtual screening design), use the BAAM skill `chemoinformatics`.

## Tools

Local, with RDKit, no network call and no approval needed:

- `chem_descriptors`: identity (canonical SMILES, InChI, InChIKey), formula, molecular weight,
  exact mass, Crippen cLogP, TPSA, H-bond donors and acceptors, rotatable bonds, rings, fraction
  Csp3, stereocentres, QED, Lipinski violations and the Veber check. Set `include_all_rdkit` for
  every RDKit 2D descriptor (at most 50 molecules).
- `chem_similarity`: ranks candidates against a query by Morgan (ECFP4-like by default), feature
  Morgan, RDKit, atom pair or MACCS fingerprints, with Tanimoto or Dice.
- `chem_substructure`: which structures contain a SMARTS (or SMILES) pattern, with match counts and
  atom indices.
- `chem_standardize`: RDKit MolStandardize cleanup, parent fragment (drops salts and solvents),
  neutralisation and canonical tautomer, with the standardised SMILES and InChIKey.

Every structure is SMILES or an InChI string starting with `InChI=`, or an object
`{"id": "...", "structure": "..."}` so results carry your labels. A structure RDKit cannot
parse is listed under `unparsed` instead of failing the call. Up to 500 molecules per call for
descriptors and standardisation, 5,000 for similarity and substructure.

Lookups, read only:

- `chem_status`: which targets exist and their routes.
- `chem_get` with `target`:
  - `pubchem`: PUG REST, for example `/compound/name/aspirin/property/MolecularFormula,MolecularWeight,IsomericSMILES,InChIKey/JSON`,
    or `/compound/smiles/cids/JSON` with `query: {"smiles": "..."}` (put a SMILES in `query`,
    never in the path, because `/`, `\` and `#` in SMILES break paths).
  - `pubchem_view`: PUG View annotations, for example `/data/compound/2244/JSON`.
  - `chembl`: the ChEMBL web services, for example `/molecule/CHEMBL25.json`,
    `/molecule.json` with `query: {"molecule_structures__standard_inchi_key": "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"}`,
    `/activity.json` with `query: {"molecule_chembl_id": "CHEMBL25", "limit": 20}`, and
    `/similarity.json` with `query: {"smiles": "...", "similarity": 70, "limit": 10}` for the nearest ChEMBL compounds.

## Rules

- Compute locally first; look up only what RDKit cannot tell you (identifiers, measured activity,
  literature-backed annotations).
- Standardise structures from different sources before comparing them, and compare by InChIKey.
- Keep PubChem CIDs, ChEMBL ids, assay ids and the RDKit fingerprint settings in any report.
- PubChem asks for no more than five requests a second; batch identifiers in one request where the
  route allows a comma separated list.
- This extension runs no local command and holds no credential. Use the Developer shell for
  scripts.

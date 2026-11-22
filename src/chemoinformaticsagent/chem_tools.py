"""Typed RDKit tools: descriptors, fingerprint similarity, substructure search and standardisation.

Everything here runs in process on the structures passed in. No tool opens a network
connection, reads a file or runs a command. Inputs are capped (molecule count and
string length) so one call stays small; a structure RDKit cannot parse is reported
per item instead of failing the whole call.
"""

import json
from typing import Any, Literal, Optional, Union

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import ToolResult
from mcp.types import TextContent, ToolAnnotations
from pydantic import BaseModel, Field

MAX_MOLECULES = 500
MAX_CANDIDATES = 5000
MAX_STRUCTURE_CHARS = 4000
MAX_PATTERN_CHARS = 1000
MAX_ALL_DESCRIPTOR_MOLECULES = 50
MAX_MATCHES_SHOWN = 10


class Molecule(BaseModel):
    id: Optional[str] = Field(default=None, max_length=200, description="Your own label for this structure, returned with its result.")
    structure: str = Field(max_length=MAX_STRUCTURE_CHARS, description="SMILES, or an InChI string starting with InChI=.")


StructureItem = Union[str, Molecule]

def _local(title: str) -> ToolAnnotations:
    return ToolAnnotations(title=title, readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def _rdkit():
    """Import RDKit on first use and silence its stderr chatter."""
    try:
        from rdkit import Chem, RDLogger
    except ImportError:  # pragma: no cover - only on a platform without an RDKit wheel
        raise ToolError("RDKit is not installed for this platform, so the local chemistry tools are unavailable.")
    RDLogger.DisableLog("rdApp.*")
    return Chem


def _result(payload: Any) -> ToolResult:
    text = json.dumps(payload, indent=2, ensure_ascii=False, default=str)
    return ToolResult(content=[TextContent(type="text", text=text)])


def _label(item: StructureItem, index: int) -> tuple[str, str]:
    if isinstance(item, Molecule):
        return (item.id or str(index)), item.structure.strip()
    if isinstance(item, dict):  # a client that skipped validation
        return str(item.get("id") or index), str(item.get("structure", "")).strip()
    return str(index), str(item).strip()


def parse_structure(text: str):
    """Return an RDKit molecule from SMILES or InChI, or None."""
    Chem = _rdkit()
    if not text or len(text) > MAX_STRUCTURE_CHARS:
        return None
    if text.startswith("InChI="):
        return Chem.MolFromInchi(text, sanitize=True, removeHs=True)
    return Chem.MolFromSmiles(text)


def _identity(mol) -> dict[str, Any]:
    Chem = _rdkit()
    out: dict[str, Any] = {"canonical_smiles": Chem.MolToSmiles(mol)}
    try:
        out["inchi"] = Chem.MolToInchi(mol)
        out["inchikey"] = Chem.MolToInchiKey(mol)
    except Exception:
        out["inchi"] = out["inchikey"] = None
    return out


def descriptor_record(mol, include_all: bool = False) -> dict[str, Any]:
    from rdkit.Chem import QED, Crippen, Descriptors, Lipinski, rdMolDescriptors

    Chem = _rdkit()
    mw = Descriptors.MolWt(mol)
    logp = Crippen.MolLogP(mol)
    hbd = Lipinski.NumHDonors(mol)
    hba = Lipinski.NumHAcceptors(mol)
    tpsa = rdMolDescriptors.CalcTPSA(mol)
    rotb = rdMolDescriptors.CalcNumRotatableBonds(mol)
    record: dict[str, Any] = {
        **_identity(mol),
        "formula": rdMolDescriptors.CalcMolFormula(mol),
        "molecular_weight": round(mw, 4),
        "exact_mass": round(Descriptors.ExactMolWt(mol), 6),
        "clogp_crippen": round(logp, 4),
        "molar_refractivity": round(Crippen.MolMR(mol), 4),
        "tpsa": round(tpsa, 4),
        "h_bond_donors": hbd,
        "h_bond_acceptors": hba,
        "rotatable_bonds": rotb,
        "heavy_atoms": mol.GetNumHeavyAtoms(),
        "rings": rdMolDescriptors.CalcNumRings(mol),
        "aromatic_rings": rdMolDescriptors.CalcNumAromaticRings(mol),
        "fraction_csp3": round(rdMolDescriptors.CalcFractionCSP3(mol), 4),
        "formal_charge": Chem.GetFormalCharge(mol),
        "stereocentres": len(Chem.FindMolChiralCenters(mol, includeUnassigned=True, useLegacyImplementation=False)),
        "qed": round(QED.qed(mol), 4),
        "lipinski_violations": int(mw > 500) + int(logp > 5) + int(hbd > 5) + int(hba > 10),
        "veber_pass": rotb <= 10 and tpsa <= 140,
    }
    if include_all:
        values = Descriptors.CalcMolDescriptors(mol)
        record["rdkit_descriptors"] = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in values.items()}
    return record


def _fingerprint_fn(kind: str, radius: int, n_bits: int):
    from rdkit.Chem import MACCSkeys, rdFingerprintGenerator

    if kind == "morgan":
        gen = rdFingerprintGenerator.GetMorganGenerator(radius=radius, fpSize=n_bits)
        return gen.GetFingerprint
    if kind == "feature_morgan":
        gen = rdFingerprintGenerator.GetMorganGenerator(
            radius=radius, fpSize=n_bits, atomInvariantsGenerator=rdFingerprintGenerator.GetMorganFeatureAtomInvGen()
        )
        return gen.GetFingerprint
    if kind == "rdkit":
        gen = rdFingerprintGenerator.GetRDKitFPGenerator(fpSize=n_bits)
        return gen.GetFingerprint
    if kind == "atom_pair":
        gen = rdFingerprintGenerator.GetAtomPairGenerator(fpSize=n_bits)
        return gen.GetFingerprint
    if kind == "maccs":
        return MACCSkeys.GenMACCSKeys
    raise ToolError(f"Unknown fingerprint {kind!r}.")


def similarity(query: str, candidates: list[StructureItem], fingerprint: str = "morgan", radius: int = 2,
               n_bits: int = 2048, metric: str = "tanimoto", top_k: int = 25, min_similarity: float = 0.0) -> dict[str, Any]:
    from rdkit import DataStructs

    qmol = parse_structure(query.strip())
    if qmol is None:
        raise ToolError("The query structure could not be parsed as SMILES or InChI.")
    fp = _fingerprint_fn(fingerprint, radius, n_bits)
    qfp = fp(qmol)
    score = DataStructs.TanimotoSimilarity if metric == "tanimoto" else DataStructs.DiceSimilarity
    hits, failed = [], []
    for index, item in enumerate(candidates):
        label, text = _label(item, index)
        mol = parse_structure(text)
        if mol is None:
            failed.append({"id": label, "structure": text[:200]})
            continue
        value = score(qfp, fp(mol))
        if value >= min_similarity:
            hits.append({"id": label, "structure": text, "similarity": round(value, 4)})
    hits.sort(key=lambda h: (-h["similarity"], h["id"]))
    return {
        "query": {"structure": query, **_identity(qmol)},
        "fingerprint": {"kind": fingerprint, "radius": radius if "morgan" in fingerprint else None,
                        "bits": None if fingerprint == "maccs" else n_bits},
        "metric": metric,
        "candidates": len(candidates),
        "returned": min(len(hits), top_k),
        "hits": hits[:top_k],
        "unparsed": failed,
    }


def substructure(pattern: str, molecules: list[StructureItem], pattern_type: str = "smarts", use_chirality: bool = False,
                 only_matches: bool = False) -> dict[str, Any]:
    Chem = _rdkit()
    text = pattern.strip()
    query = Chem.MolFromSmarts(text) if pattern_type == "smarts" else Chem.MolFromSmiles(text)
    if query is None:
        raise ToolError(f"The pattern could not be parsed as {pattern_type.upper()}.")
    params = Chem.SubstructMatchParameters()
    params.useChirality = use_chirality
    params.maxMatches = 1000
    rows, failed, matched = [], [], 0
    for index, item in enumerate(molecules):
        label, structure = _label(item, index)
        mol = parse_structure(structure)
        if mol is None:
            failed.append({"id": label, "structure": structure[:200]})
            continue
        matches = mol.GetSubstructMatches(query, params)
        if matches:
            matched += 1
        if matches or not only_matches:
            rows.append({"id": label, "structure": structure, "matches": len(matches),
                         "atom_indices": [list(m) for m in matches[:MAX_MATCHES_SHOWN]]})
    return {"pattern": text, "pattern_type": pattern_type, "use_chirality": use_chirality,
            "molecules": len(molecules), "matched": matched, "results": rows, "unparsed": failed}


STANDARDISE_STEPS = ("cleanup", "fragment_parent", "uncharge", "canonical_tautomer")


def standardise(molecules: list[StructureItem], steps: list[str]) -> dict[str, Any]:
    from rdkit.Chem.MolStandardize import rdMolStandardize

    Chem = _rdkit()
    params = rdMolStandardize.CleanupParameters()
    params.maxTautomers = 200
    params.maxTransforms = 200
    uncharger = rdMolStandardize.Uncharger()
    enumerator = rdMolStandardize.TautomerEnumerator(params)
    rows, failed = [], []
    for index, item in enumerate(molecules):
        label, structure = _label(item, index)
        mol = parse_structure(structure)
        if mol is None:
            failed.append({"id": label, "structure": structure[:200]})
            continue
        before = _identity(mol)
        applied = []
        try:
            for step in steps:
                if step == "cleanup":
                    mol = rdMolStandardize.Cleanup(mol, params)
                elif step == "fragment_parent":
                    mol = rdMolStandardize.FragmentParent(mol, params)
                elif step == "uncharge":
                    mol = uncharger.uncharge(mol)
                elif step == "canonical_tautomer":
                    mol = enumerator.Canonicalize(mol)
                applied.append(step)
        except Exception as exc:  # RDKit raises plain exceptions for odd valences
            failed.append({"id": label, "structure": structure[:200], "error": f"{type(exc).__name__} during {step}"})
            continue
        after = _identity(mol)
        rows.append({"id": label, "input": structure, "steps": applied,
                     "standardised_smiles": after["canonical_smiles"], "inchikey": after["inchikey"],
                     "input_inchikey": before["inchikey"], "changed": before["canonical_smiles"] != after["canonical_smiles"]})
    return {"steps": list(steps), "molecules": len(molecules), "results": rows, "failed": failed}


def register(mcp: FastMCP) -> None:
    def chem_descriptors(
        molecules: list[StructureItem] = Field(min_length=1, max_length=MAX_MOLECULES, description="Structures as SMILES or InChI strings, or objects with id and structure."),
        include_all_rdkit: bool = Field(default=False, description=f"Also return every RDKit 2D descriptor (about 210 values each; at most {MAX_ALL_DESCRIPTOR_MOLECULES} molecules)."),
    ) -> ToolResult:
        if include_all_rdkit and len(molecules) > MAX_ALL_DESCRIPTOR_MOLECULES:
            raise ToolError(f"include_all_rdkit takes at most {MAX_ALL_DESCRIPTOR_MOLECULES} molecules per call.")
        rows, failed = [], []
        for index, item in enumerate(molecules):
            label, text = _label(item, index)
            mol = parse_structure(text)
            if mol is None:
                failed.append({"id": label, "structure": text[:200]})
            else:
                rows.append({"id": label, "input": text, **descriptor_record(mol, include_all_rdkit)})
        return _result({"tool": "rdkit", "molecules": len(molecules), "results": rows, "unparsed": failed})

    mcp.tool(
        chem_descriptors,
        name="chem_descriptors",
        description=(
            "Compute molecular descriptors locally with RDKit: canonical SMILES, InChI and InChIKey, formula, "
            "molecular weight, exact mass, Crippen cLogP, TPSA, H-bond donors and acceptors, rotatable bonds, "
            "rings, fraction Csp3, stereocentres, QED and Lipinski and Veber checks. No network call."
        ),
        annotations=_local("RDKit descriptors"),
    )

    def chem_similarity(
        query: str = Field(max_length=MAX_STRUCTURE_CHARS, description="Query structure as SMILES or InChI."),
        candidates: list[StructureItem] = Field(min_length=1, max_length=MAX_CANDIDATES, description="Structures to rank against the query."),
        fingerprint: Literal["morgan", "feature_morgan", "rdkit", "atom_pair", "maccs"] = Field(default="morgan", description="Fingerprint type. morgan with radius 2 is ECFP4-like."),
        radius: int = Field(default=2, ge=1, le=4, description="Morgan radius."),
        n_bits: int = Field(default=2048, ge=128, le=8192, description="Fingerprint length in bits (not used by maccs)."),
        metric: Literal["tanimoto", "dice"] = Field(default="tanimoto"),
        top_k: int = Field(default=25, ge=1, le=500, description="How many of the most similar candidates to return."),
        min_similarity: float = Field(default=0.0, ge=0.0, le=1.0, description="Drop candidates below this similarity."),
    ) -> ToolResult:
        return _result(similarity(query, candidates, fingerprint, radius, n_bits, metric, top_k, min_similarity))

    mcp.tool(
        chem_similarity,
        name="chem_similarity",
        description="Rank candidate structures by fingerprint similarity to a query structure, locally with RDKit. No network call.",
        annotations=_local("RDKit similarity"),
    )

    def chem_substructure(
        pattern: str = Field(max_length=MAX_PATTERN_CHARS, description="Substructure pattern, SMARTS by default."),
        molecules: list[StructureItem] = Field(min_length=1, max_length=MAX_CANDIDATES, description="Structures to search."),
        pattern_type: Literal["smarts", "smiles"] = Field(default="smarts"),
        use_chirality: bool = Field(default=False, description="Require matching stereochemistry."),
        only_matches: bool = Field(default=False, description="Return only the structures that match."),
    ) -> ToolResult:
        return _result(substructure(pattern, molecules, pattern_type, use_chirality, only_matches))

    mcp.tool(
        chem_substructure,
        name="chem_substructure",
        description=f"Find which structures contain a SMARTS or SMILES substructure, with match counts and up to {MAX_MATCHES_SHOWN} atom index sets each, locally with RDKit. No network call.",
        annotations=_local("RDKit substructure search"),
    )

    def chem_standardize(
        molecules: list[StructureItem] = Field(min_length=1, max_length=MAX_MOLECULES, description="Structures as SMILES or InChI."),
        steps: list[Literal["cleanup", "fragment_parent", "uncharge", "canonical_tautomer"]] = Field(
            default=list(STANDARDISE_STEPS), min_length=1, max_length=4,
            description="Standardisation steps in order: cleanup (normalise functional groups, reionise), fragment_parent (keep the parent fragment, drop salts and solvents), uncharge (neutralise), canonical_tautomer.",
        ),
    ) -> ToolResult:
        return _result(standardise(molecules, list(steps)))

    mcp.tool(
        chem_standardize,
        name="chem_standardize",
        description="Standardise structures with RDKit MolStandardize (cleanup, parent fragment, neutralise, canonical tautomer) and report each standardised SMILES and InChIKey. No network call.",
        annotations=_local("RDKit standardisation"),
    )

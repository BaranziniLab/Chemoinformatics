"""Typed RDKit tools: values for known molecules, limits and the MCP surface."""

import asyncio
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chemoinformaticsagent import chem_tools  # noqa: E402
from chemoinformaticsagent.server import create_server  # noqa: E402

ASPIRIN = "CC(=O)Oc1ccccc1C(=O)O"
SALICYLIC = "O=C(O)c1ccccc1O"


def call(name, args):
    from fastmcp import Client

    async def go():
        async with Client(create_server()) as client:
            result = await client.call_tool(name, args, raise_on_error=False)
            return result

    return asyncio.run(go())


class Descriptors(unittest.TestCase):
    def test_aspirin(self):
        mol = chem_tools.parse_structure(ASPIRIN)
        d = chem_tools.descriptor_record(mol)
        self.assertEqual(d["formula"], "C9H8O4")
        self.assertAlmostEqual(d["molecular_weight"], 180.159, places=2)
        self.assertAlmostEqual(d["exact_mass"], 180.042259, places=4)
        self.assertEqual(d["inchikey"], "BSYNRYMUTXBXSQ-UHFFFAOYSA-N")
        self.assertAlmostEqual(d["tpsa"], 63.6, places=1)
        self.assertEqual(d["h_bond_donors"], 1)
        self.assertEqual(d["rotatable_bonds"], 2)
        self.assertEqual(d["aromatic_rings"], 1)
        self.assertEqual(d["lipinski_violations"], 0)
        self.assertTrue(d["veber_pass"])
        self.assertAlmostEqual(d["clogp_crippen"], 1.31, places=2)

    def test_inchi_input_gives_the_same_key(self):
        mol = chem_tools.parse_structure("InChI=1S/C9H8O4/c1-6(10)13-8-5-3-2-4-7(8)9(11)12/h2-5H,1H3,(H,11,12)")
        self.assertEqual(chem_tools.descriptor_record(mol)["inchikey"], "BSYNRYMUTXBXSQ-UHFFFAOYSA-N")

    def test_unparsable_structure_is_listed_not_fatal(self):
        result = call("chem_descriptors", {"molecules": [ASPIRIN, {"id": "bad", "structure": "C1CC(("}]})
        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(len(payload["results"]), 1)
        self.assertEqual(payload["unparsed"][0]["id"], "bad")

    def test_all_descriptors_is_capped(self):
        result = call("chem_descriptors", {"molecules": [ASPIRIN] * 51, "include_all_rdkit": True})
        self.assertTrue(result.is_error)
        result = call("chem_descriptors", {"molecules": [ASPIRIN], "include_all_rdkit": True})
        self.assertGreater(len(json.loads(result.content[0].text)["results"][0]["rdkit_descriptors"]), 150)

    def test_molecule_count_limit(self):
        result = call("chem_descriptors", {"molecules": ["C"] * (chem_tools.MAX_MOLECULES + 1)})
        self.assertTrue(result.is_error)


class Similarity(unittest.TestCase):
    def test_ranks_the_closer_molecule_first(self):
        out = chem_tools.similarity(ASPIRIN, [{"id": "benzene", "structure": "c1ccccc1"}, {"id": "salicylic", "structure": SALICYLIC}, ASPIRIN])
        ids = [h["id"] for h in out["hits"]]
        self.assertEqual(ids[0], "2")  # aspirin itself, similarity 1
        self.assertEqual(out["hits"][0]["similarity"], 1.0)
        self.assertLess(ids.index("salicylic"), ids.index("benzene"))

    def test_every_fingerprint_runs(self):
        for kind in ("morgan", "feature_morgan", "rdkit", "atom_pair", "maccs"):
            out = chem_tools.similarity(ASPIRIN, [SALICYLIC], fingerprint=kind)
            self.assertEqual(len(out["hits"]), 1, kind)

    def test_bad_query_is_an_error(self):
        result = call("chem_similarity", {"query": "not a molecule((", "candidates": [ASPIRIN]})
        self.assertTrue(result.is_error)


class Substructure(unittest.TestCase):
    def test_carboxylic_acid(self):
        out = chem_tools.substructure("C(=O)[OX2H1]", [ASPIRIN, "CCO", SALICYLIC], only_matches=True)
        self.assertEqual(out["matched"], 2)
        self.assertEqual([r["id"] for r in out["results"]], ["0", "2"])
        self.assertEqual(len(out["results"][0]["atom_indices"][0]), 3)

    def test_bad_pattern_is_an_error(self):
        result = call("chem_substructure", {"pattern": "[C;", "molecules": [ASPIRIN]})
        self.assertTrue(result.is_error)


class Standardise(unittest.TestCase):
    def test_salt_is_stripped_and_neutralised(self):
        out = chem_tools.standardise(["CC(=O)[O-].[Na+]"], list(chem_tools.STANDARDISE_STEPS))
        row = out["results"][0]
        self.assertEqual(row["standardised_smiles"], "CC(=O)O")
        self.assertTrue(row["changed"])

    def test_tautomer_canonicalisation_is_stable(self):
        a = chem_tools.standardise(["Oc1ccccn1"], ["canonical_tautomer"])["results"][0]["standardised_smiles"]
        b = chem_tools.standardise(["O=c1cccc[nH]1"], ["canonical_tautomer"])["results"][0]["standardised_smiles"]
        self.assertEqual(a, b)


class Surface(unittest.TestCase):
    def test_tools_and_annotations(self):
        from fastmcp import Client

        async def go():
            async with Client(create_server()) as client:
                return {t.name: t for t in await client.list_tools()}

        tools = asyncio.run(go())
        for name in ("chem_descriptors", "chem_similarity", "chem_substructure", "chem_standardize"):
            hints = tools[name].annotations.model_dump(by_alias=True)
            self.assertTrue(hints["readOnlyHint"], name)
            self.assertFalse(hints["openWorldHint"], name)
        self.assertIn("chem_get", tools)
        self.assertNotIn("chem_write", tools)


if __name__ == "__main__":
    unittest.main()

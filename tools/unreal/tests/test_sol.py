"""Vérifie le vrai plancher généré et les ouvertures souterraines du projet."""
import json
import math
import struct
import unittest
from pathlib import Path
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

JEU = Path(r'C:\dev\game')

class PlancherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = Path(r'C:\dev\Casa\Donnees\sol.bin').read_bytes()
        assert data[:4] == b'CASS'
        count = struct.unpack_from('<I', data, 4)[0]
        assert len(data) == 8 + 16 * count
        cls.bandes = [struct.unpack_from('<4f', data, 8 + 16 * i) for i in range(count)]

    def test_rue_voisine_tremie_est_protegee(self):
        x, z = -41.29, -114.63
        self.assertTrue(any(a <= x <= c and b <= z <= d for a, b, c, d in self.bandes))

    def test_les_ouvertures_souterraines_restent_libres(self):
        contours = []
        for name in ('underpass', 'tremie_mosquee', 'tremie_almohades'):
            data = json.loads((JEU / f'assets/{name}.json').read_text(encoding='utf-8'))
            contours += [Polygon(c).buffer(2) for c in data['cut'] if Polygon(c).is_valid]
        ouvertures = unary_union(contours)
        for b in self.bandes:
            self.assertFalse(ouvertures.intersects(box(*b)), str(b))

    def test_bandes_finies_et_ordonnees(self):
        for a, b, c, d in self.bandes:
            self.assertTrue(all(math.isfinite(x) for x in (a, b, c, d)))
            self.assertLess(a, c)
            self.assertLess(b, d)

if __name__ == '__main__':
    unittest.main()

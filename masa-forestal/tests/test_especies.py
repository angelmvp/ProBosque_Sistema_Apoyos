import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import preparar_especies as pe

HEADER = ['UPMID', 'IDConglomerado', 'Anio_C3', 'FechaInicio_C3', 'Sitio_C3', 'SitioID_C3', 'X_C3', 'Y_C3', 'SitioAccesible_C3',
          'FaseSucesional_C3', 'ClaveVegetacion_C3', 'conArbolado_C3', 'CVE_S7_C3', 'DESCRIP_S7_C3', 'Formacion_S7_C3',
          'cve_municipio', 'municipio', 'coordenadas_grados_y_acceso_validos', 'etiqueta_bosque_validada', 'estado_revision']


def site(upm, year, number, municipality, code, name, formation, ok=True):
    return [upm, '1', year, '', number, '9', '-99.6', '19.1', '1' if ok else '0', '', '', '1', code, name, formation,
            municipality, 'x', 'True' if ok else 'False', '', 'pendiente']


def write_xlsx(path, rows, sheet='Arbolado'):
    def cell(ref, value):
        if isinstance(value, (int, float)):
            return f'<c r="{ref}"><v>{value}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>'
    body = ''.join('<row r="%d">%s</row>' % (i + 1, ''.join(cell('%s%d' % (chr(65 + j), i + 1), v) for j, v in enumerate(r)))
                   for i, r in enumerate(rows))
    ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('xl/workbook.xml', f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets>'
                   f'<sheet name="Sitio" sheetId="1" r:id="rId1"/><sheet name="{sheet}" sheetId="2" r:id="rId2"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Target="worksheets/sheet2.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml', f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>UPMID</t></is></c></row></sheetData></worksheet>')
        z.writestr('xl/worksheets/sheet2.xml', f'<worksheet xmlns="{ns}"><sheetData>{body}</sheetData></worksheet>')


class EspeciesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.sites = self.dir / 'sitios.csv'
        with open(self.sites, 'w', encoding='utf-8-sig', newline='') as h:
            w = csv.writer(h)
            w.writerow(HEADER)
            w.writerow(site('100', '2015', '1', '110', 'BP', 'BOSQUE DE PINO', 'CONÍFERAS'))
            w.writerow(site('100', '2015', '2', '110', 'BP', 'BOSQUE DE PINO', 'CONÍFERAS'))
            w.writerow(site('200', '2016', '1', '8', 'BQ', 'BOSQUE DE ENCINO', 'LATIFOLIADAS'))
            w.writerow(site('300', '2016', '1', '8', 'BQ', 'BOSQUE DE ENCINO', 'LATIFOLIADAS', ok=False))
        self.catalog = self.dir / 'catalogo.json'
        self.catalog.write_text(json.dumps({'municipios': [{'cvegeo': '15110'}, {'cvegeo': '15008'}, {'cvegeo': '15001'}]}), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def test_comunidades_sin_libro(self):
        data = pe.build(None, self.sites, self.catalog)
        self.assertFalse(data['speciesSource']['loaded'])
        self.assertEqual(data['municipalities']['15110']['sites'], 2)
        self.assertEqual(data['municipalities']['15110']['communities'][0]['name'], 'Bosque de pino')
        self.assertEqual(data['municipalities']['15008']['sites'], 1)  # el sitio inaccesible se descarta
        self.assertEqual(data['municipalities']['15001'], {'sites': 0, 'years': [], 'communities': [], 'species': []})

    def test_especies_desde_libro(self):
        book = self.dir / 'infys.xlsx'
        write_xlsx(book, [
            ['UPMID', 'Anio_C3', 'Sitio_C3', 'Familia_APG_C3', 'NombreCientifico_APG_C3'],
            [100, 2015, 1, 'PINACEAE', 'Pinus montezumae'],
            [100, 2015, 1, 'PINACEAE', 'Pinus montezumae'],
            [100, 2015, 2, 'PINACEAE', 'Pinus montezumae'],
            [100, 2015, 2, 'FAGACEAE', 'Quercus laurina'],
            [200, 2016, 1, 'FAGACEAE', 'Quercus rugosa'],
            [200, 2016, 1, '', 'ND'],
            [999, 2016, 1, 'FAGACEAE', 'Quercus rugosa'],
        ])
        data = pe.build(book, self.sites, self.catalog)
        audit = data['speciesSource']['audit']
        self.assertTrue(data['speciesSource']['loaded'])
        self.assertEqual((audit['sheet'], audit['rows'], audit['joined_rows'], audit['unjoined_rows'], audit['unidentified_rows']), ('Arbolado', 7, 5, 1, 1))
        species = data['municipalities']['15110']['species']
        self.assertEqual(species[0], {'name': 'Pinus montezumae', 'family': 'Pinaceae', 'trees': 3, 'sites': 2})
        self.assertEqual(species[1]['name'], 'Quercus laurina')
        self.assertEqual([s['name'] for s in data['municipalities']['15008']['species']], ['Quercus rugosa'])

    def test_libro_sin_arbolado(self):
        book = self.dir / 'otro.xlsx'
        write_xlsx(book, [['UPMID', 'Anio_C3', 'Sitio_C3', 'UsoSuelo'], [100, 2015, 1, 'Forestal']], sheet='Suelo')
        data = pe.build(book, self.sites, self.catalog)
        self.assertFalse(data['speciesSource']['loaded'])
        self.assertEqual(data['municipalities']['15110']['species'], [])

    def test_archivo_real_de_sitios(self):
        data = pe.build(None)
        self.assertEqual(len(data['municipalities']), 125)
        self.assertEqual(data['communitiesSource']['sites'], 585)
        self.assertEqual(sum(1 for m in data['municipalities'].values() if m['sites']), 57)


if __name__ == '__main__':
    unittest.main()

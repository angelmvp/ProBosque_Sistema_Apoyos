import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildHistory, mapColor, MAP_SCALES, validateFilters } from '../dist/domain.js';

const snapshot = JSON.parse(readFileSync(new URL('../dist/data/piloto.json', import.meta.url)));
const municipalities = JSON.parse(readFileSync(new URL('../dist/data/municipios.json', import.meta.url))).features.map(f=>f.properties);
const params = (from='2017',to='2025') => ({municipality:'15',frequency:'anual',from,to});

test('total estatal suma 125 municipios y calcula el porcentaje sobre el total anterior',()=>{
  for(const row of buildHistory('real',params(),municipalities,snapshot)) {
    const current=Object.values(snapshot.municipalRecords).map(rows=>rows.find(r=>r.period===row.period));
    const prior=Object.values(snapshot.municipalRecords).map(rows=>rows.find(r=>r.period===row.reference));
    const sum=rows=>rows.reduce((n,r)=>n+r.forestHa,0);
    assert.ok(Math.abs(row.forestHa-sum(current))<1e-7);
    assert.ok(Math.abs(row.change.ha-(sum(current)-sum(prior)))<1e-7);
    assert.ok(Math.abs(row.change.pct-100*(sum(current)-sum(prior))/sum(prior))<1e-9);
    assert.equal(row.includedMunicipalities,125);
    assert.equal(row.forestValidated,false);
  }
});
test('un municipio ausente o una fuente distinta impide presentar un total estatal',()=>{
  for(const kind of ['missing','source','geometry','duplicate','catalog']){
    const copy=structuredClone(snapshot);
    const rows=copy.municipalRecords['15106'];
    const row=rows.find(r=>r.period==='2025');
    if(kind==='missing')rows.splice(rows.indexOf(row),1);
    else if(kind==='source')row.source='other';
    else if(kind==='geometry')row.geometryVersion='other';
    else if(kind==='duplicate')rows.push({...row});
    else delete copy.municipalRecords['15106'];
    const result=buildHistory('real',params('2025','2025'),municipalities,copy)[0];
    assert.equal(result.forestHa,null,kind);
    assert.equal(result.change.ha,null,kind);
  }
});
test('no salta años faltantes ni mezcla ediciones para el cambio estatal',()=>{
  for(const kind of ['missing','edition']){
    const copy=structuredClone(snapshot);
    const rows=copy.municipalRecords['15106'];
    const row=rows.find(r=>r.period==='2024');
    if(kind==='missing')rows.splice(rows.indexOf(row),1);else row.sourceFingerprint='other';
    const result=buildHistory('real',params('2025','2025'),municipalities,copy)[0];
    assert.ok(result.forestHa>0);
    assert.deepEqual(result.change,{ha:null,pct:null});
  }
});
test('total estatal sin datos no se convierte en cero ni admite bimestres',()=>{
  assert.equal(buildHistory('real',params('2026','2026'),municipalities,snapshot)[0].forestHa,null);
  assert.throws(()=>validateFilters({...params(),frequency:'bimestral',from:'2025-B1',to:'2025-B2'},municipalities,snapshot.cutoff));
});
test('colores distinguen aumentos, pérdidas, cero y ausencia con intervalos fijos',()=>{
  assert.equal(mapColor('change',-1),MAP_SCALES.change[0].color);
  assert.equal(mapColor('change',-.01),MAP_SCALES.change[1].color);
  assert.equal(mapColor('change',0),MAP_SCALES.change[2].color);
  assert.equal(mapColor('change',.01),MAP_SCALES.change[3].color);
  assert.equal(mapColor('change',1),MAP_SCALES.change[4].color);
  assert.notEqual(mapColor('change',null),mapColor('change',0));
  for(const [value,index] of [[0,0],[19.9,0],[20,1],[40,2],[60,3],[80,4],[100,4]])assert.equal(mapColor('coverage',value),MAP_SCALES.coverage[index].color);
});

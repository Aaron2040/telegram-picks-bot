/* Rebuild using Natural Earth 1:10m GeoJSON, public domain.
   https://github.com/nvkelso/natural-earth-vector/tree/master/geojson
   tmp/world10m.geojson = ne_10m_admin_0_countries.geojson
   tmp/states10m.geojson = ne_10m_admin_1_states_provinces.geojson */
const fs=require('node:fs');
const dir='webapp/wallet/';
const read=f=>fs.readFileSync(f,'utf8');
const borders={};
for (const file of ['world','states']) {
  for(const {properties:p,geometry:g} of JSON.parse(read('tmp/'+file+'10m.geojson')).features){
    const code=file==='world'?p.ISO_A2_EH:p.iso_3166_2;
    if(!['PE','CO','FR','PL','CA-ON','ES','MX'].includes(code)||p.ADMIN==='Clipperton Island') continue;
    const polygons=g.type==='Polygon'?[g.coordinates]:g.coordinates;
    borders[code]=polygons.filter(poly=>code!=='FR'||poly[0][0][1]>41)
      .map(poly=>poly.map(ring=>ring.map(pair=>pair.map(v=>+v.toFixed(5)))));
  }
}
if(Object.keys(borders).length!==7)throw Error('missing boundaries');
fs.writeFileSync(dir+'boundaries.js','// Natural Earth 1:10m · public domain · tools/build_regions.cjs\nconst geoBorders='+JSON.stringify(borders)+';\n');

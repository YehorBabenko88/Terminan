import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {buildGraphLines} from '../terminan/graph_view.mjs';

const THREE = {
  BufferGeometry: class {
    setAttribute(name, value) { this[name] = value; }
    setIndex(value) { this.index = value; }
    dispose() { this.disposed = true; }
  },
  Float32BufferAttribute: class {
    constructor(values, size) { this.array = new Float32Array(values); this.itemSize = size; }
  },
  LineSegments: class {
    constructor(geometry, material) { this.geometry = geometry; this.material = material; }
  },
};
const fixture = () => ({encoding:'math.sphere.geometry.v1-review',coordinate_frame:'cartesian_xyz',units:'synthetic',center:[0,0,0],radius:1,vertex_ids:['a','b','c'],positions:[[1,0,0],[0,1,0],[0,0,1]],edges:[[0,1],[1,2]]});
const material = {};

test('direct coordinates and edges, no mutation or new topology', () => {
  const p = fixture(), before = JSON.stringify(p), result = buildGraphLines(THREE,p,material);
  assert.deepEqual([...result.geometry.position.array],p.positions.flat());
  assert.deepEqual(result.geometry.index,p.edges.flat());
  assert.equal(result.material,material);
  assert.equal(JSON.stringify(p),before);
});
test('empty edge list stays empty', () => {
  const p=fixture();p.edges=[];assert.deepEqual(buildGraphLines(THREE,p,material).geometry.index,[]);
});
for (const [label, mutate] of [
  ['wrong encoding',p=>p.encoding='old'], ['duplicate vertex',p=>p.vertex_ids[1]='a'],
  ['nonfinite position',p=>p.positions[0][0]=Infinity], ['float32 overflow',p=>p.positions[0][0]=1e100],
  ['invalid index',p=>p.edges[0][1]=3], ['noninteger index',p=>p.edges[0][1]=0.5],
  ['invalid radius',p=>p.radius=0], ['missing position',p=>p.positions.pop()],
  ['unknown field',p=>p.qualified=true], ['wrong frame',p=>p.coordinate_frame='polar'],
]) test(label,()=>{const p=fixture();mutate(p);assert.throws(()=>buildGraphLines(THREE,p,material),TypeError);});

test('owner G19 synthetic fixture, required and byte pinned', () => {
  const raw=readFileSync(new URL('./fixtures/g19_geometry.json', import.meta.url));
  assert.equal(createHash('sha256').update(raw).digest('hex'), '506662d97be874b205b9c1f9640bbdae384899fb36860a93de43d731cdec70f8');
  const report=JSON.parse(raw);
  assert.equal(report.qualified,false);
  assert.equal(report.execution_authority,false);
  assert.equal(report.trading_authorized,false);
  assert.equal(report.geometry.owner_receipt,'SYNTHETIC-NOT-AUTHENTICATED');
  const p=JSON.parse(Buffer.from(report.geometry.raw_b64,'base64').toString('utf8'));
  const result=buildGraphLines(THREE,p,material);
  assert.deepEqual([...result.geometry.position.array],p.positions.flat());
  assert.deepEqual(result.geometry.index,p.edges.flat());
});

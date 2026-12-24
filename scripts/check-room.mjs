// The bedroom stays small, keeps its furniture and carries its own baked light.
import assert from 'node:assert/strict';
import fs from 'node:fs';

const bytes = fs.readFileSync(new URL('../site/assets/room/bedroom.glb', import.meta.url));
const asset = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)));
const triangles = asset.meshes.flatMap(m => m.primitives)
  .reduce((sum, p) => sum + asset.accessors[p.indices].count / 3, 0);

assert.ok(bytes.length <= 3e6, `GLB stays under 3 MB (${bytes.length})`);
assert.ok(triangles <= 60000, `triangle budget (${triangles})`);
assert.deepEqual(asset.nodes.map(n => n.name).sort(),
  ['Bed', 'Bookshelf', 'Chair', 'Desk', 'Dresser', 'Laptop', 'Monitor', 'Shell', 'TV', 'Window', 'ZV-E10']);
for (const material of asset.materials) assert.ok(material.extensions?.KHR_materials_unlit, `${material.name} is unlit`);
assert.equal(asset.images.length, 2, 'baked light for the room and the furniture');
console.log(`PASS: bedroom ${(bytes.length / 1e6).toFixed(2)} MB, ${triangles} triangles, furniture and baked light.`);

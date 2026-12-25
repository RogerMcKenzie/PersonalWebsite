// Every card with a room has a small, self-lit model that the visitor can stand in the middle of.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { ROOMS } from '../site/room.js';
import { extraMemoryCards } from '../site/sd-cards.js';

const furniture = {
  childhood: ['Bed', 'Bookshelf', 'Chair', 'Desk', 'Dresser', 'Laptop', 'Monitor', 'Nest_Hub', 'Shell', 'TV', 'Window'],
  college: ['Backpack_Dark', 'Backpack_Grey', 'Bed', 'Chair', 'Closet', 'Desk', 'Dresser', 'Fridge', 'Hamper', 'Lamp', 'Laptop',
    'Mirror', 'Posters', 'Purifier', 'Rack', 'Shell', 'Shoes', 'Window'],
};
const scripts = { childhood: 'build-room.py', college: 'build-current-room.py' };
assert.deepEqual(extraMemoryCards.filter(card => card.room).map(card => card.id), Object.keys(ROOMS), 'each room has its SD card');

for (const [room, { url, stand }] of Object.entries(ROOMS)) {
  const bytes = fs.readFileSync(new URL(`../site/${url.split('?')[0]}`, import.meta.url));
  const asset = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)));
  const triangles = asset.meshes.flatMap(m => m.primitives)
    .reduce((sum, p) => sum + asset.accessors[p.indices].count / 3, 0);
  assert.ok(bytes.length <= 3e6, `${room} stays under 3 MB (${bytes.length})`);
  assert.ok(triangles <= 60000, `${room} triangle budget (${triangles})`);
  const names = asset.nodes.map(n => n.name);
  for (const name of furniture[room]) assert.ok(names.includes(name), `${room} has its ${name}`);
  assert.ok(!names.includes('ZV-E10'), `${room} leaves the camera in the visitor's hands`);
  // room.js replaces the mirror's material with a live reflection.
  for (const material of asset.materials.filter(m => m.name !== 'Mirror')) {
    assert.ok(material.extensions?.KHR_materials_unlit, `${room}: ${material.name} is unlit`);
  }
  assert.equal(asset.images.length, 2, `${room} has baked light for the room and the furniture`);

  // Blender's (x, y, z) is (x, z, -y) here. The model only holds what can be seen from this spot.
  const source = fs.readFileSync(new URL(scripts[room], import.meta.url), 'utf8');
  const [x, y, z] = source.match(/STAND = \(([^)]+)\)/)[1].split(',').map(Number);
  assert.deepEqual(stand, [x, z, -y], `${room} was built for where the visitor stands`);
  for (const { name, mesh } of asset.nodes) {
    const { min, max } = asset.accessors[asset.meshes[mesh].primitives[0].attributes.POSITION];
    const inside = [0, 2].every(i => stand[i] > min[i] && stand[i] < max[i]);
    if (name === 'Shell') assert.ok(inside, `${room}: the visitor stands indoors`);
    else if (inside) assert.ok(max[1] < stand[1] - .4 || min[1] > stand[1] + .4, `${room}: the visitor stands clear of the ${name}`);
  }
  console.log(`PASS: ${room} ${(bytes.length / 1e6).toFixed(2)} MB, ${triangles} triangles, furniture, baked light and a clear place to stand.`);
}

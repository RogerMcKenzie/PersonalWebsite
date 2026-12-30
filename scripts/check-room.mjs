// Every card with a room has a small, self-lit model that the visitor can stand in the middle of.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { ROOMS } from '../site/room.js';
import { direction } from '../site/room-motion.js';
import { extraMemoryCards } from '../site/sd-cards.js';

// Same view when holding the phone upright or rolled on either side.
for (const [alpha, beta, gamma] of [[45, 90, 0], [135, 0, -90], [315, 0, 90]]) {
  const { yaw, pitch } = direction({ alpha, beta, gamma });
  assert.ok(Math.abs(Math.sin(yaw - Math.PI / 4)) < 1e-8 && Math.cos(yaw - Math.PI / 4) > 0);
  assert.ok(Math.abs(pitch) < 1e-8);
}
assert.ok(Math.abs(direction({ alpha: 0, beta: 60, gamma: 0 }).pitch + Math.PI / 6) < 1e-8);
assert.equal(direction({ alpha: null, beta: 80, gamma: 0 }), undefined);
assert.equal(direction({ alpha: 0, beta: 0, gamma: 0 }), undefined);

const furniture = {
  childhood: ['Bed', 'Bookshelf', 'Chair', 'Desk', 'Dresser', 'Laptop', 'Monitor', 'Nest_Hub', 'Shell', 'TV', 'Window'],
  college: ['Amazon', 'Backpack_Dark', 'Backpack_Grey', 'Bed', 'Case_Logic', 'Chair', 'Clogs', 'Closet', 'Desk', 'Dresser', 'Fridge',
    'Gator', 'Hamper', 'Keychain', 'Lamp', 'Laptop', 'Mirror', 'Nest_Hub', 'North_Face', 'Posters', 'Purifier', 'Rack',
    'Shell', 'Shoes', 'Silver_Runners', 'Window', 'Work_Boots'],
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
  const bounds = new Map(asset.nodes.map(({ name, mesh }) =>
    [name, asset.accessors[asset.meshes[mesh].primitives[0].attributes.POSITION]]));
  for (const name of furniture[room]) assert.ok(bounds.has(name), `${room} has its ${name}`);
  if (room === 'college') {
    assert.ok(!bounds.has('Vitamins') && !bounds.has('Lamp_Shelves'), 'Fridge and lamp shelves stay clear');
    assert.ok(bounds.get('Fridge').max[1] <= .841, 'No raised covers on the fridge');
    for (const [pair, shelf] of [['Shoes', .266], ['Silver_Runners', .266], ['Work_Boots', .066], ['Clogs', .066]]) {
      const { min, max } = bounds.get(pair);
      assert.ok(Math.abs(min[1] - shelf) < .005 && max[1] < shelf + .19, `${pair} fits its shelf`);
      assert.ok(min[2] >= -1.50 && max[2] <= -.90 && max[2] - min[2] > .17, `${pair} spans two shoes on the rack`);
    }
    const rack = bounds.get('Rack');
    for (const [item, width] of [['Keys', .085], ['Wallet', .11], ['AirPods', .065]]) {
      const part = bounds.get(item);
      assert.ok(part && Math.abs(part.min[1] - rack.max[1]) < .001, `${item} rests on the rack`);
      assert.ok([0, 2].every(i => part.min[i] >= rack.min[i] && part.max[i] <= rack.max[i]
        && part.max[i] - part.min[i] <= width), `${item} fits on the rack at pocket size`);
      assert.ok(part.min[2] > bounds.get('Purifier').max[2], `${item} clears the purifier`);
    }
    const dresser = bounds.get('Dresser'), hub = bounds.get('Nest_Hub');
    assert.ok(Math.abs(hub.min[1] - dresser.max[1]) < .001, 'Nest Hub rests on the dresser');
    assert.ok([0, 2].every(i => hub.min[i] >= dresser.min[i] && hub.max[i] <= dresser.max[i]), 'Nest Hub fits on the dresser');
    assert.ok(!bounds.has('Case') && !bounds.has('Dresser_Top'), 'Old dresser props are removed');
  }
  assert.ok(!bounds.has('ZV-E10'), `${room} leaves the camera in the visitor's hands`);
  // room.js replaces the mirror's material with a live reflection.
  for (const material of asset.materials.filter(m => m.name !== 'Mirror')) {
    assert.ok(material.extensions?.KHR_materials_unlit, `${room}: ${material.name} is unlit`);
  }
  assert.equal(asset.images.length, 2, `${room} has baked light for the room and the furniture`);

  // Blender's (x, y, z) is (x, z, -y) here. The model only holds what can be seen from this spot.
  const source = fs.readFileSync(new URL(scripts[room], import.meta.url), 'utf8');
  const [x, y, z] = source.match(/STAND = \(([^)]+)\)/)[1].split(',').map(Number);
  assert.deepEqual(stand, [x, z, -y], `${room} was built for where the visitor stands`);
  for (const [name, { min, max }] of bounds) {
    const inside = [0, 2].every(i => stand[i] > min[i] && stand[i] < max[i]);
    if (name === 'Shell') assert.ok(inside, `${room}: the visitor stands indoors`);
    else if (inside) assert.ok(max[1] < stand[1] - .4 || min[1] > stand[1] + .4, `${room}: the visitor stands clear of the ${name}`);
  }
  console.log(`PASS: ${room} ${(bytes.length / 1e6).toFixed(2)} MB, ${triangles} triangles, furniture, baked light and a clear place to stand.`);
}

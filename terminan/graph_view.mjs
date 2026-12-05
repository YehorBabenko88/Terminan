// Presentation only. The existing Math owner transport must authenticate and
// admit the report and decode strict raw JSON before invoking this adapter.
// No route, receipt authentication, scientific projection or source authority.
const fields = ['encoding', 'coordinate_frame', 'units', 'center', 'radius', 'vertex_ids', 'positions', 'edges'];
const xyz = p => Array.isArray(p) && p.length === 3 && p.every(x => typeof x === 'number' && Number.isFinite(x));

export function buildGraphLines(THREE, geometry, material) {
  if (!geometry || typeof geometry !== 'object' || Array.isArray(geometry) ||
      Object.keys(geometry).length !== fields.length || !fields.every(k => Object.hasOwn(geometry, k)) ||
      geometry.encoding !== 'math.sphere.geometry.v1-review' || geometry.coordinate_frame !== 'cartesian_xyz' ||
      typeof geometry.units !== 'string' || !geometry.units || !xyz(geometry.center) ||
      typeof geometry.radius !== 'number' || !Number.isFinite(geometry.radius) || geometry.radius <= 0) {
    throw new TypeError('Invalid geometry domain');
  }
  const {vertex_ids: ids, positions, edges} = geometry;
  if (!Array.isArray(ids) || !Array.isArray(positions) || !Array.isArray(edges) || ids.length !== positions.length ||
      ids.some(id => typeof id !== 'string' || !id) || new Set(ids).size !== ids.length ||
      !positions.every(p => xyz(p) && p.every(x => Number.isFinite(Math.fround(x)))) ||
      !edges.every(e => Array.isArray(e) && e.length === 2 && e.every(i => Number.isSafeInteger(i) && i >= 0 && i < ids.length && i <= 0xffffffff))) {
    throw new TypeError('Invalid vertices or edges');
  }
  // GPU float32 is a display representation only; never feed it into Math.
  const buffer = new THREE.BufferGeometry();
  try {
    buffer.setAttribute('position', new THREE.Float32BufferAttribute(positions.flat(), 3));
    buffer.setIndex(edges.flat());
    return new THREE.LineSegments(buffer, material);
  } catch (error) {
    buffer.dispose();
    throw error;
  }
}

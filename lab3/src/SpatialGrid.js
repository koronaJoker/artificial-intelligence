// Пространственный хеш для поиска соседей в ближайших ячейках.
export class SpatialGrid {
  constructor(cellSize) { this.cellSize = cellSize; this.cells = new Map(); }
  rebuild(fishes) {
    this.cells.clear();
    for (const fish of fishes) {
      const key = this.key(fish.position);
      if (!this.cells.has(key)) this.cells.set(key, []);
      this.cells.get(key).push(fish);
    }
  }
  key(p) { return `${Math.floor(p.x / this.cellSize)},${Math.floor(p.y / this.cellSize)}`; }
  nearby(p, radius) {
    const result = [], size = this.cellSize;
    for (let x = Math.floor((p.x - radius) / size); x <= Math.floor((p.x + radius) / size); x++) {
      for (let y = Math.floor((p.y - radius) / size); y <= Math.floor((p.y + radius) / size); y++) {
        const cell = this.cells.get(`${x},${y}`);
        if (cell) result.push(...cell);
      }
    }
    return result;
  }
}

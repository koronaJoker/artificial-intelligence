export class Fish {
  constructor(id, position, velocity, random = Math.random) {
    this.id = id;
    this.position = position;
    this.velocity = velocity;
    // Вмещает весь рисунок, включая хвост.
    this.radius = 10;
    this.tone = random();
    this.phase = random() * Math.PI * 2;
    this.trail = [];
    this.forces = {};
  }
}

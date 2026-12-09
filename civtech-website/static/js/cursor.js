// Lightweight cursor follower with a soft particle trail.
// Disabled automatically on touch devices and for reduced-motion users.
(function () {
  var finePointer = window.matchMedia("(pointer: fine)").matches;
  var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!finePointer || reducedMotion) return;

  var ring = document.createElement("div");
  ring.className = "cursor-ring";
  var dot = document.createElement("div");
  dot.className = "cursor-dot";
  document.body.appendChild(ring);
  document.body.appendChild(dot);

  var particles = [];
  for (var i = 0; i < 10; i++) {
    var p = document.createElement("div");
    p.className = "cursor-particle";
    p.style.opacity = "0";
    document.body.appendChild(p);
    particles.push({ el: p, x: -20, y: -20, life: 0 });
  }

  var mouseX = -50, mouseY = -50;
  var ringX = -50, ringY = -50;
  var particleIndex = 0;
  var lastSpawn = 0;

  window.addEventListener("pointermove", function (event) {
    mouseX = event.clientX;
    mouseY = event.clientY;
    dot.style.transform = "translate(" + (mouseX - 3.5) + "px," + (mouseY - 3.5) + "px)";

    var now = performance.now();
    if (now - lastSpawn > 45) {
      lastSpawn = now;
      var particle = particles[particleIndex % particles.length];
      particleIndex++;
      particle.x = mouseX;
      particle.y = mouseY;
      particle.life = 1;
    }
  }, { passive: true });

  function animate() {
    ringX += (mouseX - ringX) * 0.18;
    ringY += (mouseY - ringY) * 0.18;
    ring.style.transform = "translate(" + (ringX - 18) + "px," + (ringY - 18) + "px)";

    particles.forEach(function (particle) {
      if (particle.life > 0) {
        particle.life -= 0.04;
        particle.y -= 0.4;
        particle.el.style.opacity = String(Math.max(particle.life, 0) * 0.7);
        particle.el.style.transform = "translate(" + (particle.x - 3) + "px," + (particle.y - 3) + "px) scale(" + particle.life + ")";
      } else {
        particle.el.style.opacity = "0";
      }
    });

    requestAnimationFrame(animate);
  }
  requestAnimationFrame(animate);
})();

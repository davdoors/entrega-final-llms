// El lector HTTP sigue recibiendo datos mientras el navegador pinta cada cuadro.
export function textBuffer(write) {
  const segments = new Intl.Segmenter("es", {granularity: "grapheme"});
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const pending = [];
  let frame, last, credit = 0, minimum = 85, resolve;
  const drained = new Promise(done => { resolve = done; });

  function flush() {
    cancelAnimationFrame(frame);
    frame = undefined;
    if (pending.length) write(pending.splice(0).join(""));
    resolve();
  }

  function tick(now) {
    // Con más texto en espera, aumenta el ritmo. El tiempo evita depender de los Hz.
    const speed = Math.max(minimum, pending.length / 1.3);
    credit += speed * Math.max(0, now - last) / 1000;
    last = now;
    const count = Math.floor(credit);
    if (count) write(pending.splice(0, count).join(""));
    credit -= count;
    if (pending.length) frame = requestAnimationFrame(tick);
    else {
      frame = undefined;
      if (confirmed) resolve();
    }
  }

  let confirmed = false;
  function onVisibility() {
    if (document.hidden) flush();
  }
  return {
    push(delta) {
      if (reduced.matches || document.hidden) {
        if (pending.length) write(pending.splice(0).join(""));
        write(delta);
        return;
      }
      for (const {segment} of segments.segment(delta)) pending.push(segment);
      if (frame === undefined) {
        last = performance.now();
        credit = 0;
        write(pending.splice(0, 3).join(""));
        if (pending.length) frame = requestAnimationFrame(tick);
      }
    },
    complete() {
      confirmed = true;
      // Tras done, limitar la espera visual a unos tres segundos.
      minimum = Math.max(minimum, pending.length / 3);
      if (!pending.length || document.hidden || reduced.matches) flush();
      else document.addEventListener("visibilitychange", onVisibility);
      return drained;
    },
    flush,
    dispose() {
      document.removeEventListener("visibilitychange", onVisibility);
      cancelAnimationFrame(frame);
      pending.length = 0;
    }
  };
}

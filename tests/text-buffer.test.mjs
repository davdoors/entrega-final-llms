import test from "node:test";
import assert from "node:assert/strict";
import {textBuffer} from "../app/static/text-buffer.js";

function setup(reduced = false) {
  globalThis.document = new EventTarget();
  globalThis.matchMedia = () => ({matches: reduced});
  let next, text = "";
  globalThis.requestAnimationFrame = fn => { next = fn; return 1; };
  globalThis.cancelAnimationFrame = () => { next = undefined; };
  const buffer = textBuffer(part => { text += part; });
  return {buffer, read: () => text, tick: ms => next?.(performance.now() + ms)};
}

test("muestra texto antes de done y conserva el orden al acelerar", async () => {
  const {buffer, read, tick} = setup();
  buffer.push("La Laguna");
  assert.equal(read(), "La ");
  const rest = " y el Teide".repeat(150);
  buffer.push(rest);
  tick(100);
  assert.ok(read().length > 50 && read().length < rest.length);
  const end = buffer.complete();
  tick(3200);
  await end;
  assert.equal(read(), "La Laguna" + rest);
  buffer.dispose();
});

test("cancelar descarta el texto pendiente", () => {
  const {buffer, read, tick} = setup();
  buffer.push("Más información");
  buffer.dispose();
  tick(1000);
  assert.equal(read(), "Más");
});

test("movimiento reducido muestra cada fragmento al recibirlo", async () => {
  const {buffer, read} = setup(true);
  buffer.push("Santa Cruz de Tenerife");
  assert.equal(read(), "Santa Cruz de Tenerife");
  await buffer.complete();
  buffer.dispose();
});

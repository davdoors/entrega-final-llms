import test from 'node:test';
import assert from 'node:assert/strict';
import {formatAnswer} from '../app/static/answer-format.js';

test('párrafos, listas, negritas y emojis', () => {
  assert.equal(formatAnswer('📍 **La Laguna**\n\n- Paseo\n- Plaza\n\n1. Inicio\n2. Fin'), '<p>📍 <strong>La Laguna</strong></p><ul><li>Paseo</li><li>Plaza</li></ul><ol><li>Inicio</li><li>Fin</li></ol>');
});
test('HTML y enlaces del modelo no se convierten en contenido activo', () => {
  const result = formatAnswer('<img src=x onerror=alert(1)>\n**<script>**\n[x](javascript:alert(1))');
  assert.ok(!result.includes('<img'));
  assert.ok(!result.includes('<script>'));
  assert.ok(!result.includes('<a'));
  assert.ok(result.includes('&lt;img'));
});
test('prefijos parciales del streaming y marcadores incompletos', () => {
  const text = '🌡️ **Temperatura**\n\n- Mínima: 12 °C\n- Máxima: 18 °C';
  for (let i=0; i<=text.length; i++) assert.doesNotThrow(() => formatAnswer(text.slice(0,i)));
  assert.equal(formatAnswer('**La'), '<p>**La</p>');
  assert.equal(formatAnswer('uno\r\ndos'), '<p>uno<br>dos</p>');
});

test('ficha meteorológica simulada separa datos y conserva fuente y unidades', () => {
  const result = formatAnswer('📍 **Masca · 31 de diciembre**\n\n- 🌡️ **Temperatura:** entre 13,3 °C y 17 °C.\n- 💧 **Probabilidad de precipitación:** 0 %.\n\nFuente: Open-Meteo.');
  assert.ok(result.includes('<strong>Masca · 31 de diciembre</strong>'));
  assert.equal((result.match(/<li>/g) || []).length, 2);
  assert.ok(result.includes('13,3 °C y 17 °C'));
  assert.ok(result.endsWith('<p>Fuente: Open-Meteo.</p>'));
});

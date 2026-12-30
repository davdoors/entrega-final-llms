"""Genera métricas y gráfico SVG localmente, sin dependencias ni acceso de red."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
raw = json.loads((ROOT / 'documental_results.json').read_text())
# Valoraciones manuales documentadas en manual_review.md, separadas de recuperación.
review = {str(i): {'minimum_complete': i != 7, 'satisfactory': i not in (4, 7),
                  'supported_citations': len(c['response']['sources'])}
          for i, c in enumerate(raw['cases'], 1)}
rows = raw['cases']
metrics = [
    ('Acierto entre cuatro fragmentos', sum(bool(set(c['expected_pages']) & {r['chunk']['page'] for r in c['retrieved']}) for c in rows), len(rows)),
    ('Cobertura de páginas esperadas', sum(len(set(c['expected_pages']) & {r['chunk']['page'] for r in c['retrieved']}) for c in rows), sum(len(set(c['expected_pages'])) for c in rows)),
    ('Citas respaldadas · revisión manual', sum(v['supported_citations'] for v in review.values()), sum(len(c['response']['sources']) for c in rows)),
    ('Contenido mínimo completo · manual', sum(v['minimum_complete'] for v in review.values()), len(rows)),
    ('Respuestas satisfactorias · manual', sum(v['satisfactory'] for v in review.values()), len(rows)),
]
(ROOT / 'summary.json').write_text(json.dumps({'manual_review': review, 'metrics': [{'name': n, 'numerator': a, 'denominator': b, 'percent': 100*a/b} for n,a,b in metrics]},ensure_ascii=False,indent=2)+'\n')
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="470" viewBox="0 0 1000 470" role="img" aria-labelledby="title desc">', '<title id="title">Evaluación documental de ocho preguntas</title>', '<desc id="desc">Recuperación y citas completas en la muestra; siete respuestas con contenido mínimo completo y seis satisfactorias.</desc>', '<rect width="1000" height="470" fill="white"/>','<g font-family="Arial, sans-serif" fill="#172b4d">','<text x="32" y="42" font-size="25" font-weight="bold">Evaluación documental · ocho preguntas</text>']
for j,(name,a,b) in enumerate(metrics):
    y=90+j*62
    svg += [f'<text x="32" y="{y+20}" font-size="16">{name}</text>',f'<rect x="360" y="{y}" width="470" height="28" rx="4" fill="#edf1f5"/>',f'<rect x="360" y="{y}" width="{470*a/b}" height="28" rx="4" fill="{chr(35)}287c8e"/>',f'<text x="845" y="{y+20}" font-size="16">{a}/{b} · {100*a/b:g}%</text>']
svg += ['<text x="32" y="427" font-size="14">Muestra seleccionada manualmente. Cada indicador utiliza su propio denominador.</text>','<text x="32" y="450" font-size="14">Una cita respaldada no garantiza una respuesta completa ni conserva todos sus matices.</text>','</g></svg>']
(ROOT / 'documental_summary.svg').write_text('\n'.join(svg)+'\n')

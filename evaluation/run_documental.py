"""Ejecuta los ocho casos acordados una vez, sin reintentos del SDK."""
import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient
from openai import OpenAI
from app import embeddings, rag
from app.config import Settings
from app.main import app
from app.retrieval import VectorIndex

CASES = [
('Según la guía, ¿qué tiene de peculiar el reloj de la Iglesia de la Concepción de La Laguna?', [3]),
('Según la guía, ¿dónde recomienda comer en La Laguna y qué plato propone pedir?', [4]),
('¿Qué precauciones indica la guía para visitar las playas de La Orotava y cuál señala como de difícil acceso?', [10,11]),
('Según la guía, ¿qué puedo ver en Icod de los Vinos y qué piscinas naturales menciona en Garachico?', [12]),
('¿Por qué carretera recomienda la guía subir al Teide desde La Laguna y en qué mirador propone parar durante la subida?', [15]),
('Según la guía, ¿qué actividades se pueden hacer en Los Gigantes?', [21]),
('¿Qué alternativa propone la guía en Masca para quien no quiera recorrer el barranco y qué incertidumbre expresa sobre el acceso?', [22]),
('¿Qué arepera recomienda la guía entre La Orotava y Puerto de la Cruz y qué pide allí?', [25]),
]

def main():
    destination = Path('evaluation/documental_results.json')
    if destination.exists():
        raise SystemExit('Resultados existentes. No se repite la evaluación.')
    settings = Settings()
    assert settings.top_k == 4
    output = {'configuration': {k:getattr(settings,k) for k in ('llm_model','embedding_model','temperature','top_p','max_tokens','chunk_size','chunk_overlap','top_k')}, 'max_retries':0, 'cases':[]}
    original_search = VectorIndex.search
    captured = []
    def search(self, *args, **kwargs):
        results = original_search(self,*args,**kwargs)
        captured.extend(asdict(r) for r in results)
        return results
    def no_retry(**kwargs):
        kwargs['max_retries'] = 0
        return OpenAI(**kwargs)
    with patch.object(embeddings,'OpenAI',no_retry), patch.object(rag,'OpenAI',no_retry), patch.object(VectorIndex,'search',search), TestClient(app) as client:
        for number,(question,pages) in enumerate(CASES,1):
            captured.clear()
            start=perf_counter()
            response=client.post('/rag',json={'question':question})
            row={'id':number,'question':question,'expected_pages':pages,'status':response.status_code,'seconds':round(perf_counter()-start,3),'retrieved':list(captured),'response':response.json()}
            output['cases'].append(row)
            destination.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
            print(number,response.status_code,flush=True)

if __name__ == '__main__':
    main()

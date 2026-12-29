# Chuleta — Copiloto Pontia API

Consulta rápida de conceptos del proyecto.

---

## SDK (OpenAI-compatible / Gemini)

Petición típica: `model` + `messages` (+ opcional `response_format`).  
El modelo responde con la **completion** = siguiente mensaje del asistente.

### Roles (`messages`)

| Role | Quién | Uso |
|------|--------|-----|
| `system` | App / tú | Instrucciones fijas |
| `user` | Usuario | Pregunta / input |
| `assistant` | Modelo | Respuestas previas (historial) |
| `tool` | Herramienta | Resultado de una tool |

No inventar roles: son valores del protocolo.

### Cliente

```python
from openai import OpenAI

with OpenAI(
    api_key="TU_API_KEY",
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=30.0,
    max_retries=2,
) as client:
    ...
```

### Completions

| Método | Para qué | Sale |
|--------|----------|------|
| `.create(...)` | Texto libre | `message.content` → `str` |
| `.parse(..., response_format=Schema)` | Datos tipados | `message.parsed` → Pydantic |

En este proyecto: `generate_response` → `.create()` · `extract_equipment_request` → `.parse()`

#### Texto libre — `create`

```python
completion = client.chat.completions.create(
    model="gemini-3.1-flash-lite",
    messages=[
        {"role": "system", "content": "Responde en español, breve."},
        {"role": "user", "content": message},
    ],
)
texto = completion.choices[0].message.content
```

#### Datos tipados — `parse`

```python
from pydantic import BaseModel

class EquipmentRequest(BaseModel):
    product: str | None = None
    quantity: int | None = None
    region: str | None = None

completion = client.beta.chat.completions.parse(
    model="gemini-3.1-flash-lite",
    messages=[
        {"role": "system", "content": "Extrae producto, cantidad y región."},
        {"role": "user", "content": message},
    ],
    response_format=EquipmentRequest,
)
datos = completion.choices[0].message.parsed  # EquipmentRequest | None
```

## Similitud coseno

Compara la dirección de dos vectores no nulos con la misma dimensión. En el
proyecto permite comparar el embedding de una pregunta con el de un fragmento.
Una puntuación mayor indica mayor similitud según el modelo; no es una
probabilidad ni garantiza que el fragmento contenga la respuesta.

### Matemáticas

Para dos vectores de dimensión n, `a = [a₁, ..., aₙ]` y `b = [b₁, ..., bₙ]`:

1. **Producto escalar:** multiplicar las componentes correspondientes y sumar.

   ```text
   a · b = Σ(aᵢ × bᵢ) = a₁b₁ + a₂b₂ + ... + aₙbₙ
   ```

2. **Norma euclídea:** longitud del vector, generalizando el teorema de Pitágoras.

   ```text
   ‖a‖ = √Σ(aᵢ²)
   ‖b‖ = √Σ(bᵢ²)
   ```

3. **Similitud coseno:** dividir el producto escalar entre ambas longitudes.

   ```text
   similarity(a, b) = (a · b) / (‖a‖ × ‖b‖)
   ```

Se llama coseno porque el producto escalar cumple la identidad geométrica:

```text
a · b = ‖a‖ × ‖b‖ × cos(θ)

Despejando:
cos(θ) = (a · b) / (‖a‖ × ‖b‖)
```

`θ` es el ángulo entre los vectores. La división obtiene su coseno directamente,
sin calcular primero el ángulo ni llamar a `cos()`. Equivale a normalizar ambos
vectores a longitud 1 y calcular después su producto escalar. Multiplicar un
vector por un número positivo cambia su longitud, pero no esta similitud.

### Ejemplo numérico

```text
a = [3, 0]
b = [4, 4]

a · b = 3×4 + 0×4 = 12
‖a‖ = √(3² + 0²) = 3
‖b‖ = √(4² + 4²) = √32 ≈ 5,657

similarity(a, b) = 12 / (3 × √32) ≈ 0,707
```

`a` apunta horizontalmente y `b` forma una diagonal de 45°. Por tanto,
`cos(45°) ≈ 0,707`, el mismo resultado que hemos obtenido sin calcular el ángulo.

Si comparamos `[3, 0]` con `[8, 0]`, el resultado es `24 / (3 × 8) = 1`:
distintas longitudes, misma dirección.

| Ángulo | Coseno | Interpretación geométrica |
|---|---:|---|
| 0° | 1 | Misma dirección |
| 45° | ≈ 0,707 | Direcciones cercanas |
| 90° | 0 | Vectores perpendiculares |
| 180° | -1 | Direcciones opuestas |

El rango matemático es de -1 a 1. En embeddings, una puntuación negativa no
significa necesariamente que dos frases sean antónimas, ni existe un umbral
universal de relevancia. Las puntuaciones se interpretan con ejemplos del modelo
y de la tarea. Los vectores deben proceder del mismo modelo y configuración de
embeddings para que la comparación tenga sentido.

### Correspondencia con Python 3.11

```python
from math import fsum, hypot

first_norm = hypot(*first)
second_norm = hypot(*second)
dot_product = fsum(a * b for a, b in zip(first, second))
score = dot_product / (first_norm * second_norm)
```

- `zip` empareja las componentes que ocupan la misma posición.
- `fsum` suma los productos reduciendo el error de redondeo.
- `hypot(*vector)` calcula la norma euclídea.
- La división elimina el efecto de las longitudes y compara las direcciones.

Antes de ejecutar estas operaciones hay que comprobar que los vectores no estén
vacíos, tengan igual dimensión y sus normas sean distintas de cero. El coseno no
está definido para un vector nulo. Por redondeo, el cálculo informático puede
salirse mínimamente del intervalo [-1, 1].

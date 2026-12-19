# Pulso

**Elige mejor, paga menos.** Pulso enfrenta gadgets cara a cara y te dice cuál comprar, en qué tienda y con qué cupón.

En lugar de una lista infinita de resultados, Pulso te enseña dos opciones: la que recomienda el motor y una alternativa. Te quedas con una y el motor aprende de tu elección. Tras unas pocas rondas tienes un ganador, con su precio final, sus cupones y un veredicto sobre si es buen momento para comprar.

## Qué puedes buscar

| Sección | Categorías |
|---|---|
| Tecnología | Auriculares, móviles, portátiles, televisores, relojes, tablets y cámaras |
| Hogar | Aspiradores, cafeteras, freidoras de aire y lavadoras |
| Moda | Zapatillas y chaquetas, con selector de talla, aviso de cómo talla cada modelo y días de devolución |

Escribe lo que buscas con tus palabras ("una cafetera con espumador", "tele OLED para jugar") y Pulso detecta la categoría y da prioridad a los productos que encajan con tu texto.

Cada tarjeta muestra la imagen del producto, el precio final con el mejor cupón fiable, las estrellas, una ventaja y un inconveniente, un mini gráfico del precio de los últimos seis meses y los cupones en cápsulas (al tocar una se copia el código). El ganador incluye el gráfico grande del historial, tres ventajas y dos inconvenientes.

La web se puede **instalar como app** en el móvil (manifiesto y service worker incluidos).

> Esta versión funciona con un **catálogo de demostración**: marcas, tiendas y precios ficticios pero realistas. Para usar datos reales, conecta los feeds de tus redes de afiliados (ver [Datos reales](#datos-reales)).

## Puesta en marcha

Requiere Python 3.11 o superior.

```bash
pip install -r requirements.txt
uvicorn pulso.api:app --reload
```

Abre <http://localhost:8000>. La documentación interactiva de la API está en <http://localhost:8000/docs>.

Para ejecutar los tests:

```bash
pip install pytest httpx
pytest
```

Con Docker:

```bash
docker build -t pulso .
docker run -p 8000:8000 pulso
```

## Cómo decide el motor

Todo está en `pulso/engine/`. Cada pieza es pequeña y tiene sus tests.

| Módulo | Qué hace |
|---|---|
| `specs.py` | Define cada categoría: qué especificaciones importan, si es mejor más o menos, cómo se cuentan en las ventajas, prioridades, presupuestos sugeridos, tallas y palabras para detectarla. **Añadir una categoría es añadir una entrada aquí.** |
| `core.py` | Reúne los candidatos: la mejor oferta de cada producto en **tiendas verificadas**, dentro del presupuesto y de tu talla, y calcula sus características normalizadas (precio, calidad, chollo, confianza, novedad, marca, devoluciones, encaje con tu búsqueda y especificaciones). |
| `pricing.py` | Analiza el historial de precios: mínimo, mediana, percentil 25 y tendencia de los últimos 30 días. Detecta rebajas cercanas (enero, Prime Day, Black Friday) y da un veredicto: *compra ya*, *precio justo* o *espera*. |
| `coupons.py` | Aplica los cupones respetando caducidad, gasto mínimo y categoría. Estima su fiabilidad según la tasa de éxito y cuánto hace que alguien lo verificó. Solo los cupones fiables cuentan para el precio final. |
| `quality.py` | Calcula una media bayesiana de las opiniones, para que un 5,0 con tres reseñas no gane a un 4,6 con tres mil. |
| `proscons.py` | Genera ventajas e inconvenientes comparando cada producto **con sus rivales reales del pulso**, no en abstracto. |
| `preferences.py` | Aprende tus gustos con un modelo de Bradley-Terry: cada elección ajusta los pesos de cada característica, y cuanto más sorprendente es la elección, más aprende. |
| `session.py` | Gestiona el pulso. El campeón se enfrenta a retadores elegidos para que la comparación sea reñida y variada (modelo anterior, reacondicionado, más barato, gama superior). Permite deshacer. |

### Aprendizaje colectivo

Cada elección actualiza dos juegos de pesos: los de tu sesión y los de la comunidad para esa categoría (con un paso mucho menor). Una sesión nueva parte de una mezcla de pesos base y pesos de la comunidad, y después tus prioridades la ajustan. Así, cuanto más se usa Pulso, mejor recomienda desde la primera ronda.

### Confianza

- Las tiendas sin verificar **nunca aparecen**, aunque sean las más baratas. La demo incluye una tienda así para comprobarlo.
- Los enlaces de compra pasan por `/go/{oferta}`, que registra el clic y comprueba que el destino coincide con el dominio verificado de la tienda antes de redirigir.
- Los cupones poco fiables o caducados se descartan.

## API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/categories` | Secciones, categorías, prioridades, presupuestos sugeridos y tallas |
| `GET` | `/api/detect?q=` | Detecta la categoría a partir de un texto libre |
| `POST` | `/api/sessions` | Empieza un pulso: `{category, query, budget, priorities, include_refurbished, include_previous, size}` |
| `GET` | `/api/sessions/{id}` | Estado del pulso (sirve para compartirlo) |
| `POST` | `/api/sessions/{id}/pick` | Elige: `{"outcome": "champion" \| "challenger" \| "skip"}` |
| `POST` | `/api/sessions/{id}/undo` | Deshace la última elección |
| `GET` | `/api/sessions/{id}/weights` | Lo que el motor ha aprendido de ti |
| `POST` | `/api/alerts` | Alerta de bajada de precio: `{offer_id, target_price, contact}` |
| `GET` | `/api/images/{producto}.svg` | Ilustración del producto si el feed no trae foto |
| `GET` | `/go/{oferta}` | Salida controlada a la tienda |
| `GET` | `/api/health` | Estado y métricas básicas |

## Datos reales

Pulso está pensado para alimentarse de **fuentes oficiales**, no de scraping agresivo: es más estable, es legal y las tiendas no te bloquean.

1. **Feeds de afiliados** (Awin, Admitad, TradeTracker, el programa de afiliados de cada tienda). Dan catálogo, precio, stock, foto y enlace de afiliado. `pulso/sources/feed_csv.py` ya lee el formato CSV de Awin:
   ```bash
   PULSO_FEED_CSV=feed.csv PULSO_FEED_STORE="Mi tienda" PULSO_FEED_DOMAIN=mitienda.es uvicorn pulso.api:app
   ```
   Pon `PULSO_DEMO=0` para desactivar el catálogo de demostración.
2. **Historial de precios**: guarda el precio de cada feed una vez al día. Con unas semanas de datos, el veredicto empieza a ser fiable.
3. **Fichas técnicas**: los feeds no suelen traer especificaciones. Se enriquecen por EAN desde una base de datos de fichas técnicas.
4. **Cupones**: redes de afiliados y acuerdos directos con las tiendas, más la verificación de la comunidad (si un código funciona o no).

Para añadir otra fuente, crea una clase que herede de `Source` y devuelva un `Repository`.

## Estructura

```
pulso/
  api.py            API y servidor de la web
  db.py             SQLite: sesiones, pesos de la comunidad, clics y alertas
  images.py         Ilustraciones SVG de producto
  models.py         Modelos de dominio
  engine/           El motor (ver tabla)
  sources/          Fuentes de datos: demo y feeds CSV
web/                Interfaz web (HTML, CSS y JS sin dependencias)
tests/              Tests del motor y de la API
```

## Próximos pasos

- Ingesta diaria de feeds y almacenamiento del historial de precios.
- Envío real de alertas de precio (correo o notificaciones).
- Verificación de cupones por la comunidad (funciona / no funciona).
- Panel de métricas: clics, conversiones y comisiones por tienda.
- Cumplimiento del RGPD: consentimiento, anonimización y borrado de datos.

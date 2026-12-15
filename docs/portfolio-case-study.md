# InvoiceFlow: automatización de facturas con revisión humana

## Resumen

InvoiceFlow demuestra cómo automatizar la recepción y validación de facturas de proveedor sin perder trazabilidad ni la opción de revisión humana.

## Problema

Copiar datos de facturas entre correo, hojas de cálculo y sistemas internos crea tareas repetitivas y dificulta detectar errores, duplicados y estados pendientes.

## Solución

- Un webhook de n8n recibe la factura y llama a una API en Python.
- La API valida campos y totales, detecta duplicados y persiste cada registro en PostgreSQL.
- Las claves de idempotencia evitan crear otro registro cuando se reintenta la misma petición.
- Un panel permite revisar, aprobar o rechazar incidencias y conservar una nota de decisión.
- Un historial de auditoría y una exportación CSV facilitan la revisión posterior.
- Mailpit captura localmente los avisos de revisión para poder demostrar el flujo sin enviar correos reales.

## Arquitectura

```mermaid
flowchart LR
    n8n[Webhook n8n] --> api[API FastAPI]
    n8n --> mailpit[Mailpit local para avisos]
    api --> db[(PostgreSQL)]
    reviewer[Persona revisora] --> panel[Panel web]
    panel --> api
    api --> csv[CSV para Excel]
    api --> audit[Historial de revisión]
```

## Tecnologías demostradas

Python, FastAPI, SQLAlchemy, PostgreSQL, Alembic, n8n, Mailpit, Docker Compose, HTML, CSS, JavaScript y CSV/Excel.

## Resultados

### Comportamiento funcional observado

En una ejecución local del recorrido directo por API, se observó lo siguiente:

- Una factura válida quedó en estado `validated`.
- Repetir la misma petición con la misma clave idempotente devolvió el mismo registro y `replayed: true`.
- Una factura cuyo total no coincide con neto más impuestos quedó en `needs_review` con `total_mismatch`.
- Reenviar una factura existente con una clave nueva quedó en `needs_review` con `possible_duplicate` y referencia al registro original.

Este recorrido comprueba la API y no mide el tiempo del proceso manual ni valida el webhook de n8n.

### Webhook n8n observado

En la instancia local, el webhook publicado procesó una factura válida como `validated` y otra con diferencia de total como `needs_review`. Repetir el caso de revisión con la misma clave idempotente devolvió el mismo registro con `replayed: true`; n8n envió el aviso y Mailpit capturó un mensaje con asunto `InvoiceFlow: invoice requires review`. El correo quedó en la bandeja local y no se entregó a destinatarios reales.

### Latencia local de API observada

Una sesión local en Windows con Docker Desktop midió cinco peticiones por escenario mediante `python scripts/measure-api-demo.py`. Los tiempos son de ida y vuelta desde el cliente Python hasta la API por `127.0.0.1`; no representan el flujo completo de n8n ni una comparación con trabajo manual.

| Escenario | Repeticiones | Mediana | Rango |
|---|---:|---:|---:|
| Crear factura válida | 5 | 57,91 ms | 29,79–137,52 ms |
| Reintento idempotente | 5 | 17,19 ms | 13,96–78,99 ms |
| Total inconsistente | 5 | 76,15 ms | 32,91–92,44 ms |
| Posible duplicado | 5 | 32,44 ms | 23,96–37,74 ms |

### Métricas de tiempo

Mide varias veces un lote fijo y explica qué incluye cada medición. No presentes estimaciones como resultados observados.

| Medición | Manual | InvoiceFlow | Resultado observado |
|---|---:|---:|---:|
| Tiempo de procesamiento del mismo lote (segundos) | Pendiente de medir | Pendiente de medir | Pendiente de medir |

Para calcular el ahorro de tiempo: `(tiempo manual - tiempo InvoiceFlow) / tiempo manual × 100`.

## Alcance y límites de la demo

Los documentos y proveedores son ficticios. El flujo no procesa PDF ni extrae texto mediante OCR. El panel no autentica usuarios; el nombre de quien revisa es un dato escrito manualmente. La demo no se conecta a un sistema contable real.

## Cómo reproducirla

Consulta [la guía de demo](demo-walkthrough.md) para iniciar los servicios y recorrer los casos válido, idempotente y pendiente de revisión.

# ADR-001: SARIF como formato de intercambio entre herramientas y núcleo



- **Estado:** Aceptada

- **Fecha:** 2026-12-20

- **Decisores:** Operador único del proyecto

- **Referencias:** `docs/sdd.md` (ADR-01), `AGENTS.md` secciones 5 y 8



## Contexto



Preflight orquesta herramientas de análisis de terceros (Gitleaks, Semgrep, Trivy, OWASP ZAP) cuyas salidas son heterogéneas. El núcleo debe ser agnóstico de herramientas y formatos (reglas de arquitectura 2 y 3), y cada hallazgo debe ser trazable y deduplicable entre ejecuciones (atributos de calidad: reproducibilidad y trazabilidad).



## Decisión



Se adopta **SARIF 2.1.0** (estándar OASIS) como formato de intercambio preferente entre los adaptadores y el núcleo.



- Los adaptadores deben producir SARIF. Si una herramienta no lo emite de forma nativa, el adaptador declara su formato y registra un normalizador específico.

- Un único normalizador común (`SarifNormalizer`) convierte SARIF al modelo canónico `Finding`.

- El normalizador no confía en los fingerprints de la herramienta: calcula uno propio, estable, a partir de herramienta, regla, ruta relativa, hash del snippet ya redactado y un índice de ocurrencia. No depende del número de línea ni del orden de los resultados.

- El normalizador redacta los secretos de snippets, mensajes y ayudas, y convierte las rutas absolutas del contenedor en rutas relativas al Target.



## Alternativas consideradas



| Alternativa | Motivo de descarte |

|---|---|

| JSON propio por herramienta | Frágil: cada formato exige un parser distinto y el núcleo crecería con cada herramienta. |

| Modelo canónico directamente desde cada herramienta | Acopla las herramientas al núcleo y viola la regla de núcleo agnóstico. |

| Base de datos de hallazgos como intercambio | Sobrecarga prematura para un solo operador (ver ADR-04 del SDD). |



## Consecuencias



**Positivas**



- Añadir una herramienta que emite SARIF no requiere código de normalización nuevo.

- Los artefactos crudos son auditables con herramientas estándar (visores SARIF, GitHub code scanning).

- Los fingerprints propios hacen comparables los hallazgos entre ejecuciones.



**Negativas y riesgos**



- No todas las herramientas emiten SARIF completo; algunas necesitan un normalizador adicional (se evalúa por herramienta antes de integrarla).

- Los campos opcionales de SARIF varían entre herramientas; los datos específicos se conservan en `Finding.extras` sin romper el esquema.

- Si un SARIF trae el secreto en claro, la redacción depende del normalizador; por eso el adaptador de Gitleaks además usa `--redact`.



## Cumplimiento



- Pruebas de normalización con golden files (`tests/unit/test_sarif_normalizer.py`).

- Pruebas de contrato de adaptadores sobre fixtures conocidos (`tests/unit/test_gitleaks_adapter.py`).

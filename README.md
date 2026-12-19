# Preflight

> Pre-production audit orchestrator for apps and websites.

**Preflight** es una herramienta interna de línea de comandos que orquesta
auditorías de seguridad y calidad de software antes de su salida a producción.
Ejecuta herramientas de análisis existentes (SAST, SCA, detección de secretos,
DAST básico), normaliza sus resultados a un modelo canónico y genera un borrador
de informe reproducible, alineado a marcos reconocidos (OWASP ASVS, OWASP Top 10,
CWE, NIST SSDF, ISO/IEC 25010).

## Estado

**Fase 0 — Diseño.** Sin código todavía. El diseño está documentado en
[`docs/sdd.md`](./docs/sdd.md).

## Documentación

| Documento | Para quién | Contenido |
|---|---|---|
| [`AGENTS.md`](./AGENTS.md) | Asistentes de IA | Contexto global operativo (fuente de verdad) |
| [`docs/sdd.md`](./docs/sdd.md) | Desarrolladores | Documento de diseño de software |
| [`docs/adr/`](./docs/adr/) | Desarrolladores | Architecture Decision Records |
| [`GEMINI.md`](./GEMINI.md) | Gemini CLI | Puntero + notas específicas |
| [`CLAUDE.md`](./CLAUDE.md) | Claude Code | Puntero + notas específicas |

## Principios

- **Orquesta, no reinventa.** Usa herramientas maduras de terceros.
- **Reproducible.** Misma entrada + mismas versiones → mismo resultado.
- **Extensible.** Añadir una herramienta, stack o formato no toca el núcleo.
- **Trazable.** Cada hallazgo rastreable a evidencia y ejecución.
- **Aislado.** El código del cliente nunca sale del entorno controlado.

## No es

- No es un motor de análisis propio.
- No es un SaaS ni una plataforma multi-tenant.
- No decide severidad final: propone; el auditor confirma.
- No sustituye la revisión humana del código ni de la lógica de negocio.

## Roadmap

| Fase | Alcance |
|---|---|
| 0 — Diseño | Este estado actual |
| 1 — Núcleo mínimo | Un adaptador (Gitleaks), normalizador SARIF, renderizador Markdown |
| 2 — Multi-herramienta | 3–4 adaptadores, deduplicación, perfiles Node/Python |
| 3 — Revisión humana | Estado de revisión, severidad final, comparación entre runs |
| 4 — Enriquecimiento | Mapeo CWE/OWASP/ASVS, SBOM, DAST en staging |
| 5 — Sellado y PDF | Manifiesto firmado, renderizador PDF, plantillas de cliente |
| 6 — Escalado | Más stacks, más formatos, posible interfaz ligera |

## Licencia

Por definir.

## Contacto

Operador único. Ver [`AGENTS.md`](./AGENTS.md) para detalles del proyecto.

# Documento de Diseño de Software (SDD)

## Preflight — Herramienta Interna de Auditoría de Software Asistida

**Versión:** 0.1 (Borrador de diseño)
**Estado:** En diseño — sin implementación
**Audiencia:** Uso interno / equipo fundador
**Naturaleza:** Documento vivo

---

## Tabla de contenidos

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Objetivos y restricciones](#2-objetivos-y-restricciones)
3. [Atributos de calidad](#3-atributos-de-calidad)
4. [Arquitectura de alto nivel](#4-arquitectura-de-alto-nivel)
5. [Modelo de dominio canónico](#5-modelo-de-dominio-canónico)
6. [Puntos de extensión](#6-puntos-de-extensión)
7. [Decisiones arquitectónicas (ADRs)](#7-decisiones-arquitectónicas-adrs)
8. [Reproducibilidad y trazabilidad](#8-reproducibilidad-y-trazabilidad)
9. [Seguridad del sistema](#9-seguridad-del-sistema)
10. [Estrategia de pruebas](#10-estrategia-de-pruebas)
11. [Estrategia de evolución](#11-estrategia-de-evolución)
12. [Riesgos de diseño y mitigaciones](#12-riesgos-de-diseño-y-mitigaciones)
13. [Glosario](#13-glosario)

---

## 1. Resumen ejecutivo

Este documento define el diseño de una **herramienta interna de auditoría de
software** cuyo propósito es orquestar herramientas de análisis existentes,
normalizar sus resultados bajo un modelo canónico y generar borradores de
auditoría reproducibles, alineados a marcos reconocidos (OWASP ASVS, OWASP
Top 10, CWE, NIST SSDF, ISO/IEC 25010) y listos para revisión humana.

La herramienta **no implementa análisis propio**: orquesta, normaliza,
correlaciona y presenta. No sustituye al auditor; lo asiste. Su valor está
en la **reproducibilidad**, la **extensibilidad** y la **trazabilidad**.

**Principio rector:** el núcleo es pequeño y estable; todo lo específico
(herramientas, stacks, formatos de informe) vive en plugins y configuración
declarativa.

---

## 2. Objetivos y restricciones

### 2.1. Objetivo general

Disponer de una herramienta de línea de comandos, operada por una sola
persona, que permita ejecutar auditorías de software de forma reproducible,
extensible y auditable sobre aplicaciones y sitios web previos a su salida
a producción.

### 2.2. Objetivos específicos

- Orquestar herramientas de análisis existentes en un entorno aislado.
- Normalizar las salidas heterogéneas a un modelo canónico versionado.
- Correlacionar y deduplicar hallazgos entre herramientas.
- Enriquecer hallazgos con mapeo a marcos de referencia.
- Generar borradores de informe en formatos desacoplados del núcleo.
- Garantizar reproducibilidad y trazabilidad de cada ejecución.

### 2.3. No-objetivos (explícitos)

- No es un SaaS ni una plataforma multi-tenant.
- No implementa motores de análisis propios (SAST, DAST, SCA).
- No decide la severidad final de los hallazgos: propone; el humano confirma.
- No sustituye la revisión humana del código ni la evaluación de lógica de negocio.
- No opera sobre producción sin autorización expresa y entorno controlado.
- No entrena modelos ni envía código del cliente a servicios externos sin permiso.

### 2.4. Restricciones

- Un solo operador (auditor).
- Ejecutable en una máquina de trabajo estándar, preferentemente en contenedores.
- Sin dependencia de infraestructura cloud obligatoria.
- Debe operar con herramientas de terceros cuyas licencias permitan uso comercial.

---

## 3. Atributos de calidad

Priorizados en orden descendente:

| # | Atributo | Descripción | Cómo se garantiza |
|---|---|---|---|
| 1 | **Reproducibilidad** | Misma entrada + mismas versiones → mismo resultado | Lockfile de versiones, hashes de artefactos, contenedor por ejecución |
| 2 | **Extensibilidad** | Añadir herramienta, stack o formato sin tocar el núcleo | Adaptadores, perfiles y renderizadores como plugins |
| 3 | **Trazabilidad** | Cada hallazgo rastreable a herramienta, versión, evidencia y commit | Manifiestos de ejecución, fingerprints estables, artefactos persistidos |
| 4 | **Aislamiento** | El código del cliente no sale del entorno controlado | Contenedor efímero, sin red por defecto, usuario sin privilegios |
| 5 | **Simplicidad operativa** | Un comando, un entorno, un informe | CLI, configuración declarativa, pipeline lineal |

---

## 4. Arquitectura de alto nivel

### 4.1. Estilo arquitectónico

Arquitectura en **pipeline por etapas**, con dependencias en una sola dirección.
Cada etapa es un módulo sustituible y produce artefactos persistidos en disco.

### 4.2. Pipeline

[1] Ingesta y validación
│
▼
[2] Resolución de perfil (stack + nivel)
│
▼
[3] Ejecución de adaptadores (herramientas)
│
▼
[4] Recolección de artefactos crudos
│
▼
[5] Normalización (SARIF → modelo canónico)
│
▼
[6] Correlación y deduplicación
│
▼
[7] Enriquecimiento (mapeo CWE/OWASP/ASVS)
│
▼
[8] Revisión humana (asistida)
│
▼
[9] Generación de informe (Markdown/PDF)
│
▼
[10] Sellado (hash, versiones, cierre)


### 4.3. Reglas de arquitectura

1. Cada etapa consume y produce **artefactos persistidos en disco**, no solo en memoria. Esto permite reanudar, auditar y versionar.
2. El núcleo **no conoce herramientas concretas**; solo conoce la interfaz de adaptador.
3. El núcleo **no conoce formatos de salida concretos**; solo conoce el modelo canónico.
4. Todo lo específico vive en **configuración (perfiles)** o **plugins (adaptadores)**.
5. Las dependencias fluyen en una sola dirección; ninguna etapa aguas abajo modifica artefactos de etapas aguas arriba.

### 4.4. Componentes

| Componente | Responsabilidad |
|---|---|
| **CLI / Orquestador** | Punto de entrada; coordina las etapas del pipeline |
| **Gestor de perfiles** | Carga y valida la configuración declarativa por stack |
| **Ejecutor de adaptadores** | Lanza cada herramienta en contenedor aislado |
| **Recolector** | Persiste artefactos crudos con metadatos |
| **Normalizador** | Convierte salidas a modelo canónico (preferentemente SARIF) |
| **Correlador** | Deduplica y agrupa hallazgos relacionados |
| **Enriquecedor** | Mapea a CWE / OWASP / ASVS / ISO 25010 |
| **Revisor** | Interfaz para confirmar, descartar o anotar hallazgos |
| **Renderizador** | Genera el informe (Markdown/PDF) |
| **Sellador** | Genera manifiesto con hashes y versiones |

---

## 5. Modelo de dominio canónico

### 5.1. Entidades principales

| Entidad | Propósito | Notas de diseño |
|---|---|---|
| `Engagement` | Vínculo con un cliente/contrato | Contiene alcance, autorización, NDA, fechas. Inmutable una vez firmado. |
| `Target` | Qué se audita | Repo, commit, rama, entorno staging, URL. Con hash de integridad. |
| `AuditRun` | Ejecución concreta | ID único, fecha, perfil usado, versiones de herramientas, hash de configuración. **Inmutable.** |
| `Profile` | Receta de auditoría | Stack + nivel ASVS + adaptadores + reglas de correlación. Declarativo. |
| `ToolAdapterResult` | Salida cruda de una herramienta | Referencia al artefacto crudo + metadatos (versión, duración, exit code). |
| `Finding` | Hallazgo normalizado | Ver esquema en 5.2. |
| `Evidence` | Prueba asociada | Archivo/línea, snippet redactado, captura, log. Con hash. |
| `Review` | Estado humano del hallazgo | Confirmado / falso positivo / riesgo aceptado / pendiente. Con autor y fecha. |
| `Report` | Entregable | Versión, formato, hash, estado (borrador/final). |

### 5.2. Esquema conceptual de `Finding`

**Identidad**
- `id` — identificador estable único
- `fingerprint` — huella estable para deduplicar entre runs
- `source_tool` — herramienta que lo originó
- `source_rule_id` — identificador de la regla en la herramienta de origen

**Ubicación**
- `target_ref` — referencia al `Target`
- `file` — ruta relativa
- `line` — línea
- `snippet_redacted` — fragmento redactado (sin secretos)

**Clasificación**
- `category` — categoría funcional
- `cwe` — CWE asociado
- `owasp_top10` — categoría OWASP Top 10
- `asvs_requirement` — requisito ASVS (ej. `v5.0.0-6.2.1`)
- `severity_proposed` — severidad propuesta por la herramienta

**Contexto**
- `confidence` — confianza del hallazgo
- `evidence_refs` — referencias a `Evidence`
- `remediation_hint` — sugerencia de remediación

**Estado humano**
- `review_status` — pendiente / confirmado / falso positivo / riesgo aceptado
- `reviewer` — auditor
- `review_notes` — notas del auditor
- `severity_final` — severidad confirmada por el auditor

**Extensibilidad**
- `extras` — mapa libre para datos específicos de herramientas o futuras categorías

### 5.3. Principios del modelo

1. **Separación propuesta vs. confirmado**: la herramienta propone severidad; el humano confirma. El valor automático nunca se sobrescribe.
2. **Versionado del esquema**: cada `AuditRun` declara la versión del esquema canónico. Las migraciones son explícitas.
3. **Inmutabilidad de runs**: un `AuditRun` cerrado no se modifica; se crea uno nuevo. Esto da trazabilidad legal.
4. **Extensibilidad controlada**: el campo `extras` permite absorber datos específicos sin romper el esquema.

---

## 6. Puntos de extensión

La adaptabilidad de la herramienta descansa en **cuatro puntos de extensión**
bien definidos. Todo lo demás es núcleo estable.

### 6.1. Adaptadores de herramienta (plugins)

- **Interfaz:** recibe un `Target` y un `Profile`, ejecuta la herramienta en entorno aislado, devuelve un `ToolAdapterResult`.
- **Contrato:** debe producir salida en SARIF o en un formato declarado con un normalizador asociado.
- **Registro:** catálogo de adaptadores disponibles; el perfil selecciona cuáles activar.
- **Extensión:** añadir una herramienta = añadir un adaptador, sin tocar el núcleo.

### 6.2. Perfiles (configuración declarativa)

- Describen: stack detectado, nivel ASVS objetivo, adaptadores activos, parámetros, reglas de correlación, exclusiones.
- **Extensión:** añadir un stack (Go, Rust, PHP) = añadir un perfil, sin tocar el núcleo.

### 6.3. Normalizadores

- Convierten la salida de una herramienta al modelo canónico.
- Si la herramienta emite SARIF, se usa el normalizador SARIF común (DRY).
- Si no, se implementa un normalizador específico registrado junto al adaptador.
- **Extensión:** añadir un formato de entrada = añadir un normalizador.

### 6.4. Renderizadores de informe

- **Interfaz:** recibe el modelo canónico + plantilla, produce un artefacto (Markdown, PDF, HTML).
- **Extensión:** añadir un formato = añadir un renderizador. El contenido se define en una plantilla desacoplada.

---

## 7. Decisiones arquitectónicas (ADRs)

| # | Decisión | Elección | Justificación | Alternativa descartada |
|---|---|---|---|---|
| ADR-01 | Formato de intercambio entre herramientas y núcleo | **SARIF** | Estándar OASIS, soportado por la mayoría, fingerprints estables | JSON propio por herramienta (frágil, no escala) |
| ADR-02 | Modelo interno | **JSON canónico versionado** | Agnóstico de lenguaje, versionable, validable con esquema | Modelo en base de datos (sobrecarga para un operador) |
| ADR-03 | Aislamiento de ejecución | **Un contenedor por auditoría** | Evita contaminación entre clientes, reproducible | Ejecución directa en host (riesgoso, no reproducible) |
| ADR-04 | Persistencia | **Sistema de archivos estructurado + manifiestos** | Simple, auditable, versionable con git | Base de datos (prematuro para un operador) |
| ADR-05 | Configuración | **Archivos declarativos por perfil** | Extensible sin recompilar, revisable en PR | Configuración en código (rígida) |
| ADR-06 | Interfaz | **CLI primero** | Un operador, automatizable, scriptable | Interfaz web (prematuro, más superficie) |
| ADR-07 | Reproducibilidad | **Lockfile de versiones + hashes** | Permite re-ejecutar y comparar | "Última versión" (no reproducible) |
| ADR-08 | Plantillas de informe | **Desacopladas del renderizador** | Cambiar formato sin reescribir contenido | Plantilla embebida en el renderizador |

---

## 8. Reproducibilidad y trazabilidad

Requisito no negociable. Se diseña desde el inicio, no después.

### 8.1. Mecanismos

- Cada `AuditRun` guarda: hash del commit, versiones exactas de cada herramienta, hash de la configuración/perfil, hash de cada artefacto crudo.
- El informe final incluye un **manifiesto de sellado**: qué se ejecutó, con qué versiones, sobre qué commit, en qué fecha.
- Los hallazgos llevan `fingerprint` para comparar entre runs ("¿este hallazgo ya existía?").
- El informe final es **inmutable y firmado** (hash + fecha); las correcciones generan una nueva versión.

### 8.2. Justificación

No es burocracia: es lo que permite vender "auditoría reproducible" y defender
la posición del auditor ante el cliente o ante terceros.

---

## 9. Seguridad del sistema

La herramienta maneja código sensible de clientes. Se trata como sistema de
alto privilegio.

### 9.1. Controles

| Área | Control |
|---|---|
| **Aislamiento de ejecución** | Contenedor efímero, usuario sin privilegios, sin red salvo lo estrictamente necesario |
| **Secretos encontrados** | Redacción automática en evidencia, logs y borradores de informe |
| **Acceso a código** | Copia cifrada, borrado seguro al cierre, acta de borrado |
| **Configuración de red** | Por defecto sin salida a internet; envío externo requiere permiso explícito del perfil y del cliente |
| **Logs** | Sin snippets de código sin redactar; sin rutas absolutas del cliente |
| **Superficie de ataque** | CLI sin servicio de red; sin puertos abiertos |

### 9.2. Principio

El sistema debe asumir que el código del cliente es **material clasificado**.
Cada decisión de diseño debe poder justificarse frente a este principio.

---

## 10. Estrategia de pruebas

| Tipo | Objetivo |
|---|---|
| **Pruebas de contrato de adaptadores** | Cada adaptador cumple la interfaz y produce salida válida contra un fixture conocido |
| **Pruebas de normalización** | Entradas SARIF de ejemplo → modelo canónico esperado (golden files) |
| **Pruebas de correlación/deduplicación** | Casos con hallazgos duplicados entre herramientas |
| **Pruebas de reproducibilidad** | Misma entrada, mismo resultado (hash estable) |
| **Pruebas de regresión del informe** | Borrador generado contra fixture debe ser estable |
| **Pruebas de aislamiento** | Verificar que un adaptador no puede acceder a red/host no permitido |

---

## 11. Estrategia de evolución

Diseño completo, implementación incremental. Cada fase es usable por sí misma.

| Fase | Alcance | Criterio de entrada |
|---|---|---|
| **Fase 0 — Diseño** | Este documento, modelo canónico, contrato de adaptadores, esquema de perfiles | — |
| **Fase 1 — Núcleo mínimo** | Un adaptador (ej. secretos), un normalizador SARIF, un renderizador Markdown | Fase 0 cerrada |
| **Fase 2 — Multi-herramienta** | 3–4 adaptadores, deduplicación, correlación, perfiles Node y Python | 2–3 auditorías reales |
| **Fase 3 — Revisión humana** | Estado de revisión, confirmación de severidad, comparación entre runs | 3–5 auditorías reales |
| **Fase 4 — Enriquecimiento** | Mapeo CWE/OWASP/ASVS, SBOM, DAST en staging | 5–10 auditorías reales |
| **Fase 5 — Sellado y PDF** | Manifiesto firmado, renderizador PDF, plantillas de cliente | Fase 4 operativa |
| **Fase 6 — Escalado** | Más stacks, más formatos, posible interfaz ligera | Volumen que lo justifique |

**Regla de oro:** cada fase se construye **solo cuando una auditoría real la exige**.
No construir Fase 4 antes de haber completado 5 auditorías con Fase 2.

---

## 12. Riesgos de diseño y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Explosión de adaptadores y normalizadores | Mantenimiento insostenible | Contrato estricto + SARIF como formato preferente + catálogo registrado |
| Modelo canónico demasiado rígido | No admite nuevas categorías | Campo `extras` + versionado de esquema |
| Deriva entre runs (no reproducible) | Pérdida de confianza | Lockfile de versiones + hashes + contenedor por run |
| Fuga de código del cliente | Riesgo legal grave | Aislamiento por defecto, sin red, redacción, borrado seguro |
| Sobre-ingeniería temprana | No se llega a usar | Fases usables, construir solo lo exigido por auditorías reales |
| Acoplar informe al renderizador | Difícil cambiar formato | Plantilla desacoplada del renderizador |
| Dependencia de licencias de terceros | Bloqueo legal | Revisión de licencias comerciales por herramienta antes de integrar |

---

## 13. Glosario

| Término | Definición |
|---|---|
| **ASVS** | Application Security Verification Standard (OWASP) |
| **CWE** | Common Weakness Enumeration |
| **DAST** | Dynamic Application Security Testing |
| **IaC** | Infrastructure as Code |
| **NDA** | Non-Disclosure Agreement |
| **SAST** | Static Application Security Testing |
| **SARIF** | Static Analysis Results Interchange Format |
| **SBOM** | Software Bill of Materials |
| **SCA** | Software Composition Analysis |
| **SSDF** | Secure Software Development Framework (NIST) |
| **SAMM** | Software Assurance Maturity Model (OWASP) |

---

## Próximos pasos de diseño

Este documento cubre el diseño de alto nivel. Los siguientes pasos naturales
de profundización son:

- **(a)** Contrato detallado del adaptador y ciclo de vida completo de un `AuditRun`.
- **(b)** Esquema canónico completo de `Finding` con reglas de correlación entre herramientas.
- **(c)** Estructura de carpetas y manifiestos de persistencia en disco.

Se abordarán en documentos complementarios, en ese orden recomendado.

---

*Fin del documento.*

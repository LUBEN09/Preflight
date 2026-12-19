# AGENTS.md

> **Contexto global para asistentes de IA que trabajen en este repositorio.**
> Cualquier agente (Gemini CLI, Claude Code, Cursor, GitHub Copilot, Codex, etc.)
> debe leer este archivo completo antes de realizar cambios, sugerir decisiones
> o interpretar el estado del proyecto.

**Última actualización:** 2026-12-09
**Versión del documento:** 1.0
**Estado del proyecto:** Fase 0 — Diseño (sin código)

---

## 1. Identidad del proyecto

| Campo | Valor |
|---|---|
| **Nombre** | Preflight |
| **Tipo** | Herramienta interna de línea de comandos (CLI) |
| **Propósito** | Orquestar auditorías de seguridad y calidad de software antes de producción |
| **Audiencia primaria** | Un único auditor/operador (uso interno) |
| **Audiencia secundaria** | Clientes que reciben el informe de auditoría |
| **Licencia** | Por definir (probablemente MIT o Apache 2.0 si se abre; privado mientras tanto) |
| **Repositorio** | Por definir (GitHub/GitLab) |

### 1.1. Misión

Facilitar auditorías de software **reproducibles, trazables y alineadas a estándares reconocidos** (OWASP ASVS, OWASP Top 10, CWE, NIST SSDF, ISO/IEC 25010) sobre aplicaciones y sitios web que están próximos a salir a producción, reduciendo el tiempo de ejecución manual sin sacrificar el juicio humano.

### 1.2. Visión

Convertirse en la herramienta de referencia del auditor individual para producir auditorías pre-producción de calidad profesional, con un pipeline extensible que crece con las necesidades del operador y del ecosistema de herramientas de análisis.

---

## 2. Qué es y qué no es Preflight

### 2.1. Es

- Un **orquestador** de herramientas de análisis existentes.
- Un **normalizador** de resultados heterogéneos a un modelo canónico.
- Un **generador de borradores de informe** reproducibles y trazables.
- Una **herramienta CLI** operada por una sola persona.
- Un **sistema auditable**: cada decisión, ejecución y hallazgo queda registrado.

### 2.2. No es

- **No** es un motor de análisis propio (no implementa SAST, DAST, SCA, etc.).
- **No** es un SaaS ni una plataforma multi-tenant.
- **No** decide severidad final: **propone**; el auditor **confirma**.
- **No** sustituye la revisión humana del código ni la evaluación de lógica de negocio.
- **No** opera sobre producción sin autorización expresa y entorno controlado.
- **No** envía código del cliente a servicios externos sin permiso explícito.
- **No** entrena modelos de IA con código del cliente.
- **No** garantiza seguridad total: emite informes con alcance y limitaciones explícitas.

---

## 3. Objetivos y no-objetivos

### 3.1. Objetivos medibles

1. Reducir el tiempo de ejecución manual de una auditoría pre-producción en al menos un 50 % respecto al flujo manual con herramientas sueltas.
2. Producir informes que un cliente no técnico pueda entender y un equipo técnico pueda accionar.
3. Garantizar reproducibilidad: la misma entrada con las mismas versiones de herramientas produce el mismo resultado.
4. Permitir añadir una herramienta, stack o formato de informe sin modificar el núcleo.
5. Mantener trazabilidad completa de cada hallazgo hasta su evidencia.

### 3.2. No-objetivos (explícitos)

- No construir una interfaz web en fases iniciales.
- No operar como servicio en la nube.
- No soportar múltiples operadores concurrentes.
- No integrar análisis propios mientras existan herramientas maduras de terceros.
- No sustituir al auditor en la toma de decisiones finales.
- No cubrir pentesting ofensivo formal (requiere metodología y certificaciones específicas).

---

## 4. Atributos de calidad

Priorizados en orden descendente. Cualquier decisión de diseño debe respetar este orden.

| # | Atributo | Descripción | Cómo se garantiza |
|---|---|---|---|
| 1 | **Reproducibilidad** | Misma entrada + mismas versiones → mismo resultado | Lockfile de versiones, hashes de artefactos, contenedor por ejecución |
| 2 | **Extensibilidad** | Añadir herramienta, stack o formato sin tocar el núcleo | Adaptadores, perfiles y renderizadores como plugins |
| 3 | **Trazabilidad** | Cada hallazgo rastreable a herramienta, versión, evidencia y commit | Manifiestos de ejecución, fingerprints estables, artefactos persistidos |
| 4 | **Aislamiento** | El código del cliente no sale del entorno controlado | Contenedor efímero, sin red por defecto, usuario sin privilegios |
| 5 | **Auditabilidad** | Cada decisión y ejecución queda registrada | Manifiestos de sellado, ADRs, logs estructurados |
| 6 | **Simplicidad operativa** | Un comando, un entorno, un informe | CLI, configuración declarativa, pipeline lineal |

---

## 5. Arquitectura

### 5.1. Estilo arquitectónico

Arquitectura en **pipeline por etapas** con dependencias en una sola dirección. Cada etapa es un módulo sustituible y produce artefactos persistidos en disco.

### 5.2. Pipeline de auditoría
[1] Ingesta y validación
│ → valida Target, verifica contrato/autorización, recibe código cifrado
▼
[2] Resolución de perfil
│ → carga perfil declarativo (stack + nivel ASVS + adaptadores activos)
▼
[3] Ejecución de adaptadores
│ → corre cada herramienta en contenedor aislado
▼
[4] Recolección de artefactos crudos
│ → persiste salidas (idealmente SARIF) con metadatos
▼
[5] Normalización
│ → convierte SARIF/salidas heterogéneas al modelo canónico
▼
[6] Correlación y deduplicación
│ → agrupa hallazgos relacionados y elimina duplicados
▼
[7] Enriquecimiento
│ → mapea a CWE, OWASP Top 10, ASVS, ISO/IEC 25010
▼
[8] Revisión humana (asistida)
│ → confirma, descarta o anota hallazgos; define severidad final
▼
[9] Generación de informe
│ → renderiza borrador en Markdown o PDF desde plantilla desacoplada
▼
[10] Sellado
│ → manifiesto con hashes, versiones, commit, fecha; informe inmutable


### 5.3. Reglas de arquitectura (no negociables)

1. **Persistencia por etapa.** Cada etapa consume y produce artefactos persistidos en disco (no solo en memoria). Esto permite reanudar, auditar y versionar.
2. **Núcleo agnóstico de herramientas.** El núcleo no conoce herramientas concretas; solo conoce la interfaz de adaptador.
3. **Núcleo agnóstico de formatos de salida.** El núcleo solo conoce el modelo canónico y SARIF como formato de intercambio preferido.
4. **Configuración y plugins.** Todo lo específico (herramientas, stacks, formatos de informe) vive en perfiles declarativos o plugins.
5. **Dependencias unidireccionales.** Ninguna etapa aguas abajo modifica artefactos de etapas aguas arriba.
6. **Inmutabilidad de ejecuciones cerradas.** Un `AuditRun` cerrado no se modifica; las correcciones generan uno nuevo.
7. **Reproducibilidad obligatoria.** Versiones exactas de herramientas, hashes de configuración, hashes de artefactos.
8. **Revisión humana como paso obligatorio.** Ningún informe final se emite sin confirmación humana de los hallazgos críticos.

---

## 6. Modelo de dominio canónico

### 6.1. Entidades principales

| Entidad | Propósito | Notas de diseño |
|---|---|---|
| `Engagement` | Vínculo con un cliente/contrato | Contiene alcance, autorización, NDA, fechas. Inmutable una vez firmado. |
| `Target` | Qué se audita | Repo, commit, rama, entorno staging, URL. Con hash de integridad. |
| `AuditRun` | Ejecución concreta | ID único, fecha, perfil, versiones de herramientas, hash de configuración. **Inmutable.** |
| `Profile` | Receta de auditoría | Stack + nivel ASVS + adaptadores + reglas de correlación. Declarativo. |
| `ToolAdapterResult` | Salida cruda de una herramienta | Referencia al artefacto crudo + metadatos (versión, duración, exit code). |
| `Finding` | Hallazgo normalizado | Ver esquema en 6.2. |
| `Evidence` | Prueba asociada | Archivo/línea, snippet redactado, captura, log. Con hash. |
| `Review` | Estado humano del hallazgo | Confirmado / falso positivo / riesgo aceptado / pendiente. Con autor y fecha. |
| `Report` | Entregable | Versión, formato, hash, estado (borrador/final). |

### 6.2. Esquema conceptual de `Finding`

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

### 6.3. Principios del modelo

1. **Separación propuesta vs. confirmado.** La herramienta propone; el humano confirma. El valor automático nunca se sobrescribe.
2. **Versionado del esquema.** Cada `AuditRun` declara la versión del esquema canónico. Migraciones explícitas.
3. **Inmutabilidad de runs.** Un `AuditRun` cerrado no se modifica.
4. **Extensibilidad controlada.** El campo `extras` absorbe datos específicos sin romper el esquema.

---

## 7. Puntos de extensión

### 7.1. Adaptadores de herramienta (plugins)

- **Interfaz:** recibe un `Target` y un `Profile`; ejecuta la herramienta en entorno aislado; devuelve un `ToolAdapterResult`.
- **Contrato:** debe producir salida en SARIF o en un formato declarado con un normalizador asociado.
- **Registro:** catálogo de adaptadores disponibles; el perfil selecciona cuáles activar.
- **Extensión:** añadir una herramienta = añadir un adaptador, sin tocar el núcleo.

### 7.2. Perfiles (configuración declarativa)

- Describen: stack detectado, nivel ASVS objetivo, adaptadores activos, parámetros, reglas de correlación, exclusiones.
- **Extensión:** añadir un stack (Go, Rust, PHP) = añadir un perfil, sin tocar el núcleo.

### 7.3. Normalizadores

- Convierten la salida de una herramienta al modelo canónico.
- Si la herramienta emite SARIF, se usa el normalizador SARIF común (DRY).
- Si no, se implementa un normalizador específico registrado junto al adaptador.
- **Extensión:** añadir un formato de entrada = añadir un normalizador.

### 7.4. Renderizadores de informe

- **Interfaz:** recibe el modelo canónico + plantilla; produce un artefacto (Markdown, PDF, HTML).
- **Extensión:** añadir un formato = añadir un renderizador. El contenido se define en una plantilla desacoplada.

---

## 8. Stack tecnológico

### 8.1. Decisiones tomadas

| Área | Decisión | Estado |
|---|---|---|
| Lenguaje principal | **Python 3.11+** | Decidido |
| CLI framework | `click` o `typer` | Por decidir |
| Aislamiento de ejecución | Docker / Podman | Decidido |
| Formato de intercambio | SARIF 2.1.0 | Decidido |
| Modelo interno | JSON canónico versionado | Decidido |
| Informes | Markdown (MVP), PDF (fase posterior) | Decidido |
| Configuración de perfiles | YAML | Decidido |
| Empaquetado | `pyproject.toml` (PEP 621) | Decidido |

### 8.2. Herramientas de análisis planificadas

| Categoría | Herramientas candidatas | Notas |
|---|---|---|
| Secretos | Gitleaks, TruffleHog | Preferir Gitleaks por simplicidad |
| Dependencias | Trivy, npm audit, pip-audit, OWASP Dependency-Check | Trivy como orquestador principal |
| SAST | Semgrep, SonarQube Community, CodeQL | Semgrep primero; CodeQL revisar licencia |
| Contenedores/IaC | Trivy, Checkov | Trivy cubre ambos |
| DAST | OWASP ZAP baseline | Solo en staging autorizado |
| SBOM | Syft | Fase 4 |
| Calidad | ESLint, Ruff, cobertura de pruebas, Lighthouse | Según stack |

**Regla:** antes de integrar una herramienta, **verificar que su licencia permita uso comercial**.

---

## 9. Estructura de carpetas (objetivo)

preflight/
├── AGENTS.md # Este archivo (contexto global para IA)
├── GEMINI.md # Puntero a AGENTS.md (para Gemini CLI)
├── CLAUDE.md # Puntero a AGENTS.md (para Claude Code)
├── README.md # Para humanos
├── LICENSE # Por definir
├── pyproject.toml # Configuración de paquete Python
├── .gitignore
├── src/
│ └── preflight/
│ ├── init.py
│ ├── cli/ # Punto de entrada CLI
│ ├── core/ # Orquestador y modelo de dominio
│ ├── adapters/ # Adaptadores de herramientas
│ ├── normalizers/ # Normalizadores SARIF → modelo canónico
│ ├── profiles/ # Perfiles declarativos (node.yaml, python.yaml, ...)
│ └── renderers/ # Renderizadores de informe (markdown, pdf)
├── tests/
│ ├── unit/
│ ├── integration/
│ └── fixtures/
├── docs/
│ ├── sdd.md # Documento de diseño de software
│ └── adr/ # Architecture Decision Records
└── scripts/ # Scripts auxiliares (no versionados si son locales)


**Regla:** antes de crear una carpeta nueva, verificar que no exista una equivalente. Si dudas, preguntar.

---

## 10. Convenciones de código

- **Python:** PEP 8, tipado estático obligatorio (`mypy`), formateo con `ruff`.
- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).
- **Mensajes de commit:** en inglés.
- **Documentación:** en español.
- **Ramas:** `main` es estable; trabajo en `feat/<nombre>` o `fix/<nombre>`.
- **Tests:** obligatorios para el núcleo. Los adaptadores requieren tests de contrato.
- **ADRs:** cada decisión arquitectónica relevante se documenta como ADR en `docs/adr/`.

---

## 11. Seguridad (crítico)

Preflight maneja **código sensible de clientes**. Trátalo como material clasificado.

### 11.1. Reglas absolutas

- **Nunca** ejecutar una herramienta de análisis directamente en el host del auditor. Siempre en contenedor.
- **Nunca** subir código del cliente a servicios externos sin permiso explícito del perfil y del cliente.
- **Nunca** incluir secretos encontrados en logs, evidencia o informes. Redactar siempre.
- **Nunca** imprimir rutas absolutas del cliente en logs.
- **Nunca** entrenar modelos de IA con código del cliente.
- **Siempre** usar usuario sin privilegios dentro del contenedor.
- **Siempre** borrar el código del cliente al cierre de la auditoría (borrado seguro + acta).
- **Siempre** documentar alcance, metodología y limitaciones en el informe.
- **Por defecto**, los adaptadores corren sin acceso a red. El acceso externo requiere permiso explícito en el perfil.

### 11.2. Requisitos legales

- Contrato firmado antes de recibir código.
- NDA firmado antes de recibir código.
- Autorización escrita antes de recibir código o tocar staging.
- Cumplimiento de protección de datos según jurisdicción del cliente.
- Licencias de herramientas de terceros verificadas para uso comercial.
- El informe final es inmutable y firmado (hash + fecha).

### 11.3. Lenguaje en el informe

- No prometer "seguridad garantizada".
- No decir "certificado OWASP" (OWASP no certifica).
- Decir "alineado con OWASP ASVS/Top 10".
- Incluir sección explícita de "esto no cubre".

---

## 12. Estrategia de pruebas

| Tipo | Objetivo |
|---|---|
| **Pruebas de contrato de adaptadores** | Cada adaptador cumple la interfaz y produce salida válida contra un fixture conocido |
| **Pruebas de normalización** | Entradas SARIF de ejemplo → modelo canónico esperado (golden files) |
| **Pruebas de correlación/deduplicación** | Casos con hallazgos duplicados entre herramientas |
| **Pruebas de reproducibilidad** | Misma entrada, mismo resultado (hash estable) |
| **Pruebas de regresión del informe** | Borrador generado contra fixture debe ser estable |
| **Pruebas de aislamiento** | Verificar que un adaptador no puede acceder a red/host no permitido |

---

## 13. Roadmap y estado actual

### 13.1. Fase actual

**Fase 0 — Diseño.**
Sin código. El documento de diseño está en `docs/sdd.md`. Este `AGENTS.md` es la fuente de verdad operativa.

### 13.2. Fases posteriores

| Fase | Alcance | Criterio de entrada |
|---|---|---|
| **Fase 1 — Núcleo mínimo** | Un adaptador (Gitleaks), un normalizador SARIF, un renderizador Markdown | Fase 0 cerrada |
| **Fase 2 — Multi-herramienta** | 3-4 adaptadores, deduplicación, correlación, perfiles Node/Python | 2-3 auditorías reales |
| **Fase 3 — Revisión humana** | Estado de revisión, confirmación de severidad, comparación entre runs | 3-5 auditorías reales |
| **Fase 4 — Enriquecimiento** | Mapeo CWE/OWASP/ASVS, SBOM, DAST en staging | 5-10 auditorías reales |
| **Fase 5 — Sellado y PDF** | Manifiesto firmado, renderizador PDF, plantillas de cliente | Fase 4 operativa |
| **Fase 6 — Escalado** | Más stacks, más formatos, posible interfaz ligera | Volumen que lo justifique |

**Regla de oro:** no construir una fase futura hasta que una auditoría real la exija.

---

## 14. Protocolo de checkpoint y recuperación

Este proyecto puede ser operado por agentes que se interrumpen a mitad de una
tarea (cuota agotada, error de API, cierre de sesión). Para que el trabajo no se
pierda y otro agente pueda continuar, todo agente debe seguir este protocolo.

### 14.1. Al iniciar una tarea

1. Leer `AGENTS.md` completo.
2. Si existe `TASK_STATE.md`, leerlo antes de tocar código.
3. Ejecutar `git status` y `git log --oneline -10` para ver el estado real.
4. Si `TASK_STATE.md` no existe, crearlo con el objetivo, el plan de pasos y
   el próximo paso exacto.
5. Confirmar con el operador que el plan coincide con el estado del repo.

### 14.2. Durante la tarea

1. **Un paso lógico = un commit.** No acumular varios pasos en un solo commit.
2. Mensaje de commit: `wip(checkpoint): <descripción corta>` para estados
   intermedios, o el Conventional Commit definitivo (`feat(adapters): ...`) si
   el paso está completo y verificado.
3. Después de cada commit, actualizar `TASK_STATE.md`:
   - Mover el paso completado de "Pendiente" a "Hecho".
   - Anotar decisiones tomadas y bloqueos.
   - Escribir el **próximo paso exacto**.
4. Commitear `TASK_STATE.md` junto con el código o en un commit separado
   `chore(state): update task state`.

### 14.3. Al pausar o antes de agotar cuota

1. Hacer un commit WIP con todo lo que esté en vuelo:
   `wip(checkpoint): handoff baton — <estado breve>`.
2. Actualizar `TASK_STATE.md` con el estado más reciente.
3. Si hay cambios sin commitear que no deben perderse, `git stash push -m "handoff"`.
4. No dejar el working tree sucio si es posible.

### 14.4. Al retomar con otro agente (o el mismo)

1. Leer `AGENTS.md` y `TASK_STATE.md`.
2. Ejecutar `git status`, `git log --oneline -10` y `git diff HEAD~1` (o el
   último commit relevante).
3. **No asumir** lo que hizo el agente anterior: verificar en el repo.
4. Retomar desde el "Próximo paso exacto" de `TASK_STATE.md`.
5. Si hay contradicción entre `TASK_STATE.md` y el código, señalarla antes de actuar.

---

## 15. Glosario

| Término | Definición |
|---|---|
| **ADR** | Architecture Decision Record |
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
| **Staging** | Entorno de pruebas que replica producción |
| **Target** | Activo a auditar (repo, commit, URL, entorno) |

---

## 16. Referencias

- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Top 10: https://owasp.org/www-project-top-ten/
- OWASP SAMM: https://owasp.org/www-project-samm/
- NIST SSDF: https://csrc.nist.gov/Projects/ssdf
- ISO/IEC 25010: https://iso25000.com/index.php/en/iso-25000-standards/iso-25010
- CWE: https://cwe.mitre.org/
- SARIF: https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html

---

*Fin del documento.*

# Flujo de versionamiento, ramas y commits

> Este documento define cómo se versiona, ramifica y commitea en el proyecto
> Preflight. Es la fuente de verdad operativa para el trabajo con Git.
> Complementa a [`AGENTS.md`](../AGENTS.md), que define el contexto global.

**Última actualización:** 2026-12-20
**Versión del documento:** 1.1
**Aplica a:** Todo el repositorio `preflight`

---

## 1. Estrategia de ramificación: GitHub Flow

Preflight usa **GitHub Flow** como estrategia de ramificación. Es la más
adecuada para un proyecto operado por una sola persona, con entregas
incrementales y despliegue continuo[reference:1]. Se descarta Git Flow por
su sobrecarga innecesaria (dos ramas de larga vida, `develop` y `main`, más
ramas de release y hotfix) para un proyecto de un solo operador[reference:2].

### 1.1. Principios

- `main` es **siempre estable y desplegable**.
- `main` está **protegida**: no se commitea directamente en ella.
- Todo trabajo ocurre en una **rama corta** creada desde `main`.
- Las ramas se integran a `main` vía **pull request** (aunque seas el único
  revisor, el PR deja trazabilidad y permite revisión diferida).
- Las ramas se **eliminan** tras el merge.
- El historial de `main` es **lineal y limpio**: se usa **squash merge** por
  defecto para que cada PR entre como un solo commit[reference:3].

### 1.2. Ramas permanentes

| Rama | Vida | Propósito | Protección |
|---|---|---|---|
| `main` | Permanente | Código estable, desplegable en cualquier momento | Protegida: sin push directo, requiere PR y CI en verde |

No hay rama `develop`. No hay ramas `release/*` permanentes. Los releases se
marcan con **tags** sobre `main` (ver sección 5).

### 1.3. Ramas de trabajo (cortas)

| Prefijo | Propósito | Cuándo usarla | Ejemplo |
|---|---|---|---|
| `feat/` | Nueva funcionalidad | Cambio que añade capacidad nueva | `feat/tool-runner-gitleaks` |
| `fix/` | Corrección de bug | Arreglo de comportamiento incorrecto | `fix/sarif-normalizer-dedup` |
| `docs/` | Solo documentación | Cambios que no tocan código | `docs/git-workflow` |
| `refactor/` | Reestructuración sin cambio de comportamiento | Limpieza, reorganización | `refactor/core-pipeline-stages` |
| `chore/` | Mantenimiento, dependencias, CI | Tareas que no afectan producción | `chore/update-pyproject` |
| `hotfix/` | Corrección urgente en `main` | Bug crítico que debe salir ya | `hotfix/redact-secrets-in-report` |

**Regla de nombres:** `<tipo>/<descripción-corta>` en **kebab-case**,
minúsculas, 2–4 palabras, específica pero concisa[reference:4].

**Ejemplos correctos:**
- `feat/gitleaks-adapter`
- `fix/sarif-fingerprint-stability`
- `docs/adr-001-sarif-as-interchange`

**Ejemplos incorrectos:**
- `feature/GitleaksAdapter` (mayúsculas, camelCase)
- `fix` (demasiado vago)
- `mi-rama` (sin prefijo de tipo)

### 1.4. Ciclo de vida de una rama

main ──┬──────────────────────────────────────────►
│ ▲
│ │ squash merge
└── feat/nombre-descriptivo ────────────┘
│ │ │
│ │ └── commits incrementales (Conventional Commits)
│ └── push diario al remoto
└── creada desde main actualizado


1. **Actualizar `main` local:** `git checkout main && git pull origin main`.
2. **Crear la rama:** `git checkout -b feat/nombre-descriptivo`.
3. **Commitear en incrementos pequeños** siguiendo Conventional Commits
   (sección 2). Cada commit debe ser consistente y pasar los tests[reference:5].
4. **Push al remoto al menos diariamente** para respaldo y visibilidad.
5. **Abrir PR** cuando la rama esté lista (o antes, como draft, si quieres
   feedback temprano).
6. **Revisar, corregir y esperar CI en verde.**
7. **Squash merge a `main`** con un mensaje de commit limpio.
8. **Eliminar la rama** tras el merge.

**Regla de vida útil:** una rama de trabajo debería vivir **idealmente menos de
2 días** de trabajo efectivo. Si una feature es más grande, se
parte en varias ramas integradas secuencialmente.

---

## 2. Convención de commits: Conventional Commits

Preflight usa **Conventional Commits 1.0.0** como formato obligatorio de
mensajes de commit[reference:7]. Esta convención se alinea con SemVer y permite
generar changelogs y bumps de versión automáticamente[reference:8].

### 2.1. Formato

<type>[optional scope]: <description>

[optional body]

[optional footer(s)]


- **`type`**: obligatorio, minúsculas, de la lista de la sección 2.2.
- **`scope`**: opcional, entre paréntesis, describe el área afectada
  (ej. `core`, `cli`, `adapters`, `normalizers`, `report`, `docs`).
- **`description`**: obligatoria, imperativa, minúsculas, sin punto final,
  máximo ~72 caracteres[reference:9].
- **`body`**: opcional, explica el **qué** y el **por qué**, no el cómo.
- **`footer`**: opcional, para `BREAKING CHANGE`, referencias a issues, etc.

### 2.2. Tipos permitidos

| Tipo | Cuándo usarlo | Efecto en versión |
|---|---|---|
| `feat` | Nueva funcionalidad | MINOR[reference:10] |
| `fix` | Corrección de bug | PATCH[reference:11] |
| `docs` | Solo documentación | Sin bump |
| `style` | Formato, espacios, punto y coma (sin cambio de lógica) | Sin bump |
| `refactor` | Reestructuración sin cambio de comportamiento | Sin bump |
| `perf` | Mejora de rendimiento | Sin bump |
| `test` | Añadir o corregir tests | Sin bump |
| `build` | Sistema de build o dependencias externas | Sin bump |
| `ci` | Configuración de CI | Sin bump |
| `chore` | Mantenimiento, tareas auxiliares | Sin bump |
| `revert` | Revertir un commit anterior | Según el commit revertido |

**Nota:** los tipos distintos de `feat` y `fix` no tienen efecto implícito en
SemVer, salvo que incluyan `BREAKING CHANGE`[reference:12].

### 2.3. Breaking changes

Un cambio incompatible con versiones anteriores se marca de **dos formas
equivalentes** (puede usarse cualquiera, o ambas):

1. **Añadir `!` después del tipo y/o scope:**

feat!: eliminar soporte para perfiles YAML v1
feat(api)!: cambiar firma de run_audit()


2. **Incluir un footer `BREAKING CHANGE:`:**

feat: nueva interfaz de perfiles

BREAKING CHANGE: el campo tools ahora es obligatorio en todos los perfiles.


**Regla:** `BREAKING CHANGE` siempre en **mayúsculas**; el resto del mensaje
no distingue mayúsculas de minúsculas[reference:13].

### 2.4. Ejemplos correctos

feat(adapters): añadir adaptador de Gitleaks

Implementa el contrato de adaptador para Gitleaks. Ejecuta en contenedor
aislado, monta el target en read-only y devuelve SARIF con hash SHA-256.

fix(normalizers): estabilizar fingerprint de hallazgos duplicados

El fingerprint usaba la línea absoluta, que cambiaba entre runs. Ahora usa
la ruta relativa + regla + hash del snippet.

docs(adr): añadir ADR-001 sobre SARIF como formato de intercambio

refactor(core): extraer etapa de correlación a módulo propio


### 2.5. Ejemplos incorrectos

Fix bug ← sin tipo, sin scope, mayúscula, vago
feat: Añadido nuevo adaptador. ← descripción en pasado, con punto final
feat(adapters) añadir gitleaks ← falta el colon y el espacio
update stuff ← sin tipo
WIP ← no es un mensaje de commit válido


### 2.6. Reglas adicionales

- **Idioma:** los mensajes de commit van en **inglés** (convención del
  proyecto, ver `AGENTS.md` sección 10). La documentación va en español.
- **Descripción en imperativo:** "añadir", "corregir", "refactorizar" (en
  inglés: `add`, `fix`, `refactor`), no "añadido" ni "añadiendo".
- **Sin punto final** en la descripción.
- **Un commit = un cambio lógico.** Si necesitas dos cambios, dos commits[reference:14].
- **No mezclar tipos:** si un commit es `feat` y además corrige un bug, sepáralo
  en dos commits o usa `feat` con un body que lo explique.
- **Squash merge en PR:** aunque la rama tenga varios commits, el merge a `main`
  se hace con **squash** para que el historial de `main` sea lineal. El mensaje
  del squash debe ser un Conventional Commit limpio.

### 2.7. Validación automatizada

En Fase 1 se añadirá un hook de commit (por ejemplo, con `commitlint` o un
script propio) que **rechace commits que no cumplan Conventional Commits**.
Mientras no exista, la validación es manual.

---

## 3. Versionado semántico (SemVer 2.0.0)

Preflight usa **Semantic Versioning 2.0.0** para numerar sus releases.

### 3.1. Formato

MAJOR.MINOR.PATCH[-prerelease][+buildmetadata]


- **MAJOR**: cambios incompatibles en la API o en el comportamiento del CLI.
- **MINOR**: nueva funcionalidad retrocompatible.
- **PATCH**: correcciones retrocompatibles[reference:15].
- **Pre-release** (opcional): `-alpha.1`, `-beta.2`, `-rc.1`.
- **Build metadata** (opcional): `+build.123`, `+sha.abc123` (no afecta
  precedencia de versión).

### 3.2. Relación con Conventional Commits

El bump de versión se deriva automáticamente de los commits entre releases
si se sigue la convención:

| Commit | Bump |
|---|---|
| `fix:` | PATCH |
| `feat:` | MINOR |
| `BREAKING CHANGE:` o `!` | MAJOR, independientemente del tipo[reference:17] |
| `docs:`, `chore:`, `refactor:`, etc. | Sin bump |

**Regla:** un release puede acumular varios commits; se aplica el **bump de
mayor impacto** del conjunto.

### 3.3. Versiones iniciales

- **`0.x.y`** (pre-1.0): la API puede cambiar sin incrementar MAJOR. Se usa
  durante las fases 0–2.
- **`1.0.0`**: se alcanza cuando el núcleo es estable y el contrato de
  adaptadores no cambia sin MAJOR.
- Pre-releases durante el desarrollo: `0.1.0-alpha.1`, `0.2.0-beta.1`, etc.

### 3.4. Tags de release

Los releases se marcan con **tags anotados** sobre `main`:

```bash
git tag -a v0.1.0 -m "Release 0.1.0: núcleo mínimo con adaptador Gitleaks"
git push origin v0.1.0
```

Formato del tag: v<MAJOR>.<MINOR>.<PATCH> (con prefijo v).

El tag debe apuntar a un commit de main que haya pasado CI.

El tag es inmutable: si hay un error, se crea un nuevo patch, no se
re-etiqueta.

3.5. Changelog
En Fase 1 se añadirá un CHANGELOG.md generado a partir de los commits
Conventional (por ejemplo, con conventional-changelog o similar). Mientras
tanto, el changelog se mantiene manualmente en cada release.

4. Pull requests
Aunque el proyecto lo opere una sola persona, los PR son obligatorios para
integrar en main. Aportan:

Trazabilidad: cada cambio queda vinculado a una rama y a una discusión.

Revisión diferida: puedes abrir el PR y revisarlo al día siguiente con
ojos frescos.

Punto de control de CI: el PR no se mergea si CI está en rojo.

Historial limpio: el squash merge produce un commit de merge limpio.

4.1. Título del PR
El título del PR debe ser un Conventional Commit válido, porque será el
mensaje del commit de squash en main:

feat(adapters): añadir adaptador de Gitleaks
fix(normalizers): estabilizar fingerprint de hallazgos duplicados
docs: añadir flujo de versionamiento, ramas y commits

4.2. Descripción del PR
Plantilla mínima:

## Qué

Breve descripción del cambio.

## Por qué

Motivación o issue relacionado. Si cierra un issue: `Closes #12`.

## Cómo probar

Pasos para verificar el cambio manualmente, si aplica.

## Checklist

- [ ] Commits siguen Conventional Commits
- [ ] Tests pasan (`pytest`)
- [ ] Linting y tipado pasan (`ruff check .`, `mypy src/`)
- [ ] Documentación actualizada (si aplica)
- [ ] `AGENTS.md` actualizado (si aplica)

4.3. Merge
Estrategia: squash merge por defecto.

Condición: CI en verde + revisión propia (aunque sea diferida).

Después del merge: eliminar la rama remota y local.

5. Flujo completo de un cambio (receta operativa)


# 1. Actualizar main
git checkout main
git pull origin main

# 2. Crear rama
git checkout -b feat/mi-cambio

# 3. Trabajar y commitear en incrementos
git add .
git commit -m "feat(scope): descripción corta"

# 4. Push diario
git push -u origin feat/mi-cambio

# 5. Abrir PR (en el remoto) con título Conventional Commit

# 6. Esperar CI en verde, revisar, corregir si hace falta

# 7. Squash merge desde la interfaz del remoto (o con git)

# 8. Limpiar
git checkout main
git pull origin main
git branch -d feat/mi-cambio

6. Reglas de oro (resumen)
main siempre desplegable. Nada entra en main sin pasar CI y sin PR.

No se commitea directamente en main.

Una rama por cambio lógico. Corta, específica, con prefijo de tipo.

Todo commit sigue Conventional Commits. Sin excepciones.

El título del PR es un Conventional Commit válido (será el mensaje
del squash merge).

Squash merge por defecto. Historial de main lineal.

Tags vX.Y.Z para releases. Anotados, inmutables, sobre main.

Bump de versión derivado de los commits (fix → PATCH, feat → MINOR,
BREAKING CHANGE → MAJOR).

Ramas eliminadas tras el merge.

Commits en inglés; documentación en español (ver AGENTS.md sección 10).

7. Referencias
Conventional Commits 1.0.0: https://www.conventionalcommits.org/en/v1.0.0/

Semantic Versioning 2.0.0: https://semver.org/

GitHub Flow: https://docs.github.com/en/get-started/using-github/github-flow

Documento de diseño de software: docs/sdd.md

Contexto global para IA: AGENTS.md


---

### Notas sobre decisiones tomadas

**¿Por qué GitHub Flow y no Git Flow?** Para un proyecto de un solo operador con despliegue continuo, Git Flow añade sobrecarga innecesaria: rama `develop` extra, ramas `release/*`, y un proceso más pesado de merge. GitHub Flow es el más adecuado para este caso y está alineado con la regla de "un operador, simplicidad operativa" del `AGENTS.md`[reference:18][reference:19].

**¿Por qué squash merge?** Mantiene el historial de `main` lineal y limpio, con un commit por PR. Como los commits individuales de la rama ya siguen Conventional Commits, el squash merge consolida todo en un mensaje Conventional Commit limpio que alimenta el changelog y el bump de versión.

**¿Por qué el título del PR debe ser Conventional Commit?** Porque con squash merge, el título del PR se convierte en el mensaje del commit en `main`. Si no sigue la convención, rompes la cadena de generación automática de versión y changelog.

**¿Dónde encaja este documento?** En `docs/git-workflow.md`. Puedes añadir una línea en `AGENTS.md` (sección 10 o sección 16) apuntando a este archivo, para que las IA sepan que existe. Un ejemplo de línea para añadir en `AGENTS.md`:

```markdown
- Flujo de versionamiento, ramas y commits: [`docs/git-workflow.md`](./git-workflow.md)
```

---

## 8. Workflows de verificación

Dos workflows de GitHub Actions protegen `main`. Ambos deben estar en verde
para poder hacer merge.

### 8.1. `verify.yml` (check `verify`)

- **Disparadores:** push a `main` y a `feat/**`, `fix/**`, `docs/**`,
  `chore/**`, `refactor/**`; pull request hacia `main`.
- **Pasos comunes:** Python 3.11, `pip install -e ".[dev]"`, `ruff check .`,
  `ruff format --check .`, `mypy src/`, `pytest -q` y
  `python -m compileall src/`.
- **Pasos solo en PR:**
  - Validación de Conventional Commits en el rango `base..head` con
    `commitlint` y la configuración de `.commitlintrc.js`.
  - Si el diff toca `src/` o `tests/`, `TASK_STATE.md` también debe cambiar.

### 8.2. `review.yml` (check `review`)

- **Disparador:** pull request hacia `main`.
- **Qué hace:** envía `TASK_STATE.md` (la especificación) y el diff a un LLM
  mediante una API compatible con OpenAI (Groq o DeepSeek). El prompt es
  adversarial: busca fallos, no confirma.
- **Resultado:** el revisor responde con `VEREDICTO: APROBADO` o
  `VEREDICTO: RECHAZADO`. El veredicto se publica como comentario del PR
  (se actualiza en cada push) y el job falla si es `RECHAZADO` o si la
  respuesta no contiene un veredicto válido.
- **Secretos requeridos:** `GROQ_API_KEY` o `DEEPSEEK_API_KEY`
  (Settings → Secrets and variables → Actions). Opcionalmente la variable
  `REVIEW_MODEL` sobrescribe el modelo por defecto.
- **Privacidad:** el diff del PR se envía a un proveedor externo. Esto es
  aceptable para el repositorio de Preflight; **nunca** debe habilitarse en
  repositorios que contengan código de clientes.

### 8.3. Commitlint y tipo `wip`

`.commitlintrc.js` extiende `@commitlint/config-conventional` y permite
además el tipo `wip` para commits intermedios (`wip(checkpoint): ...`). Es una
excepción respecto de la sección 2.5. El título del PR (que se convierte en el
commit del squash) **no** debe usar `wip`.

### 8.4. Protección de rama en `main`

Se configura una sola vez con:

```bash
bash scripts/setup-branch-protection.sh LUBEN09/Preflight
```

Reglas aplicadas: PR obligatorio, checks `verify` y `review` obligatorios,
rama actualizada antes del merge (`strict`), historial lineal, sin force push,
sin borrado, conversaciones resueltas y `enforce_admins` activo (nadie puede
saltarse las reglas). Se exigen 0 aprobaciones humanas porque el operador es
único y no puede aprobar su propio PR; la revisión la aporta el check `review`.

Fin del documento.



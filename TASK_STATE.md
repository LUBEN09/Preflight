# TASK_STATE



> Especificación viva de la tarea en curso; el revisor adversarial del PR la usa como spec.



**Rama:** feat/fase-1-nucleo-minimo

**Fase:** 1 — Núcleo mínimo (ver AGENTS.md sección 13)

**Última actualización:** 2026-12-20

**Próximo paso:** S09 — crear el PR y verificar CI en GitHub (manual).



## Objetivo



`preflight audit --target <ruta> --profile node --out <ruta>` ejecuta Gitleaks en un contenedor aislado,

normaliza el SARIF al modelo canónico (`Finding`), y genera un informe Markdown borrador y un manifiesto sellado.



## Criterios de aceptación



1. Gitleaks corre solo en contenedor (Docker/Podman): usuario 65534, target montado `:ro`, `--network none` salvo permiso del perfil, `--cap-drop ALL`, `--read-only`.

2. El adaptador devuelve `ToolAdapterResult` con `tool_version`, `artifact_hash` (SHA-256), `duration_ms`, `exit_code` y `status`.

3. El normalizador SARIF produce `Finding` con fingerprint estable (independiente del orden y de la línea) y rutas relativas.

4. Ningún secreto aparece en findings, informe, logs ni mensajes de error (se redacta siempre).

5. Misma entrada y mismas versiones producen el mismo informe, `findings.json` y `manifest.json` (hash idéntico).

6. El directorio de salida debe estar vacío y fuera del target (las ejecuciones son inmutables).

7. El núcleo no conoce herramientas concretas; solo el registro de adaptadores y la interfaz.

8. `ruff`, `mypy src/` y `pytest` pasan; commits en inglés con Conventional Commits.



## Plan (checklist)



- [x] S01 Estructura de carpetas, pyproject.toml y TASK_STATE.md

- [x] S02 Núcleo: modelos, errores, hashing, redacción, perfiles y node.yaml

- [x] S03 Adaptadores: interfaz, Gitleaks y registro

- [x] S04 Normalizadores: interfaz y SARIF

- [x] S05 Renderizadores: interfaz, plantilla Jinja y Markdown

- [x] S06 Pipeline, CLI y versión

- [x] S07 Tests y fixtures (adaptador, normalizador, reproducibilidad, renderer, perfil, CLI)

- [x] S08 ADR-001 (SARIF como formato de intercambio)

- [ ] S09 Push de la rama, CI verify en verde, corregir si falla (manual)



## Decisiones y notas



- `jinja2` se añade a las dependencias porque la plantilla desacoplada es `.md.jinja`.

- Gitleaks devuelve exit code 1 cuando encuentra secretos: se trata como `success`; otros códigos con SARIF válido son `partial`.

- El estado de este archivo se actualiza dentro de cada commit (el commit ya refleja su propio avance).

- Los perfiles de Fase 1 no definen exclusiones; se añaden cuando una auditoría real las exija.

- CI usa `verify.yml`, `review.yml`, `.commitlintrc.js` y `scripts/setup-branch-protection.sh`.

# TASK_STATE.md

## Estado actual

- Fase: 1 — Núcleo mínimo
- Objetivo: implementar el flujo mínimo de auditoría con perfil Node, ejecución aislada, normalización SARIF, informe Markdown y CLI.
- Próximo paso: Paso 2 — archivo de configuración YAML de un perfil Node.

## Plan de pasos

- [x] Paso 1 — estructura de carpetas, `pyproject.toml` y este archivo de estado
- [ ] Paso 2 — archivo de configuración YAML de un perfil Node
- [ ] Paso 3 — ejecutor de analizador estático en contenedor aislado con salida SARIF
- [ ] Paso 4 — normalizador de SARIF al modelo interno de hallazgos
- [ ] Paso 5 — renderizador Markdown del informe
- [ ] Paso 6 — CLI `preflight audit --target <ruta> --profile <perfil> --out <ruta>`
- [ ] Paso 7 — tests y ADR-001

## Próximo paso exacto

Crear `src/preflight/profiles/node.yaml` con el perfil Node mínimo, incluyendo el adaptador, la imagen, la versión exacta, el comando y la configuración de aislamiento.

## Decisiones

- Python 3.11 o superior.
- Empaquetado PEP 621 mediante `pyproject.toml`.
- Dependencias iniciales: Click y PyYAML.
- Herramientas de desarrollo: pytest, Ruff y mypy.

## Bloqueos

- Ninguno.

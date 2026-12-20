# TASK_STATE.md

## Estado actual

- Fase: 1 — Núcleo mínimo
- Objetivo: implementar el flujo mínimo de auditoría con perfil Node, ejecución aislada, normalización SARIF, informe Markdown y CLI.
- Próximo paso: Paso 4 — normalizador de SARIF al modelo interno de hallazgos.

## Plan de pasos

- [x] Paso 1 — estructura de carpetas, `pyproject.toml` y este archivo de estado
- [x] Paso 2 — archivo de configuración YAML de un perfil Node
- [x] Paso 3 — ejecutor de analizador estático en contenedor aislado con salida SARIF
- [ ] Paso 4 — normalizador de SARIF al modelo interno de hallazgos
- [ ] Paso 5 — renderizador Markdown del informe
- [ ] Paso 6 — CLI `preflight audit --target <ruta> --profile <perfil> --out <ruta>`
- [ ] Paso 7 — tests y ADR-001

## Próximo paso exacto

Implementar `src/preflight/normalizers/sarif.py` con modelo interno de hallazgos y conversión de SARIF 2.1.0.

## Decisiones

- Python 3.11 o superior.
- Empaquetado PEP 621 mediante `pyproject.toml`.
- Dependencias iniciales: Click y PyYAML.
- Herramientas de desarrollo: pytest, Ruff y mypy.
- Perfil Node: Gitleaks 8.21.2, imagen exacta `zricethezav/gitleaks:v8.21.2`.
- Adaptador Gitleaks: Docker/Podman, montaje read-only, red deshabilitada, usuario sin privilegios y salida SARIF validada.

## Bloqueos

- Ninguno.

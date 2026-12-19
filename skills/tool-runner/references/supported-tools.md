# Herramientas soportadas

Catálogo de herramientas que `tool-runner` puede ejecutar. Cada entrada
especifica la imagen de contenedor, los flags por defecto y el formato de
salida esperado.

**Regla:** antes de añadir una herramienta, verifica que su licencia permita
uso comercial.

| Herramienta | Categoría | Imagen de contenedor | Formato de salida | Licencia | Estado |
|---|---|---|---|---|---|
| Gitleaks | Secretos | `zricethezav/gitleaks:latest` | JSON / SARIF | MIT | **Soportada (Fase 1)** |
| Semgrep | SAST | `returntocorp/semgrep:latest` | SARIF | LGPL 2.1 (revisar uso comercial) | Planificada (Fase 2) |
| Trivy | Dependencias / Contenedores / IaC | `aquasec/trivy:latest` | SARIF / JSON | Apache 2.0 | Planificada (Fase 2) |
| OWASP ZAP | DAST | `ghcr.io/zaproxy/zaproxy:stable` | JSON / SARIF | Apache 2.0 | Planificada (Fase 4) |

## Detalle: Gitleaks

- **Categoría:** Detección de secretos.
- **Imagen:** `zricethezav/gitleaks:latest`
- **Comando típico:** `gitleaks detect --source /target --report-format sarif --report-path /out/gitleaks.sarif --no-git`
- **Flags relevantes:**
  - `--source`: ruta al código montado read-only.
  - `--report-format`: `sarif` (preferido) o `json`.
  - `--no-git`: analiza el filesystem, no el historial de git.
- **Notas:** redactar secretos en cualquier log antes de devolver.
- **Estado:** soportada en Fase 1.

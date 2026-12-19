---
name: tool-runner
description: >
  Ejecuta una herramienta de análisis de seguridad (SAST, SCA, detección de
  secretos) sobre un Target en un contenedor aislado y devuelve la ruta al
  artefacto de salida, preferiblemente en formato SARIF. Úsala cuando el
  orquestador de auditoría indique que es momento de ejecutar un scanner
  concreto sobre un repositorio o entorno autorizado.
---

# tool-runner

## Propósito

Ejecutar una herramienta de análisis de seguridad sobre un `Target` de forma
aislada, reproducible y trazable, devolviendo un `ToolAdapterResult` con la
referencia al artefacto crudo y sus metadatos.

## Cuándo usar esta Skill

- Cuando el orquestador indique "ejecuta la herramienta X sobre el Target Y".
- Cuando necesites correr un scanner (Semgrep, Gitleaks, Trivy, etc.) sobre
  código del cliente en un entorno controlado.
- **Nunca** la uses para ejecutar comandos arbitrarios fuera del catálogo de
  herramientas soportadas.

## Cuándo NO usar esta Skill

- Si el Target no tiene autorización escrita y contrato firmado.
- Si la herramienta solicitada no está en el catálogo de herramientas soportadas.
- Si necesitas modificar código del cliente (eso no es análisis, es otra cosa).
- Si necesitas acceso a producción (esta Skill solo opera en entornos autorizados).

## Flujo de ejecución

1. **Leer el catálogo de herramientas soportadas.** Consulta
   `references/supported-tools.md` para obtener la imagen de contenedor, los
   flags por defecto y el formato de salida esperado.
2. **Validar el Target.** Verifica que el Target tenga:
   - Ruta de repositorio o URL de staging autorizado.
   - Commit hash (si es repo).
   - Autorización registrada en el `Engagement`.
3. **Preparar el contenedor.** Usa `scripts/run_in_container.sh` con los
   parámetros de la herramienta. El script construye la imagen, monta el
   código en modo read-only, ejecuta la herramienta con usuario sin privilegios
   y sin acceso a red (salvo lo permitido por el perfil).
4. **Ejecutar y recolectar.** El script devuelve la ruta al artefacto crudo
   (idealmente SARIF) y un JSON con metadatos: versión de la herramienta,
   duración, exit code, hash del artefacto.
5. **Devolver el resultado.** Entrega al orquestador un `ToolAdapterResult`
   con: referencia al artefacto, metadatos, y estado (éxito/fallo).

## Contrato de salida

{
"tool": "<nombre-herramienta>",
"tool_version": "<versión exacta>",
"container_image": "<imagen:tag>",
"target_ref": "<referencia al Target>",
"raw_artifact_path": "<ruta al archivo de salida>",
"raw_artifact_format": "sarif | json | text | ...",
"artifact_hash": "<sha256 del artefacto>",
"duration_ms": <número>,
"exit_code": <número>,
"status": "success | failure | partial",
"error_message": "<mensaje si status != success>"
}


## Reglas de seguridad (obligatorias)

- **Nunca** ejecutes la herramienta directamente en el host del auditor.
  Siempre en contenedor efímero.
- **Nunca** expongas el código del cliente a red externa sin permiso explícito
  del perfil y del cliente.
- **Nunca** imprimas rutas absolutas del cliente en logs.
- **Nunca** incluyas secretos encontrados en el artefacto crudo en logs o
  mensajes de salida.
- **Siempre** monta el código en modo read-only dentro del contenedor.
- **Siempre** ejecuta con usuario sin privilegios dentro del contenedor.
- **Siempre** registra la versión exacta de la herramienta y de la imagen.
- **Siempre** calcula el hash SHA-256 del artefacto de salida.

## Manejo de errores

| Situación | Acción |
|---|---|
| Herramienta no soportada | Devolver error con lista de herramientas disponibles |
| Target sin autorización | Detener ejecución, devolver error |
| Contenedor falla al iniciar | Devolver error con logs del contenedor (redactados) |
| Herramienta falla (exit code != 0) | Registrar como `status: partial` si produjo salida válida; `failure` si no |
| Artefacto vacío o corrupto | Devolver `status: failure` con motivo |
| Timeout | Devolver `status: failure` con duración y motivo |

## Referencias

- Catálogo de herramientas soportadas: `references/supported-tools.md`
- Script de ejecución: `scripts/run_in_container.sh`
- Modelo canónico de `ToolAdapterResult`: ver `AGENTS.md` sección 6.1
- Reglas de seguridad: ver `AGENTS.md` sección 11


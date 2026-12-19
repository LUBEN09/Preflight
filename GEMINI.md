# GEMINI.md — Contexto para Gemini CLI

> **Fuente de verdad del proyecto:** [AGENTS.md](./AGENTS.md).
> Léelo completo antes de realizar cualquier cambio. Este archivo solo añade
> notas específicas de Gemini CLI.

## Contexto global

Todo el contexto operativo del proyecto (misión, arquitectura, reglas de
diseño, stack, convenciones, seguridad, roadmap, reglas para asistentes de IA)
está en [AGENTS.md](./AGENTS.md).

## Notas específicas de Gemini CLI

- **Modo de uso:** CLI, un operador, uso interno.
- **Extensión del proyecto:** `preflight-extension/` (se creará en Fase 1).
- **Formato de empaquetado:** Gemini CLI Extensions (manifest `gemini-extension.json`).
- **Custom commands:** archivos `.toml` en `commands/` de la extensión.
- **Skills:** archivos `SKILL.md` en `skills/` de la extensión.
- **Contexto adicional:** además de este archivo, Gemini CLI lee los `GEMINI.md`
  que encuentre en subdirectorios. Úsalos solo para contexto local por carpeta,
  nunca para reglas globales.

## Reglas rápidas

1. Lee `AGENTS.md` completo antes de tocar nada.
2. Respeta la arquitectura y las fases del roadmap.
3. No construyas fases futuras sin auditorías reales que las exijan.
4. No introduzcas secretos, tokens ni rutas de cliente en archivos versionados.

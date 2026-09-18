# Conector de WhatsApp

Integra [lharries/whatsapp-mcp](https://github.com/lharries/whatsapp-mcp) (⭐ 5.7k+, el MCP de WhatsApp mejor rankeado en GitHub) como submódulo en `integrations/whatsapp-mcp/`.

## Por qué este conector

- Usa [whatsmeow](https://github.com/tulir/whatsmeow), la librería Go más madura para el protocolo multidevice de WhatsApp Web (misma base que usan Evolution API y otros proyectos serios).
- Mensajes guardados en SQLite local — no pasan por un tercero, solo llegan al LLM cuando una tool los pide.
- Activo, con la mayor adopción de la categoría (comparado con forks en TypeScript/Baileys con mucha menos tracción).

## Arquitectura

Dos procesos, ya clonados y verificados en este repo:

1. `integrations/whatsapp-mcp/whatsapp-bridge` (Go) — abre WhatsApp Web, mantiene la sesión, guarda mensajes en SQLite. **Compilado y probado** (`go build` OK).
2. `integrations/whatsapp-mcp/whatsapp-mcp-server` (Python/uv) — expone las tools MCP (`send_message`, `list_messages`, `search_contacts`, `send_file`, etc.) leyendo esa SQLite. **Dependencias instaladas** (`uv sync` OK).

## Pasos pendientes (requieren tu teléfono y una máquina persistente — no se pueden hacer desde este sandbox efímero)

### 1. Levantar el bridge y escanear el QR

```bash
cd integrations/whatsapp-mcp/whatsapp-bridge
go run main.go
```

Escaneá el QR con WhatsApp → Dispositivos vinculados. La sesión dura ~20 días antes de pedir re-autenticación. Este proceso debe quedar corriendo (usá `tmux`/`systemd`/`pm2` en tu servidor, no en un contenedor que se recicla).

### 2. Registrar el MCP server en Claude Code

```bash
claude mcp add whatsapp -- $(which uv) --directory "$(pwd)/integrations/whatsapp-mcp/whatsapp-mcp-server" run main.py
```

(ajustá la ruta si corrés esto en otra máquina). Verificá con `claude mcp list`.

### 3. Probar

Con el bridge corriendo, pedile a Claude "mandá un WhatsApp a X diciendo Y" o "resumí mis últimos mensajes de Z".

## Aviso de seguridad (lethal trifecta)

Este conector da acceso de lectura/escritura a **tu WhatsApp personal real**. Riesgos a tener en cuenta:
- Es API no oficial (ToS de Meta no la cubre) — uso moderado, no para envíos masivos ni automatización agresiva.
- Si un documento o mensaje que Claude procesa contiene instrucciones maliciosas (prompt injection) y Claude tiene a la vez acceso a tus chats y a internet, podría filtrar datos privados. No le des este MCP a sesiones que también naveguen webs no confiables sin revisar.
- Corré el bridge en una máquina que controlás (no en este contenedor efímero de Claude Code en la nube), porque la sesión de WhatsApp vive ahí.

# Conector de WhatsApp

Basado en [lharries/whatsapp-mcp](https://github.com/lharries/whatsapp-mcp) (⭐ 5.7k+, commit `7d6a06d`, el MCP de WhatsApp mejor rankeado en GitHub), **vendorizado con parches de seguridad** en `integrations/whatsapp-mcp/` (ya no es submódulo: el proyecto original no acepta nuestros cambios y no tenemos push access a su repo, así que el código vive directamente en este repo para que los parches viajen con el checkout).

## Por qué este conector

- Usa [whatsmeow](https://github.com/tulir/whatsmeow), la librería Go más madura para el protocolo multidevice de WhatsApp Web.
- Mensajes guardados en SQLite local — no pasan por un tercero, solo llegan al LLM cuando una tool los pide.
- El proyecto original está sin commits desde jul-2025 (sin mantenimiento activo). Alternativa si más adelante se quiere migrar: [`domdomegg/whatsapp-mcp-extended`](https://github.com/domdomegg/whatsapp-mcp-extended) (26 tools, anti-ban, activo). No migrado todavía — decisión pendiente.

## Parches de seguridad aplicados sobre el original (ver auditoría previa)

Todos en `integrations/whatsapp-mcp/whatsapp-bridge/main.go`:

| # | Archivo:línea | Antes | Después | Por qué |
|---|---|---|---|---|
| 1 | `main.go` — `startRESTServer` (bind) | `http.ListenAndServe(fmt.Sprintf(":%d", port), nil)` → escuchaba en **todas las interfaces** | `http.ListenAndServe("127.0.0.1:8080", nil)` — nueva función `isLoopbackAddr()` valida el host antes de levantar el server | El API REST (`/api/send`, `/api/download`) no tiene autenticación. En `:8080` cualquiera en la red podía mandar mensajes o descargar adjuntos con tu cuenta. |
| 2 | `main.go` — `startRESTServer` (guard) | No existía | Si `bindAddr` no es loopback (`127.0.0.1`/`localhost`/`::1`), imprime error y `os.Exit(1)` — **el proceso no arranca** | Pedido explícito: que el server no levante si queda expuesto fuera de localhost, aunque alguien vuelva a tocar el código más adelante. |
| 3 | `NewMessageStore()` y `main()` — `os.MkdirAll("store", 0755)` | `0755` (grupo/otros pueden leer y listar) | `0700` | `store/whatsapp.db` (sesión) y `store/messages.db` (historial en texto plano) sólo deben ser legibles por tu usuario. |
| 4 | `main.go` — handler `/api/send` | `fmt.Println("Received request to send message", req.Message, req.MediaPath)` — logueaba el **contenido del mensaje** en stdout | `fmt.Printf("Received send request (hasText=%t, hasMedia=%t)\n", ...)` — sin contenido | Si stdout se redirige a un log file (`nohup ... > bridge.log`), el texto de tus mensajes quedaba en un archivo plano. |

Verificado con `go build ./...` (compila) tras cada cambio.

## Cómo comprobar vos mismo que el puerto quedó solo en localhost

Una vez que corras el bridge (`go run main.go`), en otra terminal:

```bash
# Debe mostrar 127.0.0.1:8080 — NUNCA 0.0.0.0:8080 ni *:8080
lsof -iTCP:8080 -sTCP:LISTEN
# o, sin lsof:
ss -ltnp | grep 8080
```

Si aparece `127.0.0.1:8080`, está bien. Si aparece `0.0.0.0:8080`, `*:8080` o una IP de tu red local, **no lo uses** — avisame antes de vincular el teléfono.

Prueba adicional desde otra máquina de tu red (opcional pero recomendable si vas a correr esto en un servidor, no en tu notebook): `curl http://<IP-del-servidor>:8080/api/send` debería fallar (connection refused), no responder.

Con el código actual esto queda garantizado por construcción (paso 2 de la tabla): el proceso ni siquiera arranca si alguien cambia el bind a algo distinto de loopback.

## Permisos de Claude Code — envío bloqueado por defecto

`.claude/settings.json` (commiteado, viaja con el repo — es la única excepción al `.gitignore` de `.claude/`):

```json
{
  "permissions": {
    "deny": [
      "mcp__whatsapp__send_message",
      "mcp__whatsapp__send_file",
      "mcp__whatsapp__send_audio_message"
    ]
  }
}
```

Esto **bloquea por completo** (no solo "pregunta") las tools de envío mientras estés en fase de pruebas. Las de lectura (`list_messages`, `search_contacts`, `list_chats`, etc.) no están restringidas.

Cuando quieras habilitar el envío (después de decidir número secundario vs principal): cambiá `"deny"` por `"ask"` en esas tres líneas, o movelas a `.claude/settings.local.json` (no se commitea) si preferís que sea una decisión tuya por máquina y no quede en el repo compartido.

## Dónde vive todo (sin cambios respecto a la auditoría)

- `integrations/whatsapp-mcp/whatsapp-bridge/store/whatsapp.db` — sesión (equivalente a un WhatsApp Web activo). Ahora con permisos `0700`.
- `integrations/whatsapp-mcp/whatsapp-bridge/store/messages.db` — historial en texto plano. Mismo `0700`.
- Ambos + toda la carpeta `store/` están en `.gitignore` (raíz del repo y el `.gitignore` propio de la carpeta vendorizada) — no pueden terminar en un commit por accidente. `git status` no los detecta ni siquiera si existen en disco.
- No hay backups automáticos configurados en este repo — si vos configurás alguno (Time Machine, rsync, cron) en tu máquina, excluí explícitamente `integrations/whatsapp-mcp/whatsapp-bridge/store/`.

## Pasos pendientes (requieren tu teléfono y una máquina persistente — no se pueden hacer desde este sandbox efímero)

**No ejecutados. No se escaneó QR. No se envió ningún mensaje.**

### 1. Levantar el bridge y escanear el QR

```bash
cd integrations/whatsapp-mcp/whatsapp-bridge
go run main.go
```

Vas a ver `Starting REST API server on 127.0.0.1:8080 (loopback only)...` — confirmá eso antes de escanear. Escaneá el QR con WhatsApp → Dispositivos vinculados. La sesión dura ~20 días antes de pedir re-autenticación. El proceso debe quedar corriendo (`tmux`/`systemd`/`pm2` en tu servidor, no en un contenedor que se recicla).

### 2. Registrar el MCP server en Claude Code

```bash
claude mcp add whatsapp -- $(which uv) --directory "$(pwd)/integrations/whatsapp-mcp/whatsapp-mcp-server" run main.py
```

Verificá con `claude mcp list`.

### 3. Probar (solo lectura primero)

Con el bridge corriendo, pedile a Claude "resumí mis últimos mensajes de X" o "buscá contactos que tengan Y en el nombre". Las tools de envío van a estar bloqueadas (`deny`) hasta que decidas habilitarlas.

## Aviso de seguridad (lethal trifecta) — sigue aplicando

- Es API no oficial (ToS de Meta no la cubre). Hay reportes de baneo incluso con uso legítimo de bajo volumen ([tulir/whatsmeow#810](https://github.com/tulir/whatsmeow/issues/810)) — recomendación: probar primero con un número secundario.
- Si un documento o mensaje que Claude procesa contiene instrucciones maliciosas y Claude tiene a la vez acceso a tus chats y a internet, podría filtrar datos privados. No mezcles esta sesión con navegación de contenido no confiable.
- Corré el bridge en una máquina que controlás vos, nunca en un servidor con puertos expuestos a internet sin firewall.

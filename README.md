# TokenSnare - Sistema de Generación y Alerta de Honeytokens

Herramienta de seguridad defensiva para detectar accesos no autorizados mediante el despliegue de honeytokens. Un honeytoken es un recurso digital trampa diseñado para activar una alarma silenciosa cuando un atacante interactúa con él.

## Descripción General

TokenSnare consta de dos componentes principales:
- **tokensnare-server**: Servidor web basado en FastAPI que gestiona el registro de tokens y recibe notificaciones de activaciones
- **tokensnare-cli**: Herramienta de línea de comandos (dockerizada) para generar honeytokens en diferentes formatos

## Características

- Generación de 6 tipos de honeytokens (PDF, Word, QR, Web, Binarios, AWS)
- Registro de honeytokens con URLs de callback únicas
- Detección y logging de activaciones con información de fecha/hora e IP de origen
- Sistema de "call home" embebido en diferentes formatos de archivo
- Solución completamente dockerizada

## Inicio Rápido

### Prerrequisitos

- Docker y Docker Compose

### Ejecutar el Servidor

```bash
# Iniciar el servidor
docker compose up -d tokensnare-server

# Ver los logs en tiempo real
docker compose logs -f tokensnare-server
```

El servidor estará disponible en `http://localhost:8000`

Documentación de la API: `http://localhost:8000/docs`

### Generar Honeytokens con la CLI

```bash
# Generar un QR
./cli/run_cli.sh --type qr --output /output/trampa.png --server http://localhost:8000

# Generar un PDF
./cli/run_cli.sh --type pdf --output /output/confidencial.pdf --server http://localhost:8000

# Generar un Word
./cli/run_cli.sh --type word --output /output/credenciales.docx --server http://localhost:8000

# Generar un binario (Linux)
./cli/run_cli.sh --type bin --output /output/update --server http://localhost:8000 --target-os linux

# Generar un binario (Windows)
./cli/run_cli.sh --type bin --output /output/update.exe --server http://localhost:8000 --target-os windows

# Generar una pagina web con tracking
./cli/run_cli.sh --type web --output /output/confidencial.html --server http://localhost:8000

# Generar un token AWS (requiere credenciales AWS configuradas)
./cli/run_cli.sh --type aws --server https://tu-servidor-publico.com
```

Los archivos generados se guardan en el directorio `./output/`

**Nota sobre AWS**: El token AWS requiere que el servidor sea accesible desde internet (ej: usando ngrok) ya que AWS EventBridge necesita enviar callbacks al servidor.

### Detener el Servidor

```bash
docker compose down
```

## Arquitectura

### tokensnare-server

Servidor web con dos endpoints principales:
- **POST /api/tokens/register**: Registra un nuevo honeytoken y devuelve una URL única de callback
- **GET /c/{token_id}**: Endpoint de callback que recibe las activaciones de honeytokens

Cuando un token es activado, el servidor registra:
- Fecha y hora de la activación
- Dirección IP de origen
- ID del token activado

### tokensnare-cli

Aplicación de línea de comandos dockerizada. Argumentos disponibles:

| Argumento | Descripción |
|-----------|-------------|
| `--type` | Tipo de token: `pdf`, `word`, `qr`, `web`, `bin`, `aws` |
| `--output` | Ruta del archivo generado (usar `/output/` para Docker). No requerido para `aws`. |
| `--server` | URL del servidor TokenSnare |
| `--source` | (opcional) Archivo existente para modificar |
| `--target-os` | (opcional) OS objetivo para binarios: `windows`, `linux`, `macos` |
| `--stealth` | (opcional) Modo sigiloso para PDFs |
| `--message` | (opcional) Mensaje descriptivo para identificar el token en los logs |

## Tipos de Honeytokens Implementados

| Tipo | Mecanismo de Call Home |
|------|------------------------|
| **PDF** | JavaScript embebido, OpenAction, AdditionalActions, links visibles e invisibles |
| **Word (.docx)** | Template externo vinculado (attachedTemplate) |
| **QR** | URL única que al escanear activa el callback |
| **Web (.html)** | Tracking pixel (img) + fetch JavaScript |
| **Binario** | Ejecutable compilado con Go que realiza HTTP GET al callback |
| **AWS** | Credenciales IAM canary que al usarse disparan CloudWatch EventBridge → POST al servidor |

## Estructura del Proyecto

```
SegInf-TokenSnare/
├── cli/
│   ├── Dockerfile
│   ├── tokensnare_cli.py
│   ├── requirements.txt
│   └── generadores/
│       ├── gen_base.py
│       ├── gen_pdf.py
│       ├── gen_word.py
│       ├── gen_qr.py
│       ├── gen_web.py
│       ├── gen_bin.py
│       └── aws/            # Generador de tokens AWS (Pulumi)
├── server/
│   ├── Dockerfile
│   ├── main.py
│   ├── models.py
│   └── requirements.txt
├── output/                  # Archivos generados
├── docker-compose.yml
└── README.md
```

## Estado del Proyecto

- [x] Servidor backend con endpoints de registro y callback
- [x] Base de datos SQLite para persistencia
- [x] Sistema de logging de activaciones
- [x] Contenerización completa con Docker
- [x] CLI dockerizada
- [x] Generador de honeytokens PDF (5 mecanismos de callback)
- [x] Generador de documentos Word (.docx)
- [x] Generador de códigos QR
- [x] Generador de páginas web con tracking
- [x] Generador de binarios ejecutables (cross-compilation)
- [x] Generador de tokens AWS (IAM canary con CloudWatch EventBridge)

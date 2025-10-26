# Sistema RAG (Generación Aumentada por Recuperación)

Este proyecto implementa un sistema RAG (Retrieval-Augmented Generation) que combina la recuperación de información con generación de texto mediante inteligencia artificial.

## Descripción

El sistema permite:
- Conectar con Google Drive para obtener documentos
- Procesar y dividir documentos en fragmentos
- Crear embeddings vectoriales de los documentos
- Almacenar los embeddings en una base de datos vectorial
- Realizar búsquedas semánticas en los documentos
- Generar respuestas utilizando un modelo de lenguaje (LLM)

## Requisitos Previos

- Python 3.8 o superior
- Cuenta de Google Cloud con API de Google Drive habilitada
- Cuenta de servicio de Google con credenciales JSON
- Clave API de OpenAI (para funcionalidad de IA)

## Instalación

1. Clonar el repositorio:
   ```bash
   git clone <url-del-repositorio>
   cd rag2
   ```

2. Crear un entorno virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate  # En Windows: venv\Scripts\activate
   ```

3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

## Configuración

1. Copiar los archivos de ejemplo:
   ```bash
   cp .env.example .env
   cp credentials.json.example credentials.json
   ```

2. Configurar las variables de entorno en el archivo `.env`:
   - `GOOGLE_DRIVE_FOLDER_ID`: ID de la carpeta de Google Drive a procesar
   - `OPENAI_API_KEY`: Clave API de OpenAI

3. Configurar las credenciales de Google en el archivo `credentials.json`:
   - Reemplazar los valores de ejemplo con los datos reales de la cuenta de servicio

## Uso

Ejecutar la aplicación principal:
```bash
python app.py
```

La aplicación realizará los siguientes pasos:
1. Conectarse a Google Drive
2. Recuperar documentos de la carpeta especificada
3. Procesar los documentos y crear embeddings
4. Almacenar los embeddings en la base de datos vectorial
5. Iniciar el modo interactivo para hacer preguntas sobre los documentos

## Estructura del Proyecto

```
rag2/
├── app.py                 # Punto de entrada principal
├── config.py              # Configuración de la aplicación
├── requirements.txt       # Dependencias del proyecto
├── .env.example          # Ejemplo de variables de entorno
├── credentials.json.example # Ejemplo de credenciales de Google
├── services/             # Módulos de servicio
│   ├── ai_service.py     # Servicio de inteligencia artificial
│   ├── document_processor.py # Procesamiento de documentos
│   ├── google_drive_service.py # Servicio de Google Drive
│   └── vector_service.py # Servicio de base de datos vectorial
└── vector_db/            # Base de datos vectorial (generada automáticamente)
```

## Funcionalidades

### Conexión con Google Drive
- Autenticación mediante cuenta de servicio
- Recuperación de documentos de una carpeta específica
- Descarga de archivos para procesamiento local

### Procesamiento de Documentos
- Soporte para archivos PDF, TXT, DOCX y Markdown
- División de documentos en fragmentos manejables
- Extracción de texto y metadatos

### Base de Datos Vectorial
- Almacenamiento de embeddings usando ChromaDB
- Búsqueda semántica de documentos relevantes
- Gestión de metadatos de documentos

### Generación de Respuestas
- Integración con modelos de lenguaje de OpenAI
- Respuestas basadas en contexto recuperado
- Diferentes estilos de respuesta (directo, con citas, conversacional)

## Modo Interactivo

Después de la inicialización, la aplicación entra en modo interactivo donde puedes:
- Hacer preguntas sobre los documentos procesados
- Cambiar estilos de respuesta
- Ver estadísticas de la base de datos
- Obtener ayuda sobre comandos disponibles

Comandos especiales:
- `salir` o `exit`: Terminar el programa
- `estilo directo`: Respuestas directas y concisas
- `estilo con_citas`: Respuestas con referencias a fuentes
- `estilo conversacional`: Respuestas amigables y naturales
- `estadisticas`: Ver estadísticas de la base de datos
- `ayuda`: Mostrar ayuda de comandos

## Seguridad

- Las credenciales y claves API se almacenan en archivos `.env` y `credentials.json` que NO se incluyen en el control de versiones
- Los archivos de ejemplo `.env.example` y `credentials.json.example` muestran el formato esperado
- Nunca commitear archivos con credenciales reales

## Contribuir

1. Crear un fork del repositorio
2. Crear una rama para la nueva funcionalidad (`git checkout -b feature/nueva-funcionalidad`)
3. Hacer commit de los cambios (`git commit -am 'Añadir nueva funcionalidad'`)
4. Hacer push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Crear un nuevo Pull Request

## Licencia

Este proyecto es para uso educativo y no tiene una licencia específica asignada.
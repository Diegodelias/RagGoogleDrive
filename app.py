#!/usr/bin/env python3
"""
Archivo principal de la aplicación para el sistema RAG (Generación Aumentada por Recuperación).
Este script demuestra la funcionalidad principal del sistema incluyendo:
- Conectar a Google Drive
- Procesar documentos
- Guardar en base de datos vectorial
- Recuperar de la base de datos vectorial
"""

import os
from services.google_drive_service import ServicioGoogleDriveCuentaServicio
from config import Config
# Nota: ai_service aún no está implementado
# from services.ai_service import AIService
from services.vector_service import ServicioVectorial
from services.document_processor import ProcesadorDocumentos
from services.ai_service import ServicioIA

def main():
    """
    Función principal para demostrar el flujo de trabajo del sistema RAG:
    1. Conectar a Google Drive
    2. Recuperar documentos
    3. Procesar documentos (dividir texto)
    4. Crear embeddings
    5. Guardar en base de datos vectorial
    6. Recuperar y usar datos de la base de datos vectorial
    """
    print("Iniciando Sistema RAG...")
    
    # Paso 1: Inicializar servicio de Google Drive
    print("Inicializando servicio de Google Drive...")
    drive_service = ServicioGoogleDriveCuentaServicio(
        archivo_cuenta_servicio=Config.GOOGLE_CREDENTIALS_FILE or 'credentials.json'
    )
    
    # Paso 2: Conectar a Google Drive
    if not drive_service.conectar():
        print("Error al conectar a Google Drive")
        return
    
    print("Conectado exitosamente a Google Drive")
    
    # Paso 3: Verificar estado de conexión
    if drive_service.esta_conectado():
        print("Estado de conexión verificado: Conectado")
    else:
        print("Estado de conexión verificado: No Conectado")
        return
    
    # Paso 4: Recuperar documentos de una carpeta específica si está configurada
    folder_id = Config.GOOGLE_DRIVE_FOLDER_ID
    
    if folder_id:
        print(f"Recuperando documentos de la carpeta ID: {folder_id}")
        archivos = drive_service.obtener_archivos(id_carpeta=folder_id)
        print(f"Encontrados {len(archivos)} archivos en la carpeta especificada")
    else:
        print("No hay ID de carpeta específica configurado. Recuperando todos los documentos de Google Drive...")
        archivos = drive_service.obtener_archivos()
        print(f"Encontrados {len(archivos)} archivos en Google Drive")
    
    # Paso 5: Procesar documentos (esto se implementaría en los servicios)
    # Aquí es donde dividiríamos el texto y crearíamos embeddings
    # Por ahora, solo imprimiremos la información del archivo
    for archivo in archivos[:5]:  # Limitar a los primeros 5 archivos
        print(f"  - {archivo.get('name', 'Desconocido')} ({archivo.get('mimeType', 'Desconocido')})")
    
    # Paso 6: Inicializar servicio vectorial
    print("Inicializando servicio de base de datos vectorial...")
    try:
        servicio_vectorial = ServicioVectorial()
        print("Servicio vectorial inicializado exitosamente")
        
        # Inicializar procesador de documentos
        procesador_docs = ProcesadorDocumentos()
        
        # Crear directorio temporal para descargas
        directorio_temp = "temp_downloads"
        os.makedirs(directorio_temp, exist_ok=True)
        
        # Guardar documentos en la base de datos vectorial
        if archivos:
            print("Procesando documentos reales de Google Drive...")
            for i, archivo in enumerate(archivos[:3]):  # Limitar a 3 archivos para prueba
                nombre_archivo = archivo.get('name', f'archivo_{i}')
                id_google_drive = archivo.get('id', '')
                
                print(f"Procesando: {nombre_archivo}")
                
                # Descargar archivo de Google Drive
                ruta_local = os.path.join(directorio_temp, nombre_archivo)
                if drive_service.descargar_archivo(id_google_drive, ruta_local):
                    # Procesar el archivo descargado
                    resultado_procesamiento = procesador_docs.procesar_archivo(ruta_local)
                    
                    if resultado_procesamiento:
                        contenido_real = resultado_procesamiento['contenido']
                        
                        metadatos = {
                            'nombre': archivo.get('name', 'Desconocido'),
                            'tipo': archivo.get('mimeType', 'Desconocido'),
                            'id_google_drive': archivo.get('id', ''),
                            'fecha_modificacion': archivo.get('modifiedTime', ''),
                            'tamaño': archivo.get('size', '0'),
                            'extension': resultado_procesamiento.get('extension', ''),
                            'tamaño_local': resultado_procesamiento.get('tamaño', 0)
                        }
                        
                        id_documento = servicio_vectorial.guardar_documento(
                            contenido=contenido_real,
                            metadatos=metadatos,
                            id_documento=f"doc_{i}_{archivo.get('id', 'unknown')}"
                        )
                        print(f"Documento real guardado con ID: {id_documento}")
                        
                        # Limpiar archivo temporal
                        try:
                            os.remove(ruta_local)
                            print(f"Archivo temporal eliminado: {ruta_local}")
                        except:
                            pass
                    else:
                        print(f"No se pudo procesar el archivo: {nombre_archivo}")
                else:
                    print(f"Error descargando archivo: {nombre_archivo}")
        
        # Paso 7: Probar búsqueda en la base de datos vectorial
        print("Probando búsqueda en la base de datos vectorial...")
        consulta_prueba = "De que trata el documento?"
        resultados = servicio_vectorial.buscar_documentos(consulta_prueba, limite=3)
        
        if resultados:
            print(f"Encontrados {len(resultados)} documentos relevantes:")
            for i, resultado in enumerate(resultados):
                print(f"  {i+1}. Distancia: {resultado.get('distancia', 0):.4f}")
                print(f"     Contenido: {resultado.get('contenido', '')[:500]}...")
        else:
            print("No se encontraron documentos relevantes")
            
        # Obtener estadísticas
        estadisticas = servicio_vectorial.obtener_estadisticas()
        print(f"Estadísticas de la base de datos: {estadisticas}")
        
        # Limpiar directorio temporal
        try:
            import shutil
            if os.path.exists(directorio_temp):
                shutil.rmtree(directorio_temp)
                print(f"Directorio temporal eliminado: {directorio_temp}")
        except Exception as e:
            print(f"Error limpiando directorio temporal: {str(e)}")
        
    except Exception as e:
        print(f"Error con el servicio vectorial: {str(e)}")
        print("Continuando sin funcionalidad de base de datos vectorial...")
    
    # Ejemplo de uso del servicio de IA (opcional)
    try:
      
        
        print("\n" + "="*50)
        print("INICIALIZANDO SERVICIO DE IA")
        print("="*50)
        
        # Inicializar servicio de IA
        servicio_ia = ServicioIA()
        
        # Validar configuración
        config_validacion = servicio_ia.validar_configuracion()
        if config_validacion["configuracion_valida"]:
            print("✓ Configuración de IA válida")
        else:
            print("✗ Errores en configuración de IA:")
            for error in config_validacion["errores"]:
                print(f"  - {error}")
        
        # Probar servicio completo si está disponible
        if 'servicio_vectorial' in locals() and servicio_vectorial.esta_conectado():
            print("\nProbando servicio completo...")
            resultados_prueba = servicio_ia.probar_servicio_completo(servicio_vectorial)
            
            if resultados_prueba["todas_las_pruebas_ok"]:
                print("🎉 Servicio de IA funcionando correctamente!")
                
                # Iniciar consultas interactivas
                print("\n" + "="*60)
                print("CONSULTAS INTERACTIVAS RAG")
                print("="*60)
                print("Ahora puedes hacer preguntas sobre tus documentos.")
                print("Comandos especiales:")
                print("  - 'salir' o 'exit': Terminar el programa")
                print("  - 'estilo directo': Cambiar a respuestas directas")
                print("  - 'estilo con_citas': Cambiar a respuestas con citas")
                print("  - 'estilo conversacional': Cambiar a respuestas conversacionales")
                print("  - 'estadisticas': Ver estadísticas de la base de datos")
                print("  - 'ayuda': Mostrar esta ayuda")
                print("="*60)
                
                estilo_actual = "conversacional"
                
                while True:
                    try:
                        consulta = input(f"\n[{estilo_actual}] ¿Qué quieres preguntar? ").strip()
                        
                        if not consulta:
                            continue
                            
                        # Comandos especiales
                        if consulta.lower() in ['salir', 'exit', 'quit']:
                            print("¡Hasta luego! 👋")
                            break
                            
                        elif consulta.lower() == 'ayuda':
                            print("\nComandos disponibles:")
                            print("  - 'salir': Terminar el programa")
                            print("  - 'estilo directo': Respuestas directas y concisas")
                            print("  - 'estilo con_citas': Respuestas con referencias a fuentes")
                            print("  - 'estilo conversacional': Respuestas amigables y naturales")
                            print("  - 'estadisticas': Ver información de la base de datos")
                            continue
                            
                        elif consulta.lower() == 'estadisticas':
                            stats = servicio_vectorial.obtener_estadisticas()
                            print(f"\n📊 Estadísticas de la Base de Datos:")
                            print(f"  - Total documentos: {stats.get('total_documentos', 0)}")
                            print(f"  - Tamaño de la base: {stats.get('tamaño_base_datos', 'N/A')}")
                            print(f"  - Modelo de embeddings: {stats.get('modelo_embeddings', 'N/A')}")
                            continue
                            
                        elif consulta.lower().startswith('estilo '):
                            nuevo_estilo = consulta.lower().replace('estilo ', '')
                            if nuevo_estilo in ['directo', 'con_citas', 'conversacional']:
                                estilo_actual = nuevo_estilo
                                print(f"✓ Estilo cambiado a: {estilo_actual}")
                            else:
                                print("❌ Estilos disponibles: directo, con_citas, conversacional")
                            continue
                        
                        # Procesar consulta RAG
                        print(f"\n🔍 Procesando consulta...")
                        resultado = servicio_ia.consulta_completa_rag(
                            consulta=consulta,
                            servicio_vectorial=servicio_vectorial,
                            estilo_respuesta=estilo_actual,
                            max_documentos=5
                        )
                        
                        # Mostrar resultado
                        if "error" in resultado:
                            print(f"\n❌ Error: {resultado.get('mensaje', 'Error desconocido')}")
                            if resultado.get('sugerencia'):
                                print(f"💡 Sugerencia: {resultado['sugerencia']}")
                        else:
                            print(f"\n🤖 Respuesta ({estilo_actual}):")
                            print("-" * 50)
                            print(resultado['respuesta'])
                            print("-" * 50)
                            
                            # Mostrar información adicional
                            if resultado.get('documentos_utilizados', 0) > 0:
                                print(f"\n📚 Basado en {resultado['documentos_utilizados']} de {resultado.get('total_documentos', 0)} documentos encontrados")
                                
                                # Mostrar fuentes si hay documentos usados
                                if resultado.get('documentos_usados'):
                                    print("\n📖 Fuentes consultadas:")
                                    for i, doc in enumerate(resultado['documentos_usados'][:3], 1):
                                        nombre = doc.get('metadatos', {}).get('nombre', f'Documento {i}')
                                        print(f"  {i}. {nombre}")
                    
                    except KeyboardInterrupt:
                        print("\n\n¡Hasta luego! 👋")
                        break
                    except Exception as e:
                        print(f"\n❌ Error procesando consulta: {str(e)}")
                        print("Intenta reformular tu pregunta o escribe 'ayuda' para más opciones.")
                
            else:
                print("⚠ Algunas pruebas del servicio de IA fallaron")
                for error in resultados_prueba["errores"]:
                    print(f"  - {error}")
                print("No se puede iniciar el modo interactivo.")
        else:
            print("⚠ No se puede probar el servicio de IA (base de datos vectorial no disponible)")
    
    except ImportError as e:
        print(f"⚠ No se pudo importar el servicio de IA: {e}")
        print("Asegúrate de tener configurada la variable OPENAI_API_KEY en tu archivo .env")
    except Exception as e:
        print(f"⚠ Error inicializando servicio de IA: {e}")
    
    print("\n" + "="*50)
    print("Flujo de trabajo del Sistema RAG completado")
    print("="*50)


if __name__ == "__main__":
    # Instrucciones para configurar variables de entorno
    if not os.getenv('GOOGLE_DRIVE_FOLDER_ID'):
        print("Nota: Para especificar una carpeta de Google Drive, configure la variable de entorno GOOGLE_DRIVE_FOLDER_ID")
        print("Puede crear un archivo .env con: GOOGLE_DRIVE_FOLDER_ID=su_id_de_carpeta_aqui")
    
    main()
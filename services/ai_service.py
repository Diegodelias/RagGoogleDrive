import os
from typing import List, Dict, Optional, Any
from openai import OpenAI
from config import Config


class ServicioIA:
    """
    Servicio de IA para procesar consultas usando OpenAI.
    Integra con el sistema RAG para generar respuestas basadas en documentos.
    """
    
    def __init__(self, api_key: Optional[str] = None, modelo: Optional[str] = None, 
                 temperatura: Optional[float] = None):
        """
        Inicializar el servicio de IA.
        
        Args:
            api_key (str, optional): Clave API de OpenAI. Si es None, usa la del config.
            modelo (str, optional): Modelo a usar. Si es None, usa el del config.
            temperatura (float, optional): Temperatura para la generación. Si es None, usa la del config.
        """
        # Usar valores del config si no se proporcionan
        self.api_key = api_key or Config.OPENAI_API_KEY
        self.modelo = modelo or Config.AI_MODEL
        self.temperatura = temperatura or Config.TEMPERATURE
        
        # Verificar que tenemos la API key
        if not self.api_key:
            raise ValueError("API key de OpenAI no encontrada. Configura OPENAI_API_KEY en el archivo .env")
        
        # Inicializar cliente de OpenAI
        self.cliente = OpenAI(api_key=self.api_key)
        
        print(f"Servicio de IA inicializado con modelo: {self.modelo}")
    
    def esta_conectado(self) -> bool:
        """
        Verificar si el servicio está conectado a OpenAI.
        
        Returns:
            bool: True si está conectado, False en caso contrario
        """
        try:
            # Hacer una llamada simple para verificar la conexión
            response = self.cliente.models.list()
            return True
        except Exception as e:
            print(f"Error verificando conexión a OpenAI: {str(e)}")
            return False
    
    def procesar_consulta_rag(self, consulta: str, documentos: List[Dict[str, Any]], 
                            estilo_respuesta: str = "conversacional", 
                            max_documentos: int = 5) -> Dict[str, Any]:
        """
        Procesar una consulta usando RAG (Retrieval-Augmented Generation).
        
        Args:
            consulta (str): La consulta del usuario
            documentos (List[Dict]): Lista de documentos relevantes encontrados
            estilo_respuesta (str): Estilo de respuesta ("directo", "con_citas", "conversacional")
            max_documentos (int): Máximo número de documentos a usar como contexto
            
        Returns:
            Dict[str, Any]: Respuesta con texto, metadatos y estadísticas
        """
        # Verificar si hay documentos relevantes
        if not documentos or len(documentos) == 0:
            return {
                "respuesta": "No se encontró información relevante en los documentos disponibles para responder tu consulta.",
                "sugerencia": "Por favor, intenta reformular tu pregunta o usar términos diferentes.",
                "documentos_usados": [],
                "estilo": estilo_respuesta,
                "error": "sin_documentos"
            }
        
        # Limitar documentos a los más relevantes
        documentos_limitados = documentos[:max_documentos]
        
        # Formatear contexto según el estilo
        contexto = self._formatear_contexto(documentos_limitados, estilo_respuesta)
        
        # Generar respuesta
        respuesta = self._generar_respuesta(consulta, contexto, estilo_respuesta)
        
        return {
            "respuesta": respuesta,
            "documentos_usados": documentos_limitados,
            "estilo": estilo_respuesta,
            "total_documentos": len(documentos),
            "documentos_utilizados": len(documentos_limitados)
        }
    
    def _formatear_contexto(self, documentos: List[Dict[str, Any]], estilo: str) -> str:
        """
        Formatear documentos como contexto para la IA.
        
        Args:
            documentos (List[Dict]): Lista de documentos
            estilo (str): Estilo de formateo
            
        Returns:
            str: Contexto formateado
        """
        if estilo == "directo":
            # Solo el contenido, sin metadatos
            contexto = "\n\n".join([doc.get('contenido', '') for doc in documentos])
            
        elif estilo == "con_citas":
            # Con información de fuente
            contexto_parts = []
            for i, doc in enumerate(documentos, 1):
                nombre = doc.get('metadatos', {}).get('nombre', f'Documento {i}')
                contenido = doc.get('contenido', '')
                contexto_parts.append(f"[Fuente {i}: {nombre}]\n{contenido}")
            contexto = "\n\n".join(contexto_parts)
            
        else:  # conversacional
            # Formato conversacional con metadatos
            contexto_parts = []
            for i, doc in enumerate(documentos, 1):
                metadatos = doc.get('metadatos', {})
                nombre = metadatos.get('nombre', f'Documento {i}')
                tipo = metadatos.get('tipo', 'Desconocido')
                contenido = doc.get('contenido', '')
                
                contexto_parts.append(
                    f"Documento {i}: {nombre} ({tipo})\n"
                    f"Contenido: {contenido}"
                )
            contexto = "\n\n".join(contexto_parts)
        
        return contexto
    
    def _generar_respuesta(self, consulta: str, contexto: str, estilo: str) -> str:
        """
        Generar respuesta usando OpenAI.
        
        Args:
            consulta (str): Consulta del usuario
            contexto (str): Contexto formateado
            estilo (str): Estilo de respuesta
            
        Returns:
            str: Respuesta generada
        """
        # Construir prompt según el estilo
        if estilo == "directo":
            prompt = f"""Basándote únicamente en la siguiente información, responde la consulta de manera directa y concisa:

INFORMACIÓN:
{contexto}

CONSULTA: {consulta}

RESPUESTA:"""
            
        elif estilo == "con_citas":
            prompt = f"""Basándote en la información proporcionada, responde la consulta citando las fuentes cuando sea apropiado:

INFORMACIÓN:
{contexto}

CONSULTA: {consulta}

Responde de manera clara y cita las fuentes usando [Fuente X] cuando hagas referencia a información específica.

RESPUESTA:"""
            
        else:  # conversacional
            prompt = f"""Eres un asistente útil que responde preguntas basándose en documentos proporcionados. 
Responde de manera conversacional y amigable, pero siempre basándote en la información disponible.

DOCUMENTOS DISPONIBLES:
{contexto}

PREGUNTA DEL USUARIO: {consulta}

Responde de manera natural y útil, mencionando los documentos cuando sea relevante.

RESPUESTA:"""
        
        try:
            response = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Eres un asistente útil que responde preguntas basándose en documentos proporcionados."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperatura,
                max_tokens=1000
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            return f"Error generando respuesta: {str(e)}"
    
    def generar_resumen(self, texto: str, longitud: str = "medio") -> str:
        """
        Generar un resumen del texto proporcionado.
        
        Args:
            texto (str): Texto a resumir
            longitud (str): Longitud del resumen ("corto", "medio", "largo")
            
        Returns:
            str: Resumen generado
        """
        # Definir instrucciones según la longitud
        instrucciones_longitud = {
            "corto": "en 1-2 oraciones",
            "medio": "en un párrafo conciso",
            "largo": "en 2-3 párrafos detallados"
        }
        
        instruccion = instrucciones_longitud.get(longitud, "en un párrafo conciso")
        
        prompt = f"""Genera un resumen {instruccion} del siguiente texto, capturando los puntos más importantes:

TEXTO:
{texto}

RESUMEN:"""
        
        try:
            response = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Eres un experto en crear resúmenes claros y concisos."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # Temperatura más baja para resúmenes más consistentes
                max_tokens=500
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            return f"Error generando resumen: {str(e)}"
    
    def extraer_palabras_clave(self, texto: str, max_palabras: int = 10) -> List[Dict[str, Any]]:
        """
        Extraer palabras clave semánticas del texto usando IA.
        
        Args:
            texto (str): Texto del cual extraer palabras clave
            max_palabras (int): Número máximo de palabras clave a extraer
            
        Returns:
            List[Dict[str, Any]]: Lista de palabras clave con importancia
        """
        prompt = f"""Extrae las {max_palabras} palabras clave más importantes del siguiente texto.
Para cada palabra clave, proporciona:
1. La palabra clave
2. Su importancia (1-10, donde 10 es muy importante)
3. Una breve explicación de por qué es relevante

Formato de respuesta: palabra_clave|importancia|explicación

TEXTO:
{texto}

PALABRAS CLAVE:"""
        
        try:
            response = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Eres un experto en análisis de texto y extracción de palabras clave semánticas."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=300
            )
            
            # Procesar la respuesta
            respuesta = response.choices[0].message.content.strip()
            palabras_clave = []
            
            for linea in respuesta.split('\n'):
                if '|' in linea:
                    partes = linea.split('|')
                    if len(partes) >= 3:
                        try:
                            palabras_clave.append({
                                'palabra': partes[0].strip(),
                                'importancia': int(partes[1].strip()),
                                'explicacion': partes[2].strip()
                            })
                        except ValueError:
                            continue
            
            return palabras_clave
            
        except Exception as e:
            return [{"error": f"Error extrayendo palabras clave: {str(e)}"}]
    
    def validar_consulta(self, consulta: str) -> Dict[str, Any]:
        """
        Validar y mejorar una consulta del usuario.
        
        Args:
            consulta (str): Consulta a validar
            
        Returns:
            Dict[str, Any]: Resultado de la validación con sugerencias
        """
        # Verificaciones básicas
        consulta_limpia = consulta.strip()
        
        if not consulta_limpia:
            return {
                "valida": False,
                "error": "consulta_vacia",
                "mensaje": "La consulta no puede estar vacía.",
                "sugerencia": "Por favor, escribe una pregunta o consulta específica."
            }
        
        if len(consulta_limpia) < 3:
            return {
                "valida": False,
                "error": "consulta_muy_corta",
                "mensaje": "La consulta es muy corta.",
                "sugerencia": "Intenta hacer una pregunta más específica y detallada."
            }
        
        # Usar IA para mejorar la consulta
        prompt = f"""Analiza la siguiente consulta del usuario y proporciona:
1. Si la consulta es clara y específica (SÍ/NO)
2. Una versión mejorada de la consulta (si es necesario)
3. Sinónimos o términos relacionados que podrían ayudar
4. Sugerencias para hacer la consulta más efectiva

CONSULTA: {consulta_limpia}

ANÁLISIS:"""
        
        try:
            response = self.cliente.chat.completions.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Eres un experto en análisis de consultas y optimización de búsquedas."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=400
            )
            
            analisis = response.choices[0].message.content.strip()
            
            # Determinar si la consulta es clara
            es_clara = "SÍ" in analisis.upper() or "SI" in analisis.upper()
            
            return {
                "valida": True,
                "consulta_original": consulta_limpia,
                "es_clara": es_clara,
                "analisis": analisis,
                "sugerencias": self._extraer_sugerencias(analisis)
            }
            
        except Exception as e:
            return {
                "valida": True,
                "consulta_original": consulta_limpia,
                "error_analisis": f"Error analizando consulta: {str(e)}"
            }
    
    def _extraer_sugerencias(self, analisis: str) -> List[str]:
        """
        Extraer sugerencias del análisis de IA.
        
        Args:
            analisis (str): Análisis de la consulta
            
        Returns:
            List[str]: Lista de sugerencias
        """
        sugerencias = []
        lineas = analisis.split('\n')
        
        for linea in lineas:
            linea = linea.strip()
            if any(palabra in linea.lower() for palabra in ['sugerencia', 'recomendación', 'mejora']):
                sugerencias.append(linea)
        
        return sugerencias
    
    def obtener_estadisticas_uso(self) -> Dict[str, Any]:
        """
        Obtener estadísticas de uso del servicio de IA.
        
        Returns:
            Dict[str, Any]: Estadísticas de uso
        """
        return {
            "modelo_actual": self.modelo,
            "temperatura": self.temperatura,
            "conectado": self.esta_conectado(),
            "timestamp": "2024-01-01T00:00:00Z",  # Placeholder - implementar tracking real
            "total_consultas": 0,  # Placeholder - implementar contador
            "consultas_exitosas": 0,  # Placeholder - implementar contador
            "consultas_fallidas": 0  # Placeholder - implementar contador
        }
    
    def consulta_completa_rag(self, consulta: str, servicio_vectorial, 
                             estilo_respuesta: str = "conversacional",
                             max_documentos: int = 5) -> Dict[str, Any]:
        """
        Realizar una consulta completa RAG: buscar documentos y generar respuesta.
        
        Args:
            consulta (str): Consulta del usuario
            servicio_vectorial: Instancia del servicio vectorial para buscar documentos
            estilo_respuesta (str): Estilo de respuesta ("directo", "con_citas", "conversacional")
            max_documentos (int): Máximo número de documentos a usar
            
        Returns:
            Dict[str, Any]: Respuesta completa del sistema RAG
        """
        try:
            # Validar consulta
            validacion = self.validar_consulta(consulta)
            if not validacion.get("valida", True):
                return {
                    "error": "consulta_invalida",
                    "mensaje": validacion.get("mensaje", "Consulta inválida"),
                    "sugerencia": validacion.get("sugerencia", "Intenta reformular tu pregunta")
                }
            
            # Buscar documentos relevantes
            print(f"Buscando documentos para: {consulta}")
            documentos_encontrados = servicio_vectorial.buscar_documentos(
                consulta=consulta,
                limite=max_documentos
            )
            
            if not documentos_encontrados:
                return {
                    "error": "sin_documentos",
                    "mensaje": "No se encontraron documentos relevantes para tu consulta.",
                    "sugerencia": "Intenta usar términos diferentes o más específicos.",
                    "consulta_original": consulta
                }
            
            # Procesar consulta RAG
            resultado_rag = self.procesar_consulta_rag(
                consulta=consulta,
                documentos=documentos_encontrados,
                estilo_respuesta=estilo_respuesta,
                max_documentos=max_documentos
            )
            
            # Agregar metadatos adicionales
            resultado_rag.update({
                "consulta_original": consulta,
                "timestamp": "2024-01-01T00:00:00Z",  # Placeholder
                "modelo_usado": self.modelo,
                "estilo_respuesta": estilo_respuesta
            })
            
            print(f"Consulta RAG completada exitosamente")
            return resultado_rag
            
        except Exception as e:
            error_msg = f"Error en consulta RAG: {str(e)}"
            print(error_msg)  # Log del error
            
            return {
                "error": "error_sistema",
                "mensaje": "Ocurrió un error interno al procesar tu consulta.",
                "sugerencia": "Por favor, intenta nuevamente en unos momentos.",
                "consulta_original": consulta,
                "error_tecnico": str(e)  # Para debugging
            }
    
    def probar_servicio_completo(self, servicio_vectorial) -> Dict[str, Any]:
        """
        Probar el servicio completo con datos de ejemplo.
        
        Args:
            servicio_vectorial: Instancia del servicio vectorial
            
        Returns:
            Dict[str, Any]: Resultado de las pruebas
        """
        resultados_pruebas = {
            "conectividad_openai": False,
            "conectividad_vectorial": False,
            "prueba_rag_completa": False,
            "errores": [],
            "detalles": {}
        }
        
        try:
            # Prueba 1: Conectividad OpenAI
            print("Probando conectividad con OpenAI...")
            if self.esta_conectado():
                resultados_pruebas["conectividad_openai"] = True
                print("✓ Conectividad OpenAI: OK")
            else:
                resultados_pruebas["errores"].append("No se pudo conectar con OpenAI")
                print("✗ Conectividad OpenAI: FALLO")
            
            # Prueba 2: Conectividad Vectorial
            print("Probando conectividad con base de datos vectorial...")
            if servicio_vectorial.esta_conectado():
                resultados_pruebas["conectividad_vectorial"] = True
                print("✓ Conectividad Vectorial: OK")
            else:
                resultados_pruebas["errores"].append("No se pudo conectar con la base de datos vectorial")
                print("✗ Conectividad Vectorial: FALLO")
            
            # Prueba 3: RAG Completo (solo si ambas conexiones funcionan)
            if resultados_pruebas["conectividad_openai"] and resultados_pruebas["conectividad_vectorial"]:
                print("Probando flujo RAG completo...")
                
                # Obtener estadísticas de la base de datos
                stats = servicio_vectorial.obtener_estadisticas()
                resultados_pruebas["detalles"]["documentos_en_bd"] = stats.get("total_documentos", 0)
                
                if stats.get("total_documentos", 0) > 0:
                    # Hacer una consulta de prueba
                    consulta_prueba = "¿Qué información hay disponible?"
                    resultado_prueba = self.consulta_completa_rag(
                        consulta=consulta_prueba,
                        servicio_vectorial=servicio_vectorial,
                        estilo_respuesta="conversacional",
                        max_documentos=3
                    )
                    
                    if "error" not in resultado_prueba:
                        resultados_pruebas["prueba_rag_completa"] = True
                        resultados_pruebas["detalles"]["consulta_prueba"] = consulta_prueba
                        resultados_pruebas["detalles"]["respuesta_prueba"] = resultado_prueba.get("respuesta", "")[:200] + "..."
                        print("✓ Prueba RAG completa: OK")
                    else:
                        resultados_pruebas["errores"].append(f"Error en prueba RAG: {resultado_prueba.get('error', 'Desconocido')}")
                        print("✗ Prueba RAG completa: FALLO")
                else:
                    resultados_pruebas["errores"].append("No hay documentos en la base de datos vectorial para probar")
                    print("⚠ No hay documentos para probar RAG")
            
            # Resumen final
            todas_las_pruebas_ok = all([
                resultados_pruebas["conectividad_openai"],
                resultados_pruebas["conectividad_vectorial"],
                resultados_pruebas["prueba_rag_completa"]
            ])
            
            resultados_pruebas["todas_las_pruebas_ok"] = todas_las_pruebas_ok
            
            if todas_las_pruebas_ok:
                print("🎉 Todas las pruebas pasaron exitosamente!")
            else:
                print(f"⚠ Algunas pruebas fallaron. Errores: {len(resultados_pruebas['errores'])}")
            
            return resultados_pruebas
            
        except Exception as e:
            error_msg = f"Error durante las pruebas: {str(e)}"
            print(error_msg)
            resultados_pruebas["errores"].append(error_msg)
            return resultados_pruebas
    
    def validar_configuracion(self) -> Dict[str, Any]:
        """
        Validar que la configuración del servicio esté completa.
        
        Returns:
            Dict[str, Any]: Estado de la configuración
        """
        configuracion = {
            "api_key_presente": bool(self.api_key),
            "modelo_configurado": bool(self.modelo),
            "temperatura_configurada": self.temperatura is not None,
            "cliente_inicializado": self.cliente is not None,
            "errores": [],
            "advertencias": []
        }
        
        # Verificaciones
        if not configuracion["api_key_presente"]:
            configuracion["errores"].append("API key de OpenAI no configurada")
        
        if not configuracion["modelo_configurado"]:
            configuracion["errores"].append("Modelo de IA no configurado")
        
        if not configuracion["cliente_inicializado"]:
            configuracion["errores"].append("Cliente de OpenAI no inicializado")
        
        if self.temperatura < 0 or self.temperatura > 2:
            configuracion["advertencias"].append("Temperatura fuera del rango recomendado (0-2)")
        
        configuracion["configuracion_valida"] = len(configuracion["errores"]) == 0
        
        return configuracion
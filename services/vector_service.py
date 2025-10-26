import os
import json
from typing import List, Dict, Optional, Any
from pathlib import Path
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document


class ServicioVectorial:
    """
    Servicio para manejar la base de datos vectorial usando ChromaDB.
    Proporciona funcionalidades para guardar, buscar y recuperar documentos
    usando embeddings vectoriales.
    """
    
    def __init__(self, ruta_base_datos: str = "vector_db", modelo_embedding: str = "all-MiniLM-L6-v2"):
        """
        Inicializar el servicio de base de datos vectorial.
        
        Args:
            ruta_base_datos (str): Ruta donde se almacenará la base de datos ChromaDB
            modelo_embedding (str): Nombre del modelo de embeddings a usar
        """
        self.ruta_base_datos = ruta_base_datos
        self.modelo_embedding = modelo_embedding
        self.cliente_chroma = None
        self.coleccion = None
        self.modelo_embeddings = None
        self.divisor_texto = None
        
        # Inicializar componentes
        self._inicializar_chromadb()
        self._cargar_modelo_embeddings()
        self._configurar_divisor_texto()
    
    def _inicializar_chromadb(self):
        """Inicializar la conexión con ChromaDB."""
        try:
            # Crear directorio si no existe
            os.makedirs(self.ruta_base_datos, exist_ok=True)
            
            # Configurar ChromaDB
            self.cliente_chroma = chromadb.PersistentClient(
                path=self.ruta_base_datos,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Obtener o crear colección
            self.coleccion = self.cliente_chroma.get_or_create_collection(
                name="documentos_rag",
                metadata={"description": "Colección de documentos para RAG"}
            )
            
            print(f"Base de datos vectorial inicializada en: {self.ruta_base_datos}")
            
        except Exception as e:
            print(f"Error inicializando ChromaDB: {str(e)}")
            raise
    
    def _cargar_modelo_embeddings(self):
        """Cargar el modelo de embeddings."""
        try:
            print(f"Cargando modelo de embeddings: {self.modelo_embedding}")
            self.modelo_embeddings = SentenceTransformer(self.modelo_embedding)
            print("Modelo de embeddings cargado exitosamente")
            
        except Exception as e:
            print(f"Error cargando modelo de embeddings: {str(e)}")
            raise
    
    def _configurar_divisor_texto(self):
        """Configurar el divisor de texto para fragmentar documentos."""
        self.divisor_texto = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        print("Divisor de texto configurado")
    
    def esta_conectado(self) -> bool:
        """
        Verificar si el servicio está conectado a la base de datos vectorial.
        
        Returns:
            bool: True si está conectado, False en caso contrario
        """
        return self.cliente_chroma is not None and self.coleccion is not None
    
    def guardar_documento(self, contenido: str, metadatos: Dict[str, Any], 
                         id_documento: Optional[str] = None) -> str:
        """
        Guardar un documento en la base de datos vectorial.
        
        Args:
            contenido (str): Contenido del documento a guardar
            metadatos (Dict): Metadatos del documento (nombre, tipo, etc.)
            id_documento (str, optional): ID personalizado para el documento
            
        Returns:
            str: ID del documento guardado
        """
        if not self.esta_conectado():
            raise Exception("Servicio vectorial no está conectado")
        
        try:
            # Dividir el contenido en fragmentos
            fragmentos = self.divisor_texto.split_text(contenido)
            
            if not fragmentos:
                print("Advertencia: No se pudieron crear fragmentos del documento")
                return None
            
            # Generar ID único si no se proporciona
            if not id_documento:
                id_documento = f"doc_{len(fragmentos)}_{hash(contenido) % 10000}"
            
            # Preparar datos para ChromaDB
            ids_fragmentos = []
            textos_fragmentos = []
            metadatos_fragmentos = []
            
            for i, fragmento in enumerate(fragmentos):
                fragmento_id = f"{id_documento}_chunk_{i}"
                ids_fragmentos.append(fragmento_id)
                textos_fragmentos.append(fragmento)
                
                # Metadatos del fragmento
                metadatos_fragmento = metadatos.copy()
                metadatos_fragmento.update({
                    "fragmento_numero": i,
                    "total_fragmentos": len(fragmentos),
                    "id_documento": id_documento
                })
                metadatos_fragmentos.append(metadatos_fragmento)
            
            # Generar embeddings
            print(f"Generando embeddings para {len(fragmentos)} fragmentos...")
            embeddings = self.modelo_embeddings.encode(textos_fragmentos).tolist()
            
            # Guardar en ChromaDB
            self.coleccion.add(
                ids=ids_fragmentos,
                documents=textos_fragmentos,
                metadatas=metadatos_fragmentos,
                embeddings=embeddings
            )
            
            print(f"Documento guardado exitosamente: {id_documento} ({len(fragmentos)} fragmentos)")
            return id_documento
            
        except Exception as e:
            print(f"Error guardando documento: {str(e)}")
            raise
    
    def guardar_documentos_lote(self, documentos: List[Dict[str, Any]]) -> List[str]:
        """
        Guardar múltiples documentos en lote.
        
        Args:
            documentos (List[Dict]): Lista de documentos con 'contenido', 'metadatos' e 'id'
            
        Returns:
            List[str]: Lista de IDs de documentos guardados
        """
        ids_guardados = []
        
        for i, documento in enumerate(documentos):
            try:
                id_doc = self.guardar_documento(
                    contenido=documento.get('contenido', ''),
                    metadatos=documento.get('metadatos', {}),
                    id_documento=documento.get('id', f"doc_lote_{i}")
                )
                ids_guardados.append(id_doc)
                
            except Exception as e:
                print(f"Error guardando documento {i}: {str(e)}")
                continue
        
        print(f"Guardados {len(ids_guardados)} de {len(documentos)} documentos")
        return ids_guardados
    
    def buscar_documentos(self, consulta: str, limite: int = 5, 
                         filtros_metadatos: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Buscar documentos similares a una consulta.
        
        Args:
            consulta (str): Texto de búsqueda
            limite (int): Número máximo de resultados
            filtros_metadatos (Dict, optional): Filtros para metadatos
            
        Returns:
            List[Dict]: Lista de documentos encontrados con metadatos
        """
        if not self.esta_conectado():
            raise Exception("Servicio vectorial no está conectado")
        
        try:
            # Generar embedding de la consulta
            embedding_consulta = self.modelo_embeddings.encode([consulta]).tolist()[0]
            
            # Realizar búsqueda
            resultados = self.coleccion.query(
                query_embeddings=[embedding_consulta],
                n_results=limite,
                where=filtros_metadatos
            )
            
            # Formatear resultados
            documentos_encontrados = []
            
            if resultados['documents'] and resultados['documents'][0]:
                for i, documento in enumerate(resultados['documents'][0]):
                    doc_info = {
                        'contenido': documento,
                        'metadatos': resultados['metadatas'][0][i] if resultados['metadatas'] else {},
                        'distancia': resultados['distances'][0][i] if resultados['distances'] else 0.0,
                        'id': resultados['ids'][0][i] if resultados['ids'] else f"resultado_{i}"
                    }
                    documentos_encontrados.append(doc_info)
            
            print(f"Encontrados {len(documentos_encontrados)} documentos para la consulta")
            return documentos_encontrados
            
        except Exception as e:
            print(f"Error buscando documentos: {str(e)}")
            return []
    
    def obtener_documento_por_id(self, id_documento: str) -> Optional[Dict[str, Any]]:
        """
        Obtener un documento específico por su ID.
        
        Args:
            id_documento (str): ID del documento a buscar
            
        Returns:
            Dict o None: Documento encontrado o None si no existe
        """
        if not self.esta_conectado():
            raise Exception("Servicio vectorial no está conectado")
        
        try:
            # Buscar por ID
            resultados = self.coleccion.get(
                ids=[id_documento],
                include=['documents', 'metadatas']
            )
            
            if resultados['documents'] and resultados['documents'][0]:
                return {
                    'contenido': resultados['documents'][0][0],
                    'metadatos': resultados['metadatas'][0][0] if resultados['metadatas'] else {},
                    'id': id_documento
                }
            
            return None
            
        except Exception as e:
            print(f"Error obteniendo documento por ID: {str(e)}")
            return None
    
    def obtener_estadisticas(self) -> Dict[str, Any]:
        """
        Obtener estadísticas de la base de datos vectorial.
        
        Returns:
            Dict: Estadísticas de la colección
        """
        if not self.esta_conectado():
            raise Exception("Servicio vectorial no está conectado")
        
        try:
            # Obtener conteo de documentos
            conteo = self.coleccion.count()
            
            # Obtener metadatos de la colección
            info_coleccion = self.coleccion.get(limit=1, include=['metadatas'])
            
            estadisticas = {
                'total_documentos': conteo,
                'nombre_coleccion': self.coleccion.name,
                'ruta_base_datos': self.ruta_base_datos,
                'modelo_embedding': self.modelo_embedding
            }
            
            return estadisticas
            
        except Exception as e:
            print(f"Error obteniendo estadísticas: {str(e)}")
            return {}
    
    def eliminar_documento(self, id_documento: str) -> bool:
        """
        Eliminar un documento de la base de datos vectorial.
        
        Args:
            id_documento (str): ID del documento a eliminar
            
        Returns:
            bool: True si se eliminó exitosamente, False en caso contrario
        """
        if not self.esta_conectado():
            raise Exception("Servicio vectorial no está conectado")
        
        try:
            # Buscar todos los fragmentos del documento
            resultados = self.coleccion.get(
                where={"id_documento": id_documento},
                include=['ids']
            )
            
            if resultados['ids']:
                # Eliminar todos los fragmentos
                self.coleccion.delete(ids=resultados['ids'])
                print(f"Documento eliminado exitosamente: {id_documento}")
                return True
            else:
                print(f"Documento no encontrado: {id_documento}")
                return False
                
        except Exception as e:
            print(f"Error eliminando documento: {str(e)}")
            return False
    
    def limpiar_base_datos(self) -> bool:
        """
        Limpiar toda la base de datos vectorial.
        
        Returns:
            bool: True si se limpió exitosamente, False en caso contrario
        """
        if not self.esta_conectado():
            raise Exception("Servicio vectorial no está conectado")
        
        try:
            # Eliminar toda la colección
            self.cliente_chroma.delete_collection(self.coleccion.name)
            
            # Recrear la colección
            self.coleccion = self.cliente_chroma.create_collection(
                name="documentos_rag",
                metadata={"description": "Colección de documentos para RAG"}
            )
            
            print("Base de datos vectorial limpiada exitosamente")
            return True
            
        except Exception as e:
            print(f"Error limpiando base de datos: {str(e)}")
            return False

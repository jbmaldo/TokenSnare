import io
import json

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from PyPDF2 import PdfReader, PdfWriter
from PyPDF2.generic import DictionaryObject, NameObject, TextStringObject

from .gen_base import BaseGenerator

class PDFGenerator(BaseGenerator):
    
    def __init__(self, output_path, callback_url, source_pdf=None, stealth=False):
        super().__init__(output_path, callback_url)
        self.source_pdf = source_pdf
        self.stealth = stealth
        
    def generate(self):
        if self.source_pdf:
            self._generadorPDF_existente()
        else:
            self._generadorPDF_nuevo()
    # Crea en memoria el PDF de la página token. Devuelve los bytes.
    def _crear_pagina_token(self, callback_url):
        
        width, height = letter # Medidas de página por defecto de ReportLab

        packet = io.BytesIO()
        c = canvas.Canvas(packet, pagesize=(width, height))
        
        
        self.decorarCanvas(width, height, c)

        # Mecanismos
        self.agregarAnotacionInvisible(width, height, callback_url, c) 
        self.agregarTextoVisible(width, callback_url, c)
        
        c.showPage()
        c.save()
        packet.seek(0)
        return packet.read()

    def _generadorPDF_nuevo(self):

        callback = self.callback_url
        callbackAlertar = callback.replace("/c/", "/alertar/")
        token_bytes = self._crear_pagina_token(callbackAlertar)

        try:
            # Creamos el PDF final leyendo el generado con Canvas
            tokenReader = PdfReader(io.BytesIO(token_bytes))
            writer = PdfWriter()
            for p in tokenReader.pages:
                writer.add_page(p)

            writer.add_js(self.payloadJs(callback)) #Propia de PyPDF2

            if not self.stealth:
                self.agregar_OA_y_AA(writer, callback, agregarAAEnPagina=True)

            # Escribir el PDF final
            with open(self.output_path, "wb") as fileOut:
                writer.write(fileOut)
                
        except Exception as e:
            print(f"[WARN] No se pudo procesar PDF para inyección: {e}")

    def _generadorPDF_existente(self):
        
        callback = self.callback_url
        callbackAlertar = callback.replace("/c/", "/alertar/")
        token_bytes = self._crear_pagina_token(callbackAlertar)
        
        try:
            tokenReader = PdfReader(io.BytesIO(token_bytes))
            reader = PdfReader(self.source_pdf)
            writer = PdfWriter()

            # Añadir la página token al inicio
            for p in tokenReader.pages:
                writer.add_page(p)

            # Añadir todas las páginas originales
            for page in reader.pages:
                writer.add_page(page)
                
            writer.add_js(self.payloadJs(callback))
        
            if not self.stealth:
                self.agregar_OA_y_AA(writer, callback, agregarAAEnPagina=True)
            
            # Escribir resultado final
            with open(self.output_path, "wb") as fout:
                writer.write(fout)
                
        except Exception as e:
            print(f"[WARN] No se pudo procesar PDF para inyección: {e}")
    
    def agregarTextoVisible(self, width, callback_url, c):
        text_y_pos = 100
        c.setFont("Helvetica-Bold", 12)
        c.setFillColorRGB(0.1, 0.1, 0.1)
        visible_text_call = "Haga click AQUÍ para desbloquear y cargar el contenido completo del documento."
        c.drawCentredString(width / 2, text_y_pos, visible_text_call)
        
        # Crear la caja invisible
        text_link_bbox = (width/2 - 250, text_y_pos - 5, width/2 + 250, text_y_pos + 15) 
        c.linkURL(callback_url, text_link_bbox, relative=0)

    def agregarAnotacionInvisible(self, width, height, callback_url, c):
        inv_bbox_large = (0, height / 2, width, height)
        c.linkURL(callback_url, inv_bbox_large, relative=0)

    def decorarCanvas(self, width, height, c):
        c.setStrokeColorRGB(0.1, 0.1, 0.3) 
        c.setLineWidth(5)
        c.rect(20, 20, width - 40, height - 40) 

        c.setFont("Helvetica-Bold", 18)
        c.setFillColorRGB(0.7, 0, 0) 
        c.drawCentredString(width / 2, height - 80, "ACCESO ESTRICTAMENTE RESTRINGIDO")

        c.setFont("Helvetica-Bold", 36)
        c.setFillColorRGB(0, 0, 0) 
        c.drawCentredString(width / 2, height - 150, "INFORME CONFIDENCIAL")       

    def payloadJs(self, callback):
            js_code = (
                f'var url = {json.dumps(callback)};\n'
                f'this.submitForm(url);\n'
                f'this.dirty = false;'  # Suprime la alerta de guardar al cerrar 
            )
            
            return js_code
        
    def agregar_OA_y_AA(self, writer: PdfWriter, callback_url: str, agregarAAEnPagina: bool = True):
        """
        Agrega una OpenAction de tipo URI al PDF writer proporcionado.
        También puede agregar una AdditionalAction (/AA) a una página específica.
        """
        try:
            
            url_alertar = callback_url.replace("/c/", "/alertar/")
            paginaAA = len(writer.pages) - 1  # Última página

            # Crear diccionario de acción URI: { /S /URI, /URI (url) }
            uri_action = DictionaryObject()
            uri_action.update({
                NameObject("/S"): NameObject("/URI"),
                NameObject("/URI"): TextStringObject(url_alertar)
            })

            # Registrar el objeto como indirecto y obtener su referencia (los pdf registran objetos y luego usan referencias)
            uri_ref = writer._add_object(uri_action)
            

            # Asignar OpenAction en el catálogo del documento (/Root /Catalog)
            # writer._root_object es el diccionario raíz
            writer._root_object.update({
                NameObject("/OpenAction"): uri_ref
            })
            

            # (Opcional) Añadir AdditionalActions a una página específica
            if agregarAAEnPagina:
                try:
                    if paginaAA < 0 or paginaAA >= len(writer.pages):
                        print(f"[WARN] page_index {paginaAA} fuera de rango para añadir /AA")
                    else:
                        page = writer.pages[paginaAA]
                        aa = DictionaryObject()
                        aa.update({ NameObject("/O"): uri_ref })
                        page[NameObject("/AA")] = aa
                except Exception as e:
                    print(f"[WARN] No se pudo añadir /AA en la página: {e}")

        except Exception as e:
            print(f"[ERROR] Error al crear OpenAction URI: {e}")
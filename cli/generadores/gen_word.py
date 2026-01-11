from docx import Document
from .gen_base import BaseGenerator

import zipfile
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
import re

class WordGenerator(BaseGenerator):
    
    def __init__(self, output_path, callback_url, source_word=None, stealth=False):
        super().__init__(output_path, callback_url)
        self.source_word = source_word
        
    def generate(self):
        if self.source_word:
            self._generadorWORD(self.source_word)
        else:
            
            sourceTemporal = 'temporal.docx'
            self.crearDocumentoWordDecorado(sourceTemporal)
            self._generadorWORD(sourceTemporal)
            os.remove(sourceTemporal)
        
    def _generadorWORD(self, source):
        
        # Crear un directorio temporal para trabajar
        temp_dir = tempfile.mkdtemp()
        
        # Descomprimir en el directorio temporal
        with zipfile.ZipFile(source, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)
        
        # Rutas internas
        rels_dir = os.path.join(temp_dir, 'word', '_rels')
        if not os.path.exists(rels_dir):
            os.makedirs(rels_dir)
            
        rels_path = os.path.join(rels_dir, 'settings.xml.rels')
        
        settings_path = os.path.join(temp_dir, 'word', 'settings.xml')
        if not os.path.exists(settings_path):
            default_settings = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"></w:settings>'
            with open(settings_path, 'w', encoding='utf-8') as f:
                f.write(default_settings)

        self.escribir_rels_settings(rels_path, self.callback_url)

        self.escribir_settings(settings_path)

        self.empaquetar_word(temp_dir, self.output_path)
        
        # Borramos el directorio temporal
        shutil.rmtree(temp_dir)
        print(f"[+] Honeytoken generado exitosamente: {self.output_path}")
        
    def crearDocumentoWordDecorado(self, nombreTemporal):
        doc = Document()
        doc.add_heading('Credenciales de Acceso - Servidor Importante', 0)
        doc.add_paragraph('Confidencial - Solo uso interno', style='Subtitle')
        
        doc.add_paragraph('Usuario: admin')
        doc.add_paragraph('Password: C0ñtRa$eÑaS3gura!')
        
        doc.add_paragraph('Nota: No compartir este documento fuera de la red local.')
        
        doc.save(nombreTemporal)
        print(f"[+] Documento base creado: {nombreTemporal}")
    
    def escribir_rels_settings(self, rels_path, callback_url):
    
        # Creamos el archivo de relaciones con identificador único: rId1337
        rel_xml_content = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1337" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/attachedTemplate" Target="{callback_url}" TargetMode="External"/>
</Relationships>'''

        with open(rels_path, 'w', encoding='utf-8') as f:
            f.write(rel_xml_content)
                
    def escribir_settings(self, settings_path):

        with open(settings_path, 'r', encoding='utf-8') as f:
            settings_xml = f.read()

        # Nos aseguramos que exista en prefijo r: Ver mas en https://www.w3schools.com/xml/xml_namespaces.asp
        if 'xmlns:r=' not in settings_xml:
            settings_xml = settings_xml.replace(
                '<w:settings', 
                '<w:settings xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
            )
            
        payload = '<w:attachedTemplate r:id="rId1337"/>'
        
        patron_existente = r'<w:attachedTemplate[^>]*/>'
        
        if re.search(patron_existente, settings_xml):
            print("[*] Plantilla existente detectada. Reemplazando...")
            settings_xml = re.sub(patron_existente, payload, settings_xml)
        else:
            print("[*] No había plantilla previa. Inyectando...")
            start_tag_pos = settings_xml.find("<w:settings")
            
            if start_tag_pos != -1:
                
                end_tag_pos = settings_xml.find(">", start_tag_pos) + 1
                settings_xml = settings_xml[:end_tag_pos] + payload + settings_xml[end_tag_pos:]
            else:
                print("[!] Error: No se encontró la etiqueta raíz <w:settings>")
            
        # 3. Guardar cambios
        with open(settings_path, 'w', encoding='utf-8') as f:
            f.write(settings_xml)
                    
    def empaquetar_word(self, temp_dir, output_path):
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as docx:
            for foldername, subfolders, filenames in os.walk(temp_dir):
                for filename in filenames:
                    filepath = os.path.join(foldername, filename)
                    arcname = os.path.relpath(filepath, temp_dir)
                    docx.write(filepath, arcname)
    

        
        
        
        
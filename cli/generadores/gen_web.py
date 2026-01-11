from .gen_base import BaseGenerator


class WebGenerator(BaseGenerator):
    """
    Generador de honeytokens web (HTML con tracking pixel).
    Crea un archivo HTML que al abrirse realiza una peticion al callback.
    """

    def __init__(self, output_path, callback_url, title="Documento Confidencial"):
        super().__init__(output_path, callback_url)
        self.title = title

    def generate(self):
        html_content = f'''<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.title}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 40px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #c0392b;
            border-bottom: 2px solid #c0392b;
            padding-bottom: 10px;
        }}
        .warning {{
            background-color: #fcf3cf;
            border-left: 4px solid #f39c12;
            padding: 15px;
            margin: 20px 0;
        }}
        .content {{
            margin-top: 30px;
            line-height: 1.6;
        }}
    </style>
</head>
<body>
    <!-- Tracking pixel invisible -->
    <img src="{self.callback_url}" style="position:absolute;width:1px;height:1px;opacity:0;" />

    <!-- Backup: fetch con JavaScript -->
    <script>
        fetch("{self.callback_url}", {{ mode: "no-cors" }}).catch(function(){{}});
    </script>

    <div class="container">
        <h1>ACCESO RESTRINGIDO</h1>
        <div class="warning">
            <strong>AVISO:</strong> Este documento contiene informacion confidencial.
            El acceso no autorizado esta prohibido.
        </div>
        <div class="content">
            <h2>{self.title}</h2>
            <p>Este documento es de uso interno exclusivamente.</p>
            <p>Si ha recibido este archivo por error, por favor eliminelo inmediatamente.</p>
        </div>
    </div>
</body>
</html>'''

        # Asegurar extension .html
        if not self.output_path.lower().endswith('.html'):
            self.output_path += '.html'

        with open(self.output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"[OK] Pagina web generada: {self.output_path}")

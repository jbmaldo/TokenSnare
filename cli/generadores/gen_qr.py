import qrcode
from .gen_base import BaseGenerator


class QRGenerator(BaseGenerator):
    """
    Generador de honeytokens QR.
    Crea un codigo QR que al ser escaneado redirige a la URL de callback.
    """

    def __init__(self, output_path, callback_url):
        super().__init__(output_path, callback_url)

    def generate(self):
        img = qrcode.make(self.callback_url)

        # Asegurar extension .png
        if not self.output_path.lower().endswith('.png'):
            self.output_path += '.png'

        img.save(self.output_path)
        print(f"[OK] Codigo QR generado: {self.output_path}")

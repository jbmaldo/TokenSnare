import os
import argparse
import requests
import boto3

from botocore.exceptions import ClientError
from generadores.gen_bin import BinGenerator
from generadores.gen_pdf import PDFGenerator
from generadores.gen_word import WordGenerator
from generadores.gen_qr import QRGenerator
from generadores.gen_web import WebGenerator

from utils import register_token
from generadores.aws.utils import handle_aws_token

def main():
    parser = argparse.ArgumentParser(description="TokenSnare CLI - Generador de honeytokens")
    parser.add_argument("--type", required=True, help="Tipo de token (pdf, word, qr, aws, etc)")
    parser.add_argument("--output", required=False, help="Ruta del archivo generado")
    parser.add_argument("--server", default=os.getenv("SERVER_URL"), help="URL del servidor")
    parser.add_argument("--source", default=None, help="PDF existente para preponer la página token")
    parser.add_argument("--target-os", default=None, help="Sistema operativo destino (win32, linux, darwin)")
    parser.add_argument("--stealth", action="store_true", default=False, help="Si se usa, el token opera en modo sigiloso y no crea ventanas emergentes.")
    parser.add_argument("--message", default=None, help="Mensaje descriptivo para el token (se muestra en los logs al activarse)")
    args = parser.parse_args()

    if not args.server:
        print("[ERROR] Debés especificar --server")
        exit(1)

    if args.source and not os.path.isfile(args.source):
        print(f"[ERROR] El archivo fuente no existe: {args.source}")
        exit(1)

    if args.type == "aws":
        try:
            handle_aws_token(args.server, args.message)
        except Exception:
            exit(1)
        return

    if not args.output:
        print("[ERROR] Debés especificar --output")
        exit(1)
    print(f"[INFO] Registrando token en {args.server}...")
    try:
        token_data = register_token(args.server, args.type, args.message)
    except Exception:
        exit(1)
    token_id = token_data.get("token_id")
    callback_url = token_data.get("callback_url")

    print(f"[INFO] Token registrado: {token_id}")
    print(f"[INFO] Callback URL: {callback_url}")

    if args.type == "pdf":
        generator = PDFGenerator(args.output, callback_url, source_pdf=args.source, stealth=args.stealth)
    elif args.type == "bin":
        generator = BinGenerator(args.output, callback_url, source=args.source, target_os=args.target_os)
    elif args.type == "word":
        generator = WordGenerator(args.output, callback_url, source_word=args.source)
    elif args.type == "qr":
        generator = QRGenerator(args.output, callback_url)
    elif args.type == "web":
        generator = WebGenerator(args.output, callback_url)
    else:
        print(f"[ERROR] Tipo de token no soportado: {args.type}")
        exit(1)

    print(f"[INFO] Generando archivo {args.output}...")
    generator.generate()
    print(f"[OK] Archivo generado exitosamente: {args.output}")

if __name__ == "__main__":
    main()

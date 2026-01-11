import os
import boto3
import subprocess
import json
import getpass
from botocore.exceptions import ClientError
from utils import register_token

def ensure_state_bucket(region, profile):
    """
    Ensures that an S3 bucket exists for storing the Pulumi state.
    The bucket name is deterministic: tokensnare-state-{account_id}
    """
    try:
        session = boto3.Session(profile_name=profile, region_name=region)
        sts = session.client("sts")
        account_id = sts.get_caller_identity()["Account"]
        bucket_name = f"tokensnare-state-{account_id}"

        s3 = session.client("s3")

        try:
            s3.head_bucket(Bucket=bucket_name)
            print(f"[INFO] Usando bucket de estado existente: {bucket_name}")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                print(f"[INFO] Creando bucket de estado: {bucket_name}")
                s3.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': region}
                )
            else:
                raise e

        return bucket_name
    except Exception as e:
        print(f"[ERROR] Falló la configuración del bucket de estado de Pulumi: {e}")
        raise e

def handle_aws_token(server_url, message=None):
    print("[INFO] Iniciando generación de Honey Token AWS...")

    print("Por favor, ingresa las credenciales de AWS y la passphrase de Pulumi.")
    aws_region = input("AWS_DEFAULT_REGION [us-east-1]: ").strip() or "us-east-1"
    aws_profile = input("AWS_PROFILE: ").strip()
    pulumi_pass = getpass.getpass("PULUMI_CONFIG_PASSPHRASE [1234abcd]: ").strip() or "1234abcd"

    if not aws_region or not aws_profile or not pulumi_pass:
        print("[ERROR] Todos los campos son obligatorios.")
        raise ValueError("Todos los campos son obligatorios.")

    token_data = register_token(server_url, "aws", message)
    callback_url = token_data.get("callback_url")

    # Fix: Si el server_url es https, forzar https en el callback_url
    # Esto es necesario porque si el servidor está detrás de un proxy (ngrok),
    # puede que no detecte correctamente que es https y devuelva http.
    if server_url.startswith("https://") and callback_url.startswith("http://"):
        callback_url = callback_url.replace("http://", "https://", 1)

    print(f"[INFO] Callback URL generado: {callback_url}")

    env = os.environ.copy()
    env["AWS_DEFAULT_REGION"] = aws_region
    env["AWS_PROFILE"] = aws_profile
    env["PULUMI_CONFIG_PASSPHRASE"] = pulumi_pass

    bucket_name = ensure_state_bucket(aws_region, aws_profile)

    cli_dir = os.path.dirname(os.path.abspath(__file__))

    try:
        print(f"[INFO] Configurando backend de Pulumi en s3://{bucket_name}...")
        subprocess.run(
            ["pulumi", "login", f"s3://{bucket_name}"],
            cwd=cli_dir,
            env=env,
            check=True
        )

        stack_name = "dev"
        print(f"[INFO] Seleccionando stack '{stack_name}'...")
        try:
            subprocess.run(
                ["pulumi", "stack", "select", stack_name],
                cwd=cli_dir,
                env=env,
                check=True,
                capture_output=True
            )
        except subprocess.CalledProcessError:
            print(f"[INFO] Stack '{stack_name}' no existe, inicializando...")
            subprocess.run(
                ["pulumi", "stack", "init", stack_name],
                cwd=cli_dir,
                env=env,
                check=True
            )

        subprocess.run(
            ["pulumi", "config", "set", "callback_url", callback_url, "-s", stack_name],
            cwd=cli_dir,
            env=env,
            check=True
        )

        print("[INFO] Ejecutando 'pulumi up'")
        subprocess.run(
            ["pulumi", "up", "--yes", "-s", stack_name],
            cwd=cli_dir,
            env=env,
            check=True
        )

        result = subprocess.run(
            ["pulumi", "stack", "output", "-j", "--show-secrets", "-s", stack_name],
            cwd=cli_dir,
            env=env,
            capture_output=True,
            text=True,
            check=True
        )

        outputs = json.loads(result.stdout)
        access_key = outputs.get("access_key")
        secret_key = outputs.get("secret")

        print("\n" + "="*50)
        print(f"Access Key ID:     {access_key}")
        print(f"Secret Access Key: {secret_key}")
        print("="*50 + "\n")

    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Falló la ejecución de Pulumi: {e}")
        raise ValueError("Falló la ejecución de Pulumi") from e

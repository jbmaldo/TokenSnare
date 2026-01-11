import requests

def register_token(server_url, tipo, message=None):
    url = server_url.rstrip("/") + "/api/tokens/register"
    payload = {"type": tipo, "message": message} 
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"[ERROR] No se pudo registrar el token: {e}")
        raise
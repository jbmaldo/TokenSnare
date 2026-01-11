from fastapi import FastAPI, Request, Depends
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from uuid import uuid4
import logging
import json
from datetime import datetime
from starlette.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from models import Token, Activation, init_db, get_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="TokenSnare Server", version="1.0.0")

app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()
    logger.info("TokenSnare server started - Database initialized")


class TokenResponse(BaseModel):
    token_id: str
    callback_url: str

    class Config:
        from_attributes = True


@app.get("/")
def root():
    return {
        "service": "TokenSnare Server",
        "version": "1.0.0",
        "status": "active"
    }


@app.post("/api/tokens/register", response_model=TokenResponse)
async def register_token(request: Request, db: Session = Depends(get_db)):
    """Register a new honeytoken and get a unique callback URL"""
    try:
        body = await request.json()
        message = body.get("message")
    except Exception:
        message = None

    token_id = str(uuid4())

    # Get base URL from request
    base_url = str(request.base_url).rstrip('/')
    callback_url = f"{base_url}/c/{token_id}"

    # Create token in database
    db_token = Token(token_id=token_id, message=message)
    db.add(db_token)
    db.commit()
    db.refresh(db_token)

    logger.info(f"Token registered: {token_id} - Message: {message}")

    return TokenResponse(
        token_id=token_id,
        callback_url=callback_url
    )


@app.api_route("/c/{token_id}", methods=["GET", "POST", "HEAD", "OPTIONS"])
async def callback_handler(token_id: str, request: Request, db: Session = Depends(get_db)):
    """Handle honeytoken activation - the 'call home' endpoint"""
    body_bytes = await request.body()
    body_str = body_bytes.decode("utf-8", errors="replace")
    
    request_body_log = body_str
    try:
        json_body = json.loads(body_str)
        request_body_log = json.dumps(json_body, indent=2)
    except json.JSONDecodeError:
        pass

    # Check if token exists
    token = db.query(Token).filter(Token.token_id == token_id).first()
    if not token:
        logger.warning(f"Unknown token activation attempt: {token_id}")
        return Response(status_code=204)

    # Log activation
    source_ip = request.client.host

    activation = Activation(
        token_id=token_id,
        source_ip=source_ip,
        request_body=request_body_log
    )
    db.add(activation)
    db.commit()
    
    
    # Alert!
    logger.warning(
        f"🚨 HONEYTOKEN ACTIVATED! 🚨\n"
        f"  Token ID: {token_id}\n"
        f"  Message: {token.message}\n"
        f"  Source IP: {source_ip}\n"
        f"  Time: {datetime.utcnow()}\n"
        f"  Request Body:\n{request_body_log}"
    )

    # Usado por: formularios PDF maliciosos que esperan un FDF
    if request.method == "POST":
        # Es el formulario PDF: devolvemos FDF para evitar el error.
        return Response(
            content=contenidoFormularioRespuestaPDF(), 
            media_type="application/vnd.fdf", 
            status_code=200
        )
    
    # Usado por: template word
    if request.method == "HEAD":
        return Response(status_code=200)
    
    # Usado por: template word
    if request.method == "OPTIONS":
        headers = {"Allow": "OPTIONS, GET, HEAD", "DAV": "1, 2"}
        return Response(status_code=200, headers=headers)
    
    # GET o cualquier otro método que no sea POST
    return Response(status_code=204)

@app.api_route("/alertar/{token_id}")
def callback_handler(token_id: str, request: Request, db: Session = Depends(get_db)):
    """Handle honeytoken activation - the 'call home' endpoint
        """

    # Check if token exists
    token = db.query(Token).filter(Token.token_id == token_id).first()
    if not token:
        logger.warning(f"Unknown token activation attempt: {token_id}")
        return Response(status_code=204)

    # Log activation
    source_ip = request.client.host

    activation = Activation(
        token_id=token_id,
        source_ip=source_ip
    )
    db.add(activation)
    db.commit()
    
    
    # Alert!
    logger.warning(
        f"🚨 HONEYTOKEN ACTIVATED! 🚨\n"
        f"  Token ID: {token_id}\n"
        f"  Source IP: {source_ip}\n"
        f"  Time: {datetime.utcnow()}"
    )
    
    return RedirectResponse(url="/static/mapache.png", status_code=302)

def contenidoFormularioRespuestaPDF():
    fdf_response_content = (
        "%FDF-1.2\n"
        "1 0 obj\n"
        "<< /FDF << >> >>\n"
        "endobj\n"
        "trailer\n"
        "<< /Root 1 0 R >>\n"
        "%%EOF"
    )
    
    return fdf_response_content
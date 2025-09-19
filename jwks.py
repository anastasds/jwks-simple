#!/usr/bin/env python3
# HS256 JWKS demo: generate a secret, publish JWKS, issue and verify tokens.
# DEV-ONLY: Publishing 'oct' keys via JWKS exposes your secret — never do this in prod.

import os, base64, time, json
from typing import Dict, Any
from flask import Flask, jsonify, request, abort
import jwt

# ----------------------------
# Config (tweak for your env)
# ----------------------------
ISSUER = "http://localhost:3000/"
AUDIENCE = "my-api"
PORT = 3000
KID = os.environ.get("KID", "hs256-key-1")  # change per rotation
# If JWT_SECRET_B64URL is set, we will use it; otherwise we generate a random 32-byte secret
SECRET_B64URL = os.environ.get("JWT_SECRET_B64URL")

# ----------------------------
# Helpers: base64url <-> bytes
# ----------------------------
def b64url_encode(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def b64url_decode(s: str) -> bytes:
    pad = "=" * ((4 - (len(s) % 4)) % 4)
    return base64.urlsafe_b64decode(s + pad)

# ----------------------------
# Secret management (dev-only)
# ----------------------------
def load_or_create_secret() -> bytes:
    if SECRET_B64URL:
        return b64url_decode(SECRET_B64URL)
    # 32 bytes → 256-bit secret (good for HS256)
    return os.urandom(32)

SECRET_BYTES = load_or_create_secret()
SECRET_B64URL = b64url_encode(SECRET_BYTES)  # for JWKS 'k'

# ----------------------------
# JWKS (dev-only!!!)
# ----------------------------
JWKS = {
    "keys": [
        {
            "kty": "oct",
            "kid": KID,
            "use": "sig",
            "alg": "HS256",
            "k": SECRET_B64URL,
        }
    ]
}

# ----------------------------
# Token issuing
# ----------------------------
def issue_token(sub: str = "alice@example.com", ttl_seconds: int = 3600) -> str:
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": sub,
        "roles": "manager",
        "iat": now,
        "nbf": now,
        "exp": now + ttl_seconds,
    }
    headers = {"kid": KID, "typ": "JWT", "alg": "HS256"}
    # With PyJWT, pass headers via 'headers='
    token = jwt.encode(
        claims,
        SECRET_BYTES,
        algorithm="HS256",
        headers=headers,
    )
    # PyJWT returns str in recent versions
    return token

# ----------------------------
# Verification using JWKS
# ----------------------------
def pick_key_from_jwks(jwks: Dict[str, Any], kid: str) -> bytes:
    for k in jwks.get("keys", []):
        if k.get("kid") == kid and k.get("kty") == "oct" and k.get("alg") == "HS256":
            return b64url_decode(k["k"])
    raise KeyError(f"No matching HS256 key for kid={kid!r}")

def verify_token_with_jwks(token: str, expected_iss: str, expected_aud: str) -> Dict[str, Any]:
    # 1) read unverified header to get kid
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    if not kid:
        raise jwt.InvalidTokenError("Missing 'kid' in header")

    # 2) fetch JWKS (here we read our in-memory JWKS; in real life you'd HTTP GET it)
    jwks = JWKS

    # 3) find the matching symmetric key by kid
    secret = pick_key_from_jwks(jwks, kid)

    # 4) verify signature + claims
    return jwt.decode(
        token,
        secret,
        algorithms=["HS256"],
        issuer=expected_iss,
        audience=expected_aud,
        options={"require": ["iss", "aud", "exp"]},
    )

# ----------------------------
# Flask app
# ----------------------------
app = Flask(__name__)

@app.get("/.well-known/jwks.json")
def jwks_route():
    # Dev-only: This exposes the symmetric key; never do this in production.
    return jsonify(JWKS)

@app.post("/token")
def token_route():
    """
    Issue a token.
    Optional JSON body: {"sub": "...", "ttl": 3600}
    """
    body = request.get_json(silent=True) or {}
    sub = body.get("sub", "alice@example.com")
    ttl = int(body.get("ttl", 3600))
    token = issue_token(sub=sub, ttl_seconds=ttl)
    return jsonify({"token": token})

@app.post("/verify")
def verify_route():
    """
    Verify a token using the JWKS.
    Send Authorization: Bearer <token>
    or JSON body: {"token": "..." }
    """
    auth = request.headers.get("Authorization", "")
    token = None
    if auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
    else:
        body = request.get_json(silent=True) or {}
        token = body.get("token")

    if not token:
        abort(400, "Missing token (Authorization: Bearer ... or JSON {'token': '...'})")

    try:
        decoded = verify_token_with_jwks(token, ISSUER, AUDIENCE)
        return jsonify({"valid": True, "claims": decoded})
    except Exception as e:
        return jsonify({"valid": False, "error": type(e).__name__, "message": str(e)}), 400

@app.get("/")
def root():
    return jsonify({
        "issuer": ISSUER,
        "audience": AUDIENCE,
        "kid": KID,
        "jwks": f"{ISSUER}.well-known/jwks.json",
        "issue_token": f"POST {ISSUER}token",
        "verify": f"POST {ISSUER}verify",
        "note": "DEV-ONLY: Do NOT expose 'oct' JWKS in production."
    })

if __name__ == "__main__":
    print("=== HS256 JWKS Demo (DEV ONLY) ===")
    print(f"Issuer:    {ISSUER}")
    print(f"Audience:  {AUDIENCE}")
    print(f"kid:       {KID}")
    print(f"Secret(b64url): {SECRET_B64URL}")
    print(f"JWKS at:   http://localhost:{PORT}/.well-known/jwks.json")
    print("-----------------------------------")
    app.run(port=PORT, debug=True)

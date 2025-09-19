# jwks-simple

A simple JWKS server for development and testing. Uses HS256, handles `kid`s.

## Usage
Install dependencies:

```
pip install -r requirements.txt
```


Start the server:
```
python jwks.py
```

Get the JWKS (shows oct key with your kid):
```
curl -s http://localhost:3000/.well-known/jwks.json | jq
```

Issue a token:
```
curl -s -X POST http://localhost:3000/token -H "Content-Type: application/json" -d '{"sub":"alice@example.com","ttl":600}' | jq -r .token
```

Verify the token:
```
TOKEN=$(curl -s -X POST http://localhost:3000/token | jq -r .token)
curl -s -X POST http://localhost:3000/verify -H "Authorization: Bearer $TOKEN" | jq
```

You’ll see `{"valid": true, "claims": {...}}` if everything checks out (`signature` + `iss` + `aud` + `exp`).

# Reference implementation of the Cycling Coach link signature scheme, version 2.
import hmac, hashlib, base64
LABEL=b"cycling-coach-link/v2"
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def b64u_dec(s): return base64.urlsafe_b64decode(s+"="*(-len(s)%4))
def derive_key(code): return hmac.new(code.encode("utf-8"), LABEL, hashlib.sha256).digest()
def body_hash(body_bytes): return b64u(hashlib.sha256(body_bytes).digest())
def request_canon(method,path,ts,nonce,body_bytes):
    return "\n".join(["cycling-coach-link/v2",method.upper(),path,ts,nonce,body_hash(body_bytes)]).encode()
def response_canon(nonce,status,body_bytes):
    return "\n".join(["cycling-coach-link/v2/response",nonce,str(status),body_hash(body_bytes)]).encode()
def sign(key,msg): return b64u(hmac.new(key,msg,hashlib.sha256).digest())
def auth_header(code,method,path,ts,nonce,body_bytes=b""):
    k=derive_key(code); return "CoachLink v=2,ts=%s,nonce=%s,sig=%s"%(ts,nonce,sign(k,request_canon(method,path,ts,nonce,body_bytes)))
def parse_auth(h):
    if not h.startswith("CoachLink "): return None
    out={}
    for part in h[len("CoachLink "):].split(","):
        if "=" not in part: return None
        k,v=part.strip().split("=",1); out[k]=v
    return out if out.get("v")=="2" and all(k in out for k in ("ts","nonce","sig")) else None
if __name__=="__main__":
    code="test-link-code-0123456789abcdefghij"; ts="1765111200000"; nonce=b64u(bytes(range(18)))
    k=derive_key(code); print("derived key (b64url):", b64u(k)); print("nonce:", nonce)
    print("GET ping   Authorization:", auth_header(code,"GET","/link/v1/ping",ts,nonce))
    print("POST feel  body {\"feel\":4}  Authorization:", auth_header(code,"POST","/link/v1/checkin",ts,nonce,b'{"feel":4}'))
    print("response 200 body {\"ok\":true,\"version\":1}  X-Link-Sig:", sign(k,response_canon(nonce,200,b'{"ok":true,"version":1}')))
    print("response 401 empty body  X-Link-Sig:", sign(k,response_canon(nonce,401,b'')))

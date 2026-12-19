import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.serialization import pkcs12
from datetime import datetime, timedelta, timezone

PASSWORD = "DebugPass123!"

client = httpx.Client(base_url="https://sign.fergusons.club", timeout=60.0)
try:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Debug Test")])
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject).issuer_name(issuer)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=10))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=True,
                key_encipherment=False, data_encipherment=False,
                key_agreement=False, key_cert_sign=False, crl_sign=False,
                encipher_only=False, decipher_only=False,
            ), critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.CODE_SIGNING]), critical=False)
        .sign(private_key, hashes.SHA256())
    )
    pfx = pkcs12.serialize_key_and_certificates(
        name=b"Debug Test", key=private_key, cert=certificate, cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(PASSWORD.encode()),
    )
    print("PFX size:", len(pfx), "bytes")
    print("PFX starts with:", pfx[:20].hex())
    
    r = client.post("/api/sign", data={"password": PASSWORD, "output_folder": "storage"},
        files=[("files", ("debug-test.exe", b"MZ\x90\x03" + b"\x00" * 64, "application/octet-stream")),
               ("pfx_file", ("debug.pfx", pfx, "application/octet-stream"))])
    print("Sign status:", r.status_code)
    print("Sign response:", r.text[:500])
finally:
    client.close()
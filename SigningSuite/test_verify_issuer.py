import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.serialization import pkcs12
from datetime import datetime, timedelta, timezone

PASSWORD = "Live-Test-Password-1"

client = httpx.Client(base_url="https://sign.fergusons.club", timeout=60.0)
try:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = datetime.now(timezone.utc)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Issuer Test")])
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
        name=b"Issuer Test", key=private_key, cert=certificate, cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(PASSWORD.encode()),
    )
    r = client.post("/api/sign", data={"password": PASSWORD, "output_folder": "storage"},
        files=[("files", ("issuer-test.exe", b"MZ\x90\x03" + b"\x00" * 64, "application/octet-stream")),
               ("pfx_file", ("test.pfx", pfx, "application/octet-stream"))])
    print("Sign:", r.status_code, r.text[:300])
    item = r.json()["files"][0]
    if item.get("succeeded"):
        dl = client.get(item["download_url"])
        print("Download:", dl.status_code, len(dl.content), "bytes")
        v = client.post("/api/verify", files=[("files", ("issuer-test.exe", dl.content, "application/octet-stream"))])
        print("Verify:", v.status_code, v.text[:500])
    else:
        print("Sign failed:", item.get("error"))
finally:
    client.close()
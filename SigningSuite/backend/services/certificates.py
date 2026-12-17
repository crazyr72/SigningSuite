"""Create and load code-signing certificates.

Nothing here touches Qt, so it can be unit tested and reused.

Windows only treats a certificate as usable for signing when it has:

* ``basicConstraints`` with ``CA:FALSE`` - it is an end entity, not an authority,
* ``keyUsage`` including ``digitalSignature``,
* the code signing extended key usage (OID 1.3.6.1.5.5.7.3.3).

The private key is written to a PKCS#12 (``.pfx``) file, which is the format
``osslsigncode`` and PowerShell all understand. Windows refuses to load an
unprotected PKCS#12 file, so a password is mandatory.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from .. import config


class CertificateError(RuntimeError):
    """Raised when a certificate cannot be created, loaded or trusted."""


@dataclass(frozen=True)
class CertificateBundle:
    """The details of one code-signing certificate on disk."""

    subject: str
    common_name: str
    thumbprint: str
    fingerprint: str
    not_valid_before: datetime
    not_valid_after: datetime
    serial_number: str
    pfx_path: Path | None = None
    certificate_path: Path | None = None
    private_key_path: Path | None = None

    @property
    def expires_in_days(self) -> int:
        """Return how many whole days remain before the certificate expires."""
        remaining = self.not_valid_after - datetime.now(timezone.utc)
        return max(remaining.days, 0)


def _password_bytes(password: str | None) -> bytes:
    if not password:
        raise CertificateError(
            "A password is required: Windows will not load an unprotected PKCS#12 file."
        )
    return password.encode("utf-8")


def build_subject(
    common_name: str,
    organization: str = "",
    organizational_unit: str = "",
    country: str = "",
    state: str = "",
    locality: str = "",
    email: str = "",
) -> x509.Name:
    """Build the certificate subject from the fields the form collects."""

    common_name = (common_name or "").strip()

    if not common_name:
        raise CertificateError("A common name is required.")

    attributes = [x509.NameAttribute(NameOID.COMMON_NAME, common_name)]

    if organization.strip():
        attributes.append(x509.NameAttribute(NameOID.ORGANIZATION_NAME, organization.strip()))

    if organizational_unit.strip():
        attributes.append(
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, organizational_unit.strip())
        )

    if locality.strip():
        attributes.append(x509.NameAttribute(NameOID.LOCALITY_NAME, locality.strip()))

    if state.strip():
        attributes.append(x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, state.strip()))

    if country.strip():
        code = country.strip().upper()
        if len(code) != 2 or not code.isalpha():
            raise CertificateError("The country must be a two letter code, for example US or CA.")
        attributes.append(x509.NameAttribute(NameOID.COUNTRY_NAME, code))

    if email.strip():
        cleaned_email = email.strip()
        if "@" not in cleaned_email or any(ch.isspace() for ch in cleaned_email):
            raise CertificateError("Please enter a valid email address.")
        attributes.append(x509.NameAttribute(NameOID.EMAIL_ADDRESS, cleaned_email))

    return x509.Name(attributes)


def create_code_signing_certificate(
    common_name: str,
    password: str,
    organization: str = "",
    organizational_unit: str = "",
    country: str = "",
    days: int = config.DEFAULT_VALID_DAYS,
    key_size: int = config.DEFAULT_KEY_SIZE,
    output_directory: Path | str | None = None,
    pfx_name: str = config.DEFAULT_PFX_NAME,
    certificate_name: str = config.DEFAULT_CERTIFICATE_NAME,
    write_private_key: bool = False,
    state: str = "",
    locality: str = "",
    email: str = "",
) -> CertificateBundle:
    """Create a self-signed code-signing certificate and write it to disk."""

    password_bytes = _password_bytes(password)

    if days < 1 or days > 3650:
        raise CertificateError("The validity must be between 1 and 3650 days.")

    if key_size not in config.KEY_SIZES:
        raise CertificateError(
            "The key size must be one of %s." % ", ".join(map(str, config.KEY_SIZES))
        )

    directory = Path(output_directory) if output_directory else config.certificate_directory()
    directory.mkdir(parents=True, exist_ok=True)

    subject = build_subject(
        common_name=common_name,
        organization=organization,
        organizational_unit=organizational_unit,
        country=country,
        state=state,
        locality=locality,
        email=email,
    )

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
    public_key = private_key.public_key()

    now = datetime.now(timezone.utc)

    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=10))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CODE_SIGNING]),
            critical=False,
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(public_key),
            critical=False,
        )
    )

    certificate = builder.sign(private_key, hashes.SHA256())

    certificate_path = directory / certificate_name
    certificate_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))

    pfx_path = directory / pfx_name
    pfx_path.write_bytes(
        pkcs12.serialize_key_and_certificates(
            name=subject.rfc4514_string().encode("utf-8"),
            key=private_key,
            cert=certificate,
            cas=None,
            encryption_algorithm=serialization.BestAvailableEncryption(password_bytes),
        )
    )

    private_key_path = None

    if write_private_key:
        private_key_path = directory / (Path(pfx_name).stem + ".key")
        private_key_path.write_bytes(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.BestAvailableEncryption(password_bytes),
            )
        )

    return CertificateBundle(
        subject=certificate_subject(certificate),
        common_name=common_name.strip(),
        thumbprint=certificate_thumbprint(certificate),
        fingerprint=certificate_fingerprint(certificate),
        not_valid_before=certificate.not_valid_before_utc,
        not_valid_after=certificate.not_valid_after_utc,
        serial_number=format(certificate.serial_number, "X"),
        pfx_path=pfx_path,
        certificate_path=certificate_path,
        private_key_path=private_key_path,
    )


def certificate_subject(certificate: x509.Certificate) -> str:
    """Return the subject in the ``CN=..., O=...`` form Windows shows."""
    return certificate.subject.rfc4514_string()


def certificate_common_name(certificate: x509.Certificate) -> str:
    """Return just the common name, or an empty string when it is missing."""
    common_names = certificate.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    return common_names[0].value if common_names else ""


def certificate_thumbprint(certificate: x509.Certificate) -> str:
    """Return the SHA-1 thumbprint, which is the value the Windows UI displays."""
    return certificate.fingerprint(hashes.SHA1()).hex().upper()


def certificate_fingerprint(certificate: x509.Certificate) -> str:
    """Return the stronger SHA-256 fingerprint of the certificate."""
    return certificate.fingerprint(hashes.SHA256()).hex().upper()


def has_code_signing_usage(certificate: x509.Certificate) -> bool:
    """Return whether the certificate carries the code-signing extended key usage."""
    try:
        usages = certificate.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
    except x509.ExtensionNotFound:
        return False
    return ExtendedKeyUsageOID.CODE_SIGNING in usages


def load_pkcs12(pfx_path: Path | str, password: str | None = None):
    """Load a PKCS#12 file, turning the usual failures into CertificateError."""

    path = Path(pfx_path)

    if not path.exists():
        raise CertificateError("The certificate file was not found: %s" % path)

    try:
        key, certificate, additional = pkcs12.load_key_and_certificates(
            path.read_bytes(),
            password.encode("utf-8") if password else None,
        )
    except ValueError as error:
        raise CertificateError(
            "%s could not be opened. Check the password and that it is a .pfx/.p12 file. (%s)"
            % (path.name, error)
        ) from error

    if certificate is None:
        raise CertificateError("%s does not contain a certificate." % path.name)

    return key, certificate, additional


def load_bundle(pfx_path: Path | str, password: str | None = None) -> CertificateBundle:
    """Describe an existing PFX without modifying it."""

    _, certificate, _ = load_pkcs12(pfx_path, password)

    return CertificateBundle(
        subject=certificate_subject(certificate),
        common_name=certificate_common_name(certificate),
        thumbprint=certificate_thumbprint(certificate),
        fingerprint=certificate_fingerprint(certificate),
        not_valid_before=certificate.not_valid_before_utc,
        not_valid_after=certificate.not_valid_after_utc,
        serial_number=format(certificate.serial_number, "X"),
        pfx_path=Path(pfx_path),
    )


def load_public_bundle(
    certificate_path: Path | str,
    pfx_path: Path | str | None = None,
) -> CertificateBundle:
    """Describe a public PEM certificate without requiring the PFX password."""

    path = Path(certificate_path)
    try:
        certificate = x509.load_pem_x509_certificate(path.read_bytes())
    except (OSError, ValueError) as error:
        raise CertificateError(
            "%s could not be opened as a PEM certificate. (%s)" % (path.name, error)
        ) from error

    return CertificateBundle(
        subject=certificate_subject(certificate),
        common_name=certificate_common_name(certificate),
        thumbprint=certificate_thumbprint(certificate),
        fingerprint=certificate_fingerprint(certificate),
        not_valid_before=certificate.not_valid_before_utc,
        not_valid_after=certificate.not_valid_after_utc,
        serial_number=format(certificate.serial_number, "X"),
        pfx_path=Path(pfx_path) if pfx_path else None,
        certificate_path=path,
    )


def export_public_certificate(
    pfx_path: Path | str,
    password: str | None,
    output_path: Path | str,
) -> Path:
    """Write the public half of a PFX to a PEM file and return its path."""

    _, certificate, _ = load_pkcs12(pfx_path, password)

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))

    return destination


def certificate_file_for(bundle: CertificateBundle, password: str | None) -> Path:
    """Return the PEM certificate for a bundle, exporting it from the PFX if needed.

    An imported PFX has no separate certificate file, and Windows wants one before
    it will add the certificate to a trust store.
    """

    if bundle.certificate_path is not None and bundle.certificate_path.exists():
        return bundle.certificate_path

    if bundle.pfx_path is None:
        raise CertificateError("There is no certificate file to use.")

    destination = bundle.pfx_path.with_name(bundle.pfx_path.stem + ".crt")

    return export_public_certificate(bundle.pfx_path, password, destination)


def describe_bundle(bundle: CertificateBundle) -> str:
    """Render a bundle as the block of text the GUI shows in its results pane."""

    lines = [
        "Subject:      %s" % bundle.subject,
        "Thumbprint:   %s" % bundle.thumbprint,
        "SHA-256:      %s" % bundle.fingerprint,
        "Valid from:   %s" % bundle.not_valid_before.astimezone().strftime("%Y-%m-%d %H:%M"),
        "Valid until:  %s" % bundle.not_valid_after.astimezone().strftime("%Y-%m-%d %H:%M"),
        "Serial:       %s" % bundle.serial_number,
    ]

    if bundle.pfx_path:
        lines.append("PFX:          %s" % bundle.pfx_path)

    if bundle.certificate_path:
        lines.append("Certificate:  %s" % bundle.certificate_path)

    if bundle.private_key_path:
        lines.append("Private key:  %s" % bundle.private_key_path)

    return "\n".join(lines)

    private_key_path = None

    if write_private_key:
        private_key_path = directory / (Path(pfx_name).stem + ".key")
        private_key_path.write_bytes(
            private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.BestAvailableEncryption(password_bytes),
            )
        )

    return CertificateBundle(
        subject=certificate_subject(certificate),
        common_name=common_name.strip(),
        thumbprint=certificate_thumbprint(certificate),
        fingerprint=certificate_fingerprint(certificate),
        not_valid_before=certificate.not_valid_before_utc,
        not_valid_after=certificate.not_valid_after_utc,
        serial_number=format(certificate.serial_number, "X"),
        pfx_path=pfx_path,
        certificate_path=certificate_path,
        private_key_path=private_key_path,
    )

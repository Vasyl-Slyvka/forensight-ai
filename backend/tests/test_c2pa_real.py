"""Real SDK regression tests, using a generated research-only signing certificate."""

import io
import struct
from datetime import UTC, datetime, timedelta

import pytest
from PIL import Image

from app.adapters.local import analyze_c2pa
from app.fusion import fuse
from app.services.media import inspect_media


@pytest.fixture
def signed_png(tmp_path):
    import c2pa
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "ForenSight TEST signer")])
    now = datetime.now(UTC)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=3))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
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
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.EMAIL_PROTECTION]), critical=False
        )
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(key.public_key()), critical=False
        )
        .sign(key, hashes.SHA256())
    )
    pem = certificate.public_bytes(serialization.Encoding.PEM).decode()
    (tmp_path / "test-signer.pem").write_text(pem, encoding="utf-8")
    original = tmp_path / "unsigned.png"
    signed = tmp_path / "signed.png"
    Image.new("RGB", (32, 32), "navy").save(original)
    manifest = {
        "claim_generator_info": [{"name": "ForenSight TEST fixture", "version": "1"}],
        "format": "image/png",
        "title": "Not an accuracy dataset",
        "assertions": [
            {
                "label": "c2pa.actions",
                "data": {
                    "actions": [
                        {
                            "action": "c2pa.created",
                            "digitalSourceType": "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia",
                        }
                    ]
                },
            }
        ],
    }
    with c2pa.Context.from_dict(
        {
            "verify": {
                "remote_manifest_fetch": False,
                "ocsp_fetch": False,
                "verify_after_sign": False,
            }
        }
    ) as context:
        with c2pa.Signer.from_callback(
            lambda data: key.sign(data, ec.ECDSA(hashes.SHA256())), c2pa.C2paSigningAlg.ES256, pem
        ) as signer:
            with c2pa.Builder(manifest, context=context) as builder:
                builder.sign_file(original, signed, signer)
    return signed


async def test_real_signed_manifest_is_inspected_with_trust_limits(signed_png, settings):
    media = inspect_media(signed_png, settings)
    evidence = (await analyze_c2pa(signed_png, media, settings))[0]
    assert evidence.status == "completed", evidence
    assert evidence.finding == "detected", evidence
    assert evidence.details["ai_generation_declared"]
    assert evidence.details["validation_state"] in {"valid", "invalid"}
    assert evidence.details["signer_trusted"] is False
    assert (
        evidence.details["store"]["manifests"][evidence.details["store"]["active_manifest"]][
            "signature_info"
        ]["common_name"]
        == "ForenSight TEST signer"
    )
    report = fuse([evidence])
    assert "Trusted according to verifier policy" != report.provenance_integrity


async def test_tampered_signed_pixels_are_invalid(signed_png, settings):
    source = signed_png.read_bytes()
    replacement = io.BytesIO()
    Image.new("RGB", (32, 32), "red").save(replacement, format="PNG")

    def chunks(data):
        cursor = 8
        while cursor < len(data):
            length = struct.unpack(">I", data[cursor : cursor + 4])[0]
            chunk = data[cursor : cursor + length + 12]
            yield chunk[4:8], chunk
            cursor += length + 12

    idat = b"".join(chunk for name, chunk in chunks(replacement.getvalue()) if name == b"IDAT")
    inserted = False
    output = bytearray(source[:8])
    for name, chunk in chunks(source):
        if name == b"IDAT":
            if not inserted:
                output.extend(idat)
                inserted = True
        else:
            output.extend(chunk)
    tampered = signed_png.parent / "tampered.png"
    tampered.write_bytes(output)
    media = inspect_media(tampered, settings)
    evidence = (await analyze_c2pa(tampered, media, settings))[0]
    assert evidence.status == "completed", evidence
    assert evidence.details["validation_state"] == "invalid", evidence
    assert fuse([evidence]).ai_origin_evidence == "Not established"


async def test_operator_supplied_trust_policy(signed_png, settings):
    settings = settings.model_copy(
        update={"c2pa_trust_anchors_path": str(signed_png.parent / "test-signer.pem")}
    )
    evidence = (await analyze_c2pa(signed_png, inspect_media(signed_png, settings), settings))[0]
    assert evidence.status == "completed", evidence
    assert evidence.details["trust_policy"] == "operator-supplied anchors"
    assert evidence.details["validation_state"] == "trusted", evidence.details
    assert evidence.details["signer_trusted"]
    assert fuse([evidence]).ai_origin_evidence == "Supported provenance signal detected"

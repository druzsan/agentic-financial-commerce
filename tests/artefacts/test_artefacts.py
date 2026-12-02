from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from artefacts.attestation import issue_attestation, verify_attestation
from artefacts.confirmation import content_hash, issue_confirmation, verify_confirmation
from artefacts.keys import generate_private_key, public_key_from_text, public_key_to_text
from artefacts.mandate import Mandate, issue_mandate, verify_mandate
from artefacts.proof import issue_agent_proof, verify_agent_proof
from artefacts.tokens import ArtefactError, ArtefactErrorCode, KeyResolver
from artefacts.vocabulary import Operation, ProductClass

NOW = datetime(2030, 3, 1, 10, 0, tzinfo=UTC)
WALLET_KEY = generate_private_key()
AGENT_KEY = generate_private_key()
PROVIDER = "provider-blau"


def trusted_keys(key_id: str) -> Ed25519PublicKey | None:
    return WALLET_KEY.public_key() if key_id == "wallet-1" else None


def a_mandate() -> Mandate:
    return Mandate(
        id="mandate-1",
        customer_id="anna",
        agent_key=public_key_to_text(AGENT_KEY.public_key()),
        operations=frozenset({Operation.OPEN_DEPOT, Operation.BUY}),
        providers=None,
        product_classes=frozenset({ProductClass.INDEX_FUND}),
        max_per_order=Decimal("500"),
        max_total=Decimal("2000"),
        data_release=True,
        issued_at=NOW,
        valid_until=NOW + timedelta(days=30),
    )


@contextmanager
def expect_error(code: ArtefactErrorCode) -> Iterator[None]:
    with pytest.raises(ArtefactError) as caught:
        yield
    assert caught.value.code is code


def test_public_key_survives_text_form() -> None:
    key = generate_private_key().public_key()
    assert public_key_from_text(public_key_to_text(key)) == key


def test_mandate_round_trip() -> None:
    token = issue_mandate(a_mandate(), WALLET_KEY, key_id="wallet-1")
    assert verify_mandate(token, resolve_key=trusted_keys, now=NOW) == a_mandate()


def test_mandate_signed_by_an_untrusted_key_is_refused() -> None:
    token = issue_mandate(a_mandate(), generate_private_key(), key_id="someone-else")
    with expect_error(ArtefactErrorCode.UNKNOWN_KEY):
        verify_mandate(token, resolve_key=trusted_keys, now=NOW)


def test_mandate_with_a_forged_signature_is_refused() -> None:
    forged = issue_mandate(
        a_mandate().model_copy(update={"max_total": Decimal("999999")}),
        generate_private_key(),
        key_id="wallet-1",
    )
    with expect_error(ArtefactErrorCode.BAD_SIGNATURE):
        verify_mandate(forged, resolve_key=trusted_keys, now=NOW)


def test_expired_mandate_is_refused() -> None:
    token = issue_mandate(a_mandate(), WALLET_KEY, key_id="wallet-1")
    with expect_error(ArtefactErrorCode.EXPIRED):
        verify_mandate(token, resolve_key=trusted_keys, now=NOW + timedelta(days=31))


def test_token_of_another_type_is_not_a_mandate() -> None:
    proof = issue_agent_proof(
        proof_id="p1", mandate_id="mandate-1", audience=PROVIDER, agent_key=AGENT_KEY, now=NOW
    )
    with expect_error(ArtefactErrorCode.WRONG_TYPE):
        verify_mandate(proof, resolve_key=trusted_keys, now=NOW)


def test_agent_proof_round_trip() -> None:
    token = issue_agent_proof(
        proof_id="p1", mandate_id="mandate-1", audience=PROVIDER, agent_key=AGENT_KEY, now=NOW
    )
    proof = verify_agent_proof(token, mandate=a_mandate(), audience=PROVIDER, now=NOW)
    assert proof.id == "p1"


def test_proof_from_another_agent_is_refused() -> None:
    token = issue_agent_proof(
        proof_id="p1",
        mandate_id="mandate-1",
        audience=PROVIDER,
        agent_key=generate_private_key(),
        now=NOW,
    )
    with expect_error(ArtefactErrorCode.UNKNOWN_KEY):
        verify_agent_proof(token, mandate=a_mandate(), audience=PROVIDER, now=NOW)


def test_proof_for_another_provider_is_refused() -> None:
    token = issue_agent_proof(
        proof_id="p1", mandate_id="mandate-1", audience="provider-rot", agent_key=AGENT_KEY, now=NOW
    )
    with expect_error(ArtefactErrorCode.WRONG_AUDIENCE):
        verify_agent_proof(token, mandate=a_mandate(), audience=PROVIDER, now=NOW)


def test_proof_expires_quickly() -> None:
    token = issue_agent_proof(
        proof_id="p1", mandate_id="mandate-1", audience=PROVIDER, agent_key=AGENT_KEY, now=NOW
    )
    with expect_error(ArtefactErrorCode.EXPIRED):
        verify_agent_proof(
            token, mandate=a_mandate(), audience=PROVIDER, now=NOW + timedelta(minutes=2)
        )


def test_confirmation_round_trip() -> None:
    digest = content_hash({"order": "o1", "amount": "900"})
    token = issue_confirmation(
        confirmation_id="c1",
        customer_id="anna",
        subject_id="o1",
        content_hash=digest,
        wallet_key=WALLET_KEY,
        key_id="wallet-1",
        now=NOW,
        expires_at=NOW + timedelta(minutes=10),
    )
    resolver: KeyResolver = trusted_keys
    confirmation = verify_confirmation(token, resolve_key=resolver, now=NOW)
    assert confirmation.subject_id == "o1"
    assert confirmation.content_hash == digest


def test_content_hash_ignores_key_order_and_detects_changes() -> None:
    assert content_hash({"a": 1, "b": 2}) == content_hash({"b": 2, "a": 1})
    assert content_hash({"a": 1, "b": 2}) != content_hash({"a": 1, "b": 3})


def test_attestation_binds_data_to_its_issuer() -> None:
    provider_key = generate_private_key()
    report = {"provider": "Blau Invest", "end_value": "18250.40"}
    token = issue_attestation(report, issuer_id="blau", issuer_key=provider_key, now=NOW)

    def registered(key_id: str) -> Ed25519PublicKey | None:
        return provider_key.public_key() if key_id == "blau" else None

    verify_attestation(token, report, resolve_key=registered, now=NOW)
    with expect_error(ArtefactErrorCode.MISMATCH):
        flattered = report | {"end_value": "28250.40"}
        verify_attestation(token, flattered, resolve_key=registered, now=NOW)

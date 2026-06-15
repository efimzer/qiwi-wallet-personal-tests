from time import sleep
from uuid import uuid4
import pytest
from src.qiwi_client import QiwiClient, build_p2p_payload


@pytest.mark.contract
def test_one_ruble_payment_payload_matches_documentation():
    payload = build_p2p_payload(
        payment_id="aqa-1",
        recipient_wallet="+79999999998",
        amount="1.00",
    )

    assert payload == {
        "id": "aqa-1",
        "sum": {"amount": 1.0, "currency": "643"},
        "paymentMethod": {"type": "Account", "accountId": "643"},
        "comment": "AQA test payment",
        "fields": {"account": "+79999999998"},
    }, "wrong payment payload"


@pytest.mark.contract
@pytest.mark.parametrize("amount", ["0", "-1.00"])
def test_payment_payload_rejects_non_positive_amount(amount):
    with pytest.raises(ValueError, match="greater than zero"):
        build_p2p_payload("aqa-1", "+79999999998", amount)


@pytest.mark.live
def test_service_availability_by_payment_history(live_settings, qiwi_client):
    try:
        response = qiwi_client.get_payment_history(live_settings.wallet, rows=1)
    except Exception as exc:
        pytest.fail(f"QIWI API is not reachable: {exc!r}")

    assert response.status == 200, "history status is not 200"
    assert "application/json" in response.headers.get("content-type", ""), "history response is not json"

    body = response.json()
    assert isinstance(body.get("data"), list), "history data is not a list"
    assert "nextTxnId" in body, "nextTxnId is missing"
    assert "nextTxnDate" in body, "nextTxnDate is missing"


@pytest.mark.live
def test_payment_history_requires_token(live_settings, playwright_instance):
    client = QiwiClient(
        playwright=playwright_instance,
        base_url=live_settings.base_url,
        token="",
        timeout_ms=live_settings.timeout_ms,
    )

    try:
        response = client.get_payment_history(live_settings.wallet, rows=1)
    except Exception as exc:
        pytest.fail(f"QIWI API is not reachable: {exc!r}")
    finally:
        client.close()

    assert response.status in {401, 403}, "history without token was allowed"


@pytest.mark.live
def test_ruble_wallet_balance_is_positive(live_settings, qiwi_client):
    response = qiwi_client.get_accounts(live_settings.wallet)

    assert response.status == 200, "accounts status is not 200"
    body = response.json()
    accounts = body.get("accounts")
    assert isinstance(accounts, list), "accounts is not a list"

    rub_wallet = next((item for item in accounts if item.get("alias") == "qw_wallet_rub"), None)
    if rub_wallet and rub_wallet.get("hasBalance") is True and not rub_wallet.get("balance"):
        response = qiwi_client.get_accounts(live_settings.wallet, alias="qw_wallet_rub", timeout_ms=1000)
        assert response.status == 200, "accounts retry status is not 200"
        retry_accounts = response.json().get("accounts")
        assert isinstance(retry_accounts, list), "retry accounts is not a list"
        rub_wallet = next((item for item in retry_accounts if item.get("alias") == "qw_wallet_rub"), None)

    assert rub_wallet is not None, "rub wallet is missing"
    assert rub_wallet.get("hasBalance") is True, "rub wallet has no real balance"
    assert rub_wallet.get("currency") == 643, "rub wallet currency is not RUB"
    assert rub_wallet["balance"]["currency"] == 643, "balance currency is not RUB"
    assert rub_wallet["balance"]["amount"] > 0, "balance is not positive"


@pytest.mark.live
@pytest.mark.payment
def test_create_and_check_one_ruble_payment(payment_settings, qiwi_client):
    payment_id = f"aqa-{uuid4().hex}"
    response = qiwi_client.create_p2p_payment(
        payment_id=payment_id,
        recipient_wallet=payment_settings.recipient_wallet,
        amount="1.00",
    )

    assert response.status == 200, "payment status is not 200"
    body = response.json()
    assert body["id"] == payment_id, "payment id mismatch"
    assert body["sum"] == {"amount": 1.0, "currency": "643"}, "payment sum mismatch"
    assert body["fields"]["account"] == payment_settings.recipient_wallet, "recipient mismatch"
    assert body["transaction"]["state"]["code"] == "Accepted", "payment was not accepted"

    transaction_id = body["transaction"]["id"]
    for _ in range(3):
        transaction = qiwi_client.get_transaction(transaction_id, transaction_type="OUT")
        if transaction.status == 200:
            break
        sleep(1)

    assert transaction.status == 200, "transaction status is not 200"
    transaction_body = transaction.json()
    assert transaction_body["txnId"] == int(transaction_id), "transaction id mismatch"
    assert transaction_body["status"] in {"WAITING", "SUCCESS", "ERROR"}, "unknown transaction status"

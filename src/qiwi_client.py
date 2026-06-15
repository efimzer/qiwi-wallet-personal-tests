from decimal import Decimal, ROUND_DOWN
from typing import Any

from playwright.sync_api import APIResponse, Playwright

def build_p2p_payload(
    payment_id: str,
    recipient_wallet: str,
    amount: Decimal | str = "1.00",
    comment: str = "AQA test payment",
) -> dict[str, Any]:
    amount_value = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    if amount_value <= 0:
        raise ValueError("Payment amount must be greater than zero")
    if not payment_id:
        raise ValueError("payment_id is required")
    if not recipient_wallet:
        raise ValueError("recipient_wallet is required")

    return {
        "id": payment_id,
        "sum": {
            "amount": float(amount_value),
            "currency": "643",
        },
        "paymentMethod": {
            "type": "Account",
            "accountId": "643",
        },
        "comment": comment,
        "fields": {
            "account": recipient_wallet,
        },
    }


class QiwiClient:
    def __init__(self, playwright: Playwright, base_url: str, token: str, timeout_ms: int = 15000) -> None:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        self._context = playwright.request.new_context(
            base_url=base_url.rstrip("/"),
            extra_http_headers=headers,
            timeout=timeout_ms,
        )

    def close(self) -> None:
        self._context.dispose()

    def get_payment_history(self, wallet: str, rows: int = 1) -> APIResponse:
        return self._context.get(f"/payment-history/v2/persons/{wallet}/payments", params={"rows": rows})

    def get_accounts(self, wallet: str, alias: str | None = None, timeout_ms: int | None = None) -> APIResponse:
        params: dict[str, Any] = {}
        if alias:
            params["alias"] = alias
        if timeout_ms:
            params["timeout"] = timeout_ms

        if params:
            return self._context.get(f"/funding-sources/v2/persons/{wallet}/accounts", params=params)
        return self._context.get(f"/funding-sources/v2/persons/{wallet}/accounts")

    def create_p2p_payment(self, payment_id: str, recipient_wallet: str, amount: Decimal | str = "1.00") -> APIResponse:
        return self._context.post(
            "/sinap/api/v2/terms/99/payments",
            data=build_p2p_payload(payment_id, recipient_wallet, amount),
        )

    def get_transaction(self, transaction_id: str, transaction_type: str = "OUT") -> APIResponse:
        return self._context.get(
            f"/payment-history/v2/transactions/{transaction_id}",
            params={"type": transaction_type},
        )

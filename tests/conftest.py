import os
from dataclasses import dataclass
import pytest
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from src.qiwi_client import QiwiClient


@dataclass(frozen=True)
class Settings:
    base_url: str
    token: str
    wallet: str
    recipient_wallet: str
    allow_real_payment: bool
    timeout_ms: int


def _enabled(value: str | None) -> bool:
    return (value or "").lower() in {"1", "true", "yes", "y"}


@pytest.fixture(scope="session")
def settings() -> Settings:
    load_dotenv()
    return Settings(
        base_url=os.getenv("QIWI_BASE_URL", "https://edge.qiwi.com"),
        token=os.getenv("QIWI_TOKEN", ""),
        wallet=os.getenv("QIWI_WALLET", ""),
        recipient_wallet=os.getenv("QIWI_RECIPIENT_WALLET", ""),
        allow_real_payment=_enabled(os.getenv("QIWI_ALLOW_REAL_PAYMENT")),
        timeout_ms=int(os.getenv("QIWI_TIMEOUT_MS", "15000")),
    )


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture()
def qiwi_client(settings: Settings, playwright_instance):
    client = QiwiClient(
        playwright=playwright_instance,
        base_url=settings.base_url,
        token=settings.token,
        timeout_ms=settings.timeout_ms,
    )
    try:
        yield client
    finally:
        client.close()


@pytest.fixture()
def live_settings(settings: Settings) -> Settings:
    if not settings.token or not settings.wallet:
        pytest.skip("QIWI_TOKEN and QIWI_WALLET are required for live tests")
    return settings


@pytest.fixture()
def payment_settings(live_settings: Settings) -> Settings:
    if not live_settings.recipient_wallet:
        pytest.skip("QIWI_RECIPIENT_WALLET is required for payment tests")
    if not live_settings.allow_real_payment:
        pytest.skip("set QIWI_ALLOW_REAL_PAYMENT=true to run real payment tests")
    return live_settings

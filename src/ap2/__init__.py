"""
AP2 (Agentic Payment Protocol) 技术栈
基于 x402 协议的 AI 智能体自主支付系统
"""

__version__ = "0.1.0"

from .types import (
    IntentMandate,
    PaymentRequest,
    PaymentResponse,
    Credential,
    Order,
    Product,
    SwapRequest,
    SwapResponse,
    SwapTransaction,
    SwapStatus,
)

from .merchant_agent import MerchantAgent
from .credential_provider import CredentialProvider
from .payment_agent import PaymentAgent
from .shopping_agent import ShoppingAgent
from .swap_agent import SwapAgent
from .deepseek_client import DeepSeekClient

__all__ = [
    "IntentMandate",
    "PaymentRequest",
    "PaymentResponse",
    "Credential",
    "Order",
    "Product",
    "SwapRequest",
    "SwapResponse",
    "SwapTransaction",
    "SwapStatus",
    "MerchantAgent",
    "CredentialProvider",
    "PaymentAgent",
    "ShoppingAgent",
    "SwapAgent",
    "DeepSeekClient",
]


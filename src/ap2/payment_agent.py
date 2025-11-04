"""
支付处理代理 (Payment Processing Agent)
负责处理支付请求，验证授权并执行支付
"""

from typing import Optional
from datetime import datetime
from loguru import logger

from .types import (
    PaymentRequest,
    PaymentResponse,
    PaymentStatus,
    IntentMandate
)
from .credential_provider import CredentialProvider


class PaymentAgent:
    """支付处理代理服务"""
    
    def __init__(self, credential_provider: CredentialProvider):
        self.credential_provider = credential_provider
        self.transactions: dict = {}
        logger.info("支付处理代理已启动")
    
    def process_payment(
        self,
        request: PaymentRequest,
        mandate: IntentMandate
    ) -> PaymentResponse:
        """
        处理支付请求
        验证 x402 协议的授权后执行支付
        """
        logger.info(f"开始处理支付请求: {request.request_id}")
        
        # 验证授权
        is_valid = self.credential_provider.validate_mandate(
            mandate_id=mandate.mandate_id,
            required_scope=["payment"],
            amount=request.amount
        )
        
        if not is_valid:
            logger.error(f"授权验证失败: {request.request_id}")
            return PaymentResponse(
                request_id=request.request_id,
                status=PaymentStatus.FAILED,
                amount=request.amount,
                currency=request.currency,
                message="授权验证失败：授权无效或已过期"
            )
        
        # 模拟支付处理
        transaction_id = f"txn_{datetime.now().timestamp()}"
        
        # 模拟支付成功（实际场景中这里会调用真实的支付网关）
        payment_success = self._simulate_payment_processing(request)
        
        if payment_success:
            status = PaymentStatus.COMPLETED
            message = "支付成功"
            self.transactions[transaction_id] = {
                "request_id": request.request_id,
                "order_id": request.order_id,
                "amount": request.amount,
                "status": status,
                "processed_at": datetime.now()
            }
            logger.info(f"支付成功: {request.request_id}, 交易ID: {transaction_id}")
        else:
            status = PaymentStatus.FAILED
            message = "支付处理失败"
            logger.error(f"支付失败: {request.request_id}")
        
        return PaymentResponse(
            request_id=request.request_id,
            transaction_id=transaction_id if payment_success else None,
            status=status,
            amount=request.amount,
            currency=request.currency,
            message=message
        )
    
    def _simulate_payment_processing(self, request: PaymentRequest) -> bool:
        """
        模拟支付处理
        在实际场景中，这里会调用真实的支付网关 API
        """
        # 模拟网络延迟
        import time
        time.sleep(0.5)
        
        # 模拟支付成功率（90%）
        import random
        return random.random() > 0.1
    
    def get_transaction(self, transaction_id: str) -> Optional[dict]:
        """获取交易信息"""
        return self.transactions.get(transaction_id)


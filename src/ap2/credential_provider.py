"""
凭证提供方 (Credential Provider)
负责验证和管理基于 x402 协议的凭证和授权
"""

from typing import Optional, Dict
from datetime import datetime, timedelta
from loguru import logger

from .types import Credential, IntentMandate


class CredentialProvider:
    """凭证提供方服务"""
    
    def __init__(self):
        self.credentials: Dict[str, Credential] = {}
        self.mandates: Dict[str, IntentMandate] = {}
        logger.info("凭证提供方服务已启动")
    
    def create_credential(
        self,
        user_id: str,
        scope: list,
        expires_in_hours: int = 24
    ) -> Credential:
        """创建新凭证"""
        credential_id = f"cred_{user_id}_{datetime.now().timestamp()}"
        credential = Credential(
            credential_id=credential_id,
            user_id=user_id,
            scope=scope,
            expires_at=datetime.now() + timedelta(hours=expires_in_hours)
        )
        self.credentials[credential_id] = credential
        logger.info(f"创建凭证: {credential_id} for user: {user_id}")
        return credential
    
    def validate_credential(self, credential_id: str) -> bool:
        """验证凭证是否有效"""
        credential = self.credentials.get(credential_id)
        if not credential:
            logger.warning(f"凭证不存在: {credential_id}")
            return False
        
        if credential.expires_at and credential.expires_at < datetime.now():
            logger.warning(f"凭证已过期: {credential_id}")
            return False
        
        logger.info(f"凭证验证成功: {credential_id}")
        return True
    
    def create_intent_mandate(
        self,
        user_id: str,
        intent: str,
        scope: list,
        merchant_id: str,
        amount_limit: Optional[float] = None,
        expires_in_hours: int = 1
    ) -> IntentMandate:
        """
        创建意图授权 (Intent Mandate)
        这是 x402 协议的核心功能
        """
        mandate_id = f"mandate_{user_id}_{datetime.now().timestamp()}"
        mandate = IntentMandate(
            mandate_id=mandate_id,
            user_id=user_id,
            intent=intent,
            scope=scope,
            amount_limit=amount_limit,
            merchant_id=merchant_id,
            expires_at=datetime.now() + timedelta(hours=expires_in_hours)
        )
        self.mandates[mandate_id] = mandate
        logger.info(f"创建意图授权: {mandate_id} - Intent: {intent}")
        return mandate
    
    def validate_mandate(
        self,
        mandate_id: str,
        required_scope: list,
        amount: Optional[float] = None
    ) -> bool:
        """
        验证意图授权是否有效且满足要求
        这是 x402 协议验证的核心逻辑
        """
        mandate = self.mandates.get(mandate_id)
        if not mandate:
            logger.warning(f"授权不存在: {mandate_id}")
            return False
        
        if not mandate.is_valid():
            logger.warning(f"授权已过期或无效: {mandate_id}")
            return False
        
        # 检查授权范围
        for scope_item in required_scope:
            if scope_item not in mandate.scope:
                logger.warning(
                    f"授权范围不足: {mandate_id}, "
                    f"需要: {scope_item}, 但授权范围: {mandate.scope}"
                )
                return False
        
        # 检查金额限制
        if amount and mandate.amount_limit:
            if amount > mandate.amount_limit:
                logger.warning(
                    f"金额超出限制: {mandate_id}, "
                    f"请求金额: {amount}, 限制: {mandate.amount_limit}"
                )
                return False
        
        logger.info(f"授权验证成功: {mandate_id}")
        return True
    
    def get_mandate(self, mandate_id: str) -> Optional[IntentMandate]:
        """获取授权信息"""
        return self.mandates.get(mandate_id)
    
    def get_credential(self, credential_id: str) -> Optional[Credential]:
        """获取凭证信息"""
        return self.credentials.get(credential_id)


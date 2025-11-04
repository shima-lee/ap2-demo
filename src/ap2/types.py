"""
AP2 类型定义
基于 x402 协议的数据结构
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class PaymentStatus(str, Enum):
    """支付状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class OrderStatus(str, Enum):
    """订单状态枚举"""
    CREATED = "created"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class Product(BaseModel):
    """商品信息"""
    id: str
    name: str
    description: str
    price: float
    currency: str = "USD"
    stock: int = 0
    category: Optional[str] = None


class Credential(BaseModel):
    """凭证信息（基于 x402 协议）"""
    credential_id: str
    user_id: str
    scope: List[str]  # 授权范围
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IntentMandate(BaseModel):
    """
    意图授权 (Intent Mandate)
    基于 x402 协议，允许 AI 智能体在限定范围内代表用户执行操作
    """
    mandate_id: str
    user_id: str
    intent: str  # 用户意图描述
    scope: List[str]  # 授权范围，例如: ["payment", "order_creation"]
    amount_limit: Optional[float] = None  # 金额限制
    currency: str = "USD"
    expires_at: datetime
    merchant_id: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    
    def is_valid(self) -> bool:
        """检查授权是否有效"""
        if self.expires_at < datetime.now():
            return False
        return True


class PaymentRequest(BaseModel):
    """支付请求"""
    request_id: str
    mandate_id: str  # 关联的 Intent Mandate
    order_id: str
    amount: float
    currency: str = "USD"
    payment_method: str  # 支付方式
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


class PaymentResponse(BaseModel):
    """支付响应"""
    request_id: str
    transaction_id: Optional[str] = None
    status: PaymentStatus
    amount: float
    currency: str
    message: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    processed_at: datetime = Field(default_factory=datetime.now)


class Order(BaseModel):
    """订单信息"""
    order_id: str
    user_id: str
    merchant_id: str
    products: List[Product]
    total_amount: float
    currency: str = "USD"
    status: OrderStatus = OrderStatus.CREATED
    mandate_id: Optional[str] = None  # 关联的 Intent Mandate
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ShoppingRequest(BaseModel):
    """购物请求"""
    user_id: str
    query: str  # 用户查询，例如："我想买一个笔记本电脑"
    filters: Dict[str, Any] = Field(default_factory=dict)
    max_results: int = 10


class ShoppingResponse(BaseModel):
    """购物响应"""
    request_id: str
    products: List[Product]
    recommendations: List[str] = Field(default_factory=list)  # AI 推荐理由
    total_count: int
    ai_thinking: Optional[Dict[str, Any]] = Field(default=None)  # DeepSeek 思考过程


class SwapStatus(str, Enum):
    """Swap状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SwapRequest(BaseModel):
    """Swap请求"""
    user_id: str
    query: str  # 用户查询，例如："我想用1个ETH换USDT"
    from_token: Optional[str] = None  # 源代币符号
    to_token: Optional[str] = None  # 目标代币符号
    amount: Optional[float] = None  # 交换数量
    amount_type: Optional[str] = None  # "from" 或 "to"，表示amount是from还是to的数量


class SwapResponse(BaseModel):
    """Swap响应"""
    request_id: str
    from_token: str  # 源代币
    to_token: str  # 目标代币
    from_amount: float  # 源代币数量
    to_amount: float  # 目标代币数量
    exchange_rate: float  # 汇率
    recommendations: List[str] = Field(default_factory=list)  # AI 推荐理由
    ai_thinking: Optional[Dict[str, Any]] = Field(default=None)  # DeepSeek 思考过程


class SwapTransaction(BaseModel):
    """Swap交易"""
    swap_id: str
    user_id: str
    from_token: str
    to_token: str
    from_amount: float
    to_amount: float
    exchange_rate: float
    status: SwapStatus = SwapStatus.PENDING
    mandate_id: Optional[str] = None  # 关联的 Intent Mandate
    transaction_hash: Optional[str] = None  # 区块链交易哈希
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


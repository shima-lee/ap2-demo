"""
购物代理 (Shopping Agent)
负责与用户交互，理解购物意图，生成推荐，并协调整个购物流程
"""

from typing import Optional, List
from datetime import datetime, timedelta
from loguru import logger

from .types import (
    ShoppingRequest,
    ShoppingResponse,
    Product,
    Order,
    PaymentRequest,
    IntentMandate
)
from .merchant_agent import MerchantAgent
from .credential_provider import CredentialProvider
from .payment_agent import PaymentAgent
from .deepseek_client import DeepSeekClient


class ShoppingAgent:
    """购物代理服务"""
    
    def __init__(
        self,
        merchant_agent: MerchantAgent,
        credential_provider: CredentialProvider,
        payment_agent: PaymentAgent,
        use_ai_recommendations: bool = True
    ):
        self.merchant_agent = merchant_agent
        self.credential_provider = credential_provider
        self.payment_agent = payment_agent
        self.use_ai_recommendations = use_ai_recommendations
        self.deepseek_client = DeepSeekClient() if use_ai_recommendations else None
        logger.info("购物代理已启动")
    
    def handle_shopping_query(self, user_id: str, query: str) -> ShoppingResponse:
        """
        处理用户购物查询
        这是购物代理的核心功能
        """
        logger.info(f"处理购物查询: user={user_id}, query='{query}'")
        
        request = ShoppingRequest(
            user_id=user_id,
            query=query,
            max_results=10
        )
        
        # 搜索商品
        response = self.merchant_agent.search_products(request)
        
        # 使用 DeepSeek 生成个性化推荐理由
        recommendation_thinking = None
        if response.products and self.use_ai_recommendations and self.deepseek_client and self.deepseek_client.is_available():
            try:
                products_dict = [
                    {
                        "name": p.name,
                        "description": p.description,
                        "price": p.price,
                        "category": p.category or ""
                    }
                    for p in response.products
                ]
                
                ai_result = self.deepseek_client.generate_recommendations(
                    user_query=query,
                    products=products_dict
                )
                
                ai_recommendations = ai_result.get("recommendations", [])
                recommendation_thinking = ai_result.get("ai_thinking")
                
                # 将 AI 生成的推荐理由添加到现有推荐中
                if ai_recommendations:
                    response.recommendations.extend(ai_recommendations)
                    logger.info(f"DeepSeek 生成了 {len(ai_recommendations)} 条推荐理由")
            except Exception as e:
                logger.warning(f"生成 AI 推荐理由失败: {e}")
                recommendation_thinking = {
                    "status": "failed",
                    "error": str(e)
                }
                # 如果 AI 失败，使用默认推荐
                if response.products:
                    response.recommendations.append(
                        f"为您推荐 {len(response.products)} 款商品，"
                        "它们都符合您的需求"
                    )
        elif response.products:
            # 没有 AI 或 AI 不可用时，使用默认推荐
            response.recommendations.append(
                f"为您推荐 {len(response.products)} 款商品，"
                "它们都符合您的需求"
            )
        
        # 合并推荐理由的思考过程（如果有）
        if recommendation_thinking and response.ai_thinking:
            response.ai_thinking["recommendation_thinking"] = recommendation_thinking
        elif recommendation_thinking:
            if not response.ai_thinking:
                response.ai_thinking = {}
            response.ai_thinking["recommendation_thinking"] = recommendation_thinking
        
        return response
    
    def create_purchase_intent(
        self,
        user_id: str,
        product_ids: List[str],
        intent_description: str
    ) -> Optional[IntentMandate]:
        """
        创建购买意图授权
        这是 x402 协议的关键步骤：用户确认购买意图，生成授权
        """
        logger.info(
            f"创建购买意图: user={user_id}, "
            f"products={product_ids}, intent='{intent_description}'"
        )
        
        # 计算总金额
        total_amount = 0.0
        for product_id in product_ids:
            product = self.merchant_agent.get_product(product_id)
            if product:
                total_amount += product.price
        
        if total_amount == 0:
            logger.error("无法创建购买意图：商品总金额为 0")
            return None
        
        # 创建意图授权（Intent Mandate）
        # 授权范围：允许创建订单和支付
        mandate = self.credential_provider.create_intent_mandate(
            user_id=user_id,
            intent=intent_description,
            scope=["order_creation", "payment"],
            merchant_id=self.merchant_agent.merchant_id,
            amount_limit=total_amount * 1.1,  # 允许 10% 的误差
            expires_in_hours=1  # 1 小时内有效
        )
        
        logger.info(
            f"购买意图授权已创建: {mandate.mandate_id}, "
            f"金额限制: {mandate.amount_limit}"
        )
        
        return mandate
    
    def execute_purchase(
        self,
        user_id: str,
        product_ids: List[str],
        mandate_id: str,
        payment_method: str = "credit_card"
    ) -> dict:
        """
        执行购买流程
        这是 AP2 交互主链路的完整流程：
        1. 验证授权
        2. 创建订单
        3. 处理支付
        4. 确认订单
        """
        logger.info(f"开始执行购买流程: user={user_id}, mandate={mandate_id}")
        
        # 1. 获取并验证授权
        mandate = self.credential_provider.get_mandate(mandate_id)
        if not mandate:
            return {
                "success": False,
                "error": "授权不存在"
            }
        
        if not mandate.is_valid():
            return {
                "success": False,
                "error": "授权已过期或无效"
            }
        
        # 2. 创建订单
        order = self.merchant_agent.create_order(
            user_id=user_id,
            product_ids=product_ids,
            mandate_id=mandate_id
        )
        
        if not order:
            return {
                "success": False,
                "error": "订单创建失败"
            }
        
        logger.info(f"订单已创建: {order.order_id}, 总金额: {order.total_amount}")
        
        # 3. 处理支付
        payment_request = PaymentRequest(
            request_id=f"pay_req_{datetime.now().timestamp()}",
            mandate_id=mandate_id,
            order_id=order.order_id,
            amount=order.total_amount,
            currency=order.currency,
            payment_method=payment_method
        )
        
        payment_response = self.payment_agent.process_payment(
            request=payment_request,
            mandate=mandate
        )
        
        if payment_response.status != "completed":
            return {
                "success": False,
                "error": f"支付失败: {payment_response.message}",
                "order_id": order.order_id,
                "payment_status": payment_response.status
            }
        
        logger.info(f"支付成功: {payment_response.transaction_id}")
        
        # 4. 确认订单
        self.merchant_agent.confirm_order(order.order_id)
        
        return {
            "success": True,
            "order_id": order.order_id,
            "transaction_id": payment_response.transaction_id,
            "total_amount": order.total_amount,
            "currency": order.currency,
            "products": [p.name for p in order.products]
        }
    
    def get_recommendations(self, user_id: str, query: str) -> List[str]:
        """
        获取商品推荐
        在实际场景中，这里可以使用 AI 模型生成个性化推荐
        """
        response = self.handle_shopping_query(user_id, query)
        
        recommendations = []
        for product in response.products[:3]:  # 返回前 3 个推荐
            recommendations.append(
                f"{product.name} - ¥{product.price} - {product.description}"
            )
        
        return recommendations


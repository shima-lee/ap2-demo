"""
商家代理 (Merchant Agent)
负责商品管理、订单处理和与购物代理的交互
"""

from typing import List, Optional, Dict
from datetime import datetime
from loguru import logger

from .types import Product, Order, OrderStatus, ShoppingRequest, ShoppingResponse
from .deepseek_client import DeepSeekClient


class MerchantAgent:
    """商家代理服务"""
    
    def __init__(self, merchant_id: str = "merchant_001", use_ai: bool = True):
        self.merchant_id = merchant_id
        self.products: Dict[str, Product] = {}
        self.orders: Dict[str, Order] = {}
        self.use_ai = use_ai
        self.deepseek_client = DeepSeekClient() if use_ai else None
        self._init_sample_products()
        
        # 检查并报告 DeepSeek API 状态
        ai_status = "禁用"
        if use_ai:
            if self.deepseek_client and self.deepseek_client.is_available():
                ai_status = "启用 ✅"
            else:
                ai_status = "配置缺失 ⚠️ (请设置 DEEPSEEK_API_KEY)"
        
        logger.info(f"商家代理已启动: {merchant_id}, AI搜索: {ai_status}")
    
    def _init_sample_products(self):
        """初始化示例商品"""
        sample_products = [
            Product(
                id="prod_001",
                name="MacBook Pro 16英寸",
                description="Apple M3 Pro 芯片，36GB 内存，1TB SSD",
                price=24999.0,
                currency="CNY",
                stock=10,
                category="笔记本电脑"
            ),
            Product(
                id="prod_002",
                name="iPhone 15 Pro",
                description="6.1英寸 Super Retina XDR 显示屏，256GB",
                price=8999.0,
                currency="CNY",
                stock=20,
                category="手机"
            ),
            Product(
                id="prod_003",
                name="AirPods Pro",
                description="主动降噪，空间音频，MagSafe 充电盒",
                price=1899.0,
                currency="CNY",
                stock=50,
                category="耳机"
            ),
            Product(
                id="prod_004",
                name="iPad Air",
                description="M2 芯片，11英寸 Liquid Retina 显示屏，256GB",
                price=4799.0,
                currency="CNY",
                stock=15,
                category="平板电脑"
            ),
        ]
        for product in sample_products:
            self.products[product.id] = product
    
    def search_products(self, request: ShoppingRequest) -> ShoppingResponse:
        """搜索商品 - 优先使用 DeepSeek AI 进行智能搜索"""
        query = request.query.lower()
        matched_products = []
        recommendations = []
        
        # 将所有商品转换为字典格式供 AI 使用
        all_products_dict = [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "price": p.price,
                "category": p.category or ""
            }
            for p in self.products.values()
        ]
        
        # 优先使用 DeepSeek AI 进行智能搜索
        ai_thinking = None
        use_ai_search = False
        
        # 检查 DeepSeek API 是否可用
        if self.use_ai and self.deepseek_client:
            if self.deepseek_client.is_available():
                use_ai_search = True
                logger.info(f"🔍 使用 DeepSeek AI 进行智能搜索: '{request.query}'")
                try:
                    ai_result = self.deepseek_client.search_products(
                        user_query=request.query,  # 使用原始查询，保留大小写和完整语义
                        products=all_products_dict,
                        max_results=request.max_results
                    )
                    
                    matched_ids = ai_result.get("matched_product_ids", [])
                    recommendations = ai_result.get("recommendations", [])
                    ai_thinking = ai_result.get("ai_thinking")  # 保存思考过程
                    
                    # 根据 AI 返回的 ID 获取商品
                    for product_id in matched_ids:
                        if product_id in self.products:
                            matched_products.append(self.products[product_id])
                    
                    logger.info(f"✅ DeepSeek AI 搜索完成，找到 {len(matched_products)} 个商品")
                except Exception as e:
                    logger.error(f"❌ DeepSeek AI 搜索失败: {e}", exc_info=True)
                    # AI 搜索失败时，回退到基础搜索
                    logger.warning("⚠️ 回退到基础搜索方法")
                    matched_products = self._fallback_search(query, request.max_results)
                    recommendations = [f"找到 {len(matched_products)} 个匹配的商品（使用基础搜索）"]
                    ai_thinking = {
                        "status": "failed",
                        "error": str(e),
                        "message": "AI 搜索失败，使用基础搜索",
                        "fallback_used": True
                    }
            else:
                logger.warning("⚠️ DeepSeek API Key 未配置，使用基础搜索")
                matched_products = self._fallback_search(query, request.max_results)
                recommendations = [
                    f"找到 {len(matched_products)} 个匹配的商品",
                    "这些商品符合您的搜索条件（未使用AI搜索）"
                ]
                ai_thinking = {
                    "status": "disabled",
                    "message": "DeepSeek API Key 未配置，使用基础搜索",
                    "hint": "请设置 DEEPSEEK_API_KEY 环境变量以启用AI搜索"
                }
        else:
            logger.warning("⚠️ AI 搜索功能未启用，使用基础搜索")
            matched_products = self._fallback_search(query, request.max_results)
            recommendations = [
                f"找到 {len(matched_products)} 个匹配的商品",
                "这些商品符合您的搜索条件（未使用AI搜索）"
            ]
            ai_thinking = {
                "status": "disabled",
                "message": "AI 搜索未启用，使用基础搜索"
            }
        
        if not recommendations:
            recommendations = [f"为您找到 {len(matched_products)} 个相关商品"]
        
        search_method = "DeepSeek AI" if use_ai_search and matched_products else "基础搜索"
        logger.info(f"📊 搜索完成 - 方法: {search_method}, 查询: '{request.query}', 结果: {len(matched_products)} 个商品")
        
        return ShoppingResponse(
            request_id=f"req_{datetime.now().timestamp()}",
            products=matched_products,
            recommendations=recommendations,
            total_count=len(matched_products),
            ai_thinking=ai_thinking
        )
    
    def _fallback_search(self, query: str, max_results: int) -> List[Product]:
        """基础搜索方法（当 AI 不可用时使用）"""
        matched_products = []
        
        # 关键词映射
        keyword_mapping = {
            "笔记本": ["prod_001"],  # MacBook Pro
            "电脑": ["prod_001", "prod_004"],  # MacBook Pro, iPad
            "手机": ["prod_002"],  # iPhone
            "耳机": ["prod_003"],  # AirPods
            "平板": ["prod_004"],  # iPad
            "苹果": ["prod_001", "prod_002", "prod_003", "prod_004"],  # 所有 Apple 产品
        }
        
        # 检查关键词映射
        matched_ids = set()
        for keyword, product_ids in keyword_mapping.items():
            if keyword in query:
                matched_ids.update(product_ids)
        
        # 如果关键词映射没有匹配，进行文本搜索
        if not matched_ids:
            for product in self.products.values():
                # 简单的关键词匹配
                if (query in product.name.lower() or 
                    query in product.description.lower() or
                    (product.category and query in product.category.lower())):
                    matched_ids.add(product.id)
        
        # 获取匹配的商品
        for product_id in matched_ids:
            if product_id in self.products:
                matched_products.append(self.products[product_id])
        
        # 限制结果数量
        return matched_products[:max_results]
    
    def get_product(self, product_id: str) -> Optional[Product]:
        """获取单个商品信息"""
        return self.products.get(product_id)
    
    def list_products(self, category: Optional[str] = None) -> List[Product]:
        """列出商品"""
        if category:
            return [
                p for p in self.products.values()
                if p.category == category
            ]
        return list(self.products.values())
    
    def create_order(
        self,
        user_id: str,
        product_ids: List[str],
        mandate_id: Optional[str] = None
    ) -> Optional[Order]:
        """创建订单"""
        order_products = []
        total_amount = 0.0
        currency = "CNY"
        
        for product_id in product_ids:
            product = self.products.get(product_id)
            if not product:
                logger.warning(f"商品不存在: {product_id}")
                continue
            
            if product.stock <= 0:
                logger.warning(f"商品库存不足: {product_id}")
                continue
            
            order_products.append(product)
            total_amount += product.price
        
        if not order_products:
            logger.error("无法创建订单：没有有效商品")
            return None
        
        order_id = f"order_{user_id}_{datetime.now().timestamp()}"
        order = Order(
            order_id=order_id,
            user_id=user_id,
            merchant_id=self.merchant_id,
            products=order_products,
            total_amount=total_amount,
            currency=currency,
            mandate_id=mandate_id,
            status=OrderStatus.CREATED
        )
        
        self.orders[order_id] = order
        logger.info(f"创建订单: {order_id}, 总金额: {total_amount} {currency}")
        
        return order
    
    def confirm_order(self, order_id: str) -> bool:
        """确认订单"""
        order = self.orders.get(order_id)
        if not order:
            logger.warning(f"订单不存在: {order_id}")
            return False
        
        if order.status != OrderStatus.CREATED:
            logger.warning(f"订单状态不允许确认: {order_id}, 当前状态: {order.status}")
            return False
        
        order.status = OrderStatus.CONFIRMED
        logger.info(f"订单已确认: {order_id}")
        return True
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单信息"""
        return self.orders.get(order_id)
    
    def list_orders(self, user_id: Optional[str] = None) -> List[Order]:
        """列出订单"""
        if user_id:
            return [o for o in self.orders.values() if o.user_id == user_id]
        return list(self.orders.values())


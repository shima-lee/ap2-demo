"""
AP2 Demo API 服务器
提供 RESTful API 接口供前端调用
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
import uvicorn
import os
from loguru import logger

# 尝试加载 .env 文件
try:
    from dotenv import load_dotenv
    load_dotenv()
    load_dotenv('config/.env')
except ImportError:
    pass

from src.ap2 import (
    MerchantAgent,
    CredentialProvider,
    PaymentAgent,
    ShoppingAgent,
    SwapAgent
)

# 全局实例（在实际应用中应该使用依赖注入）
merchant_agent = None
credential_provider = None
payment_agent = None
shopping_agent = None
swap_agent = None


# 初始化应用
app = FastAPI(title="AP2 Demo API", version="1.0.0")

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求/响应模型
class ShoppingQueryRequest(BaseModel):
    user_id: str
    query: str


class ProductSelectionRequest(BaseModel):
    user_id: str
    product_ids: List[str]
    intent_description: Optional[str] = None


class PurchaseRequest(BaseModel):
    user_id: str
    product_ids: List[str]
    mandate_id: str
    payment_method: str = "credit_card"


class SwapQueryRequest(BaseModel):
    user_id: str
    query: str


class SwapCreateIntentRequest(BaseModel):
    user_id: str
    from_token: str
    to_token: str
    from_amount: float
    to_amount: float


class SwapExecuteRequest(BaseModel):
    user_id: str
    from_token: str
    to_token: str
    from_amount: float
    to_amount: float
    mandate_id: str


class FlowStep(BaseModel):
    step_id: int
    step_name: str
    status: str  # pending, processing, completed, failed
    message: str
    timestamp: datetime
    data: Optional[Dict[str, Any]] = None


class FlowStatus(BaseModel):
    current_step: int
    steps: List[FlowStep]
    result: Optional[Dict[str, Any]] = None


# 全局流程状态（实际应用中应该使用 Redis 或数据库）
flow_statuses: Dict[str, FlowStatus] = {}


def init_agents():
    """初始化所有代理"""
    global merchant_agent, credential_provider, payment_agent, shopping_agent, swap_agent
    
    if merchant_agent is None:
        import os
        # 检查是否启用 AI
        use_ai = bool(os.getenv("DEEPSEEK_API_KEY"))
        
        merchant_agent = MerchantAgent(use_ai=use_ai)
        credential_provider = CredentialProvider()
        payment_agent = PaymentAgent(credential_provider)
        shopping_agent = ShoppingAgent(
            merchant_agent=merchant_agent,
            credential_provider=credential_provider,
            payment_agent=payment_agent,
            use_ai_recommendations=use_ai
        )
        swap_agent = SwapAgent(
            credential_provider=credential_provider,
            use_ai=use_ai
        )
        logger.info(f"AP2 组件初始化完成，AI搜索: {'启用' if use_ai else '禁用'}")


def create_flow_status(session_id: str) -> FlowStatus:
    """创建流程状态"""
    steps = [
        FlowStep(
            step_id=1,
            step_name="用户发起购物查询",
            status="pending",
            message="等待用户输入",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=2,
            step_name="商品搜索与匹配",
            status="pending",
            message="等待搜索",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=3,
            step_name="展示商品推荐",
            status="pending",
            message="等待推荐",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=4,
            step_name="用户确认购买意图",
            status="pending",
            message="等待用户确认",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=5,
            step_name="创建意图授权 (Intent Mandate)",
            status="pending",
            message="等待创建授权",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=6,
            step_name="验证授权有效性",
            status="pending",
            message="等待验证",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=7,
            step_name="创建订单",
            status="pending",
            message="等待创建订单",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=8,
            step_name="处理支付",
            status="pending",
            message="等待支付",
            timestamp=datetime.now()
        ),
        FlowStep(
            step_id=9,
            step_name="确认订单",
            status="pending",
            message="等待确认",
            timestamp=datetime.now()
        ),
    ]
    
    return FlowStatus(
        current_step=0,
        steps=steps,
        result=None
    )


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    init_agents()


@app.get("/")
async def root():
    """根路径"""
    return {"message": "AP2 Demo API", "version": "1.0.0"}


@app.get("/api/products", response_model=List[Dict])
async def get_products():
    """获取所有商品列表"""
    init_agents()
    products = merchant_agent.list_products()
    return [product.dict() for product in products]


@app.post("/api/shopping/query")
async def search_products(request: ShoppingQueryRequest):
    """搜索商品"""
    init_agents()
    
    session_id = f"{request.user_id}_{datetime.now().timestamp()}"
    flow_status = create_flow_status(session_id)
    flow_statuses[session_id] = flow_status
    
    try:
        # 步骤 1: 用户发起购物查询
        flow_status.steps[0].status = "completed"
        flow_status.steps[0].message = f"用户查询: {request.query}"
        flow_status.steps[0].timestamp = datetime.now()
        flow_status.current_step = 1
        
        # 步骤 2: 商品搜索
        flow_status.steps[1].status = "processing"
        flow_status.steps[1].timestamp = datetime.now()
        
        shopping_response = shopping_agent.handle_shopping_query(
            request.user_id,
            request.query
        )
        
        flow_status.steps[1].status = "completed"
        flow_status.steps[1].message = f"找到 {shopping_response.total_count} 个商品"
        flow_status.steps[1].data = {
            "product_count": shopping_response.total_count
        }
        flow_status.current_step = 2
        
        # 步骤 3: 展示推荐
        flow_status.steps[2].status = "completed"
        flow_status.steps[2].message = "商品推荐已生成"
        flow_status.steps[2].data = {
            "recommendations": shopping_response.recommendations
        }
        
        return {
            "session_id": session_id,
            "products": [p.dict() for p in shopping_response.products],
            "recommendations": shopping_response.recommendations,
            "total_count": shopping_response.total_count,
            "flow_status": flow_status.dict(),
            "ai_thinking": shopping_response.ai_thinking  # 添加 DeepSeek 思考过程
        }
    except Exception as e:
        logger.error(f"搜索商品失败: {e}")
        flow_status.steps[1].status = "failed"
        flow_status.steps[1].message = f"搜索失败: {str(e)}"
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/shopping/create-intent")
async def create_purchase_intent(request: ProductSelectionRequest):
    """创建购买意图授权"""
    init_agents()
    
    try:
        # 计算总金额
        total_amount = 0.0
        products = []
        for product_id in request.product_ids:
            product = merchant_agent.get_product(product_id)
            if product:
                total_amount += product.price
                products.append(product)
        
        if total_amount == 0:
            raise HTTPException(status_code=400, detail="商品总金额为 0")
        
        # 生成意图描述
        if not request.intent_description:
            product_names = [p.name for p in products]
            intent_description = f"购买 {', '.join(product_names)}，总价 ¥{total_amount}"
        else:
            intent_description = request.intent_description
        
        # 步骤 4: 用户确认购买意图
        # 这里假设已经确认，直接创建授权
        
        # 步骤 5: 创建意图授权
        mandate = shopping_agent.create_purchase_intent(
            user_id=request.user_id,
            product_ids=request.product_ids,
            intent_description=intent_description
        )
        
        if not mandate:
            raise HTTPException(status_code=500, detail="创建授权失败")
        
        return {
            "mandate_id": mandate.mandate_id,
            "intent": mandate.intent,
            "scope": mandate.scope,
            "amount_limit": mandate.amount_limit,
            "expires_at": mandate.expires_at.isoformat(),
            "products": [p.dict() for p in products],
            "total_amount": total_amount
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建购买意图失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/shopping/purchase")
async def execute_purchase(request: PurchaseRequest):
    """执行购买流程"""
    init_agents()
    
    session_id = f"{request.user_id}_{datetime.now().timestamp()}"
    flow_status = create_flow_status(session_id)
    flow_statuses[session_id] = flow_status
    
    try:
        # 步骤 6: 验证授权
        flow_status.steps[5].status = "processing"
        flow_status.steps[5].timestamp = datetime.now()
        
        mandate = credential_provider.get_mandate(request.mandate_id)
        if not mandate:
            flow_status.steps[5].status = "failed"
            flow_status.steps[5].message = "授权不存在"
            raise HTTPException(status_code=400, detail="授权不存在")
        
        if not mandate.is_valid():
            flow_status.steps[5].status = "failed"
            flow_status.steps[5].message = "授权已过期"
            raise HTTPException(status_code=400, detail="授权已过期")
        
        flow_status.steps[5].status = "completed"
        flow_status.steps[5].message = "授权验证成功"
        flow_status.current_step = 6
        
        # 步骤 7: 创建订单
        flow_status.steps[6].status = "processing"
        flow_status.steps[6].timestamp = datetime.now()
        
        order = merchant_agent.create_order(
            user_id=request.user_id,
            product_ids=request.product_ids,
            mandate_id=request.mandate_id
        )
        
        if not order:
            flow_status.steps[6].status = "failed"
            flow_status.steps[6].message = "订单创建失败"
            raise HTTPException(status_code=500, detail="订单创建失败")
        
        flow_status.steps[6].status = "completed"
        flow_status.steps[6].message = f"订单已创建: {order.order_id}"
        flow_status.steps[6].data = {
            "order_id": order.order_id,
            "total_amount": order.total_amount
        }
        flow_status.current_step = 7
        
        # 步骤 8: 处理支付
        flow_status.steps[7].status = "processing"
        flow_status.steps[7].timestamp = datetime.now()
        
        from src.ap2.types import PaymentRequest
        payment_request = PaymentRequest(
            request_id=f"pay_req_{datetime.now().timestamp()}",
            mandate_id=request.mandate_id,
            order_id=order.order_id,
            amount=order.total_amount,
            currency=order.currency,
            payment_method=request.payment_method
        )
        
        payment_response = payment_agent.process_payment(
            request=payment_request,
            mandate=mandate
        )
        
        if payment_response.status != "completed":
            flow_status.steps[7].status = "failed"
            flow_status.steps[7].message = f"支付失败: {payment_response.message}"
            return {
                "success": False,
                "error": payment_response.message,
                "order_id": order.order_id,
                "payment_status": payment_response.status,
                "flow_status": flow_status.dict()
            }
        
        flow_status.steps[7].status = "completed"
        flow_status.steps[7].message = f"支付成功: {payment_response.transaction_id}"
        flow_status.steps[7].data = {
            "transaction_id": payment_response.transaction_id
        }
        flow_status.current_step = 8
        
        # 步骤 9: 确认订单
        flow_status.steps[8].status = "processing"
        flow_status.steps[8].timestamp = datetime.now()
        
        merchant_agent.confirm_order(order.order_id)
        
        flow_status.steps[8].status = "completed"
        flow_status.steps[8].message = "订单已确认"
        flow_status.current_step = 9
        
        result = {
            "success": True,
            "order_id": order.order_id,
            "transaction_id": payment_response.transaction_id,
            "total_amount": order.total_amount,
            "currency": order.currency,
            "products": [p.name for p in order.products]
        }
        
        flow_status.result = result
        
        return {
            "success": True,
            **result,
            "flow_status": flow_status.dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"执行购买失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/flow/{session_id}")
async def get_flow_status(session_id: str):
    """获取流程状态"""
    flow_status = flow_statuses.get(session_id)
    if not flow_status:
        raise HTTPException(status_code=404, detail="流程状态不存在")
    return flow_status.dict()


@app.get("/api/swap/tokens")
async def get_supported_tokens():
    """获取支持的代币列表"""
    init_agents()
    tokens = swap_agent.get_supported_tokens()
    return {"tokens": tokens}


@app.post("/api/swap/query")
async def query_swap(request: SwapQueryRequest):
    """查询swap信息"""
    init_agents()
    
    try:
        swap_response = swap_agent.handle_swap_query(
            request.user_id,
            request.query
        )

        print(swap_response)
        return {
            "from_token": swap_response.from_token,
            "to_token": swap_response.to_token,
            "from_amount": swap_response.from_amount,
            "to_amount": swap_response.to_amount,
            "exchange_rate": swap_response.exchange_rate,
            "recommendations": swap_response.recommendations,
            "ai_thinking": swap_response.ai_thinking
        }
    except Exception as e:
        logger.error(f"查询swap失败: {e}", exc_info=True)
        # 即使解析失败，也尝试返回一个有用的错误响应
        import traceback
        error_detail = str(e)
        if len(error_detail) > 200:
            error_detail = error_detail[:200] + "..."
        raise HTTPException(
            status_code=500, 
            detail=f"查询swap失败: {error_detail}。请检查您的查询格式，例如：'我想用1个ETH换USDT'"
        )


@app.post("/api/swap/create-intent")
async def create_swap_intent(request: SwapCreateIntentRequest):
    """创建swap意图授权"""
    init_agents()
    
    try:
        mandate = swap_agent.create_swap_intent(
            user_id=request.user_id,
            from_token=request.from_token,
            to_token=request.to_token,
            from_amount=request.from_amount,
            to_amount=request.to_amount
        )
        
        if not mandate:
            raise HTTPException(status_code=500, detail="创建授权失败")
        
        return {
            "mandate_id": mandate.mandate_id,
            "intent": mandate.intent,
            "scope": mandate.scope,
            "amount_limit": mandate.amount_limit,
            "expires_at": mandate.expires_at.isoformat(),
            "from_token": request.from_token,
            "to_token": request.to_token,
            "from_amount": request.from_amount,
            "to_amount": request.to_amount
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"创建swap意图失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/swap/execute")
async def execute_swap(request: SwapExecuteRequest):
    """执行swap交易"""
    init_agents()
    
    try:
        # 验证授权
        mandate = credential_provider.get_mandate(request.mandate_id)
        if not mandate:
            raise HTTPException(status_code=400, detail="授权不存在")
        
        if not mandate.is_valid():
            raise HTTPException(status_code=400, detail="授权已过期")
        
        # 执行swap
        swap_transaction = swap_agent.execute_swap(
            user_id=request.user_id,
            from_token=request.from_token,
            to_token=request.to_token,
            from_amount=request.from_amount,
            to_amount=request.to_amount,
            mandate_id=request.mandate_id
        )
        
        return {
            "success": True,
            "swap_id": swap_transaction.swap_id,
            "transaction_hash": swap_transaction.transaction_hash,
            "from_token": swap_transaction.from_token,
            "to_token": swap_transaction.to_token,
            "from_amount": swap_transaction.from_amount,
            "to_amount": swap_transaction.to_amount,
            "exchange_rate": swap_transaction.exchange_rate,
            "status": swap_transaction.status
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"执行swap失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)


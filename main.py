"""
AP2 演示主程序
演示基于 x402 协议的 AP2 交互主链路
"""

import json
import os
from loguru import logger
from datetime import datetime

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
    ShoppingAgent
)


def print_separator():
    """打印分隔线"""
    print("\n" + "=" * 80 + "\n")


def demo_shopping_flow():
    """演示完整的购物流程"""
    print_separator()
    print("🚀 AP2 技术栈演示 - 基于 x402 协议的交互主链路")
    print_separator()
    
    # 初始化所有组件
    logger.info("初始化 AP2 组件...")
    
    # 检查是否启用 AI（从环境变量读取）
    import os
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
    
    user_id = "user_001"
    
    # ========== 步骤 1: 用户发起购物查询 ==========
    print("📱 步骤 1: 用户发起购物查询")
    print(f"用户: {user_id}")
    print("查询: '我想买一个笔记本电脑'")
    print_separator()
    
    query = "我想买一个笔记本电脑"
    shopping_response = shopping_agent.handle_shopping_query(user_id, query)
    
    print(f"✅ 找到 {shopping_response.total_count} 个匹配的商品:")
    for i, product in enumerate(shopping_response.products, 1):
        print(f"  {i}. {product.name}")
        print(f"     价格: ¥{product.price}")
        print(f"     描述: {product.description}")
        print()
    
    if shopping_response.recommendations:
        print("💡 AI 推荐理由:")
        for rec in shopping_response.recommendations:
            print(f"  - {rec}")
    
    print_separator()
    
    # ========== 步骤 2: 用户选择商品并创建购买意图 ==========
    print("🛒 步骤 2: 用户选择商品并创建购买意图授权 (Intent Mandate)")
    print("用户选择: MacBook Pro 16英寸")
    print_separator()
    
    selected_product_id = "prod_001"
    product = merchant_agent.get_product(selected_product_id)
    
    if not product:
        print("❌ 商品不存在")
        return
    
    print(f"选中的商品: {product.name}")
    print(f"价格: ¥{product.price}")
    print()
    
    intent_description = f"购买 {product.name}，价格 ¥{product.price}"
    mandate = shopping_agent.create_purchase_intent(
        user_id=user_id,
        product_ids=[selected_product_id],
        intent_description=intent_description
    )
    
    if not mandate:
        print("❌ 创建购买意图失败")
        return
    
    print("✅ 意图授权 (Intent Mandate) 已创建:")
    print(f"  授权ID: {mandate.mandate_id}")
    print(f"  用户意图: {mandate.intent}")
    print(f"  授权范围: {', '.join(mandate.scope)}")
    print(f"  金额限制: ¥{mandate.amount_limit}")
    print(f"  有效期至: {mandate.expires_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("📋 这是 x402 协议的核心：用户授权 AI 智能体在限定范围内代表用户执行操作")
    print_separator()
    
    # ========== 步骤 3: 执行购买流程 ==========
    print("💳 步骤 3: 执行购买流程（验证授权 → 创建订单 → 处理支付 → 确认订单）")
    print_separator()
    
    print("🔄 正在处理...")
    result = shopping_agent.execute_purchase(
        user_id=user_id,
        product_ids=[selected_product_id],
        mandate_id=mandate.mandate_id,
        payment_method="credit_card"
    )
    
    print_separator()
    
    if result["success"]:
        print("✅ 购买成功！")
        print(f"  订单ID: {result['order_id']}")
        print(f"  交易ID: {result['transaction_id']}")
        print(f"  总金额: ¥{result['total_amount']}")
        print(f"  商品: {', '.join(result['products'])}")
        print()
        print("📊 完整流程总结:")
        print("  1. ✅ 用户发起购物查询")
        print("  2. ✅ 购物代理搜索并推荐商品")
        print("  3. ✅ 用户确认购买意图，生成 Intent Mandate (x402 协议)")
        print("  4. ✅ 凭证提供方验证授权")
        print("  5. ✅ 商家代理创建订单")
        print("  6. ✅ 支付处理代理验证授权并执行支付")
        print("  7. ✅ 商家代理确认订单")
    else:
        print(f"❌ 购买失败: {result.get('error', '未知错误')}")
    
    print_separator()
    
    # ========== 步骤 4: 查看订单详情 ==========
    if result.get("success"):
        print("📦 步骤 4: 查看订单详情")
        print_separator()
        
        order = merchant_agent.get_order(result["order_id"])
        if order:
            print(f"订单ID: {order.order_id}")
            print(f"状态: {order.status.value}")
            print(f"总金额: ¥{order.total_amount} {order.currency}")
            print(f"创建时间: {order.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"关联授权: {order.mandate_id}")
            print()
            print("商品列表:")
            for product in order.products:
                print(f"  - {product.name}: ¥{product.price}")
        
        print_separator()


def demo_credential_validation():
    """演示凭证验证流程"""
    print_separator()
    print("🔐 演示: x402 协议授权验证流程")
    print_separator()
    
    credential_provider = CredentialProvider()
    user_id = "user_002"
    
    # 创建授权
    mandate = credential_provider.create_intent_mandate(
        user_id=user_id,
        intent="购买商品",
        scope=["payment", "order_creation"],
        merchant_id="merchant_001",
        amount_limit=1000.0,
        expires_in_hours=1
    )
    
    print(f"创建授权: {mandate.mandate_id}")
    print(f"金额限制: ¥{mandate.amount_limit}")
    print()
    
    # 验证有效授权
    print("测试 1: 验证有效授权（金额在限制内）")
    is_valid = credential_provider.validate_mandate(
        mandate_id=mandate.mandate_id,
        required_scope=["payment"],
        amount=500.0
    )
    print(f"结果: {'✅ 验证通过' if is_valid else '❌ 验证失败'}")
    print()
    
    # 验证超出金额限制的授权
    print("测试 2: 验证超出金额限制的授权")
    is_valid = credential_provider.validate_mandate(
        mandate_id=mandate.mandate_id,
        required_scope=["payment"],
        amount=2000.0
    )
    print(f"结果: {'✅ 验证通过' if is_valid else '❌ 验证失败（预期：超出金额限制）'}")
    print()
    
    # 验证范围不足的授权
    print("测试 3: 验证授权范围不足的情况")
    is_valid = credential_provider.validate_mandate(
        mandate_id=mandate.mandate_id,
        required_scope=["admin"],  # 不在授权范围内
        amount=500.0
    )
    print(f"结果: {'✅ 验证通过' if is_valid else '❌ 验证失败（预期：授权范围不足）'}")
    print_separator()


if __name__ == "__main__":
    # 配置日志
    logger.remove()
    logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
        level="INFO"
    )
    
    try:
        # 运行主演示
        demo_shopping_flow()
        
        # 运行授权验证演示
        demo_credential_validation()
        
        print("\n🎉 演示完成！")
        print("\n💡 关键概念:")
        print("  - x402 协议: 允许 AI 智能体在用户授权下代表用户执行操作")
        print("  - Intent Mandate: 意图授权，定义授权范围和限制")
        print("  - AP2 组件: 商家代理、凭证提供方、支付处理代理、购物代理")
        print("  - 安全机制: 授权验证、金额限制、范围限制、时间限制")
        
    except KeyboardInterrupt:
        print("\n\n👋 演示已中断")
    except Exception as e:
        logger.error(f"演示过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


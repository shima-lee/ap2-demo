#!/usr/bin/env python3
"""
DeepSeek API 集成测试脚本
用于验证 DeepSeek API 配置是否正确
"""

import os
import sys

# 尝试加载 .env 文件
try:
    from dotenv import load_dotenv
    # 尝试从项目根目录和 config 目录加载 .env
    load_dotenv()
    load_dotenv('config/.env')
except ImportError:
    pass

from src.ap2.deepseek_client import DeepSeekClient

def test_deepseek_connection():
    """测试 DeepSeek API 连接"""
    print("=" * 60)
    print("🧪 DeepSeek API 集成测试")
    print("=" * 60)
    print()
    
    # 检查 API Key
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        print("❌ 错误: 未找到 DEEPSEEK_API_KEY 环境变量")
        print()
        print("请设置环境变量:")
        print("  export DEEPSEEK_API_KEY=sk-your-api-key")
        print()
        print("或者创建 config/.env 文件:")
        print("  DEEPSEEK_API_KEY=sk-your-api-key")
        return False
    
    print(f"✅ 找到 API Key: {api_key[:10]}...{api_key[-4:]}")
    print()
    
    # 创建客户端
    client = DeepSeekClient(api_key=api_key)
    
    if not client.is_available():
        print("❌ 错误: DeepSeek 客户端不可用")
        return False
    
    print("✅ DeepSeek 客户端初始化成功")
    print()
    
    # 测试简单的 API 调用
    print("📡 测试 API 连接...")
    messages = [
        {"role": "user", "content": "你好，请简单介绍一下你自己"}
    ]
    
    response = client.chat_completion(messages=messages, max_tokens=100)
    
    if not response:
        print("❌ API 调用失败")
        return False
    
    try:
        content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
        print("✅ API 调用成功")
        print()
        print("响应内容:")
        print(f"  {content[:100]}...")
        print()
        
        # 测试商品搜索功能
        print("🛒 测试商品搜索功能...")
        products = [
            {
                "id": "prod_001",
                "name": "MacBook Pro 16英寸",
                "description": "Apple M3 Pro 芯片，36GB 内存，1TB SSD",
                "price": 24999.0,
                "category": "笔记本电脑"
            },
            {
                "id": "prod_002",
                "name": "iPhone 15 Pro",
                "description": "6.1英寸 Super Retina XDR 显示屏，256GB",
                "price": 8999.0,
                "category": "手机"
            },
            {
                "id": "prod_003",
                "name": "AirPods Pro",
                "description": "主动降噪，空间音频，MagSafe 充电盒",
                "price": 1899.0,
                "category": "耳机"
            }
        ]
        
        search_result = client.search_products(
            user_query="我想买一个笔记本电脑",
            products=products,
            max_results=2
        )
        
        print("✅ 商品搜索测试完成")
        print()
        print("搜索结果:")
        print(f"  匹配商品ID: {search_result.get('matched_product_ids', [])}")
        print(f"  推荐理由: {search_result.get('recommendations', [])}")
        print()
        
        print("=" * 60)
        print("✅ 所有测试通过！DeepSeek API 集成正常")
        print("=" * 60)
        return True
        
    except Exception as e:
        print(f"❌ 解析响应失败: {e}")
        print(f"响应内容: {response}")
        return False


if __name__ == "__main__":
    success = test_deepseek_connection()
    sys.exit(0 if success else 1)


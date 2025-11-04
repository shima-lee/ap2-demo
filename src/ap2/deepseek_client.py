"""
DeepSeek API 客户端
用于智能商品搜索和推荐
"""

import os
import json
import requests
from typing import List, Dict, Optional, Any
from loguru import logger

# 尝试加载环境变量（如果安装了 python-dotenv）
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class DeepSeekClient:
    """DeepSeek API 客户端"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化 DeepSeek 客户端
        
        Args:
            api_key: DeepSeek API 密钥，如果不提供则从环境变量读取
        """
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY")
        self.api_url = "https://api.deepseek.com/chat/completions"
        self.model = "deepseek-chat"  # 可以使用 deepseek-chat 或 deepseek-reasoner
        
        if not self.api_key:
            logger.warning("DeepSeek API Key 未配置，将使用基础搜索功能")
    
    def is_available(self) -> bool:
        """检查 API 是否可用"""
        return self.api_key is not None
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
        stream: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        调用 DeepSeek Chat API
        
        Args:
            messages: 消息列表，格式为 [{"role": "user", "content": "..."}]
            temperature: 温度参数，控制输出随机性
            max_tokens: 最大生成 token 数
            stream: 是否使用流式输出
            
        Returns:
            API 响应结果，如果失败返回 None
        """
        if not self.is_available():
            return None
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        data = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"DeepSeek API 调用失败: {e}")
            return None
    
    def search_products(
        self,
        user_query: str,
        products: List[Dict[str, Any]],
        max_results: int = 10
    ) -> Dict[str, Any]:
        """
        使用 DeepSeek 进行智能商品搜索
        
        Args:
            user_query: 用户查询
            products: 商品列表，每个商品包含 id, name, description, price, category 等字段
            max_results: 最大返回结果数
            
        Returns:
            包含匹配商品ID列表、推荐理由和思考过程的字典
        """
        if not self.is_available():
            return {
                "matched_product_ids": [],
                "recommendations": ["DeepSeek API 未配置，使用基础搜索"],
                "ai_thinking": {
                    "status": "disabled",
                    "message": "DeepSeek API 未配置"
                }
            }
        
        # 构建商品信息字符串
        products_info = []
        for product in products:
            products_info.append(
                f"ID: {product['id']}, "
                f"名称: {product['name']}, "
                f"描述: {product['description']}, "
                f"价格: ¥{product['price']}, "
                f"分类: {product.get('category', 'N/A')}"
            )
        
        products_text = "\n".join(products_info)
        
        system_prompt = """你是一个专业的购物助手。根据用户的查询，从商品列表中选择最匹配的商品。
请仔细分析用户的需求，考虑商品名称、描述、分类等信息的匹配度。
返回 JSON 格式，包含：
1. matched_ids: 匹配的商品ID列表（按匹配度排序）
2. reasoning: 推荐理由（简要说明为什么推荐这些商品）

商品列表：
{products}"""

        user_prompt = f"""用户查询: {user_query}

请从上述商品列表中选择最匹配的商品，最多返回 {max_results} 个。
返回格式必须是有效的 JSON：
{{
    "matched_ids": ["prod_001", "prod_002"],
    "reasoning": "推荐理由..."
}}"""

        messages = [
            {"role": "system", "content": system_prompt.format(products=products_text)},
            {"role": "user", "content": user_prompt}
        ]
        
        # 记录发送给 DeepSeek 的内容
        ai_thinking = {
            "status": "processing",
            "step": "分析用户查询",
            "user_query": user_query,
            "products_count": len(products),
            "system_prompt": system_prompt.format(products=products_text),
            "user_prompt": user_prompt,
            "raw_response": None,
            "parsed_result": None,
            "error": None
        }
        
        response = self.chat_completion(
            messages=messages,
            temperature=0.3,  # 降低温度以获得更确定的结果
            max_tokens=500
        )
        
        if not response:
            ai_thinking["status"] = "failed"
            ai_thinking["error"] = "API 调用失败"
            return {
                "matched_product_ids": [],
                "recommendations": ["AI 搜索服务暂时不可用"],
                "ai_thinking": ai_thinking
            }
        
        try:
            # 获取原始响应
            raw_content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            ai_thinking["raw_response"] = raw_content
            ai_thinking["step"] = "解析 AI 响应"
            
            # 提取 token 使用信息
            usage = response.get("usage", {})
            ai_thinking["tokens"] = {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0)
            }
            
            content = raw_content
            
            # 尝试解析 JSON
            # DeepSeek 可能返回 markdown 代码块，需要提取 JSON
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
                ai_thinking["step"] = "从 Markdown 代码块中提取 JSON"
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                content = content[json_start:json_end].strip()
                ai_thinking["step"] = "从代码块中提取 JSON"
            
            result = json.loads(content)
            ai_thinking["parsed_result"] = result
            ai_thinking["status"] = "completed"
            ai_thinking["step"] = "匹配完成"
            
            return {
                "matched_product_ids": result.get("matched_ids", [])[:max_results],
                "recommendations": [result.get("reasoning", "AI 推荐的商品")],
                "ai_thinking": ai_thinking
            }
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            ai_thinking["status"] = "failed"
            ai_thinking["error"] = str(e)
            ai_thinking["step"] = "解析失败"
            logger.warning(f"解析 DeepSeek 响应失败: {e}, 响应内容: {raw_content if 'raw_content' in locals() else 'N/A'}")
            return {
                "matched_product_ids": [],
                "recommendations": ["AI 分析完成，但结果解析失败"],
                "ai_thinking": ai_thinking
            }
    
    def generate_recommendations(
        self,
        user_query: str,
        products: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        使用 DeepSeek 生成个性化推荐理由
        
        Args:
            user_query: 用户原始查询
            products: 已匹配的商品列表
            
        Returns:
            包含推荐理由列表和思考过程的字典
        """
        if not self.is_available() or not products:
            return {
                "recommendations": [],
                "ai_thinking": {
                    "status": "disabled",
                    "message": "DeepSeek API 未配置或没有商品"
                }
            }
        
        products_summary = []
        for product in products:
            products_summary.append(
                f"- {product['name']} (¥{product['price']}): {product['description']}"
            )
        
        system_prompt = """你是一个专业的购物助手，擅长为用户提供商品推荐和建议。
请根据用户的查询和推荐的商品，生成2-3条简洁、有说服力的推荐理由。
每条理由应该：
1. 简洁明了（不超过30字）
2. 突出商品优势
3. 考虑用户需求
4. 使用友好的语气"""

        user_prompt = f"""用户查询: {user_query}

推荐的商品：
{chr(10).join(products_summary)}

请生成2-3条推荐理由，每条一行，直接返回理由文本，不要添加编号或格式。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # 记录思考过程
        ai_thinking = {
            "status": "processing",
            "step": "生成推荐理由",
            "user_query": user_query,
            "products_count": len(products),
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "raw_response": None,
            "parsed_recommendations": None,
            "error": None
        }
        
        response = self.chat_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=200
        )
        
        if not response:
            ai_thinking["status"] = "failed"
            ai_thinking["error"] = "API 调用失败"
            return {
                "recommendations": [],
                "ai_thinking": ai_thinking
            }
        
        try:
            raw_content = response.get("choices", [{}])[0].get("message", {}).get("content", "")
            ai_thinking["raw_response"] = raw_content
            
            # 提取 token 使用信息
            usage = response.get("usage", {})
            ai_thinking["tokens"] = {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0)
            }
            
            # 按行分割，过滤空行
            recommendations = [
                line.strip() 
                for line in raw_content.split("\n") 
                if line.strip() and not line.strip().startswith("#")
            ]
            recommendations = recommendations[:3]  # 最多返回3条
            
            ai_thinking["parsed_recommendations"] = recommendations
            ai_thinking["status"] = "completed"
            ai_thinking["step"] = "推荐理由生成完成"
            
            return {
                "recommendations": recommendations,
                "ai_thinking": ai_thinking
            }
        except (KeyError, IndexError) as e:
            ai_thinking["status"] = "failed"
            ai_thinking["error"] = str(e)
            logger.warning(f"生成推荐理由失败: {e}")
            return {
                "recommendations": [],
                "ai_thinking": ai_thinking
            }


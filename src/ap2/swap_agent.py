"""
加密货币 Swap 代理 (Swap Agent)
负责处理加密货币交换业务，使用 DeepSeek AI 理解用户意图
"""

from typing import Optional, Dict, List
from datetime import datetime, timedelta
from loguru import logger
import uuid
import random
import json
import re

from .types import (
    SwapRequest,
    SwapResponse,
    SwapTransaction,
    SwapStatus,
    IntentMandate
)
from .credential_provider import CredentialProvider
from .deepseek_client import DeepSeekClient


# 支持的代币列表和模拟汇率
SUPPORTED_TOKENS = {
    "BTC": {"name": "Bitcoin", "decimals": 8},
    "ETH": {"name": "Ethereum", "decimals": 18},
    "USDT": {"name": "Tether", "decimals": 6},
    "USDC": {"name": "USD Coin", "decimals": 6},
    "BNB": {"name": "Binance Coin", "decimals": 18},
    "SOL": {"name": "Solana", "decimals": 9},
    "MATIC": {"name": "Polygon", "decimals": 18},
    "ADA": {"name": "Cardano", "decimals": 6},
    "DOT": {"name": "Polkadot", "decimals": 10},
    "AVAX": {"name": "Avalanche", "decimals": 18},
}

# 模拟汇率数据（实际应用中应该从交易所API获取）
MOCK_EXCHANGE_RATES = {
    ("BTC", "USDT"): 45000.0,
    ("ETH", "USDT"): 2800.0,
    ("USDT", "USDC"): 1.0,
    ("BNB", "USDT"): 320.0,
    ("SOL", "USDT"): 100.0,
    ("MATIC", "USDT"): 0.85,
    ("ADA", "USDT"): 0.5,
    ("DOT", "USDT"): 7.0,
    ("AVAX", "USDT"): 35.0,
}


class SwapAgent:
    """加密货币 Swap 代理服务"""
    
    def __init__(
        self,
        credential_provider: CredentialProvider,
        use_ai: bool = True
    ):
        self.credential_provider = credential_provider
        self.use_ai = use_ai
        self.deepseek_client = DeepSeekClient() if use_ai else None
        self.swap_transactions: Dict[str, SwapTransaction] = {}
        logger.info("Swap 代理已启动")
    
    def get_exchange_rate(self, from_token: str, to_token: str) -> Optional[float]:
        """
        获取汇率
        
        Args:
            from_token: 源代币符号
            to_token: 目标代币符号
            
        Returns:
            汇率（1个from_token可以换多少个to_token），如果找不到则返回None
        """
        # 直接匹配
        if (from_token, to_token) in MOCK_EXCHANGE_RATES:
            return MOCK_EXCHANGE_RATES[(from_token, to_token)]
        
        # 反向匹配
        if (to_token, from_token) in MOCK_EXCHANGE_RATES:
            return 1.0 / MOCK_EXCHANGE_RATES[(to_token, from_token)]
        
        # 通过USDT/USDC中转
        usdt_rate = None
        if (from_token, "USDT") in MOCK_EXCHANGE_RATES:
            usdt_rate = MOCK_EXCHANGE_RATES[(from_token, "USDT")]
        elif ("USDT", from_token) in MOCK_EXCHANGE_RATES:
            usdt_rate = 1.0 / MOCK_EXCHANGE_RATES[("USDT", from_token)]
        
        to_usdt_rate = None
        if (to_token, "USDT") in MOCK_EXCHANGE_RATES:
            to_usdt_rate = MOCK_EXCHANGE_RATES[(to_token, "USDT")]
        elif ("USDT", to_token) in MOCK_EXCHANGE_RATES:
            to_usdt_rate = 1.0 / MOCK_EXCHANGE_RATES[("USDT", to_token)]
        
        if usdt_rate and to_usdt_rate:
            return usdt_rate / to_usdt_rate
        
        # 如果都找不到，返回一个随机模拟值
        logger.warning(f"未找到 {from_token}/{to_token} 的汇率，使用模拟值")
        return random.uniform(0.1, 10.0)
    
    def parse_swap_query(
        self,
        user_query: str,
        available_tokens: List[str]
    ) -> Dict[str, any]:
        """
        使用 DeepSeek AI 解析用户的swap查询
        
        Args:
            user_query: 用户查询
            available_tokens: 可用代币列表
            
        Returns:
            包含解析结果的字典
        """
        if not self.use_ai or not self.deepseek_client or not self.deepseek_client.is_available():
            # 简单的关键词匹配作为后备方案
            return self._fallback_parse(user_query, available_tokens)
        
        tokens_info = "\n".join([
            f"- {token}: {SUPPORTED_TOKENS.get(token, {}).get('name', token)}"
            for token in available_tokens
        ])
        
        system_prompt = """你是一个专业的加密货币交易助手。根据用户的查询，解析出swap请求的参数。
用户的查询可能包含：
1. 源代币（from_token）：要交换的代币
2. 目标代币（to_token）：想要换成的代币
3. 数量（amount）：要交换的数量

请仔细分析用户的意图，识别代币符号和数量。
**重要：必须返回有效的JSON格式，不要添加任何markdown代码块标记，不要添加注释。**

返回格式示例（纯JSON，无其他文字）：
{{"from_token": "ETH", "to_token": "USDT", "amount": 1.0, "amount_type": "from"}}

规则：
- from_token和to_token必须是可用代币列表中的符号（大写）
- amount为数字或null（如果用户未指定）
- amount_type为"from"（源代币数量）或"to"（目标代币数量）
- 如果无法确定某个字段，设为null

可用代币列表：
{tokens}"""
        
        formatted_system_prompt = system_prompt.format(tokens=tokens_info)
        
        user_prompt = f"""用户查询: {user_query}

请解析这个swap请求，只返回JSON对象，不要添加任何其他文字或格式标记。"""
        
        messages = [
            {"role": "system", "content": formatted_system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        # 记录思考过程
        ai_thinking = {
            "status": "processing",
            "step": "解析用户查询",
            "user_query": user_query,
            "system_prompt": formatted_system_prompt,
            "user_prompt": user_prompt,
            "raw_response": None,
            "parsed_result": None,
            "error": None
        }
        response = self.deepseek_client.chat_completion(
            messages=messages,
            temperature=0.3,
            max_tokens=300
        )
        
        if not response:
            ai_thinking["status"] = "failed"
            ai_thinking["error"] = "API 调用失败"
            return {
                "from_token": None,
                "to_token": None,
                "amount": None,
                "amount_type": None,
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
            
            # 尝试解析 JSON
            content = raw_content.strip()
            
            # 移除 markdown 代码块标记
            if "```json" in content:
                json_start = content.find("```json") + 7
                json_end = content.find("```", json_start)
                if json_end > json_start:
                    content = content[json_start:json_end].strip()
            elif "```" in content:
                json_start = content.find("```") + 3
                json_end = content.find("```", json_start)
                if json_end > json_start:
                    content = content[json_start:json_end].strip()
            
            # 尝试找到JSON对象（可能包含在文本中）
            # 查找第一个 { 和最后一个 }
            if "{" in content and "}" in content:
                start_idx = content.find("{")
                end_idx = content.rfind("}")
                if start_idx < end_idx:
                    content = content[start_idx:end_idx + 1]
            
            # 清理内容：移除可能的注释和多余的空白
            content = content.strip()
            
            # 如果内容看起来不完整（只有部分JSON），尝试从开头提取
            if content.startswith('"') or content.startswith("'"):
                # 如果开头是引号但没有大括号，可能是响应被截断了
                logger.warning(f"响应可能不完整: {content[:100]}")
                # 尝试在整个原始响应中查找JSON
                if "{" in raw_content and "}" in raw_content:
                    start_idx = raw_content.find("{")
                    end_idx = raw_content.rfind("}")
                    if start_idx < end_idx:
                        content = raw_content[start_idx:end_idx + 1].strip()
            
            # 如果content为空，尝试从原始响应中提取
            if not content or len(content) < 10:
                logger.warning(f"提取的JSON内容为空或太短，原始响应: {raw_content[:200]}")
                # 尝试使用后备解析
                return self._fallback_parse_with_ai_thinking(user_query, available_tokens, ai_thinking)
            
            try:
                result = json.loads(content)
            except json.JSONDecodeError as e:
                # 如果JSON解析失败，尝试修复常见问题
                logger.warning(f"JSON解析失败，尝试修复: {e}, 内容: {content[:200]}")
                
                # 尝试移除可能的注释行
                lines = content.split('\n')
                cleaned_lines = []
                for line in lines:
                    line = line.strip()
                    # 跳过注释行
                    if line.startswith('//') or line.startswith('#'):
                        continue
                    # 移除行尾注释
                    if '//' in line:
                        line = line[:line.index('//')].strip()
                    cleaned_lines.append(line)
                content = '\n'.join(cleaned_lines)
                
                try:
                    result = json.loads(content)
                except json.JSONDecodeError as e2:
                    logger.error(f"JSON解析彻底失败: {e2}, 清理后内容: {content[:200]}")
                    # 使用后备解析
                    return self._fallback_parse_with_ai_thinking(user_query, available_tokens, ai_thinking)
            
            ai_thinking["parsed_result"] = result
            ai_thinking["status"] = "completed"
            ai_thinking["step"] = "解析完成"
            
            return {
                "from_token": result.get("from_token"),
                "to_token": result.get("to_token"),
                "amount": result.get("amount"),
                "amount_type": result.get("amount_type", "from"),
                "ai_thinking": ai_thinking
            }
        except (KeyError, IndexError, AttributeError) as e:
            ai_thinking["status"] = "failed"
            ai_thinking["error"] = str(e)
            logger.warning(f"解析 DeepSeek 响应失败: {e}, 原始响应: {raw_content[:200] if 'raw_content' in locals() else 'N/A'}")
            # 使用后备解析
            return self._fallback_parse_with_ai_thinking(user_query, available_tokens, ai_thinking)
    
    def _fallback_parse(self, user_query: str, available_tokens: List[str]) -> Dict[str, any]:
        """后备解析方案：简单的关键词匹配"""
        query_upper = user_query.upper()
        from_token = None
        to_token = None
        amount = None
        
        # 查找代币符号
        for token in available_tokens:
            if token in query_upper:
                if from_token is None:
                    from_token = token
                elif to_token is None and token != from_token:
                    to_token = token
        
        # 查找数字
        numbers = re.findall(r'\d+\.?\d*', user_query)
        if numbers:
            try:
                amount = float(numbers[0])
            except ValueError:
                pass
        
        return {
            "from_token": from_token,
            "to_token": to_token,
            "amount": amount,
            "amount_type": "from",
            "ai_thinking": {
                "status": "disabled",
                "message": "使用简单关键词匹配"
            }
        }
    
    def _fallback_parse_with_ai_thinking(
        self, 
        user_query: str, 
        available_tokens: List[str],
        ai_thinking: Dict[str, any]
    ) -> Dict[str, any]:
        """使用后备解析方案，但保留AI思考过程"""
        fallback_result = self._fallback_parse(user_query, available_tokens)
        
        # 更新AI思考过程
        ai_thinking["status"] = "failed"
        ai_thinking["fallback_used"] = True
        ai_thinking["fallback_result"] = fallback_result
        
        # 合并结果
        fallback_result["ai_thinking"] = ai_thinking
        
        return fallback_result
    
    def handle_swap_query(self, user_id: str, query: str) -> SwapResponse:
        """
        处理用户的swap查询
        
        Args:
            user_id: 用户ID
            query: 用户查询
            
        Returns:
            SwapResponse对象
        """
        logger.info(f"处理swap查询: user={user_id}, query='{query}'")
        
        try:
            available_tokens = list(SUPPORTED_TOKENS.keys())
            
            # 使用AI解析查询
            parsed = self.parse_swap_query(query, available_tokens)
            from_token = parsed.get("from_token")
            to_token = parsed.get("to_token")
            amount = parsed.get("amount")
            amount_type = parsed.get("amount_type", "from")
            ai_thinking = parsed.get("ai_thinking")
            
            logger.debug(f"解析结果: from_token={from_token}, to_token={to_token}, amount={amount}")
            
            # 验证代币
            if not from_token or from_token not in SUPPORTED_TOKENS:
                logger.warning(f"无法识别源代币: {from_token}")
                response = SwapResponse(
                    request_id=f"swap_req_{datetime.now().timestamp()}",
                    from_token="",
                    to_token="",
                    from_amount=0.0,
                    to_amount=0.0,
                    exchange_rate=0.0,
                    recommendations=["无法识别源代币，请使用支持的代币符号"],
                    ai_thinking=ai_thinking
                )
                logger.info(f"返回错误响应: 源代币识别失败")
                return response
            
            if not to_token or to_token not in SUPPORTED_TOKENS:
                logger.warning(f"无法识别目标代币: {to_token}")
                response = SwapResponse(
                    request_id=f"swap_req_{datetime.now().timestamp()}",
                    from_token=from_token or "",
                    to_token="",
                    from_amount=0.0,
                    to_amount=0.0,
                    exchange_rate=0.0,
                    recommendations=["无法识别目标代币，请使用支持的代币符号"],
                    ai_thinking=ai_thinking
                )
                logger.info(f"返回错误响应: 目标代币识别失败")
                return response
            
            if from_token == to_token:
                logger.info(f"源代币和目标代币相同: {from_token}")
                response = SwapResponse(
                    request_id=f"swap_req_{datetime.now().timestamp()}",
                    from_token=from_token,
                    to_token=to_token,
                    from_amount=0.0,
                    to_amount=0.0,
                    exchange_rate=1.0,
                    recommendations=["源代币和目标代币相同，无需交换"],
                    ai_thinking=ai_thinking
                )
                return response
            
            # 获取汇率
            exchange_rate = self.get_exchange_rate(from_token, to_token)
            logger.info(f"获取汇率: 1 {from_token} = {exchange_rate} {to_token}")
            
            # 计算数量
            if amount is None:
                amount = 1.0  # 默认1个
                logger.info(f"未指定数量，使用默认值: {amount}")
            
            if amount_type == "from":
                from_amount = amount
                to_amount = from_amount * exchange_rate
            else:
                to_amount = amount
                from_amount = to_amount / exchange_rate if exchange_rate > 0 else 0.0
            
            logger.info(f"计算结果: {from_amount} {from_token} = {to_amount} {to_token}")
            
            # 生成推荐理由
            recommendations_result = self._generate_recommendations(
                from_token, to_token, from_amount, to_amount, exchange_rate, query
            )
            
            # 确保recommendations是列表
            recommendations_list = recommendations_result.get("recommendations", [])
            if not isinstance(recommendations_list, list):
                recommendations_list = [str(recommendations_list)] if recommendations_list else []
            
            # 合并推荐理由的思考过程
            if recommendations_result.get("ai_thinking") and ai_thinking:
                if not ai_thinking.get("recommendation_thinking"):
                    ai_thinking["recommendation_thinking"] = recommendations_result.get("ai_thinking")
            elif recommendations_result.get("ai_thinking"):
                if not ai_thinking:
                    ai_thinking = {}
                ai_thinking["recommendation_thinking"] = recommendations_result.get("ai_thinking")
            
            response = SwapResponse(
                request_id=f"swap_req_{datetime.now().timestamp()}",
                from_token=from_token,
                to_token=to_token,
                from_amount=from_amount,
                to_amount=to_amount,
                exchange_rate=exchange_rate,
                recommendations=recommendations_list,
                ai_thinking=ai_thinking
            )
            
            logger.info(f"✅ Swap查询处理完成: {from_amount} {from_token} → {to_amount} {to_token}")
            return response
            
        except Exception as e:
            logger.error(f"❌ 处理swap查询时发生错误: {e}", exc_info=True)
            # 返回错误响应
            return SwapResponse(
                request_id=f"swap_req_{datetime.now().timestamp()}",
                from_token="",
                to_token="",
                from_amount=0.0,
                to_amount=0.0,
                exchange_rate=0.0,
                recommendations=[f"处理查询时发生错误: {str(e)}"],
                ai_thinking={
                    "status": "failed",
                    "error": str(e),
                    "message": "处理swap查询时发生异常"
                }
            )
    
    def _generate_recommendations(
        self,
        from_token: str,
        to_token: str,
        from_amount: float,
        to_amount: float,
        exchange_rate: float,
        user_query: str
    ) -> Dict[str, any]:
        """生成推荐理由"""
        if not self.use_ai or not self.deepseek_client or not self.deepseek_client.is_available():
            return {
                "recommendations": [
                    f"将 {from_amount} {from_token} 交换为 {to_amount:.6f} {to_token}",
                    f"当前汇率: 1 {from_token} = {exchange_rate:.6f} {to_token}"
                ],
                "ai_thinking": {"status": "disabled"}
            }
        
        try:
            ai_result = self.deepseek_client.generate_recommendations(
                user_query=user_query,
                products=[{
                    "name": f"{from_token} → {to_token}",
                    "description": f"汇率: 1 {from_token} = {exchange_rate:.6f} {to_token}",
                    "price": exchange_rate,
                    "category": "crypto_swap"
                }]
            )
            
            recommendations = ai_result.get("recommendations", [])
            if not recommendations:
                recommendations = [
                    f"将 {from_amount} {from_token} 交换为 {to_amount:.6f} {to_token}",
                    f"当前汇率: 1 {from_token} = {exchange_rate:.6f} {to_token}"
                ]
            
            return {
                "recommendations": recommendations,
                "ai_thinking": ai_result.get("ai_thinking")
            }
        except Exception as e:
            logger.warning(f"生成推荐理由失败: {e}")
            return {
                "recommendations": [
                    f"将 {from_amount} {from_token} 交换为 {to_amount:.6f} {to_token}",
                    f"当前汇率: 1 {from_token} = {exchange_rate:.6f} {to_token}"
                ],
                "ai_thinking": {"status": "failed", "error": str(e)}
            }
    
    def create_swap_intent(
        self,
        user_id: str,
        from_token: str,
        to_token: str,
        from_amount: float,
        to_amount: float
    ) -> Optional[IntentMandate]:
        """
        创建swap意图授权
        
        Args:
            user_id: 用户ID
            from_token: 源代币
            to_token: 目标代币
            from_amount: 源代币数量
            to_amount: 目标代币数量
            
        Returns:
            IntentMandate对象
        """
        logger.info(
            f"创建swap意图: user={user_id}, "
            f"{from_amount} {from_token} → {to_amount} {to_token}"
        )
        
        intent_description = f"将 {from_amount} {from_token} 交换为 {to_amount:.6f} {to_token}"
        
        # 创建意图授权
        mandate = self.credential_provider.create_intent_mandate(
            user_id=user_id,
            intent=intent_description,
            scope=["swap_execution"],
            merchant_id="swap_service",
            amount_limit=from_amount * 1.1,  # 允许10%的误差
            expires_in_hours=1  # 1小时内有效
        )
        
        logger.info(f"Swap意图授权已创建: {mandate.mandate_id}")
        return mandate
    
    def execute_swap(
        self,
        user_id: str,
        from_token: str,
        to_token: str,
        from_amount: float,
        to_amount: float,
        mandate_id: str
    ) -> SwapTransaction:
        """
        执行swap交易
        
        Args:
            user_id: 用户ID
            from_token: 源代币
            to_token: 目标代币
            from_amount: 源代币数量
            to_amount: 目标代币数量
            mandate_id: 授权ID
            
        Returns:
            SwapTransaction对象
        """
        logger.info(f"开始执行swap: user={user_id}, mandate={mandate_id}")
        
        # 验证授权
        mandate = self.credential_provider.get_mandate(mandate_id)
        if not mandate or not mandate.is_valid():
            raise ValueError("授权无效或已过期")
        
        # 获取汇率
        exchange_rate = self.get_exchange_rate(from_token, to_token)
        
        # 创建swap交易
        swap_id = f"swap_{uuid.uuid4().hex[:8]}"
        transaction_hash = f"0x{uuid.uuid4().hex}"
        
        swap_transaction = SwapTransaction(
            swap_id=swap_id,
            user_id=user_id,
            from_token=from_token,
            to_token=to_token,
            from_amount=from_amount,
            to_amount=to_amount,
            exchange_rate=exchange_rate,
            status=SwapStatus.COMPLETED,
            mandate_id=mandate_id,
            transaction_hash=transaction_hash
        )
        
        self.swap_transactions[swap_id] = swap_transaction
        
        logger.info(f"Swap交易完成: {swap_id}, tx_hash={transaction_hash}")
        return swap_transaction
    
    def get_supported_tokens(self) -> List[str]:
        """获取支持的代币列表"""
        return list(SUPPORTED_TOKENS.keys())


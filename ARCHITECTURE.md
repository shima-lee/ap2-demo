# AP2 技术栈架构说明

## 项目概述

本项目演示了基于 Google x402 协议的 AP2 (Agentic Payment Protocol) 技术栈的核心交互链路。

## 核心组件

### 1. 凭证提供方 (CredentialProvider)

**位置**: `src/ap2/credential_provider.py`

**职责**:
- 创建和管理用户凭证 (Credential)
- 创建和管理意图授权 (Intent Mandate)
- 验证授权是否有效（基于 x402 协议）

**关键方法**:
- `create_intent_mandate()`: 创建意图授权
- `validate_mandate()`: 验证授权是否满足要求

### 2. 商家代理 (MerchantAgent)

**位置**: `src/ap2/merchant_agent.py`

**职责**:
- 管理商品库存
- 处理商品搜索
- 创建和管理订单
- 确认订单状态

**关键方法**:
- `search_products()`: 搜索商品
- `create_order()`: 创建订单
- `confirm_order()`: 确认订单

### 3. 支付处理代理 (PaymentAgent)

**位置**: `src/ap2/payment_agent.py`

**职责**:
- 处理支付请求
- 验证支付授权（基于 x402 协议）
- 执行支付交易
- 管理交易记录

**关键方法**:
- `process_payment()`: 处理支付请求

### 4. 购物代理 (ShoppingAgent)

**位置**: `src/ap2/shopping_agent.py`

**职责**:
- 与用户交互
- 理解购物意图
- 协调整个购物流程
- 生成购买意图授权

**关键方法**:
- `handle_shopping_query()`: 处理购物查询
- `create_purchase_intent()`: 创建购买意图授权
- `execute_purchase()`: 执行完整购买流程

## 交互流程

```
用户查询
  ↓
购物代理 → 搜索商品
  ↓
用户选择商品
  ↓
购物代理 → 创建 Intent Mandate (x402 协议)
  ↓
凭证提供方 → 存储授权
  ↓
购物代理 → 执行购买
  ├─→ 商家代理 → 创建订单
  ├─→ 支付代理 → 验证授权 → 处理支付
  └─→ 商家代理 → 确认订单
  ↓
返回结果
```

## x402 协议核心概念

### Intent Mandate (意图授权)

允许 AI 智能体在用户授权下代表用户执行操作的机制。

**关键属性**:
- `scope`: 授权范围（例如：["payment", "order_creation"]）
- `amount_limit`: 金额限制
- `expires_at`: 过期时间
- `intent`: 用户意图描述

### 授权验证流程

1. **检查授权是否存在**
2. **检查授权是否过期**
3. **检查授权范围是否满足要求**
4. **检查金额是否在限制内**

## 数据模型

所有数据模型定义在 `src/ap2/types.py`:

- `Product`: 商品信息
- `Credential`: 凭证信息
- `IntentMandate`: 意图授权（x402 协议核心）
- `PaymentRequest`: 支付请求
- `PaymentResponse`: 支付响应
- `Order`: 订单信息
- `ShoppingRequest`: 购物请求
- `ShoppingResponse`: 购物响应

## 扩展建议

1. **集成真实支付网关**: 在 `PaymentAgent._simulate_payment_processing()` 中集成真实的支付 API
2. **集成 AI 模型**: 在 `ShoppingAgent` 中使用 AI 模型生成个性化推荐
3. **添加数据库**: 使用数据库持久化存储订单、授权等信息
4. **添加 Web API**: 使用 Flask/FastAPI 创建 RESTful API
5. **添加前端界面**: 创建 Web 或移动端界面

## 安全考虑

1. **授权验证**: 所有操作都需要验证授权
2. **金额限制**: 防止超出用户授权的金额
3. **时间限制**: 授权有过期时间
4. **范围限制**: 授权只能用于指定的操作范围

## 参考资料

- [Google AP2 官方仓库](https://github.com/google-agentic-commerce/AP2)
- [x402 协议规范](https://datatracker.ietf.org/doc/draft-dabc-x402/)


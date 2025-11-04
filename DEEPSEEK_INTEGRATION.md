# DeepSeek API 集成指南

## 概述

本项目已集成 DeepSeek API，用于增强商品搜索和推荐功能。通过 AI 智能分析用户查询，提供更精准的商品匹配和个性化推荐。

## 功能特性

### 1. 智能商品搜索
- 使用 DeepSeek 理解用户自然语言查询
- 智能匹配商品名称、描述、分类等信息
- 按匹配度排序返回结果

### 2. 个性化推荐理由
- 基于用户查询和商品特征生成推荐理由
- 突出商品优势和用户需求匹配点
- 提供2-3条简洁有说服力的推荐理由

## 配置步骤

### 1. 获取 DeepSeek API Key

1. 访问 [DeepSeek 开放平台](https://platform.deepseek.com/)
2. 注册并登录账户
3. 在左侧导航栏点击 "API key"
4. 点击 "创建 API key"
5. 输入密钥描述，确认创建
6. **重要**: 复制生成的 API 密钥（创建后无法再次查看）

### 2. 配置环境变量

**方式一：使用配置文件**

1. 复制配置示例文件：
```bash
cp config/env.example config/.env
```

2. 编辑 `config/.env` 文件，填入你的 API Key：
```bash
DEEPSEEK_API_KEY=sk-your-actual-api-key-here
```

3. 加载环境变量（Python 会自动从 `.env` 文件读取）

**方式二：直接设置环境变量**

```bash
# macOS/Linux
export DEEPSEEK_API_KEY=sk-your-actual-api-key-here

# Windows
set DEEPSEEK_API_KEY=sk-your-actual-api-key-here
```

### 3. 验证配置

运行项目，如果看到以下日志，说明 AI 功能已启用：

```
商家代理已启动: merchant_001, AI搜索: 启用
购物代理已启动
```

如果看到 "AI搜索: 禁用"，说明 API Key 未配置或无效。

## 使用示例

### 命令行演示

```bash
# 设置 API Key
export DEEPSEEK_API_KEY=sk-your-key

# 运行演示
python main.py
```

### Web 界面演示

```bash
# 设置 API Key
export DEEPSEEK_API_KEY=sk-your-key

# 启动 Web 服务
./start_web.sh
```

## API 调用流程

### 商品搜索流程

```
用户查询: "我想买一个5000元以内的笔记本电脑"
  ↓
DeepSeek API 分析查询
  ↓
理解需求: 笔记本电脑、预算5000元以内
  ↓
匹配商品: 分析商品名称、描述、价格
  ↓
返回结果: 按匹配度排序的商品列表 + 推荐理由
```

### 推荐理由生成流程

```
匹配的商品列表
  ↓
DeepSeek API 分析商品特征
  ↓
结合用户查询生成推荐理由
  ↓
返回2-3条个性化推荐理由
```

## 代码结构

### DeepSeek 客户端

位置: `src/ap2/deepseek_client.py`

主要方法：
- `search_products()`: 智能商品搜索
- `generate_recommendations()`: 生成推荐理由
- `chat_completion()`: 底层 API 调用

### 集成点

1. **MerchantAgent** (`src/ap2/merchant_agent.py`)
   - `search_products()`: 使用 DeepSeek 进行商品匹配

2. **ShoppingAgent** (`src/ap2/shopping_agent.py`)
   - `handle_shopping_query()`: 使用 DeepSeek 生成推荐理由

## 降级机制

如果 DeepSeek API 不可用（未配置、网络错误、API 错误等），系统会自动降级到基础搜索方法：

- 使用关键词映射和文本匹配
- 生成简单的推荐理由
- 保证系统基本功能可用

## 错误处理

### 常见问题

1. **API Key 无效**
   - 检查 API Key 是否正确
   - 确认 API Key 是否已激活
   - 查看 DeepSeek 平台账户状态

2. **网络连接失败**
   - 检查网络连接
   - 确认可以访问 `api.deepseek.com`
   - 检查防火墙设置

3. **API 调用超时**
   - 默认超时时间为 10 秒
   - 可在 `deepseek_client.py` 中调整 `timeout` 参数

4. **响应解析失败**
   - DeepSeek 返回格式异常时会自动降级
   - 检查日志中的错误信息

## 成本优化

### 控制 API 调用

DeepSeek API 按 token 计费，可以通过以下方式优化成本：

1. **限制最大 token 数**
   - 搜索功能：`max_tokens=500`
   - 推荐功能：`max_tokens=200`

2. **降低温度参数**
   - 搜索功能：`temperature=0.3`（更确定的结果）
   - 推荐功能：`temperature=0.7`（更自然的表达）

3. **缓存机制**（建议）
   - 对相同查询缓存结果
   - 减少重复 API 调用

## 性能优化建议

1. **异步调用**: 可以考虑使用异步 HTTP 客户端（如 `aiohttp`）
2. **批量处理**: 多个商品时可以考虑批量调用
3. **结果缓存**: 缓存常见查询的结果
4. **超时控制**: 合理设置超时时间，避免长时间等待

## 测试

### 测试 API 连接

```python
from src.ap2.deepseek_client import DeepSeekClient
import os

# 设置 API Key
os.environ["DEEPSEEK_API_KEY"] = "sk-your-key"

# 创建客户端
client = DeepSeekClient()

# 测试连接
if client.is_available():
    print("✅ DeepSeek API 可用")
    
    # 测试搜索
    products = [
        {"id": "prod_001", "name": "MacBook Pro", "description": "笔记本电脑", "price": 24999, "category": "笔记本电脑"}
    ]
    result = client.search_products("我想买笔记本电脑", products)
    print("搜索结果:", result)
else:
    print("❌ DeepSeek API 不可用")
```

## 参考资源

- [DeepSeek API 文档](https://api-docs.deepseek.com/)
- [DeepSeek 开放平台](https://platform.deepseek.com/)
- [API 定价](https://platform.deepseek.com/pricing)

## 注意事项

1. **API Key 安全**: 不要将 API Key 提交到代码仓库
2. **使用限制**: 注意 DeepSeek API 的调用频率限制
3. **成本控制**: 监控 API 使用量，避免意外费用
4. **错误处理**: 生产环境应该实现完善的错误处理和降级机制


# Web 界面使用指南

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动服务

**方式一：使用启动脚本（推荐）**

```bash
./start_web.sh
```

**方式二：手动启动**

```bash
# 终端 1: 启动 API 服务器
python api_server.py

# 终端 2: 打开前端界面
# macOS
open frontend/index.html

# Linux
xdg-open frontend/index.html

# Windows
start frontend/index.html
```

### 3. 访问界面

在浏览器中打开 `frontend/index.html` 文件

**注意**: 由于浏览器安全策略，如果直接从文件系统打开 HTML，API 请求可能会被阻止。建议：

1. **使用本地服务器**（推荐）:
   ```bash
   # 在 frontend 目录下启动简单 HTTP 服务器
   cd frontend
   python3 -m http.server 8080
   # 然后访问 http://localhost:8080
   ```

2. **或修改浏览器安全设置**（不推荐，仅用于开发）

## 功能说明

### 商品搜索

1. 在搜索框中输入商品关键词，例如：
   - "我想买一个笔记本电脑"
   - "手机"
   - "耳机"
   - "平板电脑"

2. 点击"搜索"按钮或按 Enter 键

3. 系统会显示匹配的商品列表

### 选择商品

1. 点击商品卡片或"选择"按钮来选择商品
2. 选中的商品会高亮显示
3. 可以同时选择多个商品

### 创建购买意图授权

1. 选择商品后，点击"创建购买意图授权"按钮
2. 系统会创建基于 x402 协议的 Intent Mandate
3. 授权信息会显示在界面上，包括：
   - 授权ID
   - 用户意图
   - 授权范围
   - 金额限制
   - 有效期

### 执行购买

1. 创建授权后，点击"执行购买"按钮
2. 系统会依次执行：
   - 验证授权有效性
   - 创建订单
   - 处理支付
   - 确认订单
3. 右侧的流程可视化面板会实时显示每个步骤的状态

### 流程可视化

右侧面板实时显示完整的购买流程，包括：

1. ✅ **用户发起购物查询** - 用户输入搜索关键词
2. ✅ **商品搜索与匹配** - 系统搜索匹配的商品
3. ✅ **展示商品推荐** - 显示推荐的商品列表
4. ✅ **用户确认购买意图** - 用户选择商品
5. ✅ **创建意图授权** - 生成 x402 协议的授权
6. ⏳ **验证授权有效性** - 验证授权是否有效
7. ⏳ **创建订单** - 创建订单记录
8. ⏳ **处理支付** - 执行支付流程
9. ⏳ **确认订单** - 确认订单完成

每个步骤的状态：
- 🟦 **pending** - 等待处理（灰色）
- 🟨 **processing** - 正在处理（黄色，有动画效果）
- 🟩 **completed** - 已完成（绿色）
- 🟥 **failed** - 失败（红色）

## API 接口说明

### 商品搜索

```http
POST /api/shopping/query
Content-Type: application/json

{
  "user_id": "user_001",
  "query": "我想买一个笔记本电脑"
}
```

### 创建购买意图

```http
POST /api/shopping/create-intent
Content-Type: application/json

{
  "user_id": "user_001",
  "product_ids": ["prod_001"],
  "intent_description": "购买 MacBook Pro"
}
```

### 执行购买

```http
POST /api/shopping/purchase
Content-Type: application/json

{
  "user_id": "user_001",
  "product_ids": ["prod_001"],
  "mandate_id": "mandate_xxx",
  "payment_method": "credit_card"
}
```

### 获取所有商品

```http
GET /api/products
```

## 故障排除

### 问题：API 请求失败

**原因**: CORS 策略或 API 服务器未启动

**解决方案**:
1. 确保 API 服务器正在运行（`python api_server.py`）
2. 检查 API 地址是否正确（默认: http://localhost:8000）
3. 如果从文件系统打开 HTML，请使用本地 HTTP 服务器

### 问题：前端无法连接到 API

**原因**: 浏览器安全策略阻止跨域请求

**解决方案**:
1. 使用本地 HTTP 服务器打开前端页面
2. 或者修改 `frontend/index.html` 中的 `apiBaseUrl` 配置

### 问题：端口 8000 已被占用

**解决方案**:
1. 修改 `api_server.py` 最后一行的端口号
2. 同时修改 `frontend/index.html` 中的 `apiBaseUrl`

## 技术栈

- **后端**: FastAPI + Python
- **前端**: Vue.js 3 (CDN)
- **HTTP 客户端**: Axios
- **样式**: 原生 CSS（响应式设计）

## 下一步

查看 [README.md](README.md) 了解更多关于 AP2 技术栈的信息。


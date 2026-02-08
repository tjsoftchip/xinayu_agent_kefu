# 闲鱼智能客服 RPA 系统 - 项目上下文文档

## 项目概述

这是一个专为闲鱼小商家打造的 AI 智能客服系统，基于 Playwright 浏览器自动化 + Coze AI 智能体实现。该系统经真实店铺实战打磨，支持多模态理解、消息聚合回复、跨会话记忆、主动营销等功能，能够边挂机边工作，互不干扰。

**核心特性：**
- 🖼️ 多模态识别：支持图片理解，自动识别报错截图、商品图片并准确回复
- 🎯 消息队列聚合：用户连发多条消息时，合并理解后统一回复，避免"已读乱回"
- 🧠 跨会话记忆：用户切换商品窗口咨询，对话记忆不丢失
- 💬 主动营销：用户沉默时智能判断是否跟进，避免客户流失
- 🔗 深度平台集成：支持跨窗口会话管理、商品信息一键同步

## 技术栈

- **语言：** Python 3.8+
- **浏览器自动化：** Playwright >= 1.40.0
- **AI 智能体：** Coze API (https://api.coze.cn)
- **数据库：** MySQL (pymysql)
- **GUI 框架：** Tkinter
- **HTTP 客户端：** httpx >= 0.25.0
- **日志：** loguru >= 0.7.0
- **图片处理：** Pillow >= 10.0.0
- **配置管理：** python-dotenv >= 1.0.0
- **异步框架：** asyncio

## 项目结构

```
xinayu_agent_kefu/
├── main.py                    # 主入口文件
├── config.py                  # 配置管理模块
├── message_handler.py         # 消息处理核心逻辑
├── coze_client.py             # Coze API 客户端
├── xianyu_browser.py          # 闲鱼浏览器自动化
├── db_manager.py              # 数据库管理
├── gui.py                     # 图形用户界面
├── logger_setup.py            # 日志配置
├── .env.example               # 配置文件模板
├── requirements.txt           # Python 依赖
├── start.bat                  # Windows 启动脚本
├── install.bat                # Windows 安装脚本
├── clear_user_session.py      # 清理用户会话工具
└── coze_vars_config.json      # Coze 变量配置
```

## 核心模块说明

### 1. main.py
主入口文件，支持两种运行模式：
- **auto 模式：** 自动回复模式，系统自动处理消息并回复
- **manual 模式：** 手动确认模式，需要人工确认后才发送回复

**启动命令：**
```bash
python main.py --mode auto      # 自动回复模式
python main.py --mode manual    # 手动确认模式
```

### 2. config.py
配置管理模块，包含以下配置项：

**Coze API 配置：**
- `COZE_API_TOKEN`: Coze API 令牌（必填）
- `COZE_BOT_ID`: Coze 机器人 ID（必填）
- `COZE_API_BASE`: API 基础 URL（国内版：https://api.coze.cn）

**闲鱼配置：**
- `XIANYU_CHECK_INTERVAL`: 检查新消息间隔（秒），默认 10
- `XIANYU_URL`: 闲鱼网页版消息页面 URL

**消息处理配置：**
- `SKIP_DUPLICATE_MSG`: 是否跳过重复消息，默认 true
- `MSG_EXPIRE_SECONDS`: 消息去重过期时间（秒），默认 60
- `MESSAGE_MERGE_ENABLED`: 是否启用消息合并，默认 true
- `MESSAGE_MERGE_WAIT_SECONDS`: 等待合并的时间窗口（秒），默认 3
- `MESSAGE_MERGE_MIN_LENGTH`: 低于此长度的消息触发等待，默认 5

**主动营销配置：**
- `INACTIVE_ENABLED`: 是否启用主动发消息，默认 true
- `INACTIVE_TIMEOUT_MINUTES`: 超时时间（分钟），默认 3
- `INACTIVE_MESSAGE`: 发送给 Coze 的触发消息，默认 "[inactive]"
- `INACTIVE_SKIP_RESPONSE`: Coze 跳过发送的回复，默认 "[inact_skip]"

**对话记忆配置：**
- `MEMORY_ENABLED`: 是否启用跨会话记忆，默认 true
- `MEMORY_CONTEXT_ROUNDS`: 获取历史对话轮数，默认 5

**浏览器配置：**
- `HEADLESS`: 是否无头模式运行，默认 false
- `USER_DATA_DIR`: 浏览器数据目录，用于保持登录状态
- `BROWSER_WIDTH`: 浏览器窗口宽度，默认 1280
- `BROWSER_HEIGHT`: 浏览器窗口高度，默认 800

**数据库配置：**
- `DB_HOST`: 数据库主机，默认 localhost
- `DB_PORT`: 数据库端口，默认 3306
- `DB_USER`: 数据库用户名，默认 root
- `DB_PASSWORD`: 数据库密码
- `DB_NAME`: 数据库名称，默认 xianyu

### 3. message_handler.py
消息处理核心逻辑，包含以下功能：

**消息合并机制：**
- 检测用户短消息（少于 MESSAGE_MERGE_MIN_LENGTH 字符）
- 等待 MESSAGE_MERGE_WAIT_SECONDS 秒，收集连续消息
- 合并后统一处理，避免 AI 回复混乱

**跨会话记忆：**
- 当用户从新商品发起会话时，自动获取其旧会话的历史记录
- 构建上下文前缀，传递给新会话的第一条消息
- 支持配置获取的历史对话轮数（MEMORY_CONTEXT_ROUNDS）

**Inactive 主动发消息：**
- 用户沉默超过 INACTIVE_TIMEOUT_MINUTES 分钟后触发
- 检查订单状态，排除已付款用户
- 发送内部触发消息 "[inactive]" 给 Coze
- Coze 可选择回复内容或跳过发送（返回 "[inact_skip]"）

**重复消息过滤：**
- 基于消息内容 + 买家昵称生成唯一标识
- 在 MSG_EXPIRE_SECONDS 秒内跳过重复消息
- 定期清理过期的已处理标记

### 4. coze_client.py
Coze API 客户端，提供以下功能：

**异步方法：**
- `create_conversation(user_id)`: 创建新会话
- `get_conversation_history(conversation_id, limit)`: 获取会话历史消息
- `chat(user_message, user_id, conversation_id, custom_variables)`: 发送消息并获取回复
- `clear_conversation_context(conversation_id)`: 清除会话上下文

**同步方法（供 GUI 使用）：**
- `list_conversations_sync(page_num, page_size)`: 获取会话列表
- `delete_conversation_sync(conversation_id)`: 删除会话
- `clear_conversation_context_sync(conversation_id)`: 清除会话上下文

**自定义变量传递：**
- `buyer_name`: 买家用户名
- `order_status`: 订单状态
- `product_info`: 商品信息（包含标题、价格、备注）
- `customer_type`: 客户类型（new/returning）
- `USER_INPUT`: 用户消息内容
- `CONVERSATION_NAME`: 会话名称

### 5. xianyu_browser.py
闲鱼浏览器自动化模块，提供以下功能：

**会话管理：**
- `get_conversation_list()`: 获取所有会话列表
- `get_unread_conversations()`: 获取有未读消息的会话
- `enter_conversation(conversation)`: 进入指定会话
- `go_back_to_list()`: 返回会话列表

**消息处理：**
- `get_current_conversation_messages()`: 获取当前会话的消息列表（包括图片）
- `send_message(content)`: 发送消息

**数据提取：**
- `get_product_info()`: 获取当前会话关联的商品信息（标题、价格、订单状态）
- `get_user_id(max_retries)`: 获取当前会话的用户唯一 ID（闲鱼号）
- `get_item_id(max_retries)`: 获取当前会话关联的商品 ID

**登录状态：**
- `check_login_status()`: 检查是否已登录
- `wait_for_login(timeout)`: 等待用户手动登录

**订单状态映射：**
系统内置了订单状态映射表，将闲鱼原始状态转换为简化状态：
- '交易成功' → '已完成'
- '去评价' → '已完成'
- '交易关闭' → '已关闭'
- '交易取消' → '已取消'
- '等待买家收货' → '已发货'
- '等待卖家发货' → '已付款'
- '等待买家付款' → '待付款'
- '退款中' → '退款中'
- '已退款' → '已退款'

### 6. db_manager.py
数据库管理模块，管理以下数据表：

**users 表（用户信息）：**
- `buyer_name`: 买家昵称（唯一）
- `coze_conversation_id`: Coze 会话 ID
- `is_whitelist`: 是否白名单用户
- `created_at`: 创建时间
- `updated_at`: 更新时间

**conversation_history 表（对话历史）：**
- `buyer_name`: 买家昵称
- `role`: 角色（user/assistant）
- `content`: 消息内容
- `coze_conversation_id`: Coze 会话 ID
- `created_at`: 创建时间

**user_sessions 表（用户会话）：**
- `user_id`: 闲鱼用户唯一 ID
- `item_id`: 商品 ID
- `buyer_name`: 买家昵称
- `product_title`: 商品标题（前 15 字）
- `conversation_id`: Coze 会话 ID
- `summary`: 会话摘要
- `inactive_sent`: 是否已发送过 inactive
- `customer_type`: 客户类型（new/returning）
- `order_status`: 订单状态
- `last_message_at`: 最后消息时间
- `created_at`: 创建时间
- `updated_at`: 更新时间
- 唯一索引：unique_user_item (user_id, item_id)

**products 表（商品信息）：**
- `item_id`: 商品 ID（主键）
- `title`: 商品标题
- `price`: 商品价格
- `notes`: 备注
- `created_at`: 创建时间
- `updated_at`: 更新时间

### 7. gui.py
图形用户界面，提供以下功能：

**页面布局：**
- 左侧导航栏：概览、用户管理、会话管理、商品管理、Coze 配置、日志、设置
- 右侧内容区：各功能页面的具体内容

**主要功能：**
- 启动/停止 RPA 系统
- 暂停/恢复 消息处理
- 用户管理：查看用户列表、设置白名单、查看对话历史
- 会话管理：查看会话列表、清除会话、查看对话记录
- 商品管理：查看商品列表、添加/编辑商品信息
- Coze 配置：配置 Coze 变量、订单状态映射、系统提示词
- 日志查看：实时查看系统日志
- 系统设置：配置系统参数

### 8. logger_setup.py
日志配置模块，提供以下功能：
- 配置 loguru 日志输出格式
- 支持控制台输出和文件输出
- 提供 GUI 对话记录回调函数
- 支持日志输出重定向到 GUI 界面

## 数据库设计

### users 表
```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_name VARCHAR(255) NOT NULL UNIQUE,
    coze_conversation_id VARCHAR(255),
    is_whitelist TINYINT(1) DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### conversation_history 表
```sql
CREATE TABLE conversation_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    coze_conversation_id VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### user_sessions 表
```sql
CREATE TABLE user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL COMMENT '闲鱼用户唯一ID',
    item_id VARCHAR(50) NOT NULL COMMENT '商品ID',
    buyer_name VARCHAR(255) COMMENT '买家昵称',
    product_title VARCHAR(100) COMMENT '商品标题（前15字）',
    conversation_id VARCHAR(255) COMMENT 'Coze会话ID',
    summary TEXT COMMENT '会话摘要',
    inactive_sent TINYINT(1) DEFAULT 0 COMMENT '是否已发送过inactive',
    customer_type VARCHAR(20) DEFAULT 'new' COMMENT '客户类型: new/returning',
    order_status VARCHAR(50) COMMENT '订单状态',
    last_message_at DATETIME COMMENT '最后消息时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_item (user_id, item_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### products 表
```sql
CREATE TABLE products (
    item_id VARCHAR(50) PRIMARY KEY COMMENT '商品ID',
    title VARCHAR(255) COMMENT '商品标题',
    price VARCHAR(20) COMMENT '商品价格',
    notes TEXT COMMENT '备注',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

## 安装和运行

### 环境要求
- Python 3.8+
- MySQL 5.7+
- Chromium 浏览器（Playwright 会自动下载）

### 安装步骤

1. **克隆项目：**
```bash
git clone https://github.com/xinxinxiangrong1994/xinayu_agent_kefu.git
cd xinayu_agent_kefu
```

2. **安装 Python 依赖：**
```bash
pip install -r requirements.txt
```

3. **安装 Playwright 浏览器：**
```bash
playwright install chromium
```

4. **配置环境变量：**
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的配置
```

**必填配置：**
- `COZE_API_TOKEN`: Coze API 令牌
- `COZE_BOT_ID`: Coze 机器人 ID
- `DB_HOST`: 数据库主机
- `DB_PORT`: 数据库端口
- `DB_USER`: 数据库用户名
- `DB_PASSWORD`: 数据库密码
- `DB_NAME`: 数据库名称

5. **创建数据库：**
```sql
CREATE DATABASE xianyu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

6. **运行程序：**

**GUI 模式（推荐）：**
```bash
python gui.py
```

**命令行模式：**
```bash
# 自动回复模式
python main.py --mode auto

# 手动确认模式
python main.py --mode manual
```

**Windows 用户：**
```bash
# 双击运行
start.bat
```

## 开发规范

### 代码风格
- 使用类型注解（Type Hints）
- 使用 async/await 异步编程
- 使用 loguru 进行日志记录
- 遵循 PEP 8 代码规范
- 使用中文注释

### 日志级别
- `DEBUG`: 调试信息，用于开发阶段
- `INFO`: 一般信息，如启动、停止、会话创建等
- `WARNING`: 警告信息，如未获取到某些数据
- `ERROR`: 错误信息，如异常、失败等

### 错误处理
- 使用 try-except 捕获异常
- 记录详细的错误日志
- 对于网络请求，使用适当的超时设置
- 对于关键操作，提供重试机制

### 数据库操作
- 使用上下文管理器管理数据库连接
- 使用参数化查询防止 SQL 注入
- 及时提交事务
- 在异常时回滚事务

## 测试

项目包含以下测试文件：
- `test_coze.py`: Coze API 测试
- `test_coze_memory.py`: Coze 记忆功能测试
- `test_custom_vars.py`: 自定义变量测试
- `test_gui.py`: GUI 测试

运行测试：
```bash
python test_coze.py
python test_coze_memory.py
python test_custom_vars.py
python test_gui.py
```

## 常见问题

### 1. 登录失败
- 确保浏览器数据目录（USER_DATA_DIR）有正确的权限
- 检查是否首次运行，需要手动登录一次
- 尝试删除 browser_data 目录后重新登录

### 2. 消息无法发送
- 检查输入框选择器是否正确
- 检查发送按钮选择器是否正确
- 尝试增加 CONVERSATION_ENTER_DELAY 配置值
- 检查是否有浏览器弹窗阻挡

### 3. Coze API 调用失败
- 检查 COZE_API_TOKEN 和 COZE_BOT_ID 是否正确
- 检查网络连接是否正常
- 检查 Coze API 是否有访问限制
- 查看日志中的详细错误信息

### 4. 数据库连接失败
- 检查数据库配置是否正确
- 检查数据库服务是否启动
- 检查数据库用户权限
- 检查防火墙设置

### 5. 消息合并不准确
- 调整 MESSAGE_MERGE_WAIT_SECONDS 配置
- 调整 MESSAGE_MERGE_MIN_LENGTH 配置
- 检查是否启用了消息合并功能

## 项目维护

### 更新依赖
```bash
pip install --upgrade -r requirements.txt
playwright install --with-deps chromium
```

### 清理数据
```bash
# 清理用户会话
python clear_user_session.py
```

### 备份数据库
```bash
mysqldump -u root -p xianyu > backup.sql
```

### 恢复数据库
```bash
mysql -u root -p xianyu < backup.sql
```

## 技术文档

详细的技术文档和功能更新方案请参考：
- `docs/功能更新方案文档.md`
- `docs/闲鱼智能客服RPA_技术方案文档.docx`

## 联系方式

- 作者：xinxinxiangrong1994
- 项目地址：https://github.com/xinxinxiangrong1994/xinayu_agent_kefu
- 邮箱：740074553@qq.com
- 微信：15701327230

## 许可证

本项目采用开源许可证，详见 LICENSE 文件。

## 致谢

感谢所有对本项目做出贡献的开发者和用户。
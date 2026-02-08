"""LLM客户端模块 - 支持多种大语言模型"""
import httpx
from typing import Optional, List, Dict
from loguru import logger
from config import Config


class LLMClient:
    """LLM大语言模型客户端 - 支持多种模型提供商"""

    def __init__(self):
        self.provider = Config.LLM_PROVIDER
        self.api_key = Config.LLM_API_KEY
        self.api_base = Config.LLM_API_BASE
        self.model = Config.LLM_MODEL
        self.vision_model = Config.LLM_VISION_MODEL
        self.vision_enabled = Config.LLM_VISION_ENABLED
        self.max_tokens = Config.LLM_MAX_TOKENS
        self.temperature = Config.LLM_TEMPERATURE

        # 本地模型配置
        self.local_base = Config.LLM_LOCAL_BASE
        self.local_model = Config.LLM_LOCAL_MODEL

        # 会话存储 (conversation_id -> messages)
        self.conversations: Dict[str, List[Dict]] = {}

        # 设置请求头
        self.headers = {
            "Content-Type": "application/json",
        }

        # 根据提供商设置API Key
        if self.api_key:
            self.headers["Authorization"] = f"Bearer {self.api_key}"

        logger.info(f"[LLM] 初始化客户端 - 提供商: {self.provider}, 模型: {self.model}")

    def _get_endpoint(self, endpoint_type: str) -> str:
        """获取API端点"""
        base = self.api_base

        # 本地模型使用Ollama格式
        if self.provider == "ollama":
            base = self.local_base
            if endpoint_type == "chat":
                return f"{base}/api/chat"
            elif endpoint_type == "generate":
                return f"{base}/api/generate"

        # 其他模型使用OpenAI兼容格式
        if endpoint_type == "chat":
            return f"{base}/chat/completions"
        elif endpoint_type == "models":
            return f"{base}/models"

        return base

    def _build_messages(self, user_message: str, conversation_id: Optional[str] = None,
                       custom_variables: Optional[Dict] = None, images: List[str] = None) -> List[Dict]:
        """构建消息列表"""
        messages = []

        # 获取历史消息
        if conversation_id and conversation_id in self.conversations:
            messages = self.conversations[conversation_id].copy()

        # 构建系统提示词
        system_prompt = self._build_system_prompt(custom_variables)

        # 添加系统提示词（如果存在）
        if system_prompt:
            # 检查是否已有系统消息
            if not messages or messages[0].get("role") != "system":
                messages.insert(0, {"role": "system", "content": system_prompt})
            else:
                # 更新现有系统消息
                messages[0]["content"] = system_prompt

        # 处理用户消息（包含图片）
        if images and self.vision_enabled:
            # 多模态消息
            content = [
                {"type": "text", "text": user_message}
            ]
            for img_url in images:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": img_url}
                })
            messages.append({"role": "user", "content": content})
        else:
            # 纯文本消息
            messages.append({"role": "user", "content": user_message})

        return messages

    def _build_system_prompt(self, custom_variables: Optional[Dict] = None) -> str:
        """构建系统提示词"""
        prompt = "你是一个专业的闲鱼客服助手，负责回答买家的问题。"

        if custom_variables:
            parts = []

            # 买家信息
            if "buyer_name" in custom_variables:
                parts.append(f"买家姓名: {custom_variables['buyer_name']}")

            # 订单状态
            if "order_status" in custom_variables:
                parts.append(f"订单状态: {custom_variables['order_status']}")

            # 商品信息
            if "product_info" in custom_variables:
                product = custom_variables['product_info']
                if isinstance(product, dict):
                    if "title" in product:
                        parts.append(f"商品标题: {product['title']}")
                    if "price" in product:
                        parts.append(f"商品价格: {product['price']}")
                    if "notes" in product:
                        parts.append(f"商品备注: {product['notes']}")
                else:
                    parts.append(f"商品信息: {product}")

            # 客户类型
            if "customer_type" in custom_variables:
                customer_type = custom_variables['customer_type']
                if customer_type == "returning":
                    parts.append("这是回头客，请提供更个性化的服务。")

            # 自定义提示词
            if "prompt" in custom_variables:
                parts.append(f"\n{custom_variables['prompt']}")

            if parts:
                prompt += "\n\n" + "\n".join(parts)

        return prompt

    async def chat(
        self,
        user_message: str,
        user_id: str = "default_user",
        conversation_id: Optional[str] = None,
        custom_variables: Optional[Dict] = None,
        images: List[str] = None,
    ) -> tuple:
        """
        发送消息给LLM并获取回复

        Args:
            user_message: 用户消息
            user_id: 用户标识
            conversation_id: 会话ID，用于保持上下文
            custom_variables: 自定义变量
            images: 图片URL列表

        Returns:
            tuple: (回复内容, conversation_id)
        """
        try:
            # 如果没有会话ID，创建新会话
            if not conversation_id:
                conversation_id = await self.create_conversation(user_id)
                logger.info(f"[LLM] 创建新会话: {conversation_id}")

            # 构建消息列表
            messages = self._build_messages(user_message, conversation_id, custom_variables, images)

            # 选择模型
            model = self.vision_model if images and self.vision_enabled else self.model

            logger.info(f"[LLM] 发送消息 - user_id: {user_id}, conversation_id: {conversation_id}, model: {model}")
            logger.debug(f"[LLM] 消息内容: {user_message[:100]}...")

            # 构建请求
            payload = {
                "model": model,
                "messages": messages,
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
            }

            # Ollama特殊处理
            if self.provider == "ollama":
                payload["stream"] = False
                payload["model"] = self.local_model

            # 调用API
            reply = await self._call_api(payload)

            if reply:
                # 保存对话历史
                self.conversations[conversation_id] = messages
                self.conversations[conversation_id].append({"role": "assistant", "content": reply})

                logger.info(f"[LLM] 获取回复: {reply[:100]}...")
                return (reply, conversation_id)
            else:
                error_msg = "抱歉，系统暂时无法处理您的请求，请稍后再试。"
                logger.error(f"[LLM] 获取回复失败")
                return (error_msg, conversation_id)

        except Exception as e:
            logger.error(f"[LLM] 聊天异常: {e}")
            return ("抱歉，系统出现错误，请稍后再试。", conversation_id)

    async def _call_api(self, payload: Dict) -> str:
        """调用LLM API"""
        endpoint = self._get_endpoint("chat")

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    endpoint,
                    headers=self.headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

                logger.debug(f"[LLM] API响应: {data}")

                # 解析响应
                if self.provider == "ollama":
                    # Ollama格式
                    if "message" in data:
                        return data["message"]["content"]
                else:
                    # OpenAI兼容格式
                    if "choices" in data and len(data["choices"]) > 0:
                        return data["choices"][0]["message"]["content"]

                logger.error(f"[LLM] 无法解析API响应: {data}")
                return ""

        except httpx.TimeoutException:
            logger.error("[LLM] API请求超时")
            return ""
        except httpx.HTTPStatusError as e:
            logger.error(f"[LLM] API请求失败: {e.response.status_code} - {e.response.text}")
            return ""
        except Exception as e:
            logger.error(f"[LLM] API调用异常: {e}")
            return ""

    async def create_conversation(self, user_id: str) -> str:
        """
        为用户创建一个新的会话

        Args:
            user_id: 用户标识

        Returns:
            conversation_id
        """
        import uuid
        conversation_id = f"{user_id}_{uuid.uuid4().hex[:8]}"
        self.conversations[conversation_id] = []
        logger.info(f"[LLM] 创建会话: {conversation_id}")
        return conversation_id

    async def get_conversation_history(self, conversation_id: str, limit: int = 10) -> List[Dict]:
        """
        获取会话的历史消息记录

        Args:
            conversation_id: 会话ID
            limit: 获取的消息数量

        Returns:
            list: 消息列表
        """
        if not conversation_id or conversation_id not in self.conversations:
            return []

        messages = self.conversations[conversation_id]
        # 返回最近的limit条消息
        return messages[-limit:] if len(messages) > limit else messages

    async def clear_conversation_context(self, conversation_id: str) -> bool:
        """
        清除指定会话的上下文

        Args:
            conversation_id: 会话ID

        Returns:
            是否清除成功
        """
        if not conversation_id:
            logger.warning("[LLM] 清除上下文失败: conversation_id 为空")
            return False

        if conversation_id in self.conversations:
            # 保留系统消息，清除其他消息
            messages = self.conversations[conversation_id]
            self.conversations[conversation_id] = [
                msg for msg in messages if msg.get("role") == "system"
            ]
            logger.info(f"[LLM] 成功清除会话上下文: {conversation_id}")
            return True
        else:
            logger.warning(f"[LLM] 会话不存在: {conversation_id}")
            return False

    # ========== 同步方法（供GUI使用） ==========

    def list_conversations_sync(self, page_num: int = 1, page_size: int = 50) -> Dict:
        """
        获取会话列表 - 同步版本

        Args:
            page_num: 页码
            page_size: 每页条目数

        Returns:
            dict: {'conversations': [...], 'has_more': bool, 'total': int}
        """
        conversations = [
            {
                'id': conv_id,
                'user_id': conv_id.split('_')[0] if '_' in conv_id else 'unknown',
                'created_at': '2024-01-01',
                'updated_at': '2024-01-01',
            }
            for conv_id in list(self.conversations.keys())
        ]

        return {
            'conversations': conversations,
            'has_more': False,
            'total': len(conversations)
        }

    def delete_conversation_sync(self, conversation_id: str) -> bool:
        """
        删除指定会话 - 同步版本

        Args:
            conversation_id: 会话ID

        Returns:
            是否删除成功
        """
        if not conversation_id:
            return False

        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            logger.info(f"[LLM] 成功删除会话: {conversation_id}")
            return True
        else:
            logger.warning(f"[LLM] 会话不存在: {conversation_id}")
            return False

    def clear_conversation_context_sync(self, conversation_id: str) -> bool:
        """
        清除指定会话的上下文 - 同步版本

        Args:
            conversation_id: 会话ID

        Returns:
            是否清除成功
        """
        if not conversation_id:
            logger.warning("[LLM] 清除上下文失败: conversation_id 为空")
            return False

        if conversation_id in self.conversations:
            messages = self.conversations[conversation_id]
            self.conversations[conversation_id] = [
                msg for msg in messages if msg.get("role") == "system"
            ]
            logger.info(f"[LLM] 成功清除会话上下文: {conversation_id}")
            return True
        else:
            logger.warning(f"[LLM] 会话不存在: {conversation_id}")
            return False


# 简单测试
if __name__ == "__main__":
    import asyncio

    async def test():
        client = LLMClient()
        reply, conv_id = await client.chat("你好，这个商品还在吗？")
        print(f"回复: {reply}")
        print(f"会话ID: {conv_id}")

    asyncio.run(test())
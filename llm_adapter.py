"""LLM适配器模块 - 统一不同模型的调用接口"""
from typing import Optional, List, Dict
from loguru import logger
from llm_client import LLMClient


class LLMAdapter:
    """LLM适配器 - 提供统一的调用接口"""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    async def chat(
        self,
        user_message: str,
        user_id: str = "default_user",
        conversation_id: Optional[str] = None,
        additional_context: Optional[str] = None,
        custom_variables: Optional[Dict] = None,
    ) -> tuple:
        """
        发送消息并获取回复（适配器接口）

        Args:
            user_message: 用户消息
            user_id: 用户标识
            conversation_id: 会话ID
            additional_context: 额外上下文信息
            custom_variables: 自定义变量

        Returns:
            tuple: (回复内容, conversation_id)
        """
        # 解析图片URL
        images = self._extract_images(user_message)
        # 移除图片URL，只保留文本
        clean_message = self._remove_image_urls(user_message)

        # 添加额外上下文
        if additional_context:
            clean_message = f"{additional_context}\n{clean_message}"

        # 调用LLM客户端
        return await self.llm_client.chat(
            user_message=clean_message,
            user_id=user_id,
            conversation_id=conversation_id,
            custom_variables=custom_variables,
            images=images,
        )

    def _extract_images(self, message: str) -> List[str]:
        """
        从消息中提取图片URL

        Args:
            message: 消息内容

        Returns:
            图片URL列表
        """
        images = []
        lines = message.split('\n')

        for line in lines:
            line = line.strip()
            # 检查是否是URL
            if line.startswith('http://') or line.startswith('https://'):
                # 检查是否是图片URL
                if any(ext in line.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']):
                    images.append(line)

        return images

    def _remove_image_urls(self, message: str) -> str:
        """
        从消息中移除图片URL

        Args:
            message: 消息内容

        Returns:
            清理后的消息
        """
        lines = message.split('\n')
        clean_lines = []

        for line in lines:
            line = line.strip()
            # 跳过图片URL
            if line.startswith('http://') or line.startswith('https://'):
                if any(ext in line.lower() for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']):
                    continue
            clean_lines.append(line)

        return '\n'.join(clean_lines)

    async def create_conversation(self, user_id: str) -> Optional[str]:
        """
        创建新会话

        Args:
            user_id: 用户标识

        Returns:
            conversation_id
        """
        return await self.llm_client.create_conversation(user_id)

    async def get_conversation_history(self, conversation_id: str, limit: int = 10) -> List[Dict]:
        """
        获取会话历史

        Args:
            conversation_id: 会话ID
            limit: 消息数量

        Returns:
            消息列表
        """
        return await self.llm_client.get_conversation_history(conversation_id, limit)

    async def clear_conversation_context(self, conversation_id: str) -> bool:
        """
        清除会话上下文

        Args:
            conversation_id: 会话ID

        Returns:
            是否成功
        """
        return await self.llm_client.clear_conversation_context(conversation_id)

    # ========== 同步方法（供GUI使用） ==========

    def list_conversations_sync(self, page_num: int = 1, page_size: int = 50) -> Dict:
        """
        获取会话列表 - 同步版本

        Args:
            page_num: 页码
            page_size: 每页条目数

        Returns:
            dict
        """
        return self.llm_client.list_conversations_sync(page_num, page_size)

    def delete_conversation_sync(self, conversation_id: str) -> bool:
        """
        删除会话 - 同步版本

        Args:
            conversation_id: 会话ID

        Returns:
            是否成功
        """
        return self.llm_client.delete_conversation_sync(conversation_id)

    def clear_conversation_context_sync(self, conversation_id: str) -> bool:
        """
        清除会话上下文 - 同步版本

        Args:
            conversation_id: 会话ID

        Returns:
            是否成功
        """
        return self.llm_client.clear_conversation_context_sync(conversation_id)


# 简单测试
if __name__ == "__main__":
    import asyncio

    async def test():
        from config import Config
        llm_client = LLMClient()
        adapter = LLMAdapter(llm_client)

        # 测试图片URL提取
        test_msg = "你好\nhttps://example.com/image.jpg\n这个商品怎么样？"
        images = adapter._extract_images(test_msg)
        clean_msg = adapter._remove_image_urls(test_msg)
        print(f"提取的图片: {images}")
        print(f"清理后的消息: {clean_msg}")

        # 测试聊天
        reply, conv_id = await adapter.chat("你好，这个商品还在吗？")
        print(f"回复: {reply}")
        print(f"会话ID: {conv_id}")

    asyncio.run(test())

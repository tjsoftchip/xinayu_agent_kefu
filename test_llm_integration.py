"""LLM集成测试脚本"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from llm_client import LLMClient
from llm_adapter import LLMAdapter
from db_manager import db_manager


async def test_llm_client():
    """测试LLM客户端"""
    print("=" * 50)
    print("测试LLM客户端")
    print("=" * 50)

    # 显示配置
    print(f"提供商: {Config.LLM_PROVIDER}")
    print(f"模型: {Config.LLM_MODEL}")
    print(f"API Base: {Config.LLM_API_BASE}")
    print(f"API Key: {Config.LLM_API_KEY[:20]}..." if Config.LLM_API_KEY else "API Key: 未设置")

    if not Config.LLM_API_KEY and Config.LLM_PROVIDER != "ollama":
        print("\n警告: 未设置API Key，跳过LLM测试")
        print("请在.env文件中设置LLM_API_KEY")
        return False

    try:
        client = LLMClient()
        adapter = LLMAdapter(client)

        # 测试创建会话
        print("\n1. 测试创建会话...")
        conv_id = await adapter.create_conversation("test_user")
        print(f"   ✓ 会话ID: {conv_id}")

        # 测试发送消息
        print("\n2. 测试发送消息...")
        reply, conv_id = await adapter.chat(
            user_message="你好，请简单介绍一下自己。",
            user_id="test_user",
            conversation_id=conv_id
        )
        print(f"   ✓ 回复: {reply[:100]}...")

        # 测试获取历史
        print("\n3. 测试获取对话历史...")
        history = await adapter.get_conversation_history(conv_id, limit=10)
        print(f"   ✓ 历史消息数: {len(history)}")

        # 测试清除上下文
        print("\n4. 测试清除上下文...")
        result = await adapter.clear_conversation_context(conv_id)
        print(f"   ✓ 清除结果: {result}")

        print("\n✓ LLM客户端测试通过")
        return True

    except Exception as e:
        print(f"\n✗ LLM客户端测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_sqlite_db():
    """测试SQLite数据库"""
    print("\n" + "=" * 50)
    print("测试SQLite数据库")
    print("=" * 50)

    try:
        # 测试连接
        print("\n1. 测试数据库连接...")
        if db_manager.connect():
            print(f"   ✓ 数据库连接成功: {Config.DB_PATH}")
        else:
            print("   ✗ 数据库连接失败")
            return False

        # 测试初始化表
        print("\n2. 测试初始化数据表...")
        if db_manager.init_tables():
            print("   ✓ 数据表初始化成功")
        else:
            print("   ✗ 数据表初始化失败")
            return False

        # 测试用户操作
        print("\n3. 测试用户操作...")
        user = db_manager.get_or_create_user("测试用户")
        print(f"   ✓ 创建/获取用户: {user['buyer_name']}")

        # 测试添加消息
        print("\n4. 测试添加消息...")
        db_manager.add_message("测试用户", "user", "这是一条测试消息")
        db_manager.add_message("测试用户", "assistant", "这是一条测试回复")
        print("   ✓ 消息添加成功")

        # 测试获取历史
        print("\n5. 测试获取对话历史...")
        history = db_manager.get_conversation_history("测试用户", limit=10)
        print(f"   ✓ 获取到 {len(history)} 条历史消息")

        # 测试会话操作
        print("\n6. 测试会话操作...")
        session = db_manager.get_or_create_session(
            user_id="test_user_123",
            item_id="item_456",
            buyer_name="测试用户",
            order_status="待付款"
        )
        print(f"   ✓ 创建/获取会话: user_id={session['user_id']}, item_id={session['item_id']}")

        # 测试商品操作
        print("\n7. 测试商品操作...")
        db_manager.add_or_update_product(
            item_id="item_456",
            title="测试商品",
            price="99.99",
            notes="这是一个测试商品"
        )
        product = db_manager.get_product("item_456")
        print(f"   ✓ 商品: {product['title']}, 价格: {product['price']}")

        # 关闭连接
        db_manager.close()
        print("\n✓ SQLite数据库测试通过")
        return True

    except Exception as e:
        print(f"\n✗ SQLite数据库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_config():
    """测试配置"""
    print("=" * 50)
    print("测试配置")
    print("=" * 50)

    try:
        print(f"\nLLM配置:")
        print(f"  提供商: {Config.LLM_PROVIDER}")
        print(f"  模型: {Config.LLM_MODEL}")
        print(f"  API Base: {Config.LLM_API_BASE}")
        print(f"  API Key: {'已设置' if Config.LLM_API_KEY else '未设置'}")
        print(f"  视觉模型: {Config.LLM_VISION_MODEL}")
        print(f"  视觉启用: {Config.LLM_VISION_ENABLED}")

        print(f"\n数据库配置:")
        print(f"  类型: {Config.DB_TYPE}")
        print(f"  路径: {Config.DB_PATH}")

        print(f"\n系统配置:")
        print(f"  检查间隔: {Config.XIANYU_CHECK_INTERVAL}秒")
        print(f"  消息合并: {Config.MESSAGE_MERGE_ENABLED}")
        print(f"  对话记忆: {Config.MEMORY_ENABLED}")

        print("\n✓ 配置测试通过")
        return True

    except Exception as e:
        print(f"\n✗ 配置测试失败: {e}")
        return False


async def main():
    """主测试函数"""
    print("\n" + "=" * 50)
    print("闲鱼智能客服 - LLM集成测试")
    print("=" * 50)

    results = []

    # 测试配置
    results.append(("配置测试", test_config()))

    # 测试SQLite数据库
    results.append(("SQLite数据库测试", test_sqlite_db()))

    # 测试LLM客户端
    results.append(("LLM客户端测试", await test_llm_client()))

    # 总结
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)

    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")

    all_passed = all(result for _, result in results)

    if all_passed:
        print("\n🎉 所有测试通过！系统升级成功！")
    else:
        print("\n⚠️  部分测试失败，请检查错误信息")

    return all_passed


if __name__ == "__main__":
    asyncio.run(main())

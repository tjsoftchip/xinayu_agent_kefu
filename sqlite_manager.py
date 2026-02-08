"""SQLite数据库管理模块"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from config import Config
from logger_setup import logger


class SQLiteManager:
    """SQLite数据库管理器"""

    def __init__(self):
        self.config = Config()
        self.db_path = self.config.DB_PATH
        self.connection = None

    def connect(self):
        """连接数据库"""
        try:
            # 确保数据库文件所在目录存在
            db_file = Path(self.db_path)
            db_file.parent.mkdir(parents=True, exist_ok=True)

            self.connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
                timeout=30.0
            )
            # 启用外键约束
            self.connection.execute("PRAGMA foreign_keys = ON")
            # 设置行工厂，返回字典格式
            self.connection.row_factory = sqlite3.Row
            logger.info(f"SQLite数据库连接成功: {self.db_path}")
            return True
        except Exception as e:
            logger.error(f"SQLite数据库连接失败: {e}")
            return False

    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("SQLite数据库连接已关闭")

    def _ensure_connection(self):
        """确保数据库连接有效"""
        try:
            self.connection.execute("SELECT 1")
        except Exception as e:
            logger.warning(f"数据库连接断开，尝试重连: {e}")
            self.connect()

    def init_tables(self):
        """初始化数据表"""
        try:
            cursor = self.connection.cursor()

            # 创建用户表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    buyer_name TEXT NOT NULL UNIQUE,
                    llm_conversation_id TEXT,
                    is_whitelist INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建对话历史表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    buyer_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    llm_conversation_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建用户会话表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    item_id TEXT NOT NULL,
                    buyer_name TEXT,
                    product_title TEXT,
                    conversation_id TEXT,
                    summary TEXT,
                    inactive_sent INTEGER DEFAULT 0,
                    customer_type TEXT DEFAULT 'new',
                    order_status TEXT,
                    last_message_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, item_id)
                )
            """)

            # 创建商品信息表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    item_id TEXT PRIMARY KEY,
                    title TEXT,
                    price TEXT,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_buyer_name ON users(buyer_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_conv_history_buyer ON conversation_history(buyer_name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_item ON user_sessions(item_id)")

            self.connection.commit()
            logger.info("SQLite数据表初始化成功")
            return True
        except Exception as e:
            logger.error(f"SQLite数据表初始化失败: {e}")
            return False

    def get_or_create_user(self, buyer_name):
        """获取或创建用户"""
        try:
            cursor = self.connection.cursor()

            # 先查找用户
            cursor.execute(
                "SELECT * FROM users WHERE buyer_name = ?",
                (buyer_name,)
            )
            user = cursor.fetchone()

            if user:
                return dict(user)

            # 创建新用户
            cursor.execute(
                "INSERT INTO users (buyer_name) VALUES (?)",
                (buyer_name,)
            )
            self.connection.commit()

            # 获取新创建的用户
            cursor.execute(
                "SELECT * FROM users WHERE buyer_name = ?",
                (buyer_name,)
            )
            return dict(cursor.fetchone())
        except Exception as e:
            logger.error(f"获取/创建用户失败: {e}")
            return None

    def update_conversation_id(self, buyer_name, conversation_id):
        """更新用户的conversation_id（如果用户不存在则创建）"""
        try:
            # 先确保用户存在
            self.get_or_create_user(buyer_name)

            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE users SET llm_conversation_id = ? WHERE buyer_name = ?",
                (conversation_id, buyer_name)
            )
            self.connection.commit()
            logger.info(f"更新用户 {buyer_name} 的conversation_id: {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"更新conversation_id失败: {e}")
            return False

    def clear_conversation_id(self, buyer_name):
        """清除用户的conversation_id并清空对话历史"""
        try:
            cursor = self.connection.cursor()
            # 清除 conversation_id
            cursor.execute(
                "UPDATE users SET llm_conversation_id = NULL WHERE buyer_name = ?",
                (buyer_name,)
            )
            # 清空该用户的对话历史
            cursor.execute(
                "DELETE FROM conversation_history WHERE buyer_name = ?",
                (buyer_name,)
            )
            self.connection.commit()
            logger.info(f"已清除用户 {buyer_name} 的会话ID和对话历史")
            return True
        except Exception as e:
            logger.error(f"清除conversation_id失败: {e}")
            return False

    def get_conversation_id(self, buyer_name):
        """获取用户的conversation_id"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT llm_conversation_id FROM users WHERE buyer_name = ?",
                (buyer_name,)
            )
            result = cursor.fetchone()
            if result and result['llm_conversation_id']:
                return result['llm_conversation_id']
            return None
        except Exception as e:
            logger.error(f"获取conversation_id失败: {e}")
            return None

    def add_message(self, buyer_name, role, content, conversation_id=None):
        """添加对话消息"""
        try:
            # 确保用户存在
            self.get_or_create_user(buyer_name)

            # 如果没传conversation_id，从用户表获取
            if not conversation_id:
                conversation_id = self.get_conversation_id(buyer_name)

            cursor = self.connection.cursor()
            cursor.execute(
                "INSERT INTO conversation_history (buyer_name, role, content, llm_conversation_id) VALUES (?, ?, ?, ?)",
                (buyer_name, role, content, conversation_id)
            )
            self.connection.commit()
            logger.debug(f"保存消息 - 用户:{buyer_name}, 角色:{role}, 会话ID:{conversation_id}")
            return True
        except Exception as e:
            logger.error(f"添加消息失败: {e}")
            return False

    def get_conversation_history(self, buyer_name, limit=10):
        """获取用户的对话历史"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """
                SELECT role, content, llm_conversation_id, created_at
                FROM conversation_history
                WHERE buyer_name = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (buyer_name, limit)
            )
            messages = [dict(row) for row in cursor.fetchall()]
            # 反转顺序，让最早的消息在前面
            return list(reversed(messages))
        except Exception as e:
            logger.error(f"获取对话历史失败: {e}")
            return []

    def get_conversation_count(self, buyer_name):
        """获取用户的对话轮数"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT COUNT(*) as count FROM conversation_history WHERE buyer_name = ?",
                (buyer_name,)
            )
            result = cursor.fetchone()
            return result['count'] if result else 0
        except Exception as e:
            logger.error(f"获取对话轮数失败: {e}")
            return 0

    def is_user_in_whitelist(self, buyer_name: str) -> bool:
        """检查用户是否在白名单中"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT is_whitelist FROM users WHERE buyer_name = ?",
                (buyer_name,)
            )
            result = cursor.fetchone()
            if result:
                return bool(result.get('is_whitelist', 0))
            return False
        except Exception as e:
            logger.error(f"检查白名单状态失败: {e}")
            return False

    def set_user_whitelist(self, buyer_name: str, is_whitelist: bool) -> bool:
        """设置用户的白名单状态"""
        try:
            # 确保用户存在
            self.get_or_create_user(buyer_name)

            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE users SET is_whitelist = ? WHERE buyer_name = ?",
                (1 if is_whitelist else 0, buyer_name)
            )
            self.connection.commit()
            status = "加入" if is_whitelist else "移出"
            logger.info(f"用户 {buyer_name} 已{status}白名单")
            return True
        except Exception as e:
            logger.error(f"设置白名单状态失败: {e}")
            return False

    def get_whitelist_users(self) -> list:
        """获取所有白名单用户"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT buyer_name FROM users WHERE is_whitelist = 1 ORDER BY updated_at DESC"
            )
            return [row['buyer_name'] for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取白名单用户列表失败: {e}")
            return []

    def get_all_users_with_status(self) -> list:
        """获取所有用户及其状态"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT u.buyer_name, u.llm_conversation_id, u.is_whitelist,
                       (SELECT COUNT(*) FROM conversation_history ch WHERE ch.buyer_name = u.buyer_name) as msg_count,
                       u.updated_at
                FROM users u
                ORDER BY u.updated_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取用户列表失败: {e}")
            return []

    # ========== user_sessions 表操作方法 ==========

    def get_or_create_session(self, user_id: str, item_id: str, buyer_name: str = None,
                             order_status: str = None, product_title: str = None) -> dict:
        """获取或创建用户会话"""
        try:
            cursor = self.connection.cursor()

            # 先查找会话
            cursor.execute(
                "SELECT * FROM user_sessions WHERE user_id = ? AND item_id = ?",
                (user_id, item_id)
            )
            session = cursor.fetchone()

            if session:
                session = dict(session)
                # 更新最后消息时间
                if product_title:
                    cursor.execute(
                        "UPDATE user_sessions SET last_message_at = CURRENT_TIMESTAMP, product_title = ? WHERE user_id = ? AND item_id = ?",
                        (product_title, user_id, item_id)
                    )
                    session['product_title'] = product_title
                else:
                    cursor.execute(
                        "UPDATE user_sessions SET last_message_at = CURRENT_TIMESTAMP WHERE user_id = ? AND item_id = ?",
                        (user_id, item_id)
                    )
                self.connection.commit()
                return session

            # 检查该用户是否有其他会话
            cursor.execute(
                "SELECT COUNT(*) as cnt, MAX(inactive_sent) as inactive_sent FROM user_sessions WHERE user_id = ?",
                (user_id,)
            )
            result = cursor.fetchone()
            has_other_sessions = result['cnt'] > 0
            customer_type = 'returning' if has_other_sessions else 'new'
            inherit_inactive_sent = 1 if result['inactive_sent'] else 0

            # 创建新会话
            cursor.execute(
                """INSERT INTO user_sessions
                   (user_id, item_id, buyer_name, product_title, customer_type, order_status, last_message_at, inactive_sent)
                   VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)""",
                (user_id, item_id, buyer_name, product_title, customer_type, order_status, inherit_inactive_sent)
            )
            self.connection.commit()

            # 获取新创建的会话
            cursor.execute(
                "SELECT * FROM user_sessions WHERE user_id = ? AND item_id = ?",
                (user_id, item_id)
            )
            return dict(cursor.fetchone())
        except Exception as e:
            logger.error(f"获取/创建会话失败: {e}")
            return None

    def get_session(self, user_id: str, item_id: str) -> dict:
        """获取指定用户和商品的会话"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT * FROM user_sessions WHERE user_id = ? AND item_id = ?",
                (user_id, item_id)
            )
            result = cursor.fetchone()
            return dict(result) if result else None
        except Exception as e:
            logger.error(f"获取会话失败: {e}")
            return None

    def delete_session(self, user_id: str, item_id: str) -> bool:
        """删除指定用户和商品的会话"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute(
                "DELETE FROM user_sessions WHERE user_id = ? AND item_id = ?",
                (user_id, item_id)
            )
            self.connection.commit()
            logger.info(f"已删除会话: user_id={user_id}, item_id={item_id}")
            return True
        except Exception as e:
            logger.error(f"删除会话失败: {e}")
            return False

    def update_session_conversation_id(self, user_id: str, item_id: str, conversation_id: str) -> bool:
        """更新会话的conversation_id"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET conversation_id = ? WHERE user_id = ? AND item_id = ?",
                (conversation_id, user_id, item_id)
            )
            self.connection.commit()
            logger.info(f"更新会话 conversation_id: user={user_id}, item={item_id}, conv={conversation_id}")
            return True
        except Exception as e:
            logger.error(f"更新会话conversation_id失败: {e}")
            return False

    def update_session_message_time(self, user_id: str, item_id: str) -> bool:
        """更新会话的最后消息时间"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET last_message_at = CURRENT_TIMESTAMP WHERE user_id = ? AND item_id = ?",
                (user_id, item_id)
            )
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"更新最后消息时间失败: {e}")
            return False

    def update_session_order_status(self, user_id: str, item_id: str, order_status: str) -> bool:
        """更新会话的订单状态"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET order_status = ? WHERE user_id = ? AND item_id = ?",
                (order_status, user_id, item_id)
            )
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"更新订单状态失败: {e}")
            return False

    def set_inactive_sent(self, user_id: str, sent: bool = True) -> bool:
        """设置用户的inactive发送状态"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET inactive_sent = ? WHERE user_id = ?",
                (1 if sent else 0, user_id)
            )
            self.connection.commit()
            logger.info(f"用户 {user_id} inactive_sent 设置为 {sent}")
            return True
        except Exception as e:
            logger.error(f"设置inactive状态失败: {e}")
            return False

    def is_inactive_sent(self, user_id: str) -> bool:
        """检查用户是否已发送过inactive"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT inactive_sent FROM user_sessions WHERE user_id = ? LIMIT 1",
                (user_id,)
            )
            result = cursor.fetchone()
            if result:
                return bool(result.get('inactive_sent', 0))
            return False
        except Exception as e:
            logger.error(f"检查inactive状态失败: {e}")
            return False

    def get_user_last_message_time(self, user_id: str):
        """获取用户所有会话中的最后消息时间"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT MAX(last_message_at) as last_time FROM user_sessions WHERE user_id = ?",
                (user_id,)
            )
            result = cursor.fetchone()
            if result and result['last_time']:
                return datetime.fromisoformat(result['last_time'])
            return None
        except Exception as e:
            logger.error(f"获取最后消息时间失败: {e}")
            return None

    def get_inactive_candidates(self, timeout_minutes: int = 3) -> list:
        """获取需要发送inactive的用户列表"""
        try:
            paid_statuses = ['paid', '已付款', '待发货', '已发货', '交易成功']
            paid_status_str = ','.join(['?' for _ in paid_statuses])

            cursor = self.connection.cursor()
            cursor.execute(f"""
                SELECT user_id, MAX(last_message_at) as last_time,
                       MAX(buyer_name) as buyer_name,
                       GROUP_CONCAT(DISTINCT item_id) as item_ids,
                       GROUP_CONCAT(DISTINCT conversation_id) as conversation_ids
                FROM user_sessions
                WHERE inactive_sent = 0
                  AND (order_status IS NULL OR order_status NOT IN ({paid_status_str}))
                  AND last_message_at IS NOT NULL
                  AND last_message_at < datetime('now', '-' || ? || ' minutes')
                GROUP BY user_id
            """, (*paid_statuses, timeout_minutes))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取inactive候选用户失败: {e}")
            return []

    def get_user_sessions(self, user_id: str) -> list:
        """获取用户的所有会话"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT * FROM user_sessions WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取用户会话列表失败: {e}")
            return []

    def update_session_summary(self, user_id: str, item_id: str, summary: str) -> bool:
        """更新会话摘要"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET summary = ? WHERE user_id = ? AND item_id = ?",
                (summary, user_id, item_id)
            )
            self.connection.commit()
            logger.info(f"更新会话摘要: user={user_id}, item={item_id}")
            return True
        except Exception as e:
            logger.error(f"更新会话摘要失败: {e}")
            return False

    def get_all_sessions_with_status(self) -> list:
        """获取所有会话及其状态"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT s.user_id, s.item_id, s.buyer_name, s.product_title, s.conversation_id,
                       s.customer_type, s.order_status, s.inactive_sent,
                       s.last_message_at, s.updated_at,
                       COALESCE(u.is_whitelist, 0) as is_whitelist
                FROM user_sessions s
                LEFT JOIN users u ON s.buyer_name = u.buyer_name
                ORDER BY s.updated_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取会话列表失败: {e}")
            return []

    def reset_user_inactive_status(self, user_id: str) -> bool:
        """重置用户的inactive状态"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET inactive_sent = 0 WHERE user_id = ?",
                (user_id,)
            )
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"重置inactive状态失败: {e}")
            return False

    def update_session_buyer_name(self, user_id: str, buyer_name: str) -> bool:
        """更新用户所有会话的buyer_name"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE user_sessions SET buyer_name = ? WHERE user_id = ?",
                (buyer_name, user_id)
            )
            self.connection.commit()
            logger.info(f"更新用户 {user_id} 的 buyer_name: {buyer_name}")
            return True
        except Exception as e:
            logger.error(f"更新buyer_name失败: {e}")
            return False

    def get_user_other_sessions(self, user_id: str, exclude_item_id: str = None) -> list:
        """获取用户的其他会话"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            if exclude_item_id:
                cursor.execute(
                    """SELECT * FROM user_sessions
                       WHERE user_id = ?
                       AND item_id != ?
                       AND conversation_id IS NOT NULL
                       AND conversation_id != ''
                       ORDER BY last_message_at DESC""",
                    (user_id, exclude_item_id)
                )
            else:
                cursor.execute(
                    """SELECT * FROM user_sessions
                       WHERE user_id = ?
                       AND conversation_id IS NOT NULL
                       AND conversation_id != ''
                       ORDER BY last_message_at DESC""",
                    (user_id,)
                )
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取用户其他会话失败: {e}")
            return []

    def get_session_by_conversation_id(self, conversation_id: str) -> dict:
        """根据conversation_id获取会话信息"""
        try:
            self._ensure_connection()
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT * FROM user_sessions WHERE conversation_id = ?",
                (conversation_id,)
            )
            result = cursor.fetchone()
            return dict(result) if result else None
        except Exception as e:
            logger.error(f"根据conversation_id获取会话失败: {e}")
            return None

    def get_all_conversation_ids(self) -> list:
        """获取所有的 conversation_id"""
        try:
            self._ensure_connection()
            conversation_ids = []
            cursor = self.connection.cursor()

            # 从 user_sessions 表获取
            cursor.execute("""
                SELECT DISTINCT conversation_id, buyer_name, item_id, updated_at
                FROM user_sessions
                WHERE conversation_id IS NOT NULL AND conversation_id != ''
                ORDER BY updated_at DESC
            """)
            sessions = cursor.fetchall()
            for s in sessions:
                conversation_ids.append({
                    'conversation_id': s['conversation_id'],
                    'buyer_name': s.get('buyer_name', ''),
                    'item_id': s.get('item_id', ''),
                    'source': 'user_sessions',
                    'updated_at': str(s.get('updated_at', ''))
                })

            # 从 users 表获取
            cursor.execute("""
                SELECT DISTINCT llm_conversation_id, buyer_name, updated_at
                FROM users
                WHERE llm_conversation_id IS NOT NULL AND llm_conversation_id != ''
                ORDER BY updated_at DESC
            """)
            users = cursor.fetchall()
            existing_ids = {c['conversation_id'] for c in conversation_ids}
            for u in users:
                if u['llm_conversation_id'] not in existing_ids:
                    conversation_ids.append({
                        'conversation_id': u['llm_conversation_id'],
                        'buyer_name': u.get('buyer_name', ''),
                        'item_id': '',
                        'source': 'users',
                        'updated_at': str(u.get('updated_at', ''))
                    })

            return conversation_ids
        except Exception as e:
            logger.error(f"获取所有conversation_id失败: {e}")
            return []

    # ========== products 表操作方法 ==========

    def get_product(self, item_id: str) -> dict:
        """获取商品信息"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT * FROM products WHERE item_id = ?",
                (item_id,)
            )
            result = cursor.fetchone()
            return dict(result) if result else None
        except Exception as e:
            logger.error(f"获取商品信息失败: {e}")
            return None

    def add_or_update_product(self, item_id: str, title: str = None,
                              price: str = None, notes: str = None) -> bool:
        """添加或更新商品信息"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO products (item_id, title, price, notes)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(item_id) DO UPDATE SET
                    title = COALESCE(?, title),
                    price = COALESCE(?, price),
                    notes = COALESCE(?, notes),
                    updated_at = CURRENT_TIMESTAMP
            """, (item_id, title, price, notes, title, price, notes))
            self.connection.commit()
            return True
        except Exception as e:
            logger.error(f"添加/更新商品信息失败: {e}")
            return False

    def get_all_products(self) -> list:
        """获取所有商品"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM products ORDER BY updated_at DESC")
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"获取商品列表失败: {e}")
            return []

    def delete_product(self, item_id: str) -> bool:
        """删除商品"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM products WHERE item_id = ?", (item_id,))
            self.connection.commit()
            logger.info(f"删除商品: {item_id}")
            return True
        except Exception as e:
            logger.error(f"删除商品失败: {e}")
            return False


def clear_all_tables(self):
        """清空所有数据表"""
        try:
            cursor = self.connection.cursor()

            # 清空各个表
            cursor.execute("DELETE FROM conversation_history")
            cursor.execute("DELETE FROM user_sessions")
            cursor.execute("DELETE FROM products")
            cursor.execute("DELETE FROM users")

            self.connection.commit()
            logger.info("已清空所有数据表")
            return True
        except Exception as e:
            logger.error(f"清空数据表失败: {e}")
            return False


# 创建全局实例
db_manager = SQLiteManager()
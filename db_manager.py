"""数据库管理模块 - 使用SQLite"""
from sqlite_manager import db_manager, SQLiteManager

# 导出SQLite管理器
DBManager = SQLiteManager

# 创建全局实例（从sqlite_manager导入）
db_manager = db_manager

# 为了向后兼容，保留原有的类名
class DBManager(SQLiteManager):
    """数据库管理器 - SQLite版本（向后兼容）"""
    pass
"""
GUI系统设置页面更新说明

本文件说明了如何修改gui.py中的系统设置页面，以支持LLM配置。

需要修改的主要部分：
1. _create_system_settings_page 方法
2. _load_config 方法
3. _auto_save_config 方法
4. _test_coze_connection 方法（改为_test_llm_connection）
5. _validate_required_config 方法
"""

# ============================================================
# 替换 _create_system_settings_page 方法中的Coze配置部分
# ============================================================

def _create_system_settings_page_NEW(self):
    """创建系统设置页（新版本 - 支持LLM配置）"""
    page = ttk.Frame(self.content_frame)
    self.pages["system_settings"] = page

    # LLM模型配置
    llm_frame = ttk.LabelFrame(page, text="LLM模型配置", padding=15)
    llm_frame.pack(fill="x", padx=20, pady=15)

    # 提供商选择
    row1 = ttk.Frame(llm_frame)
    row1.pack(fill="x", pady=5)
    ttk.Label(row1, text="模型提供商:", width=15).pack(side="left")
    self.llm_provider_var = tk.StringVar(value="openai")
    provider_combo = ttk.Combobox(row1, textvariable=self.llm_provider_var, width=20, state="readonly")
    provider_combo['values'] = ('openai', 'qwen', 'ernie', 'zhipu', 'baichuan', 'moonshot', 'ollama')
    provider_combo.pack(side="left", padx=5)
    provider_combo.bind("<<ComboboxSelected>>", self._on_provider_change)

    # API Key
    row2 = ttk.Frame(llm_frame)
    row2.pack(fill="x", pady=5)
    ttk.Label(row2, text="API Key:", width=15).pack(side="left")
    self.llm_api_key_var = tk.StringVar()
    self.llm_api_key_entry = ttk.Entry(row2, textvariable=self.llm_api_key_var, width=50, show="*")
    self.llm_api_key_entry.pack(side="left", padx=5)
    self.llm_api_key_entry.bind("<FocusOut>", lambda e: self._auto_save_config())
    self.show_llm_key = tk.BooleanVar(value=False)
    ttk.Checkbutton(row2, text="显示", variable=self.show_llm_key,
                   command=self._toggle_llm_key_visibility).pack(side="left", padx=5)

    # API Base
    row3 = ttk.Frame(llm_frame)
    row3.pack(fill="x", pady=5)
    ttk.Label(row3, text="API Base URL:", width=15).pack(side="left")
    self.llm_api_base_var = tk.StringVar(value="https://api.openai.com/v1")
    api_base_entry = ttk.Entry(row3, textvariable=self.llm_api_base_var, width=50)
    api_base_entry.pack(side="left", padx=5)
    api_base_entry.bind("<FocusOut>", lambda e: self._auto_save_config())

    # 模型名称
    row4 = ttk.Frame(llm_frame)
    row4.pack(fill="x", pady=5)
    ttk.Label(row4, text="模型名称:", width=15).pack(side="left")
    self.llm_model_var = tk.StringVar(value="gpt-3.5-turbo")
    model_entry = ttk.Entry(row4, textvariable=self.llm_model_var, width=30)
    model_entry.pack(side="left", padx=5)
    model_entry.bind("<FocusOut>", lambda e: self._auto_save_config())
    ttk.Button(row4, text="测试连接", command=self._test_llm_connection).pack(side="left", padx=20)

    # 多模态配置
    vision_frame = ttk.LabelFrame(page, text="多模态配置（图片解析）", padding=15)
    vision_frame.pack(fill="x", padx=20, pady=10)

    vrow1 = ttk.Frame(vision_frame)
    vrow1.pack(fill="x", pady=5)
    ttk.Label(vrow1, text="启用图片解析:", width=15).pack(side="left")
    self.vision_enabled_var = tk.BooleanVar(value=False)
    ttk.Checkbutton(vrow1, variable=self.vision_enabled_var,
                   command=self._auto_save_config).pack(side="left")

    vrow2 = ttk.Frame(vision_frame)
    vrow2.pack(fill="x", pady=5)
    ttk.Label(vrow2, text="视觉模型:", width=15).pack(side="left")
    self.vision_model_var = tk.StringVar(value="gpt-4-vision-preview")
    vision_model_entry = ttk.Entry(vrow2, textvariable=self.vision_model_var, width=30)
    vision_model_entry.pack(side="left", padx=5)
    vision_model_entry.bind("<FocusOut>", lambda e: self._auto_save_config())

    # 本地模型配置（Ollama）
    local_frame = ttk.LabelFrame(page, text="本地模型配置（Ollama）", padding=15)
    local_frame.pack(fill="x", padx=20, pady=10)

    lrow1 = ttk.Frame(local_frame)
    lrow1.pack(fill="x", pady=5)
    ttk.Label(lrow1, text="服务地址:", width=15).pack(side="left")
    self.local_base_var = tk.StringVar(value="http://localhost:11434")
    local_base_entry = ttk.Entry(lrow1, textvariable=self.local_base_var, width=40)
    local_base_entry.pack(side="left", padx=5)
    local_base_entry.bind("<FocusOut>", lambda e: self._auto_save_config())

    lrow2 = ttk.Frame(local_frame)
    lrow2.pack(fill="x", pady=5)
    ttk.Label(lrow2, text="本地模型:", width=15).pack(side="left")
    self.local_model_var = tk.StringVar(value="llama2")
    local_model_entry = ttk.Entry(lrow2, textvariable=self.local_model_var, width=30)
    local_model_entry.pack(side="left", padx=5)
    local_model_entry.bind("<FocusOut>", lambda e: self._auto_save_config())

    # 模型参数配置
    params_frame = ttk.LabelFrame(page, text="模型参数配置", padding=15)
    params_frame.pack(fill="x", padx=20, pady=10)

    prow1 = ttk.Frame(params_frame)
    prow1.pack(fill="x", pady=5)
    ttk.Label(prow1, text="最大Token数:", width=15).pack(side="left")
    self.max_tokens_var = tk.StringVar(value="2000")
    max_tokens_entry = ttk.Entry(prow1, textvariable=self.max_tokens_var, width=15)
    max_tokens_entry.pack(side="left", padx=5)
    max_tokens_entry.bind("<FocusOut>", lambda e: self._auto_save_config())

    ttk.Label(prow1, text="Temperature:").pack(side="left", padx=(20, 5))
    self.temperature_var = tk.StringVar(value="0.7")
    temperature_entry = ttk.Entry(prow1, textvariable=self.temperature_var, width=10)
    temperature_entry.pack(side="left")
    temperature_entry.bind("<FocusOut>", lambda e: self._auto_save_config())

    # SQLite数据库配置
    db_frame = ttk.LabelFrame(page, text="SQLite数据库配置（对话记忆）", padding=15)
    db_frame.pack(fill="x", padx=20, pady=10)

    dbrow = ttk.Frame(db_frame)
    dbrow.pack(fill="x", pady=5)
    ttk.Label(dbrow, text="数据库路径:", width=15).pack(side="left")
    self.db_path_var = tk.StringVar(value="xianyu.db")
    db_path_entry = ttk.Entry(dbrow, textvariable=self.db_path_var, width=40)
    db_path_entry.pack(side="left", padx=5)
    db_path_entry.bind("<FocusOut>", lambda e: self._auto_save_config())
    ttk.Button(dbrow, text="测试连接", command=self._test_db_connection).pack(side="left", padx=20)

    # 浏览器窗口配置
    browser_frame = ttk.LabelFrame(page, text="浏览器窗口配置", padding=15)
    browser_frame.pack(fill="x", padx=20, pady=10)

    browser_row = ttk.Frame(browser_frame)
    browser_row.pack(fill="x", pady=5)
    ttk.Label(browser_row, text="窗口宽度:", width=15).pack(side="left")
    self.browser_width_var = tk.StringVar(value="1280")
    browser_width_entry = ttk.Entry(browser_row, textvariable=self.browser_width_var, width=8)
    browser_width_entry.pack(side="left", padx=5)
    browser_width_entry.bind("<FocusOut>", lambda e: self._auto_save_config())
    ttk.Label(browser_row, text="窗口高度:").pack(side="left", padx=(20, 5))
    self.browser_height_var = tk.StringVar(value="800")
    browser_height_entry = ttk.Entry(browser_row, textvariable=self.browser_height_var, width=8)
    browser_height_entry.pack(side="left")
    browser_height_entry.bind("<FocusOut>", lambda e: self._auto_save_config())
    ttk.Label(browser_row, text="(修改后需重启客户端生效)", foreground="gray").pack(side="left", padx=15)

    # 保存配置按钮
    save_frame = ttk.Frame(page)
    save_frame.pack(fill="x", padx=20, pady=15)
    ttk.Button(save_frame, text="💾 保存所有配置", command=self._save_config, width=20).pack(side="left")
    self.save_status_var = tk.StringVar(value="")
    ttk.Label(save_frame, textvariable=self.save_status_var, foreground="green").pack(side="left", padx=15)

    # 提示信息
    info_label = tk.Label(page,
                          text="提示：选择不同的模型提供商后，请参考官方文档填写对应的API配置。",
                          fg="gray", justify="left")
    info_label.pack(fill="x", padx=20, pady=5)


# ============================================================
# 新增的方法
# ============================================================

def _on_provider_change(self, event=None):
    """提供商选择变化时的处理"""
    provider = self.llm_provider_var.get()

    # 根据提供商设置默认值
    if provider == "openai":
        self.llm_api_base_var.set("https://api.openai.com/v1")
        self.llm_model_var.set("gpt-3.5-turbo")
        self.vision_model_var.set("gpt-4-vision-preview")
    elif provider == "qwen":
        self.llm_api_base_var.set("https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.llm_model_var.set("qwen-turbo")
        self.vision_model_var.set("qwen-vl-max")
    elif provider == "ernie":
        self.llm_api_base_var.set("https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat")
        self.llm_model_var.set("ernie-bot-turbo")
        self.vision_model_var.set("ernie-vision")
    elif provider == "zhipu":
        self.llm_api_base_var.set("https://open.bigmodel.cn/api/paas/v4")
        self.llm_model_var.set("glm-4")
        self.vision_model_var.set("glm-4v")
    elif provider == "baichuan":
        self.llm_api_base_var.set("https://api.baichuan-ai.com/v1")
        self.llm_model_var.set("Baichuan4")
        self.vision_model_var.set("")
    elif provider == "moonshot":
        self.llm_api_base_var.set("https://api.moonshot.cn/v1")
        self.llm_model_var.set("moonshot-v1-8k")
        self.vision_model_var.set("")
    elif provider == "ollama":
        self.llm_api_base_var.set("")
        self.llm_model_var.set("")
        self.vision_model_var.set("")

    self._auto_save_config()


def _toggle_llm_key_visibility(self):
    """切换API密钥显示/隐藏"""
    if self.show_llm_key.get():
        self.llm_api_key_entry.config(show="")
    else:
        self.llm_api_key_entry.config(show="*")


def _test_llm_connection(self):
    """测试LLM API连接"""
    provider = self.llm_provider_var.get()
    api_key = self.llm_api_key_var.get().strip()
    api_base = self.llm_api_base_var.get().strip()
    model = self.llm_model_var.get().strip()

    if provider != "ollama" and not api_key:
        messagebox.showerror("错误", "请先填写 API Key")
        return

    if provider == "ollama":
        if not self.local_base_var.get():
            messagebox.showerror("错误", "请先填写本地模型服务地址")
            return
        api_base = self.local_base_var.get()
        model = self.local_model_var.get()

    try:
        import httpx

        headers = {
            "Content-Type": "application/json"
        }

        if provider != "ollama" and api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        # 构建测试请求
        if provider == "ollama":
            endpoint = f"{api_base}/api/generate"
            payload = {
                "model": model,
                "prompt": "你好",
                "stream": False
            }
        else:
            endpoint = f"{api_base}/chat/completions"
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": "你好"}],
                "max_tokens": 10
            }

        with httpx.Client(timeout=30) as client:
            response = client.post(endpoint, headers=headers, json=payload)

            if response.status_code == 200:
                messagebox.showinfo("成功", f"LLM API 连接成功！\n\n提供商: {provider}\n模型: {model}")
                self._log(f"LLM API 连接测试成功: {provider}/{model}")
            else:
                error_msg = response.text
                messagebox.showerror("错误", f"LLM API 连接失败:\n{error_msg}")
                self._log(f"LLM API 连接失败: {error_msg}")

    except Exception as e:
        messagebox.showerror("错误", f"LLM API 连接失败:\n{e}")
        self._log(f"LLM API 连接失败: {e}")


def _test_db_connection(self):
    """测试SQLite数据库连接"""
    try:
        import sqlite3
        db_path = self.db_path_var.get()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT sqlite_version()")
        version = cursor.fetchone()[0]
        conn.close()
        messagebox.showinfo("成功", f"SQLite数据库连接成功！\n\n数据库版本: {version}")
        self._log("SQLite数据库连接测试成功")
    except Exception as e:
        messagebox.showerror("错误", f"数据库连接失败: {e}")
        self._log(f"数据库连接失败: {e}")


# ============================================================
# 修改 _load_config 方法
# ============================================================

def _load_config_NEW(self):
    """加载配置（新版本）"""
    self.llm_provider_var.set(os.getenv("LLM_PROVIDER", "openai"))
    self.llm_api_key_var.set(os.getenv("LLM_API_KEY", ""))
    self.llm_api_base_var.set(os.getenv("LLM_API_BASE", "https://api.openai.com/v1"))
    self.llm_model_var.set(os.getenv("LLM_MODEL", "gpt-3.5-turbo"))
    self.vision_enabled_var.set(os.getenv("LLM_VISION_ENABLED", "false").lower() == "true")
    self.vision_model_var.set(os.getenv("LLM_VISION_MODEL", "gpt-4-vision-preview"))
    self.local_base_var.set(os.getenv("LLM_LOCAL_BASE", "http://localhost:11434"))
    self.local_model_var.set(os.getenv("LLM_LOCAL_MODEL", "llama2"))
    self.max_tokens_var.set(os.getenv("LLM_MAX_TOKENS", "2000"))
    self.temperature_var.set(os.getenv("LLM_TEMPERATURE", "0.7"))

    self.interval_var.set(os.getenv("XIANYU_CHECK_INTERVAL", "2"))
    self.skip_duplicate_var.set(os.getenv("SKIP_DUPLICATE_MSG", "true").lower() == "true")
    self.msg_expire_var.set(os.getenv("MSG_EXPIRE_SECONDS", "60"))
    self.inactive_enabled_var.set(os.getenv("INACTIVE_ENABLED", "true").lower() == "true")
    self.inactive_timeout_var.set(os.getenv("INACTIVE_TIMEOUT_MINUTES", "3"))
    self.enter_delay_var.set(os.getenv("CONVERSATION_ENTER_DELAY", "1.5"))
    self.db_path_var.set(os.getenv("DB_PATH", "xianyu.db"))
    self.memory_enabled_var.set(os.getenv("MEMORY_ENABLED", "true").lower() == "true")
    self.memory_rounds_var.set(os.getenv("MEMORY_CONTEXT_ROUNDS", "5"))
    self.merge_enabled_var.set(Config.MESSAGE_MERGE_ENABLED)
    self.merge_wait_var.set(str(Config.MESSAGE_MERGE_WAIT_SECONDS))
    self.merge_min_length_var.set(str(Config.MESSAGE_MERGE_MIN_LENGTH))
    self.browser_width_var.set(os.getenv("BROWSER_WIDTH", "1280"))
    self.browser_height_var.set(os.getenv("BROWSER_HEIGHT", "800"))

    # 更新 spinbox 状态
    self._on_duplicate_toggle()
    self._on_inactive_toggle()


# ============================================================
# 修改 _auto_save_config 方法
# ============================================================

def _auto_save_config_NEW(self):
    """自动保存配置（新版本）"""
    try:
        if not self.env_path.exists():
            self.env_path.touch()

        set_key(str(self.env_path), "LLM_PROVIDER", self.llm_provider_var.get())
        set_key(str(self.env_path), "LLM_API_KEY", self.llm_api_key_var.get())
        set_key(str(self.env_path), "LLM_API_BASE", self.llm_api_base_var.get())
        set_key(str(self.env_path), "LLM_MODEL", self.llm_model_var.get())
        set_key(str(self.env_path), "LLM_VISION_ENABLED", str(self.vision_enabled_var.get()).lower())
        set_key(str(self.env_path), "LLM_VISION_MODEL", self.vision_model_var.get())
        set_key(str(self.env_path), "LLM_LOCAL_BASE", self.local_base_var.get())
        set_key(str(self.env_path), "LLM_LOCAL_MODEL", self.local_model_var.get())
        set_key(str(self.env_path), "LLM_MAX_TOKENS", self.max_tokens_var.get())
        set_key(str(self.env_path), "LLM_TEMPERATURE", self.temperature_var.get())

        set_key(str(self.env_path), "XIANYU_CHECK_INTERVAL", self.interval_var.get())
        set_key(str(self.env_path), "HEADLESS", "false")
        set_key(str(self.env_path), "SKIP_DUPLICATE_MSG", str(self.skip_duplicate_var.get()).lower())
        set_key(str(self.env_path), "MSG_EXPIRE_SECONDS", self.msg_expire_var.get())
        set_key(str(self.env_path), "INACTIVE_ENABLED", str(self.inactive_enabled_var.get()).lower())
        set_key(str(self.env_path), "INACTIVE_TIMEOUT_MINUTES", self.inactive_timeout_var.get())
        set_key(str(self.env_path), "CONVERSATION_ENTER_DELAY", self.enter_delay_var.get())
        set_key(str(self.env_path), "DB_TYPE", "sqlite")
        set_key(str(self.env_path), "DB_PATH", self.db_path_var.get())
        set_key(str(self.env_path), "MEMORY_ENABLED", str(self.memory_enabled_var.get()).lower())
        set_key(str(self.env_path), "MEMORY_CONTEXT_ROUNDS", self.memory_rounds_var.get())
        set_key(str(self.env_path), "MESSAGE_MERGE_ENABLED", str(self.merge_enabled_var.get()).lower())
        set_key(str(self.env_path), "MESSAGE_MERGE_WAIT_SECONDS", self.merge_wait_var.get())
        set_key(str(self.env_path), "MESSAGE_MERGE_MIN_LENGTH", self.merge_min_length_var.get())
        set_key(str(self.env_path), "BROWSER_WIDTH", self.browser_width_var.get())
        set_key(str(self.env_path), "BROWSER_HEIGHT", self.browser_height_var.get())

        load_dotenv(self.env_path, override=True)

        # 同步更新 Config 类属性
        Config.MESSAGE_MERGE_ENABLED = self.merge_enabled_var.get()
        Config.MESSAGE_MERGE_WAIT_SECONDS = float(self.merge_wait_var.get())
        Config.MESSAGE_MERGE_MIN_LENGTH = int(self.merge_min_length_var.get())
        Config.BROWSER_WIDTH = int(self.browser_width_var.get())
        Config.BROWSER_HEIGHT = int(self.browser_height_var.get())
    except Exception as e:
        logger.error(f"自动保存配置失败: {e}")


# ============================================================
# 修改 _validate_required_config 方法
# ============================================================

def _validate_required_config_NEW(self) -> bool:
    """验证必要配置是否已填写（新版本）"""
    provider = self.llm_provider_var.get()
    if provider != "ollama" and not self.llm_api_key_var.get():
        messagebox.showwarning("警告", "请先填写 API Key")
        self._show_page("system_settings")
        return False
    return True

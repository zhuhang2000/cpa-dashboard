# 项目开发约定

## 页面或功能调整后默认启动测试页面

- 每次修改前端页面、样式、交互、路由或任何用户可见的功能/接口后，在通过相关测试、lint 与前端构建之后，**默认启动本地测试服务并在内置浏览器中打开对应的测试页面**，方便用户直接验收（除非用户明确要求不启动）。
- 纯问答、文档修改或与页面/功能体验无关的脚本改动无需启动。

### 启动步骤

1. **构建前端**：前端有改动时，先执行 `cd frontend && npm run build` 更新 `frontend/dist`（后端直接托管该静态目录）。
2. **启动本地后端服务**：在后台常驻运行：
   ```bash
   cd backend && .venv/bin/python server.py
   ```
   服务监听 `http://127.0.0.1:18400`，使用 `backend/data-dev/portal.sqlite`。
   - 若后端代码有改动且旧服务已在运行，先停止旧服务再重启；仅重新构建前端产物时可直接复用运行中的服务。
   - 若本次改动涉及 CPA 密钥同步、节点分流或模拟用量扣费，同时在项目根目录后台启动 `python3 backend/tools/devstack.py run`（端口 `18399`）。

### 打开与登录测试页面

- 使用内置浏览器打开 `http://127.0.0.1:18400`，按改动场景使用本地预置账号登录并直接跳转到受影响的页面，保持标签页开启供用户测试（预览过程中不要额外修改数据）：
  - 管理员 / 前后台联测：`admin` / `admin123`
  - 普通用户：`test1` / `test123`（或 `test2` / `test123`）
- 在最终回复中写明已打开的测试页面地址和当前登录账号。

## 常用检查命令

- 后端测试与代码检查（优先使用模块方式运行，避免移动目录后 venv 脚本 shebang 失效）：
  ```bash
  backend/.venv/bin/python -m pytest backend/tests
  backend/.venv/bin/python -m ruff check backend && backend/.venv/bin/python -m ruff format --check backend
  ```
- 前端检查与构建：
  ```bash
  cd frontend && npm run lint && npm run build
  ```

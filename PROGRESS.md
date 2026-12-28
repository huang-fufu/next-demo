# next-demo 项目进度

> 每次做完一块，回来按日期追加到「更新日志」，不改动旧记录。
> 最后更新：2026-12-27

---

## 一、项目信息

| 项       | 内容                                                            |
| -------- | --------------------------------------------------------------- |
| 项目路径 | `D:\next-demo`                                                  |
| GitHub   | https://github.com/huang-fufu/next-demo.git（分支 `main`）      |
| 服务器   | 阿里云 ECS（Ubuntu 24.04），公网 IP `47.119.36.35`              |
| 访问地址 | http://47.119.36.35:8081/                                       |
| 前端     | Next.js 16.5.3，静态导出（`output: "export"`）→ `/var/www/next-demo` |
| 后端     | FastAPI + uvicorn，`127.0.0.1:8000`，systemd 服务 `next-demo-api` |
| 数据库   | SQLite：`background/app.db`（`analyses`、`events` 两张表）      |
| 反代     | Nginx `:8081`：`/` 走静态文件；`/api/` 反代到 `http://127.0.0.1:8000` |

### 线上架构

```
浏览器 / 手机
  │  http://47.119.36.35:8081/
  ▼
Nginx :8081
  ├─ /            → /var/www/next-demo（Next 静态导出产物）
  └─ /api/...     → proxy_pass → 127.0.0.1:8000
                                    ▼
                          FastAPI（systemd 常驻，仅监听本机）
                            ├─ config.py 读 .env
                            ├─ db.py 读写 background/app.db
                            └─ /api/me、/api/history、/api/analyze、/api/track
```

---

## 二、更新日志

### 2026-12-28

**域名与备案（进行中）**

- 已购买域名；阿里云备案已提交，处于审核中（材料：个人主体、网站信息、备注含必填的个人网站承诺原文、人脸核身）
- 决定：**备案通过前先不做 DNS 解析**，等审核通过后一次性配（A 记录 `@`/`www` → `47.119.36.35`）并考虑 80/443、SSL、页脚备案号、公安备案
- 备案期间注意：保持手机畅通（阿里云初审电话 + 工信部 12381 短信核验 24 小时内）、不改主体/服务器/网站内容、`http://47.119.36.35:8081/` 保持可访问

**本地 SQLite → PostgreSQL 迁移（已完成本地验证）**

- 安装 PostgreSQL 16（EDB 安装包，路径 `D:\PostgreSQL16`，数据目录 `D:\PostgreSQL16\data`，端口 `5432`，Windows 服务 `postgresql-x64-16`）
- 安装踩坑：安装目录不能选盘符根或已存在非空文件夹；`psql` 不在 PATH，需用完整路径 `D:\PostgreSQL16\bin\psql.exe`；`nextdemo` 首次密码认证失败 → 用 postgres 超级用户 `ALTER USER nextdemo WITH PASSWORD 'devpass';` 重置
- 建库建用户：`CREATE USER nextdemo WITH PASSWORD 'devpass';`、`CREATE DATABASE nextdemo OWNER nextdemo;`，`SELECT 1;` 验证通过
- 代码改动：
  - `requirements.txt`：新增 `psycopg[binary]`
  - `config.py`：新增 `database_url` 字段；本地 `.env` 新增 `DATABASE_URL=postgresql://nextdemo:devpass@127.0.0.1:5432/nextdemo`
  - `db.py` 重写：`?`→`%s`、`AUTOINCREMENT`→`GENERATED ALWAYS AS IDENTITY`、`sqlite3.Row`→`psycopg.rows.dict_row`、`created_at` 改 `TIMESTAMPTZ DEFAULT now()`、查询用 `to_char(created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')` 保持原格式；`with get_conn() as conn` 自动提交/回滚；函数签名与返回结构不变
  - `main.py`、`page.js`、Nginx、systemd 均未改
- 数据迁移脚本 `background/migrate_to_pg.py`：
  - 先备份旧库 `app.db.bak`，迁移前记录旧库 `records / visitors / events` 作为验收基线（SQLite 只读不改）
  - `TRUNCATE analyses, events RESTART IDENTITY` 保证脚本可重复跑
  - 显式带 `id` 插入，需加 `OVERRIDING SYSTEM VALUE`（否则报 `GeneratedAlways: 不能向列 "id" 插入非 DEFAULT 值`）
  - SQLite 时间为 UTC → 插入时拼接 `+00:00` 避免时区偏移 8 小时
  - 迁移完 `setval(pg_get_serial_sequence('analyses','id'), COALESCE(MAX(id),1))` 对齐自增序列（`events` 同理），否则下一条 `INSERT` 会主键冲突
  - 脚本末尾打印迁移条数便于和旧库对照
- 验收四条：① 条数对上 ② 孤儿（空 `session_id`）为 0 ③ 访客数（`COUNT(DISTINCT session_id)`）对上 ④ 同浏览器打开历史还在（无痕窗口为空）
- 本地验证：`fastapi dev main.py` + `npm run dev` 正常，日志 `GET /api/history`、`POST /api/analyze`、`POST /api/track` 均 200（本地 3000→8000 仍是跨源，出现 `OPTIONS ... 200` 正常）；PSQL 查询 `analyses` 为 `records = 7`（需与旧库基线 + 新增次数对照确认）；PG 查询命令：
  - `PGPASSWORD` 环境变量指向 `devpass`，`psql -h 127.0.0.1 -U nextdemo -d nextdemo -c "SELECT COUNT(*) ..."`
- 回滚方案：`app.db.bak` 保留原 SQLite；改回旧版 `db.py`/`config.py`、去掉 `DATABASE_URL` 即可退回 SQLite

**待办 / 未验证（2026-12-28）**

- [ ] 核对 PG `records` = 旧库 `records` + 新增分析次数；`visitors`、`orphans`、`events` 同理
- [ ] `git add` 提交：`background/config.py`、`background/db.py`、`background/requirements.txt`、`background/migrate_to_pg.py`、`PROGRESS.md`；`.gitignore` 加 `background/*.db.bak`（不要提交备份文件）
- [ ] 服务器端迁移：`apt install postgresql` → 建 `nextdemo` 用户/库（强密码）→ 备份 `app.db` 并记旧数 → `git pull` + `pip install` → `.env` 加 `DATABASE_URL` → `systemctl stop next-demo-api` → 跑 `migrate_to_pg.py` → `systemctl start next-demo-api` → 四条验收 + 手机访问 8081
- [ ] 服务器 PG 保持只监听 `127.0.0.1:5432`，安全组不开 5432
- [ ] 备案审核进度跟踪（电话 / 12381 短信）

### 2026-12-27

**Nginx 8081 反向代理 + 前后端同源（完成）**

- 静态文件就位：`/var/www/next-demo`（由 `/root/next-demo/out/` 拷贝，`chmod -R 755`），解决 Nginx 的 `www-data` 读不到 `/root` 的问题
- 新增站点配置 `/etc/nginx/sites-available/next-demo`：`listen 8081`、`root /var/www/next-demo`、`location /api/ { proxy_pass http://127.0.0.1:8000; }`、`location / { try_files $uri $uri/ /index.html; }`
- 启用并生效：`ln -sf` 到 `sites-enabled` → `nginx -t` 通过 → `systemctl reload nginx`
- 安全组入方向放行 `8081/8081`；`ufw` 为 inactive，不做处理
- 验证通过：
  - 服务器本机 `curl -i http://127.0.0.1:8081/api/me` → 200 + `Server: nginx` + `set-cookie: session_id=...; HttpOnly`
  - 浏览器/手机访问 `http://47.119.36.35:8081/` 正常，分析接口 `/api/analyze` 200，历史接口有数据递增
  - Network 里请求地址是 `47.119.36.35:8081/api/...`，不再出现 `:8000`
- 同源的意义：协议/域名/端口一致 → 不用 CORS、没有 OPTIONS 预检、cookie 自动带；后端 8000 只绑 `127.0.0.1`，不对公网暴露
- 保留项：`CORSMiddleware` 与 `credentials: "include"` 不删（本地 3000→8000 仍跨源）；后端 `.env` 的 `ALLOWED_ORIGINS` 留空不碍事

**systemd 常驻（验证与说明补全）**

- 服务文件 `/etc/systemd/system/next-demo-api.service`：`WorkingDirectory=.../background`、`EnvironmentFile=.../.env`、`ExecStart=.../.venv/bin/fastapi run main.py --host 127.0.0.1 --port 8000`、`Restart=always`、`RestartSec=3`、`WantedBy=multi-user.target`
- `systemctl daemon-reload` → `systemctl enable --now next-demo-api` → `systemctl status` 为 `active (running)`；日志显示 `Uvicorn running on http://127.0.0.1:8000`
- 日常操作：改代码/改 `.env` 后 `systemctl restart next-demo-api`；日志 `journalctl -u next-demo-api -f`

**访客日志：学习 + 实操**

- 认识两个日志：`/var/log/nginx/access.log`（访问记录）、`/var/log/nginx/error.log`（Nginx 报错）
- 一行日志字段：访客 IP、时间、方法+路径、状态码、返回大小、Referer、UA
- 常用命令：
  - `tail -n 20`、`tail -f`、`grep " 404 "`、`grep "/api/analyze"`
  - `awk '{print $7}' access.log | sort | uniq -c | sort -rn | head -10`（Top 路径）
  - `awk '{print $9}' access.log | sort | uniq -c | sort -rn`（状态码分布）
- 状态码含义：200 正常、304 缓存命中、404 找不到、500 后端异常、502 网关错误（后端没起来）
- 学会分辨扫描器 / 真实访客：
  - 扫描器：`zgrab`、`CensysInspect`、`HeadlessChrome`、`Go-http-client`、只有 `Mozilla/5.0`；路径多为 `/phpinfo.php`、`/aaa9`、`/geoserver/web/`、`/@vite/client` 等；大片 404
  - 真实访客：带完整浏览器 UA（如手机 MiuiBrowser）、访问 `/`、`/_next/...`、`/api/...`，状态 200/304
  - `127.0.0.1` 是自己本机 curl，`117.181.122.59` 是自己电脑，`39.144.68.252` 是手机流量
- 502 演练步骤：`systemctl stop next-demo-api` → 访问 `/api/me` 得 502 → `error.log` 出现 `connect() failed (111: Connection refused) ... upstream: http://127.0.0.1:8000` → `systemctl start` 恢复
- 认知边界：日志学到“能查错、能看数、会分辨扫描器”即可，不必深入安全对抗/日志采集平台

**前端埋点落地（commit `6cb3e9b feat: 前端埋点 /api/track + events 表`）**

- 收集模型：前端在行为发生时机调用 `track(event, props)` → `POST /api/track` → 后端 `save_event()` 写入 SQLite `events` 表
- `events` 表字段：`id`、`session_id`、`event`、`props`（JSON 字符串）、`created_at`
- 后端改动：
  - `models.py`：新增 `TrackRequest(event: str, props: dict)`
  - `db.py`：`init_db()` 增建 `events` 表；新增 `save_event(event, props, session_id)`
  - `main.py`：新增 `POST /api/track`，复用 `request.state.session_id`
- 前端改动（`src/app/page.js`）：
  - 新增 `track()` 辅助函数：`credentials: "include"`、`keepalive: true`、`.catch(() => {})` 静默失败
  - `load()` 拉取 `/api/history` 成功后上报 `page_view`（附 `historyCount`）——放在请求之后，避开首次访问无 cookie 时并发拆分会话
  - `handleAnalyze()` 三个上报点：发请求前 `analyze_submit`；请求失败/网络异常 `analyze_fail`；成功 `analyze_success`（附 `textLen`，不采集正文）
- 规划事件：`page_view`、`analyze_submit`、`analyze_success`、`analyze_fail`
- 漏斗 SQL 思路：用 `session_id` 串联 `page_view → analyze_submit → analyze_success/fail`，算转化率
- 认知：埋点无需注册第三方平台（百度统计需域名且偏宏观流量）；自建复用现有 `session_id` + SQLite；协调分工为前端管“何时报 + 报什么”，后端管“接收 + 存储”
- 上线步骤：本地提交推送 → 服务器 `git pull` → `npm run build` + 拷贝 `out/` 到 `/var/www/next-demo/` → `systemctl restart next-demo-api`（重启自动建 `events` 表）

**讨论与知识补充（仅思路，未动手）**

- 域名解析：买域名 + 实名 → 云解析 DNS 加 A 记录（主机记录 `@`/`www`，记录值 `47.119.36.35`）→ `nslookup` 验证；80/443 需 ICP 备案，`IP.nip.io` 可临时替代；Nginx `server_name _` 无需改动
- 流量/访客日志：不依赖域名，`access.log` 现在就能看；`goaccess` 可视化可选；给站点单独配 `access_log` 可区分 8081 站点
- **下一步方案：SQLite → PostgreSQL（未开始）**：本地/服务器各装 PG、建库建用户、`requirements.txt` 加 `psycopg[binary]`、`config.py` + `.env` 加 `DATABASE_URL`、重写 `db.py`（`?`→`%s`、`AUTOINCREMENT`→`GENERATED ALWAYS AS IDENTITY`、`sqlite3.Row`→`dict_row`、`created_at` 用 `to_char` 保持原格式）、本地验证后上线、旧数据迁移可选、`5432` 不对公网开放

**待办 / 未验证**

- [ ] 安全组确认已删除 `8000` 放行（保留 8081）；Windows `curl http://47.119.36.35:8000/api/me` 应连不上
- [ ] 浏览器 F12 复核：Network 无 `OPTIONS` 预检、只有一条 `POST /api/analyze`
- [ ] 自愈演练：服务器 `pkill -f "fastapi run main.py"` → 等 5 秒 → `systemctl status` 应重新 running
- [ ] 可选：`reboot` 验证开机自启
- [ ] 历史记录列表 UI 仍未渲染（`historyList` 已有数据，JSX 尚无列表区）
- [ ] `/api/profile` 路由仍缺（前端用默认常量兜底，可选补齐）
- [ ] 控制台核对 `.env`：`ALLOWED_ORIGINS` 可留空、`DEBUG=false`
- [ ] PostgreSQL 迁移（思路已有，动手待排期）
- [ ] 域名 + HTTPS（等买域名后再说）

### 2026-12-26（前置记录，来自提交与部署过程）

- `73e86c2 feat: SQLite 会话持久化 + 前后端配置化`：`config.py`（pydantic-settings）、`.env`/`.env.example`、`db.py`、session 中间件、`/api/analyze`、`/api/history`、`/api/me`；`.gitignore` 忽略 `.env*` 但放行 `!.env.example` / `background/.env.example`
- `afb1385 chore: 配置 Next 静态导出（关闭 cacheComponents/partialPrefetching）`：`next.config.mjs` 加 `output: "export"`，解决与 Next 16 `cacheComponents` 冲突，构建产出 `out/`
- 服务器部署前半段：`git clone`（GnuTLS 报错重试）→ `python3-venv` + `.venv` + `pip install -r requirements.txt`（阿里云镜像）→ 建 `.env` + `chmod 600` → `fastapi run` 验证 `/api/me` 200 → 前端 `npm ci` + `npm run build` → `/var/www/next-demo` 拷贝 → systemd service 创建启动

---

## 三、常用命令速查

```bash
# 服务器 - 后端常驻
systemctl status next-demo-api --no-pager | head -5
systemctl restart next-demo-api
journalctl -u next-demo-api -n 50 --no-pager
journalctl -u next-demo-api -f

# 服务器 - Nginx
nginx -t
systemctl reload nginx
tail -f /var/log/nginx/access.log
tail -n 30 /var/log/nginx/error.log

# 服务器 - 更新上线
cd /root/next-demo && git pull
npm run build
cp -r /root/next-demo/out/. /var/www/next-demo/
chmod -R 755 /var/www/next-demo
systemctl restart next-demo-api

# 验证
curl -i http://127.0.0.1:8081/api/me
curl -I http://127.0.0.1:8081/

# 本地开发
cd D:\next-demo\background && .venv\Scripts\activate && fastapi dev main.py
cd D:\next-demo && npm run dev
```

# MSHD 2.0 多源异构灾情数据管理系统

《软件工程理论与实践》课程项目成品与全生命周期工程文档仓库。

MSHD 2.0 是国家震情应急管理系统的子系统，核心目标是：**面向多源异构地震灾情数据，完成 36 位一体化编码的两级校验与语义解码、版本与时效全周期管理、条件查询、分口径统计分析与 34 省区离线矢量态势地图可视化，并按外部授权请求生成冻结快照分批输出。**

---

## 界面概览（v4.0）

前端位于独立工程 [`web/`](web/)，基于 **Vue 3 + Element Plus + ECharts 6** 构建零外链离线单页应用（构建产物随静态资源同源分发），围绕 11 个角色门控视图组织：态势总览（服务端全量聚合与嵌入指标卡图表）、灾情列表（五大灾情分类快捷切换、行政区检索、36 位编码五段解剖与历史版本切换抽屉、解码 CSV/Excel 导出）、接入与校核（表格导入/免密钥文本录入/多媒体批量上传/开放 JSON 接口/数据库游标与异常队列补正）、一体化编码助手、统计分析（显式区分 `SUM`、`MAX_AVG` 与受灾程度 `DISTRIBUTION` 口径并支持下钻溯源）、34 省区离线矢量态势地图、外部数据输出状态机（含授权载体引用预览）、账户与角色管理、字典发布回退与时效策略、M11 独立审计检索（支持隐藏定时备份噪声）、M12 备份与恢复一致性核验（支持按手动/定时筛选与备注展示）。

| 灾情态势总览 | 34 省区离线矢量态势地图 |
|---|---|
| ![灾情态势总览](docs/05-delivery/screenshots/ui-overview.png) | ![灾情态势地图](docs/05-delivery/screenshots/ui-map.png) |

| 一体化编码助手（58.9 万地区级联与校验） | M11 独立操作与越权审计检索 |
|---|---|
| ![一体化编码助手](docs/05-delivery/screenshots/ui-codec.png) | ![独立审计检索](docs/05-delivery/screenshots/ui-audit.png) |

| M12 备份、SHA-256 核验与受控恢复 | 登录与 36 位编码结构示教 |
|---|---|
| ![备份与恢复核验](docs/05-delivery/screenshots/ui-backups.png) | ![登录与编码结构](docs/05-delivery/screenshots/ui-login.png) |

---

## 当前能力与边界

本项目采用增量迭代开发，当前仓库处于 **v4.0 三层容器化与全栈升级状态**，全面覆盖《MSHD 2.0 需求规格说明书（V1.1）》全部 20 项功能需求（`FR-01`–`FR-20` / `M01`–`M12`）：

| 迭代 / 阶段 | 核心能力 | 当前状态 |
|---|---|---|
| **第 1 迭代** | API / Excel / CSV 文字灾情接入、36 位一体化编码校验与解码、批次结果与请求幂等、实时时间窗口查询、管理员登录 | 已实现并通过自动化验收 |
| **第 2 迭代** | 只读数据库游标导入、图片/音视频/文本媒体上传与受控查看、异常队列补正与乐观锁版本纠错、定时/手动归档与恢复、经纬网坐标地图、分来源分类统计、外部输出快照与失败重试、角色与地区/事件范围权限、字典版本发布与时效窗口配置 | 已实现并通过自动化验收 |
| **质量审评与第 3 迭代（v3.0.0）** | **M11 独立审计模块**（接入/媒体/401/403 越权自动留痕、多条件分页检索与脱敏 CSV 导出）、**M12 备份恢复模块**（计划/手动分离目录备份、SHA-256 清单、干跑核验、受控恢复与损坏中止差异报告及 RPO/RTO 核算）、`REQUESTER` 授权 `media_ref` 与 HTTP Range 206 分段流、服务端总览/地图全量聚合、受灾程度 `DISTRIBUTION` 统计与溯源下钻、58.9 万条行政区 5 级级联/分级检索、动态字典下发与版本回退、一体化 36 位编码助手、解码 CSV/XLSX 导出 | 已闭环并合并 |
| **v4.0 架构与部署升级** | **MySQL 8.0 + Flyway (`V1__init.sql`) + Actuator 健康探针**（PR `#8`）、**Vue 3 + Element Plus + ECharts 6 独立前端工程 `web/`**（PR `#9`）、**Nginx 网关 → Spring Boot API → MySQL 8 三层 Docker Compose 编排 + GitHub Actions CI 3/3 门禁 + 校内 Linux 实机部署**（PR `#7`） | 已合并并实机上线验证（28 项 JUnit + A01–A08 + CI 3/3 全绿） |
| **后续可演进项（非课程展示阻塞）** | 后端按领域分包重构与媒体落文件系统（Issue `#5` V3）、50 并发 / 10 万条持续 30 分钟生产级压测（`NFR-01` / `NFR-03`） | 保留标准架构演进路径，当前单机实测边界明确记录于测试报告 |

> **技术栈演进说明**：早期迭代（v1–v3）采用嵌入式 H2 + 同源原生 JS 以快速验证全需求（见 [ADR-001](docs/adr/ADR-001-monolith-h2-and-native-web.md)）；v4.0 已演进为 **Spring Boot 3.2 + Spring JDBC + Flyway + MySQL 8.0 + Vue 3 / Element Plus / ECharts 6 + Docker Compose 三层容器编排**（见 [ADR-003](docs/adr/ADR-003-containerized-three-tier-deployment-and-ci-gates.md)）。

---

## 环境要求与支持平台

- **已验证平台**：Windows 11（PowerShell 5.1 / 7）、Linux（Bash / Docker Compose；GitHub Actions `ubuntu-latest` CI 自动校验）
- **Java**：JDK 17 及以上（Maven Wrapper 随仓附带，无需预装 Maven）
- **Python**：3.10 及以上（用于执行聚合端到端验收与并发性能基线脚本）
- **地区字典**：
  - **开箱即用**：仓库内置轻量演示字典 [`app/src/test/resources/test-regions.csv`](app/src/test/resources/test-regions.csv)（涵盖青海玛多、四川汶川、北京东城等样例地区）。未提供外部全量字典时，启动脚本与验收脚本会自动回退到该文件。
  - **全量课程字典**：课程提供的 110 MB `region_code(1).xls`（589,096 条 12 位行政区编码）因体积限制不纳入 Git 历史。将其放至仓库上级目录 `../region_code(1).xls`，或通过环境变量 `MSHD_REGIONS` / `--regions` 参数指定即可自动启用全量加载。

---

## 快速启动

### 1. 构建并运行单元测试

```powershell
Set-Location app
.\mvnw.cmd test package
```

> 若系统 `PATH` 中的 `java` 不可用或版本低于 17，请先设置 `$env:JAVA_HOME`（例如 `$env:JAVA_HOME = 'C:\path\to\jdk-17'`）。

### 2. 启动本地服务

回到仓库根目录，按 [`.env.example`](.env.example) 约定在当前进程注入凭据（密码至少 12 位，接入密钥至少 16 位，二者不得相同）并启动：

```powershell
$env:MSHD_ADMIN_PASSWORD = Read-Host '设置管理员密码（至少 12 位）'
$env:MSHD_PROVIDER_KEY   = Read-Host '设置数据提供方接入密钥（至少 16 位）'
$env:MSHD_JWT_SECRET     = Read-Host '设置稳定会话签名密钥（建议至少 32 位）'
.\scripts\run-local.ps1 -Port 8080
```

### 3. 快速体验步骤

1. 检查健康接口：`http://127.0.0.1:8080/api/v1/health`，应返回 HTTP `200` 及 `"code": "OK"`。
2. 浏览器访问 `http://127.0.0.1:8080/`，首次使用 `course-admin` 与刚才设置的密码登录。首次启动后账户写入 H2 数据库，后续重启沿用同一账户。设置 `MSHD_JWT_SECRET` 后，重启也不会使已有 JWT 因签名密钥变化而失效。
3. 进入左侧导航 **「接入与异常校核」**，点击 **下载样例 CSV** 并上传，随后可在 **「态势总览」**、**「灾情列表」**（点击单条记录展开 36 位编码五段解剖抽屉）与 **「统计分析」** 中查看解码与聚合结果。

### 4. Docker Compose 三层容器一键启动（推荐）

以“Nginx 网关 → Spring Boot API（含 Vue 3 静态产物）→ MySQL 8 底座（Flyway 自动迁移）”三层拓扑运行（详见 [ADR-003](docs/adr/ADR-003-containerized-three-tier-deployment-and-ci-gates.md)）：

```bash
cp .env.example .env
# 正式/服务器部署前请将 .env 中所有占位密码替换为随机强凭据
docker compose up -d --build --wait
# 默认入口：http://127.0.0.1:18080/（挂载 ../region_code(1).xls 请确保文件可读并叠加 -f deploy/compose.full-regions.yaml）
```

Linux/macOS 裸机运行需先注入凭据环境变量再启动（与 Windows 版 `scripts/run-local.ps1` 对等）：

```bash
export MSHD_ADMIN_PASSWORD='<至少 12 位管理员密码>'
export MSHD_PROVIDER_KEY='<至少 16 位接入密钥>'
./scripts/run-local.sh --port 8080 --build
```

部署完成后运行只读冒烟校验（纯文本解析 `.env`，不经过 shell `source` 且不污染正式库；一次性测试库或 CI 可追加 `--smoke-ingest` 验证写入闭环）：

```bash
python3 scripts/check_deployment.py --base-url http://127.0.0.1:18080 --env-file .env
```

---

## 聚合验证与性能基线

仓库提供统一的自动化验证入口，依次执行 **JUnit 5 单元/契约测试（28 项，连接独立 MySQL 测试库 `mshd_test`） → Maven 打包 → 第 1/2/3 迭代全量端到端验收（A01–A08）**（不污染正式业务库）：

```powershell
python scripts/verify.py
```

常用参数：
- `--skip-build`：跳过 Maven 测试与打包，直接验收现有 `app/target/mshd-core-2.0.0.jar`
- `--perf`：额外执行本机并发查询基线（默认 20 线程 × 200 请求）
- `--java <path>`：显式指定 `java` 可执行文件路径
- `--regions <path>`：显式指定地区字典路径（`.xls` 或 `.csv`）

---

## 安全与数据边界

- **禁止提交秘密**：管理员密码、接入密钥、外部只读源凭据均通过进程环境变量注入（见 [`.env.example`](.env.example)），严禁写入源码、配置文件或提交到 Git。
- **运行数据与源码分离**：服务默认仅监听 `127.0.0.1`，H2 运行库保存在启动工作目录下的 `data/`（已由 [`.gitignore`](.gitignore) 忽略）。
- **大文件不入库**：110 MB 地区字典 `*.xls`、`*.jar`、`*.zip` 交付包均不进入 Git 历史。

---

## 仓库目录与全过程文档导航

所有课程与工程过程文档已按软件工程生命周期整理归档至 [`docs/`](docs/README.md)：

```text
mshd-2.0/
├── README.md                 # 项目总览、界面展示、快速启动与文档导航
├── AGENTS.md                 # 人与 Agent 共用的仓库治理宪法与业务不变量
├── .env.example              # 环境变量键名与安全占位示例
├── compose.yaml              # v4.0 三层容器编排（gateway / api / mysql，项目名 mshd）
├── .github/workflows/ci.yml  # GitHub Actions 自动化验证、构建与容器冒烟流水线
├── deploy/                   # 多阶段 Dockerfile、Nginx 网关配置与 Compose 叠加层
├── web/                      # Vue 3 + Element Plus + ECharts 6 离线前端源码工程
├── app/                      # Spring Boot 3.2 后端（MySQL 8 + Flyway + Actuator）与打包静态产物
│   └── README.md             # 应用子系统契约：模块映射、API、配置与失败语义
├── scripts/                  # 聚合验证、部署冒烟、跨平台启动与演示造数脚本
└── docs/                     # 全生命周期过程文档（唯一权威索引见 docs/README.md）
    ├── README.md             # 文档地图与单一事实来源矩阵
    ├── 00-project-brief/     # 课程原始实验项目需求书与 36 位编码表
    ├── 01-requirements/      # 需求规格说明书（MD/DOCX）、基线 JSON、用例图与实践记录
    ├── 02-architecture/      # 概要设计说明书（MD/DOCX）、架构/ER/部署图与低保真原型
    ├── 03-detailed-design/   # 第 1/2 迭代详细设计、14 张 UML 图与 Python 参考验证实现
    ├── 04-testing/           # 软件测试报告（实测度量）与平台下载故障取证记录
    ├── 05-delivery/          # 交付与试运行手册、迭代验收记录与 v2.1.1 实测截图
    ├── adr/                  # 架构决策记录（ADR-001 / ADR-002）
    └── review/               # 对照课程第 3–9 章的全链路质量审评与缺陷闭环报告
```

| 目标 | 权威入口 |
|---|---|
| 查阅全过程文档目录与事实来源矩阵 | [docs/README.md](docs/README.md) |
| 了解需求基线与功能/非功能验收标准 | [docs/01-requirements/MSHD2.0需求规格说明书.md](docs/01-requirements/MSHD2.0需求规格说明书.md) |
| 了解架构选型、模块划分与 ER 模型 | [docs/02-architecture/MSHD2.0概要设计说明书.md](docs/02-architecture/MSHD2.0概要设计说明书.md) |
| 查看第 1 / 第 2 / 第 3 迭代详细设计与 UML 图 | [docs/03-detailed-design/MSHD2.0详细设计说明书.md](docs/03-detailed-design/MSHD2.0详细设计说明书.md) · [第2迭代详细设计](docs/03-detailed-design/第2迭代详细设计.md) · [第3迭代详细设计](docs/03-detailed-design/第3迭代详细设计.md) |
| 查看应用模块边界、API 契约与配置优先级 | [app/README.md](app/README.md) |
| 查阅软件测试计划、验收与性能实测报告 | [docs/04-testing/MSHD2.0软件测试报告.md](docs/04-testing/MSHD2.0软件测试报告.md) |
| 查阅全链路质量审评与缺陷修复账本 | [docs/review/全链路质量审评与迭代报告.md](docs/review/全链路质量审评与迭代报告.md) |
| 查阅架构决策记录（ADR） | [ADR-001](docs/adr/ADR-001-monolith-h2-and-native-web.md) · [ADR-002](docs/adr/ADR-002-coding-validation-and-statistics-invariants.md) · [ADR-003](docs/adr/ADR-003-containerized-three-tier-deployment-and-ci-gates.md) |
| 部署、试运行与回退操作 | [docs/05-delivery/交付与试运行手册.md](docs/05-delivery/交付与试运行手册.md) |
| 遵守开发、评审、测试与 Git 规范 | [AGENTS.md](AGENTS.md) |

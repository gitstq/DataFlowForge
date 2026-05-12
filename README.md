<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Tests-69%20Passing-brightgreen.svg" alt="69 Tests Passing" />
  <img src="https://img.shields.io/badge/Version-1.0.0-orange.svg" alt="v1.0.0" />
</p>

<h1 align="center">🔥 DataFlowForge</h1>

<p align="center">
  <strong>轻量级 AI 数据管道编排引擎</strong><br/>
  <strong>輕量級 AI 資料管線編排引擎</strong><br/>
  <strong>Lightweight AI Data Pipeline Orchestration Engine</strong>
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> · <a href="#繁體中文">繁體中文</a> · <a href="#english">English</a>
</p>

---

<a id="简体中文"></a>

# 🔥 DataFlowForge — 轻量级 AI 数据管道编排引擎

> 用 YAML 定义管道，让数据流动起来。DataFlowForge 是一个专为 AI 场景设计的数据管道编排引擎，帮助你以最少的代码完成从数据采集、清洗、转换到输出的全流程自动化。

## 📌 项目定位

在构建 AI 应用时，数据准备往往是最耗时、最容易出错的环节。无论是 RAG 索引构建、文档批量处理，还是网页数据采集与 ETL，开发者都需要面对以下痛点：

- **管道逻辑散落在脚本中**：缺乏统一抽象，难以复用和维护
- **全量处理效率低下**：每次运行都从头开始，浪费大量计算资源
- **数据质量不可控**：缺少系统化的质量校验机制，脏数据直接影响下游效果
- **数据血缘缺失**：输出结果出现问题时，无法快速追溯到源头

DataFlowForge 正是为了解决这些问题而生。它以 **YAML 声明式定义** 为核心，配合 **SQLite 状态追踪** 实现增量处理，内置 **数据质量检查** 和 **血缘追踪**，让你专注于业务逻辑本身，而非管道基础设施。

### 🎯 与其他方案的差异

| 特性 | DataFlowForge | Apache Airflow | Prefect | Luigi |
|:---|:---:|:---:|:---:|:---:|
| 零依赖部署 | ✅ | ❌ | ❌ | ❌ |
| YAML 定义管道 | ✅ | ❌ (Python) | ❌ (Python) | ❌ (Python) |
| 内置增量处理 | ✅ | 需插件 | 需插件 | 需插件 |
| 数据血缘追踪 | ✅ | ❌ | ❌ | ❌ |
| 内置质量检查 | ✅ | ❌ | ❌ | ❌ |
| AI 场景优化 | ✅ | ❌ | 部分 | ❌ |
| Web 监控面板 | ✅ | ✅ | ✅ | ❌ |
| 学习曲线 | 低 | 高 | 中 | 中 |

## ✨ 核心特性

### 🔥 YAML 驱动的管道定义
用简洁的 YAML 文件描述完整的数据处理管道。无需编写复杂的编排代码，声明数据源、转换步骤和输出目标即可。YAML 即文档，团队成员可以轻松理解和修改管道逻辑。

### ⚡ 增量处理
基于 SQLite 的状态追踪机制，自动记录每个文件的处理状态。**只处理新增或变更的文件**，跳过未变化的数据。对于大规模文档集，增量处理可以将运行时间从小时级降低到秒级。

### 🔗 数据血缘追踪
每一条输出记录都携带完整的来源信息。你可以从任意输出结果追溯到原始数据源、经过的转换步骤和中间状态。调试数据问题时，再也不用大海捞针。

### 🛡️ 数据质量检查
内置丰富的质量规则引擎，支持以下规则类型：

| 规则类型 | 说明 | 示例 |
|:---|:---|:---|
| `not_empty` | 字段非空检查 | 确保内容字段不为空 |
| `min_length` | 最小长度检查 | 内容不少于 10 个字符 |
| `regex` | 正则表达式匹配 | 验证邮箱格式 |
| `unique` | 唯一性检查 | 确保 ID 不重复 |
| `range` | 数值范围检查 | 确保年龄在 0-150 之间 |

### 🔌 丰富的连接器生态
开箱即用的数据源和输出连接器：

- **文件系统**：CSV、JSON、JSONL、TXT、Markdown
- **数据库**：SQLite 读写
- **网络**：URL 内容抓取、REST API 调用
- **扩展**：通过插件机制轻松添加自定义连接器

### 🔄 强大的转换能力
覆盖 AI 数据准备的核心场景：

- **文本处理**：清洗（text_clean）、分块（text_chunk）、信息提取（text_extract）
- **数据操作**：过滤（filter）、映射（map）、去重（deduplicate）、聚合（aggregate）
- **AI 增强**：向量化嵌入（embed）、摘要生成（summarize）、文本分类（classify）

### 📊 Web 监控面板
内置基于 Flask 的实时监控面板，访问 `localhost:8765` 即可查看管道运行状态、处理进度和历史记录。无需额外部署监控工具。

### 📋 内置模板库
提供开箱即用的管道模板，覆盖常见场景：

- **RAG 索引构建**：文档采集 → 分块 → 清洗 → 向量化 → 存储
- **文档批量处理**：多格式读取 → 统一转换 → 质量校验 → 输出
- **网页数据采集**：URL 列表 → 内容抓取 → 结构化提取 → 存储
- **数据 ETL**：多源读取 → 清洗转换 → 聚合 → 写入目标

### 🖥️ 精美的命令行界面
基于 Rich 库构建的现代化终端 UI，提供彩色表格、进度条、旋转动画等交互元素。命令行操作也能拥有出色的视觉体验。

### 🧪 完善的测试覆盖
**69 个测试全部通过**，覆盖核心管道引擎、连接器、转换器、质量检查等所有关键模块。代码质量有保障，你可以放心地在生产环境中使用。

## 🚀 快速开始

### 环境要求

- **Python** 3.10 或更高版本
- **pip** 包管理器
- **SQLite**（Python 标准库自带）

### 安装方式

**方式一：通过 pip 安装（推荐）**

```bash
pip install dataflowforge
```

**方式二：从源码安装（开发模式）**

```bash
git clone https://github.com/your-org/dataflowforge.git
cd dataflowforge
python setup.py develop
```

### 三步上手

**第一步：从模板初始化项目**

```bash
dataflowforge init my-rag-pipeline
```

**第二步：编辑管道配置**

打开生成的 `pipeline.yaml`，根据你的需求修改数据源、转换步骤和输出目标。

**第三步：运行管道**

```bash
dataflowforge run pipeline.yaml
```

就是这么简单！管道会自动执行增量处理，只处理新增或变更的数据。

## 📖 详细使用指南

### CLI 命令参考

DataFlowForge 提供了完整的命令行工具集：

#### `dataflowforge run <pipeline.yaml>`
运行指定的数据管道。支持增量处理模式，自动跳过已处理的文件。

```bash
# 运行管道
dataflowforge run pipeline.yaml

# 强制全量重新处理
dataflowforge run pipeline.yaml --force
```

#### `dataflowforge init <name>`
从内置模板初始化一个新项目。会自动创建管道配置文件和示例数据目录。

```bash
# 使用默认模板初始化
dataflowforge init my-pipeline

# 查看可用模板
dataflowforge list
```

#### `dataflowforge list`
列出所有可用的管道模板。

```bash
dataflowforge list
```

输出示例：
```
Available templates:
  rag-index       - RAG 索引构建管道
  doc-process     - 文档批量处理管道
  web-crawl       - 网页数据采集管道
  data-etl        - 数据 ETL 管道
```

#### `dataflowforge validate <pipeline.yaml>`
验证管道配置文件的正确性，检查语法错误和逻辑问题。

```bash
dataflowforge validate pipeline.yaml
```

#### `dataflowforge lineage <pipeline.yaml>`
展示管道的数据血缘关系，可视化数据从源到目标的完整流转路径。

```bash
dataflowforge lineage pipeline.yaml
```

#### `dataflowforge dashboard`
启动 Web 监控面板，在浏览器中实时查看管道运行状态。

```bash
dataflowforge dashboard
# 访问 http://localhost:8765
```

#### `dataflowforge status`
查看管道的历史运行记录和处理统计。

```bash
dataflowforge status
```

### 管道配置详解

一个完整的管道配置文件包含以下部分：

```yaml
# 管道基本信息
name: my-pipeline          # 管道名称（必填）
version: "1.0"             # 配置版本号（必填）

# 数据源定义
sources:
  - id: docs               # 数据源唯一标识
    type: file             # 连接器类型
    config:                # 连接器配置
      path: ./data/docs    # 数据路径
      format: markdown     # 文件格式
      recursive: true      # 是否递归扫描子目录

# 转换步骤定义
transforms:
  - id: chunk              # 转换步骤唯一标识
    type: text_chunk       # 转换器类型
    input: docs            # 输入源（引用 source 或上一个 transform 的 id）
    config:                # 转换器配置
      chunk_size: 500      # 分块大小
      overlap: 50          # 重叠字符数

  - id: clean
    type: text_clean
    input: chunk
    config:
      remove_empty: true
      strip_whitespace: true

# 输出目标定义
sinks:
  - id: output             # 输出目标唯一标识
    type: file             # 连接器类型
    input: clean           # 输入源
    config:
      path: ./output       # 输出路径
      format: jsonl        # 输出格式

# 数据质量规则
quality:
  rules:
    - type: not_empty      # 规则类型
      field: content       # 检查字段
    - type: min_length
      field: content
      value: 10            # 最小长度值
```

### 连接器配置参考

#### 文件连接器（file）

```yaml
type: file
config:
  path: ./data             # 文件或目录路径
  format: csv              # 支持: csv, json, jsonl, txt, markdown
  recursive: true          # 递归扫描子目录
  encoding: utf-8          # 文件编码
```

#### SQLite 连接器（sqlite）

```yaml
type: sqlite
config:
  database: ./data.db      # 数据库文件路径
  table: documents         # 表名
  query: "SELECT * FROM docs WHERE status = 'active'"  # 可选自定义查询
```

#### URL 连接器（url）

```yaml
type: url
config:
  urls:                    # URL 列表
    - https://example.com/page1
    - https://example.com/page2
  timeout: 30              # 请求超时（秒）
  headers:                 # 自定义请求头
    User-Agent: DataFlowForge/1.0
```

#### REST API 连接器（rest_api）

```yaml
type: rest_api
config:
  base_url: https://api.example.com
  endpoint: /v1/documents
  method: GET              # HTTP 方法
  params:                  # 查询参数
    limit: 100
  headers:                 # 请求头
    Authorization: "Bearer {token}"
  pagination:              # 分页配置
    type: cursor
    cursor_field: next_cursor
```

### 转换器配置参考

#### 文本分块（text_chunk）

```yaml
type: text_chunk
config:
  chunk_size: 500          # 每块最大字符数
  overlap: 50              # 块间重叠字符数
  separator: "\n"          # 分隔符（默认按段落）
```

#### 文本清洗（text_clean）

```yaml
type: text_clean
config:
  remove_empty: true       # 移除空内容
  strip_whitespace: true   # 去除首尾空白
  remove_html: true        # 移除 HTML 标签
  normalize_unicode: true  # Unicode 标准化
```

#### 过滤（filter）

```yaml
type: filter
config:
  field: status            # 过滤字段
  operator: eq             # 操作符: eq, ne, gt, lt, gte, lte, contains, regex
  value: "active"          # 比较值
```

#### 去重（deduplicate）

```yaml
type: deduplicate
config:
  field: content           # 去重依据字段
  strategy: exact          # 策略: exact, fuzzy, semantic
```

#### AI 嵌入（embed）

```yaml
type: embed
config:
  model: text-embedding-3-small  # 嵌入模型
  field: content                 # 待嵌入字段
  output_field: embedding        # 输出字段名
```

### 完整示例：RAG 索引构建管道

```yaml
name: rag-index
version: "1.0"
sources:
  - id: docs
    type: file
    config:
      path: ./data/docs
      format: markdown
      recursive: true
transforms:
  - id: chunk
    type: text_chunk
    input: docs
    config:
      chunk_size: 500
      overlap: 50
  - id: clean
    type: text_clean
    input: chunk
    config:
      remove_empty: true
      strip_whitespace: true
  - id: embed
    type: embed
    input: clean
    config:
      model: text-embedding-3-small
      field: content
      output_field: embedding
sinks:
  - id: output
    type: file
    input: embed
    config:
      path: ./output
      format: jsonl
quality:
  rules:
    - type: not_empty
      field: content
    - type: min_length
      field: content
      value: 10
```

## 💡 设计理念与路线图

### 设计理念

1. **约定优于配置**：合理的默认值让你只需关注核心配置，减少样板代码
2. **渐进式复杂度**：简单场景用 YAML 搞定，复杂场景可以编写自定义转换器
3. **可观测性优先**：内置血缘追踪和质量检查，数据问题可追溯、可定位
4. **AI 原生设计**：针对 RAG、文档处理等 AI 场景深度优化，而非通用 ETL 的简单封装
5. **轻量独立**：核心依赖极少，无需 Kubernetes 或消息队列，单机即可运行

### 技术选型理由

| 技术 | 选型理由 |
|:---|:---|
| **Python 3.10+** | AI 生态最完善的语言，match-case 等新特性提升开发效率 |
| **YAML** | 人类可读的声明式配置格式，天然适合管道定义 |
| **SQLite** | 零配置嵌入式数据库，完美适配状态追踪和血缘存储 |
| **Rich** | Python 生态最优秀的终端 UI 库，提供表格、进度条等丰富组件 |
| **Flask** | 轻量级 Web 框架，仅用于监控面板，不引入过多依赖 |

### 发展路线图

- [x] **v1.0** — 核心管道引擎、连接器、转换器、质量检查、CLI、Web 面板
- [ ] **v1.1** — 分布式执行支持（多节点并行处理）
- [ ] **v1.2** — 更多 AI 转换器（Rerank、Entity Extraction、Translation）
- [ ] **v1.3** — 可视化管道编辑器（Web 拖拽式编排）
- [ ] **v2.0** — 插件市场与社区生态

## 📦 构建与部署指南

### 从源码构建

```bash
# 克隆仓库
git clone https://github.com/your-org/dataflowforge.git
cd dataflowforge

# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
python -m pytest tests/ -v

# 构建分发包
python setup.py sdist bdist_wheel
```

### 部署方式

**单机部署（推荐）**

```bash
pip install dataflowforge
dataflowforge run pipeline.yaml
```

**Docker 部署**

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY pipeline.yaml .
COPY data/ ./data/
RUN pip install dataflowforge
CMD ["dataflowforge", "run", "pipeline.yaml"]
```

**生产环境建议**

- 使用 `--force` 参数定期执行全量重建，防止增量状态累积误差
- 配合 cron 或 systemd timer 实现定时执行
- Web 面板建议通过反向代理（Nginx）暴露，并配置访问控制

## 🤝 参与贡献

我们欢迎并感谢每一位贡献者！无论是提交 Bug 报告、改进文档，还是贡献代码，都是对项目的宝贵支持。

### 提交 Issue

- 使用清晰的标题描述问题
- 附上完整的复现步骤和管道配置
- 包含运行环境信息（Python 版本、操作系统等）

### 提交 Pull Request

1. Fork 本仓库并创建特性分支：`git checkout -b feature/my-feature`
2. 确保所有测试通过：`python -m pytest tests/ -v`
3. 提交变更并推送：`git commit -m "Add my feature"` && `git push`
4. 创建 Pull Request，详细描述变更内容

### 代码规范

- 遵循 PEP 8 编码规范
- 为新功能编写对应的单元测试
- 保持 69 个测试全部通过

## 📄 许可证

本项目基于 [MIT License](https://opensource.org/licenses/MIT) 开源。

```
MIT License

Copyright (c) 2024 DataFlowForge Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<a id="繁體中文"></a>

# 🔥 DataFlowForge — 輕量級 AI 資料管線編排引擎

> 用 YAML 定義管線，讓資料流動起來。DataFlowForge 是一個專為 AI 場景設計的資料管線編排引擎，協助你以最少的程式碼完成從資料採集、清洗、轉換到輸出的全流程自動化。

## 📌 專案定位

在建構 AI 應用時，資料準備往往是最耗時、最容易出錯的環節。無論是 RAG 索引建構、文件批次處理，還是網頁資料採集與 ETL，開發者都需要面對以下痛點：

- **管線邏輯散落在腳本中**：缺乏統一抽象，難以複用和維護
- **全量處理效率低下**：每次執行都從頭開始，浪費大量運算資源
- **資料品質不可控**：缺少系統化的品質校驗機制，髒資料直接影響下游效果
- **資料血緣缺失**：輸出結果出現問題時，無法快速追溯到源頭

DataFlowForge 正是為了解決這些問題而生。它以 **YAML 宣告式定義** 為核心，配合 **SQLite 狀態追蹤** 實現增量處理，內建 **資料品質檢查** 和 **血緣追蹤**，讓你專注於業務邏輯本身，而非管線基礎設施。

### 🎯 與其他方案的差異

| 特性 | DataFlowForge | Apache Airflow | Prefect | Luigi |
|:---|:---:|:---:|:---:|:---:|
| 零依賴部署 | ✅ | ❌ | ❌ | ❌ |
| YAML 定義管線 | ✅ | ❌ (Python) | ❌ (Python) | ❌ (Python) |
| 內建增量處理 | ✅ | 需外掛 | 需外掛 | 需外掛 |
| 資料血緣追蹤 | ✅ | ❌ | ❌ | ❌ |
| 內建品質檢查 | ✅ | ❌ | ❌ | ❌ |
| AI 場景優化 | ✅ | ❌ | 部分 | ❌ |
| Web 監控面板 | ✅ | ✅ | ✅ | ❌ |
| 學習曲線 | 低 | 高 | 中 | 中 |

## ✨ 核心特性

### 🔥 YAML 驅動的管線定義
用簡潔的 YAML 檔案描述完整的資料處理管線。無需撰寫複雜的編排程式碼，宣告資料來源、轉換步驟和輸出目標即可。YAML 即文件，團隊成員可以輕鬆理解和修改管線邏輯。

### ⚡ 增量處理
基於 SQLite 的狀態追蹤機制，自動記錄每個檔案的處理狀態。**只處理新增或變更的檔案**，跳過未變化的資料。對於大規模文件集，增量處理可以將執行時間從小時級降低到秒級。

### 🔗 資料血緣追蹤
每一條輸出記錄都攜帶完整的來源資訊。你可以從任意輸出結果追溯到原始資料來源、經過的轉換步驟和中間狀態。除錯資料問題時，再也不用大海撈針。

### 🛡️ 資料品質檢查
內建豐富的品質規則引擎，支援以下規則類型：

| 規則類型 | 說明 | 範例 |
|:---|:---|:---|
| `not_empty` | 欄位非空檢查 | 確保內容欄位不為空 |
| `min_length` | 最小長度檢查 | 內容不少於 10 個字元 |
| `regex` | 正規表達式比對 | 驗證電子郵件格式 |
| `unique` | 唯一性檢查 | 確保 ID 不重複 |
| `range` | 數值範圍檢查 | 確保年齡在 0-150 之間 |

### 🔌 豐富的連接器生態
開箱即用的資料來源和輸出連接器：

- **檔案系統**：CSV、JSON、JSONL、TXT、Markdown
- **資料庫**：SQLite 讀寫
- **網路**：URL 內容抓取、REST API 呼叫
- **擴充**：透過外掛機制輕鬆新增自訂連接器

### 🔄 強大的轉換能力
涵蓋 AI 資料準備的核心場景：

- **文字處理**：清洗（text_clean）、分塊（text_chunk）、資訊擷取（text_extract）
- **資料操作**：過濾（filter）、映射（map）、去重（deduplicate）、聚合（aggregate）
- **AI 增強**：向量化嵌入（embed）、摘要生成（summarize）、文字分類（classify）

### 📊 Web 監控面板
內建基於 Flask 的即時監控面板，訪問 `localhost:8765` 即可查看管線執行狀態、處理進度和歷史紀錄。無需額外部署監控工具。

### 📋 內建模板庫
提供開箱即用的管線模板，涵蓋常見場景：

- **RAG 索引建構**：文件採集 → 分塊 → 清洗 → 向量化 → 儲存
- **文件批次處理**：多格式讀取 → 統一轉換 → 品質校驗 → 輸出
- **網頁資料採集**：URL 列表 → 內容抓取 → 結構化擷取 → 儲存
- **資料 ETL**：多源讀取 → 清洗轉換 → 聚合 → 寫入目標

### 🖥️ 精美的命令列介面
基於 Rich 函式庫建構的現代化終端 UI，提供彩色表格、進度條、旋轉動畫等互動元素。命令列操作也能擁有出色的視覺體驗。

### 🧪 完善的測試覆蓋
**69 個測試全部通過**，涵蓋核心管線引擎、連接器、轉換器、品質檢查等所有關鍵模組。程式碼品質有保障，你可以放心地在生產環境中使用。

## 🚀 快速開始

### 環境需求

- **Python** 3.10 或更高版本
- **pip** 套件管理器
- **SQLite**（Python 標準函式庫內建）

### 安裝方式

**方式一：透過 pip 安裝（推薦）**

```bash
pip install dataflowforge
```

**方式二：從原始碼安裝（開發模式）**

```bash
git clone https://github.com/your-org/dataflowforge.git
cd dataflowforge
python setup.py develop
```

### 三步上手

**第一步：從模板初始化專案**

```bash
dataflowforge init my-rag-pipeline
```

**第二步：編輯管線配置**

打開生成的 `pipeline.yaml`，根據你的需求修改資料來源、轉換步驟和輸出目標。

**第三步：執行管線**

```bash
dataflowforge run pipeline.yaml
```

就是這麼簡單！管線會自動執行增量處理，只處理新增或變更的資料。

## 📖 詳細使用指南

### CLI 命令參考

DataFlowForge 提供了完整的命令列工具集：

#### `dataflowforge run <pipeline.yaml>`
執行指定的資料管線。支援增量處理模式，自動跳過已處理的檔案。

```bash
# 執行管線
dataflowforge run pipeline.yaml

# 強制全量重新處理
dataflowforge run pipeline.yaml --force
```

#### `dataflowforge init <name>`
從內建模板初始化一個新專案。會自動建立管線配置檔案和範例資料目錄。

```bash
# 使用預設模板初始化
dataflowforge init my-pipeline

# 查看可用模板
dataflowforge list
```

#### `dataflowforge list`
列出所有可用的管線模板。

```bash
dataflowforge list
```

輸出範例：
```
Available templates:
  rag-index       - RAG 索引建構管線
  doc-process     - 文件批次處理管線
  web-crawl       - 網頁資料採集管線
  data-etl        - 資料 ETL 管線
```

#### `dataflowforge validate <pipeline.yaml>`
驗證管線配置檔案的正確性，檢查語法錯誤和邏輯問題。

```bash
dataflowforge validate pipeline.yaml
```

#### `dataflowforge lineage <pipeline.yaml>`
展示管線的資料血緣關係，視覺化資料從來源到目標的完整流轉路徑。

```bash
dataflowforge lineage pipeline.yaml
```

#### `dataflowforge dashboard`
啟動 Web 監控面板，在瀏覽器中即時查看管線執行狀態。

```bash
dataflowforge dashboard
# 訪問 http://localhost:8765
```

#### `dataflowforge status`
查看管線的歷史執行紀錄和處理統計。

```bash
dataflowforge status
```

### 管線配置詳解

一個完整的管線配置檔案包含以下部分：

```yaml
# 管線基本資訊
name: my-pipeline          # 管線名稱（必填）
version: "1.0"             # 配置版本號（必填）

# 資料來源定義
sources:
  - id: docs               # 資料來源唯一識別碼
    type: file             # 連接器類型
    config:                # 連接器配置
      path: ./data/docs    # 資料路徑
      format: markdown     # 檔案格式
      recursive: true      # 是否遞迴掃描子目錄

# 轉換步驟定義
transforms:
  - id: chunk              # 轉換步驟唯一識別碼
    type: text_chunk       # 轉換器類型
    input: docs            # 輸入來源（引用 source 或上一個 transform 的 id）
    config:                # 轉換器配置
      chunk_size: 500      # 分塊大小
      overlap: 50          # 重疊字元數

  - id: clean
    type: text_clean
    input: chunk
    config:
      remove_empty: true
      strip_whitespace: true

# 輸出目標定義
sinks:
  - id: output             # 輸出目標唯一識別碼
    type: file             # 連接器類型
    input: clean           # 輸入來源
    config:
      path: ./output       # 輸出路徑
      format: jsonl        # 輸出格式

# 資料品質規則
quality:
  rules:
    - type: not_empty      # 規則類型
      field: content       # 檢查欄位
    - type: min_length
      field: content
      value: 10            # 最小長度值
```

### 連接器配置參考

#### 檔案連接器（file）

```yaml
type: file
config:
  path: ./data             # 檔案或目錄路徑
  format: csv              # 支援: csv, json, jsonl, txt, markdown
  recursive: true          # 遞迴掃描子目錄
  encoding: utf-8          # 檔案編碼
```

#### SQLite 連接器（sqlite）

```yaml
type: sqlite
config:
  database: ./data.db      # 資料庫檔案路徑
  table: documents         # 資料表名稱
  query: "SELECT * FROM docs WHERE status = 'active'"  # 可選自訂查詢
```

#### URL 連接器（url）

```yaml
type: url
config:
  urls:                    # URL 列表
    - https://example.com/page1
    - https://example.com/page2
  timeout: 30              # 請求逾時（秒）
  headers:                 # 自訂請求標頭
    User-Agent: DataFlowForge/1.0
```

#### REST API 連接器（rest_api）

```yaml
type: rest_api
config:
  base_url: https://api.example.com
  endpoint: /v1/documents
  method: GET              # HTTP 方法
  params:                  # 查詢參數
    limit: 100
  headers:                 # 請求標頭
    Authorization: "Bearer {token}"
  pagination:              # 分頁配置
    type: cursor
    cursor_field: next_cursor
```

### 轉換器配置參考

#### 文字分塊（text_chunk）

```yaml
type: text_chunk
config:
  chunk_size: 500          # 每塊最大字元數
  overlap: 50              # 塊間重疊字元數
  separator: "\n"          # 分隔符（預設按段落）
```

#### 文字清洗（text_clean）

```yaml
type: text_clean
config:
  remove_empty: true       # 移除空內容
  strip_whitespace: true   # 去除首尾空白
  remove_html: true        # 移除 HTML 標籤
  normalize_unicode: true  # Unicode 標準化
```

#### 過濾（filter）

```yaml
type: filter
config:
  field: status            # 過濾欄位
  operator: eq             # 運算子: eq, ne, gt, lt, gte, lte, contains, regex
  value: "active"          # 比較值
```

#### 去重（deduplicate）

```yaml
type: deduplicate
config:
  field: content           # 去重依據欄位
  strategy: exact          # 策略: exact, fuzzy, semantic
```

#### AI 嵌入（embed）

```yaml
type: embed
config:
  model: text-embedding-3-small  # 嵌入模型
  field: content                 # 待嵌入欄位
  output_field: embedding        # 輸出欄位名稱
```

### 完整範例：RAG 索引建構管線

```yaml
name: rag-index
version: "1.0"
sources:
  - id: docs
    type: file
    config:
      path: ./data/docs
      format: markdown
      recursive: true
transforms:
  - id: chunk
    type: text_chunk
    input: docs
    config:
      chunk_size: 500
      overlap: 50
  - id: clean
    type: text_clean
    input: chunk
    config:
      remove_empty: true
      strip_whitespace: true
  - id: embed
    type: embed
    input: clean
    config:
      model: text-embedding-3-small
      field: content
      output_field: embedding
sinks:
  - id: output
    type: file
    input: embed
    config:
      path: ./output
      format: jsonl
quality:
  rules:
    - type: not_empty
      field: content
    - type: min_length
      field: content
      value: 10
```

## 💡 設計理念與路線圖

### 設計理念

1. **約定優於配置**：合理的預設值讓你只需關注核心配置，減少樣板程式碼
2. **漸進式複雜度**：簡單場景用 YAML 搞定，複雜場景可以撰寫自訂轉換器
3. **可觀測性優先**：內建血緣追蹤和品質檢查，資料問題可追溯、可定位
4. **AI 原生設計**：針對 RAG、文件處理等 AI 場景深度優化，而非通用 ETL 的簡單封裝
5. **輕量獨立**：核心依賴極少，無需 Kubernetes 或訊息佇列，單機即可執行

### 技術選型理由

| 技術 | 選型理由 |
|:---|:---|
| **Python 3.10+** | AI 生態最完善的語言，match-case 等新特性提升開發效率 |
| **YAML** | 人類可讀的宣告式配置格式，天然適合管線定義 |
| **SQLite** | 零配置嵌入式資料庫，完美適配狀態追蹤和血緣儲存 |
| **Rich** | Python 生態最優秀的終端 UI 函式庫，提供表格、進度條等豐富元件 |
| **Flask** | 輕量級 Web 框架，僅用於監控面板，不引入過多依賴 |

### 發展路線圖

- [x] **v1.0** — 核心管線引擎、連接器、轉換器、品質檢查、CLI、Web 面板
- [ ] **v1.1** — 分散式執行支援（多節點平行處理）
- [ ] **v1.2** — 更多 AI 轉換器（Rerank、Entity Extraction、Translation）
- [ ] **v1.3** — 視覺化管線編輯器（Web 拖曳式編排）
- [ ] **v2.0** — 外掛市場與社群生態

## 📦 建構與部署指南

### 從原始碼建構

```bash
# 複製仓库
git clone https://github.com/your-org/dataflowforge.git
cd dataflowforge

# 安裝開發依賴
pip install -e ".[dev]"

# 執行測試
python -m pytest tests/ -v

# 建構分發套件
python setup.py sdist bdist_wheel
```

### 部署方式

**單機部署（推薦）**

```bash
pip install dataflowforge
dataflowforge run pipeline.yaml
```

**Docker 部署**

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY pipeline.yaml .
COPY data/ ./data/
RUN pip install dataflowforge
CMD ["dataflowforge", "run", "pipeline.yaml"]
```

**生產環境建議**

- 使用 `--force` 參數定期執行全量重建，防止增量狀態累積誤差
- 配合 cron 或 systemd timer 實現定時執行
- Web 面板建議透過反向代理（Nginx）暴露，並配置存取控制

## 🤝 參與貢獻

我們歡迎並感謝每一位貢獻者！無論是提交 Bug 回報、改進文件，還是貢獻程式碼，都是對專案的寶貴支持。

### 提交 Issue

- 使用清晰的標題描述問題
- 附上完整的重現步驟和管線配置
- 包含執行環境資訊（Python 版本、作業系統等）

### 提交 Pull Request

1. Fork 本倉庫並建立特性分支：`git checkout -b feature/my-feature`
2. 確保所有測試通過：`python -m pytest tests/ -v`
3. 提交變更並推送：`git commit -m "Add my feature"` && `git push`
4. 建立 Pull Request，詳細描述變更內容

### 程式碼規範

- 遵循 PEP 8 編碼規範
- 為新功能撰寫對應的單元測試
- 保持 69 個測試全部通過

## 📄 授權條款

本專案基於 [MIT License](https://opensource.org/licenses/MIT) 開源。

```
MIT License

Copyright (c) 2024 DataFlowForge Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

<a id="english"></a>

# 🔥 DataFlowForge — Lightweight AI Data Pipeline Orchestration Engine

> Define pipelines with YAML, set your data in motion. DataFlowForge is a data pipeline orchestration engine purpose-built for AI workloads, helping you automate the entire flow from data ingestion, cleaning, and transformation to output — with minimal code.

## 📌 Project Positioning

Data preparation is consistently the most time-consuming and error-prone phase of building AI applications. Whether you are building RAG indexes, batch-processing documents, or crawling and transforming web data, developers face a common set of challenges:

- **Pipeline logic scattered across scripts** — no unified abstraction, hard to reuse and maintain
- **Full-reprocess inefficiency** — every run starts from scratch, wasting significant compute resources
- **Uncontrolled data quality** — no systematic validation mechanism; dirty data degrades downstream results
- **Missing data lineage** — when output goes wrong, there is no way to trace it back to the source

DataFlowForge was built to solve exactly these problems. At its core is **YAML declarative pipeline definition**, paired with **SQLite-based state tracking** for incremental processing, built-in **data quality checks**, and **lineage tracing** — so you can focus on your business logic instead of pipeline infrastructure.

### 🎯 How We Compare

| Feature | DataFlowForge | Apache Airflow | Prefect | Luigi |
|:---|:---:|:---:|:---:|:---:|
| Zero-dependency deploy | ✅ | ❌ | ❌ | ❌ |
| YAML pipeline definition | ✅ | ❌ (Python) | ❌ (Python) | ❌ (Python) |
| Built-in incremental processing | ✅ | Plugin needed | Plugin needed | Plugin needed |
| Data lineage tracking | ✅ | ❌ | ❌ | ❌ |
| Built-in quality checks | ✅ | ❌ | ❌ | ❌ |
| AI-workload optimization | ✅ | ❌ | Partial | ❌ |
| Web monitoring dashboard | ✅ | ✅ | ✅ | ❌ |
| Learning curve | Low | High | Medium | Medium |

## ✨ Core Features

### 🔥 YAML-Driven Pipeline Definition
Describe complete data processing pipelines in clean, concise YAML. No complex orchestration code required — simply declare your sources, transformation steps, and sinks. YAML serves as living documentation, making it easy for any team member to understand and modify pipeline logic.

### ⚡ Incremental Processing
A SQLite-backed state tracking mechanism automatically records the processing status of every file. **Only new or changed files are processed**, while unchanged data is skipped entirely. For large document collections, incremental processing can reduce runtime from hours to seconds.

### 🔗 Data Lineage Tracking
Every output record carries complete provenance information. Trace any result back to its original data source, the transformation steps it passed through, and all intermediate states. No more needle-in-a-haystack debugging when data issues arise.

### 🛡️ Data Quality Checks
A rich, built-in quality rule engine supporting the following rule types:

| Rule Type | Description | Example |
|:---|:---|:---|
| `not_empty` | Non-empty field validation | Ensure content field is not empty |
| `min_length` | Minimum length validation | Content must be at least 10 characters |
| `regex` | Regular expression matching | Validate email format |
| `unique` | Uniqueness validation | Ensure no duplicate IDs |
| `range` | Numeric range validation | Ensure age is between 0 and 150 |

### 🔌 Rich Connector Ecosystem
Ready-to-use data source and sink connectors out of the box:

- **File system**: CSV, JSON, JSONL, TXT, Markdown
- **Database**: SQLite read/write
- **Network**: URL content fetching, REST API calls
- **Extensible**: Add custom connectors through the plugin mechanism

### 🔄 Powerful Transformations
Covers the core scenarios of AI data preparation:

- **Text processing**: Cleaning (`text_clean`), chunking (`text_chunk`), information extraction (`text_extract`)
- **Data operations**: Filtering (`filter`), mapping (`map`), deduplication (`deduplicate`), aggregation (`aggregate`)
- **AI augmentation**: Vector embedding (`embed`), summarization (`summarize`), text classification (`classify`)

### 📊 Web Dashboard
A built-in Flask-powered real-time monitoring dashboard. Visit `localhost:8765` to view pipeline run status, processing progress, and historical records. No separate monitoring tooling required.

### 📋 Built-in Template Library
Ready-to-use pipeline templates covering common scenarios:

- **RAG index building**: Document ingestion → Chunking → Cleaning → Embedding → Storage
- **Batch document processing**: Multi-format read → Unified transform → Quality validation → Output
- **Web data crawling**: URL list → Content fetching → Structured extraction → Storage
- **Data ETL**: Multi-source read → Clean & transform → Aggregate → Write to target

### 🖥️ Beautiful CLI
A modern terminal UI built on the Rich library, featuring colored tables, progress bars, spinners, and other interactive elements. Command-line operations deserve a great visual experience too.

### 🧪 Comprehensive Testing
**All 69 tests passing**, covering the core pipeline engine, connectors, transformers, quality checks, and all other critical modules. Code quality you can trust in production environments.

## 🚀 Quick Start

### Prerequisites

- **Python** 3.10 or later
- **pip** package manager
- **SQLite** (included with Python standard library)

### Installation

**Option 1: Install via pip (recommended)**

```bash
pip install dataflowforge
```

**Option 2: Install from source (development mode)**

```bash
git clone https://github.com/your-org/dataflowforge.git
cd dataflowforge
python setup.py develop
```

### Three Steps to Get Running

**Step 1: Initialize from a template**

```bash
dataflowforge init my-rag-pipeline
```

**Step 2: Edit the pipeline configuration**

Open the generated `pipeline.yaml` and customize the sources, transformation steps, and sinks to match your requirements.

**Step 3: Run the pipeline**

```bash
dataflowforge run pipeline.yaml
```

That's it! The pipeline automatically runs in incremental mode, processing only new or changed data.

## 📖 Detailed Usage Guide

### CLI Command Reference

DataFlowForge ships with a complete set of CLI commands:

#### `dataflowforge run <pipeline.yaml>`
Execute the specified data pipeline. Supports incremental processing mode, automatically skipping already-processed files.

```bash
# Run a pipeline
dataflowforge run pipeline.yaml

# Force a full reprocessing run
dataflowforge run pipeline.yaml --force
```

#### `dataflowforge init <name>`
Initialize a new project from a built-in template. Automatically creates the pipeline configuration file and sample data directory.

```bash
# Initialize with the default template
dataflowforge init my-pipeline

# View available templates
dataflowforge list
```

#### `dataflowforge list`
List all available pipeline templates.

```bash
dataflowforge list
```

Example output:
```
Available templates:
  rag-index       - RAG index building pipeline
  doc-process     - Batch document processing pipeline
  web-crawl       - Web data crawling pipeline
  data-etl        - Data ETL pipeline
```

#### `dataflowforge validate <pipeline.yaml>`
Validate the pipeline configuration file, checking for syntax errors and logical issues.

```bash
dataflowforge validate pipeline.yaml
```

#### `dataflowforge lineage <pipeline.yaml>`
Display the data lineage of a pipeline, visualizing the complete data flow path from source to sink.

```bash
dataflowforge lineage pipeline.yaml
```

#### `dataflowforge dashboard`
Start the web monitoring dashboard. View pipeline run status in real time from your browser.

```bash
dataflowforge dashboard
# Visit http://localhost:8765
```

#### `dataflowforge status`
View historical pipeline run records and processing statistics.

```bash
dataflowforge status
```

### Pipeline Configuration Deep Dive

A complete pipeline configuration file consists of the following sections:

```yaml
# Pipeline metadata
name: my-pipeline          # Pipeline name (required)
version: "1.0"             # Configuration version (required)

# Source definitions
sources:
  - id: docs               # Unique source identifier
    type: file             # Connector type
    config:                # Connector configuration
      path: ./data/docs    # Data path
      format: markdown     # File format
      recursive: true      # Recursively scan subdirectories

# Transformation definitions
transforms:
  - id: chunk              # Unique transform identifier
    type: text_chunk       # Transformer type
    input: docs            # Input source (references a source or previous transform id)
    config:                # Transformer configuration
      chunk_size: 500      # Chunk size in characters
      overlap: 50          # Overlap between chunks

  - id: clean
    type: text_clean
    input: chunk
    config:
      remove_empty: true
      strip_whitespace: true

# Sink definitions
sinks:
  - id: output             # Unique sink identifier
    type: file             # Connector type
    input: clean           # Input source
    config:
      path: ./output       # Output path
      format: jsonl        # Output format

# Data quality rules
quality:
  rules:
    - type: not_empty      # Rule type
      field: content       # Field to check
    - type: min_length
      field: content
      value: 10            # Minimum length value
```

### Connector Configuration Reference

#### File Connector (`file`)

```yaml
type: file
config:
  path: ./data             # File or directory path
  format: csv              # Supported: csv, json, jsonl, txt, markdown
  recursive: true          # Recursively scan subdirectories
  encoding: utf-8          # File encoding
```

#### SQLite Connector (`sqlite`)

```yaml
type: sqlite
config:
  database: ./data.db      # Database file path
  table: documents         # Table name
  query: "SELECT * FROM docs WHERE status = 'active'"  # Optional custom query
```

#### URL Connector (`url`)

```yaml
type: url
config:
  urls:                    # List of URLs
    - https://example.com/page1
    - https://example.com/page2
  timeout: 30              # Request timeout (seconds)
  headers:                 # Custom request headers
    User-Agent: DataFlowForge/1.0
```

#### REST API Connector (`rest_api`)

```yaml
type: rest_api
config:
  base_url: https://api.example.com
  endpoint: /v1/documents
  method: GET              # HTTP method
  params:                  # Query parameters
    limit: 100
  headers:                 # Request headers
    Authorization: "Bearer {token}"
  pagination:              # Pagination configuration
    type: cursor
    cursor_field: next_cursor
```

### Transformer Configuration Reference

#### Text Chunking (`text_chunk`)

```yaml
type: text_chunk
config:
  chunk_size: 500          # Maximum characters per chunk
  overlap: 50              # Overlap characters between chunks
  separator: "\n"          # Separator (defaults to paragraph breaks)
```

#### Text Cleaning (`text_clean`)

```yaml
type: text_clean
config:
  remove_empty: true       # Remove empty content
  strip_whitespace: true   # Strip leading/trailing whitespace
  remove_html: true        # Remove HTML tags
  normalize_unicode: true  # Unicode normalization
```

#### Filter (`filter`)

```yaml
type: filter
config:
  field: status            # Field to filter on
  operator: eq             # Operators: eq, ne, gt, lt, gte, lte, contains, regex
  value: "active"          # Comparison value
```

#### Deduplicate (`deduplicate`)

```yaml
type: deduplicate
config:
  field: content           # Field to deduplicate on
  strategy: exact          # Strategies: exact, fuzzy, semantic
```

#### AI Embedding (`embed`)

```yaml
type: embed
config:
  model: text-embedding-3-small  # Embedding model
  field: content                 # Field to embed
  output_field: embedding        # Output field name
```

### Full Example: RAG Index Building Pipeline

```yaml
name: rag-index
version: "1.0"
sources:
  - id: docs
    type: file
    config:
      path: ./data/docs
      format: markdown
      recursive: true
transforms:
  - id: chunk
    type: text_chunk
    input: docs
    config:
      chunk_size: 500
      overlap: 50
  - id: clean
    type: text_clean
    input: chunk
    config:
      remove_empty: true
      strip_whitespace: true
  - id: embed
    type: embed
    input: clean
    config:
      model: text-embedding-3-small
      field: content
      output_field: embedding
sinks:
  - id: output
    type: file
    input: embed
    config:
      path: ./output
      format: jsonl
quality:
  rules:
    - type: not_empty
      field: content
    - type: min_length
      field: content
      value: 10
```

## 💡 Design Philosophy & Roadmap

### Design Philosophy

1. **Convention over configuration** — Sensible defaults let you focus on what matters, reducing boilerplate
2. **Progressive complexity** — Simple use cases are handled with YAML alone; complex scenarios can leverage custom transformers
3. **Observability first** — Built-in lineage tracking and quality checks make data issues traceable and diagnosable
4. **AI-native design** — Deeply optimized for RAG, document processing, and other AI workloads — not just a thin wrapper around generic ETL
5. **Lightweight & standalone** — Minimal core dependencies; no Kubernetes or message queues needed; runs on a single machine

### Technology Choices

| Technology | Rationale |
|:---|:---|
| **Python 3.10+** | The language with the most mature AI ecosystem; features like `match-case` boost developer productivity |
| **YAML** | Human-readable declarative format, naturally suited for pipeline definitions |
| **SQLite** | Zero-config embedded database, perfectly suited for state tracking and lineage storage |
| **Rich** | The premier terminal UI library in the Python ecosystem — tables, progress bars, and more |
| **Flask** | Lightweight web framework, used solely for the monitoring dashboard without heavy dependencies |

### Roadmap

- [x] **v1.0** — Core pipeline engine, connectors, transformers, quality checks, CLI, web dashboard
- [ ] **v1.1** — Distributed execution support (multi-node parallel processing)
- [ ] **v1.2** — Additional AI transformers (Rerank, Entity Extraction, Translation)
- [ ] **v1.3** — Visual pipeline editor (drag-and-drop web-based orchestration)
- [ ] **v2.0** — Plugin marketplace and community ecosystem

## 📦 Build & Deploy Guide

### Building from Source

```bash
# Clone the repository
git clone https://github.com/your-org/dataflowforge.git
cd dataflowforge

# Install development dependencies
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -v

# Build distribution packages
python setup.py sdist bdist_wheel
```

### Deployment Options

**Single-machine deployment (recommended)**

```bash
pip install dataflowforge
dataflowforge run pipeline.yaml
```

**Docker deployment**

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY pipeline.yaml .
COPY data/ ./data/
RUN pip install dataflowforge
CMD ["dataflowforge", "run", "pipeline.yaml"]
```

**Production recommendations**

- Use the `--force` flag to periodically run full rebuilds, preventing incremental state drift
- Pair with `cron` or systemd timers for scheduled execution
- Expose the web dashboard through a reverse proxy (e.g., Nginx) with access control configured

## 🤝 Contributing

We welcome and appreciate every contributor! Whether it is filing a bug report, improving documentation, or contributing code, every contribution is valued.

### Filing Issues

- Use a clear, descriptive title
- Include full reproduction steps and your pipeline configuration
- Provide environment details (Python version, OS, etc.)

### Submitting Pull Requests

1. Fork this repository and create a feature branch: `git checkout -b feature/my-feature`
2. Ensure all tests pass: `python -m pytest tests/ -v`
3. Commit and push your changes: `git commit -m "Add my feature"` && `git push`
4. Open a Pull Request with a detailed description of the changes

### Code Standards

- Follow PEP 8 conventions
- Write unit tests for all new features
- Keep all 69 tests passing

## 📄 License

This project is released under the [MIT License](https://opensource.org/licenses/MIT).

```
MIT License

Copyright (c) 2024 DataFlowForge Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

# PostgreSQL 学习指南

> 从零到运维：一份可以直接拿来学和查的 PostgreSQL 手册
> 版本基准：**PostgreSQL 16**（主流稳定版），涉及 12/13/14/15/17/18 的差异处会单独标注。
> 适用读者：有 SQL 基础、想系统掌握 PostgreSQL 的开发与运维人员。

---

## 目录

**第 1 部分：基础**

- [1. 学习路线与环境准备](#1-学习路线与环境准备)
- [2. 架构总览](#2-架构总览)
- [3. 数据类型](#3-数据类型)
- [4. DDL 与约束](#4-ddl-与约束)
- [5. DML 与数据操作](#5-dml-与数据操作)
- [6. 查询](#6-查询)
- [7. 内置函数与操作符](#7-内置函数与操作符)
- [8. 事务与并发控制](#8-事务与并发控制)

**第 2 部分：进阶**

- [9. 物理存储结构](#9-物理存储结构)
- [10. 索引](#10-索引)
- [11. 视图与物化视图](#11-视图与物化视图)
- [12. 锁机制](#12-锁机制)
- [13. 触发器与规则](#13-触发器与规则)
- [14. 函数、存储过程与扩展](#14-函数存储过程与扩展)
- [15. 分区表](#15-分区表)
- [16. 复制与高可用](#16-复制与高可用)
- [17. 备份与恢复](#17-备份与恢复)

**第 3 部分：运维**

- [18. 安装与核心参数配置](#18-安装与核心参数配置)
- [19. 用户权限与安全](#19-用户权限与安全)
- [20. 日志与诊断体系](#20-日志与诊断体系)
- [21. VACUUM 与膨胀治理](#21-vacuum-与膨胀治理)
- [22. 监控与日常巡检](#22-监控与日常巡检)
- [23. 性能诊断与优化](#23-性能诊断与优化)
- [24. 常见故障与错误码](#24-常见故障与错误码)
- [25. 容量规划与变更管理](#25-容量规划与变更管理)

**附录**

- [附录 A：命令与系统视图速查](#附录-a命令与系统视图速查)
- [附录 B：高频面试题](#附录-b高频面试题)
- [附录 C：练习与资源](#附录-c练习与资源)
- [附录 D：与 MySQL、Oracle 的关键差异](#附录-d与-mysqloracle-的关键差异)

---

# 第 1 部分：基础

## 1. 学习路线与环境准备

### 1.1 PostgreSQL 是什么

PostgreSQL（简称 PG）是一个**开源的对象-关系型数据库**，起源于 1986 年伯克利的 POSTGRES 项目，1996 年更名 PostgreSQL。

**它的核心特点：**

| 特点 | 说明 |
|---|---|
| 许可证宽松 | PostgreSQL License（类 BSD/MIT），可自由商用、修改、闭源分发，**无 copyleft 传染** |
| 标准兼容好 | 对 SQL 标准支持度在所有开源库中最高（窗口函数、CTE、JSON、递归、GROUPING SETS 都早于 MySQL） |
| 扩展性极强 | `CREATE EXTENSION` 一条语句装扩展；支持自定义类型、操作符、索引方法、外部数据包装器（FDW） |
| 类型系统丰富 | 数组、JSON/JSONB、范围类型、枚举、复合类型、UUID、网络地址、全文检索、PostGIS 几何 |
| MVCC 实现独特 | 更新 = 插入新行 + 标记旧行死，**必须靠 VACUUM 清理**（这是 PG 运维的核心课题，详见第 21 章） |
| 进程模型 | 一个连接一个后端进程（fork），连接昂贵，**必须配连接池** |
| 复制 | 物理流复制 + 逻辑复制两套，都基于 WAL |
| 生态 | 云厂商几乎全支持（RDS/Aurora/Cloud SQL/Azure/阿里云 PolarDB-PG），工具链成熟 |

**适用场景：** 复杂查询与报表、地理信息（PostGIS）、JSON 半结构化、需要强一致与丰富类型的业务、以及"不想被商业数据库绑定"的场景。

### 1.2 版本与支持周期

- 每年 9 月发一个大版本，**社区支持 5 年**（含 5 年安全修复）。
- 版本号规则：`16.3` = 大版本 16 的小版本 3（小版本只修 bug，不改变行为）。
- 大版本升级**必须**用 `pg_upgrade` 或逻辑复制，不能直接替换二进制（数据目录格式不兼容）。

| 大版本 | 关键特性（了解即可） |
|---|---|
| 12 | 声明式分区增强、`REINDEX CONCURRENTLY`、生成列、`pg_stat_progress_*` |
| 13 | 并行 vacuum、增量排序、`pg_stat_progress_basebackup`、B-tree 去重 |
| 14 | `lz4` TOAST 压缩、`idle_session_timeout`、`pg_stat_progress_copy`、管道模式 |
| 15 | `MERGE` 语句、`public` schema 默认收紧、逻辑复制行过滤、`pg_stat_io`? （16 才有）、`jsonb` 下标 |
| 16 | `pg_stat_io`、逻辑复制从备库发起、`pg_stat_progress_vacuum` 增强、并行 `RIGHT/FULL JOIN` 哈希 |
| 17 | `pg_basebackup --incremental`、`json_table()`、`MERGE ... RETURNING`、`pg_stat_checkpointer`、`MAINTAIN` 权限、`pg_wait_events` 视图 |
| 18 | 异步 I/O（`io_method`）、`uuidv7()`、虚拟生成列、多列 B-tree skip scan、OAuth 认证 |

### 1.3 安装

**（1）包管理器安装（推荐，生产也常用）**

```bash
# Debian / Ubuntu（官方 PGDG 源）
sudo sh -c 'echo "deb https://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'
curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo gpg --dearmor -o /etc/apt/trusted.gpg.d/pgdg.gpg
sudo apt update
sudo apt install -y postgresql-16 postgresql-client-16
# 默认数据目录：/var/lib/postgresql/16/main，配置：/etc/postgresql/16/main/

# RHEL / Rocky / CentOS
sudo dnf install -y https://download.postgresql.org/pub/repos/yum/reporpms/EL-9-x86_64/pgdg-redhat-repo-latest.noarch.rpm
sudo dnf -qy module disable postgresql
sudo dnf install -y postgresql16-server postgresql16-contrib
sudo /usr/pgsql-16/bin/postgresql-16-setup initdb
sudo systemctl enable --now postgresql-16
```

**（2）Docker（开发测试最省事）**

```bash
docker run -d --name pg16 \
  -e POSTGRES_PASSWORD=Postgres#2024 \
  -e POSTGRES_INITDB_ARGS="--encoding=UTF8 --locale=C" \
  -p 5432:5432 \
  -v pgdata:/var/lib/postgresql/data \
  postgres:16

docker exec -it pg16 psql -U postgres
```

**（3）源码编译**（需要特定扩展或最新版本时）

```bash
sudo apt install -y build-essential libreadline-dev zlib1g-dev libssl-dev
./configure --prefix=/usr/local/pgsql --with-openssl --with-lz4 --with-zstd --with-icu
make -j$(nproc) && sudo make install
```

> **编译期关键选项**：`--with-icu`（ICU 排序规则，支持中文/多语言 collation）、`--with-lz4 --with-zstd`（TOAST 与 WAL 压缩）、`--with-openssl`（SSL）。生产环境建议全开。

### 1.4 初始化与目录结构

```bash
# 手工初始化（包安装已自动完成）
sudo -u postgres /usr/lib/postgresql/16/bin/initdb \
  -D /var/lib/postgresql/16/main \
  -E UTF8 --locale=C.UTF-8 \
  -U postgres

# 启动 / 停止 / 重载 / 状态
pg_ctl -D /var/lib/postgresql/16/main start
pg_ctl -D /var/lib/postgresql/16/main stop -m fast
pg_ctl -D /var/lib/postgresql/16/main reload
pg_ctl -D /var/lib/postgresql/16/main status

# 系统服务方式
systemctl start postgresql-16
systemctl reload postgresql-16
```

**PGDATA 目录结构：**

```
PGDATA/
├── base/               # 各数据库的数据文件（子目录名 = 数据库 OID）
├── global/             # 共享系统表（pg_database、pg_authid 等）
├── pg_wal/             # WAL 预写日志（旧名 pg_xlog）
├── pg_xact/            # 事务提交状态（旧名 pg_clog）
├── pg_multixact/       # 多事务（行锁）状态
├── pg_subtrans/        # 子事务状态
├── pg_tblspc/          # 表空间软链接
├── pg_stat/            # 统计信息（14+ 才存在，15 起改为共享内存）
├── pg_hba.conf         # 客户端认证配置（改完 reload 生效）
├── pg_ident.conf       # 外部认证用户名映射
├── postgresql.conf     # 主配置
├── postgresql.auto.conf# ALTER SYSTEM 写入的配置（优先级更高）
├── postmaster.pid      # 进程锁与启动信息
└── postmaster.opts     # 上次启动参数
```

**几个容易踩的点：**

- `postgresql.auto.conf` 由 `ALTER SYSTEM` 写入，**优先级高于 postgresql.conf**，排查参数不生效先看它。
- 数据库对外只暴露 **一个 port（5432）**，所有 database 共享同一实例。
- 数据目录**权限必须 0700**，属主必须是运行 PG 的操作系统用户，否则拒绝启动。

### 1.5 psql 常用元命令

```bash
psql -h 127.0.0.1 -p 5432 -U app_user -d shop
# 免密：~/.pgpass（chmod 600），格式 host:port:db:user:password
```

| 元命令 | 作用 |
|---|---|
| `\l` | 列出数据库 |
| `\c shop` | 切换数据库 |
| `\dn` | 列出 schema |
| `\dt` | 列出表 |
| `\d+ orders` | 表结构 + 存储 + 注释 |
| `\di+` | 索引 |
| `\df` | 函数 |
| `\dv` / `\dm` | 视图 / 物化视图 |
| `\du` / `\dg` | 角色 |
| `\dp` / `\z` | 权限 |
| `\x` | 展开显示（宽表必备） |
| `\timing` | 显示每句耗时 |
| `\watch 2` | 每 2 秒重跑上一条 SQL（相当于 watch） |
| `\e` | 用编辑器写多行 SQL |
| `\i file.sql` | 执行文件 |
| `\copy` | 客户端侧 COPY（不需要服务器文件权限） |
| `\?` / `\h` | 帮助 |

### 1.6 学习路线建议

```
第 1 周：安装 + psql + 建库建表 + 基本 CRUD + 事务（第 1–8 章）
第 2 周：索引 + EXPLAIN + 视图（第 10–11 章、第 23 章前半）
第 3 周：锁 + 触发器 + 函数/存储过程（第 12–14 章）
第 4 周：分区 + 复制 + 备份恢复（第 15–17 章）
第 5 周起：VACUUM/膨胀/监控/故障/升级（第 18–25 章）
```

**每天必练的三件事：** 写 SQL、看执行计划（`EXPLAIN (ANALYZE, BUFFERS)`）、查系统视图（`pg_stat_activity`）。

---

## 2. 架构总览

### 2.1 进程模型

PostgreSQL 是**多进程**架构（不是 MySQL 的单进程多线程）：

```
                    客户端连接
                        │
                ┌───────┴────────┐
                │  postmaster    │  主进程（监听 5432、fork 后端、崩溃恢复调度）
                └───────┬────────┘
        ┌───────────────┼────────────────┬──────────────────┐
        │               │                │                  │
   backend(1)      backend(2)      checkpointer      background writer
   后端进程        后端进程         检查点进程          后台写进程
        │               │                │                  │
   每个连接一个     每个连接一个      walwriter        autovacuum launcher
   独立进程         独立进程         WAL 写进程        → autovacuum worker ×N
                                                       logical replication launcher
                                                       archiver（归档）
                                                       startup（恢复/备库回放）
```

**关键含义：**

| 事实 | 带来的影响 |
|---|---|
| 一个连接 = 一个操作系统进程 | 内存开销大（每连接几 MB），`max_connections` 不能盲目调大，**必须上连接池**（pgbouncer） |
| 进程间通过**共享内存**通信 | 共享缓冲区受 `shared_buffers` 限制，需要操作系统页缓存配合 |
| 主进程 postmaster 是唯一入口 | `kill -9` 后端进程会导致整个实例重启（postmaster 会杀掉所有子进程做恢复） |
| fork 开销 | 连接建立慢（约 5–10ms），高并发短连接场景必须用池化 |

**后台进程清单：**

| 进程 | 职责 | 相关参数/视图 |
|---|---|---|
| **checkpointer** | 定期把脏页刷盘，写检查点 | `checkpoint_timeout`、`max_wal_size`、`pg_stat_bgwriter`（17 起拆到 `pg_stat_checkpointer`） |
| **background writer** | 持续小批量刷脏页，平滑 I/O | `bgwriter_lru_maxpages`、`bgwriter_delay` |
| **walwriter** | 把 WAL buffer 刷到 WAL 文件（提交时也可能由后端自己刷） | `wal_buffers`、`commit_delay` |
| **autovacuum launcher** | 调度 autovacuum worker | `autovacuum_*`、`pg_stat_progress_vacuum` |
| **archiver** | 把 WAL 归档到 `archive_command` | `archive_mode`、`pg_stat_archiver` |
| **startup** | 崩溃恢复 / 备库回放 WAL | `pg_stat_recovery_prefetch`（15+） |
| **logical replication launcher** | 逻辑复制 apply worker | `pg_stat_subscription` |

> **PG 15 起**：不再有独立的 `stats collector` 进程，统计信息改为共享内存 + 定时刷盘，`pg_stat_tmp` 目录消失（性能更好，也更简单）。少了一个"为什么 stats 不更新"的坑。

### 2.2 内存结构

```
共享内存（实例级，所有进程共享）
├── shared_buffers           # 共享缓冲区（PG 自己的缓存，默认 128MB）
├── wal_buffers              # WAL 缓冲区（默认 -1 → 自动 = shared_buffers/32，最大 16MB）
├── 锁表 / 进程表 / 统计信息等

本地内存（每个后端进程独立）
├── work_mem                 # 排序/哈希/位图的内存上限（每节点！）
├── maintenance_work_mem     # VACUUM / CREATE INDEX / ALTER 用的内存
├── temp_buffers             # 临时表缓存
└── catalog cache            # 系统表缓存
```

**容量规划口诀（单机）：**

| 参数 | 建议值 | 说明 |
|---|---|---|
| `shared_buffers` | 物理内存 × 25%（最大 8–16GB 通常够了） | 太大反而增加 checkpoint 抖动 |
| `effective_cache_size` | 物理内存 × 50%–75% | **只是给优化器的估算值**，不占内存 |
| `work_mem` | 64MB–256MB（`内存 / (max_connections × 3)`） | 每个排序/哈希节点都独立分配，复杂查询会乘倍数 |
| `maintenance_work_mem` | 1GB–2GB | 影响 VACUUM、建索引速度 |
| `wal_buffers` | 16MB（或 -1 自动） | |

> ⚠️ **`work_mem` 是最容易搞崩内存的参数**：一条 SQL 有 5 个排序 + 10 个并发连接 → 5 × 10 × work_mem。设成 1GB 而没算清楚，会直接 OOM 被 OOM Killer 杀掉。

### 2.3 存储层次与逻辑结构

**逻辑结构（与 MySQL/Oracle 的最大不同）：**

```
实例（Instance，一个 5432 端口）
└── 数据库（Database，可多个，相互隔离）
    └── schema（命名空间，默认 public）
        └── 表 / 索引 / 视图 / 函数 / 类型 / 序列
```

| 对比项 | PostgreSQL | MySQL | Oracle |
|---|---|---|---|
| 层级 | 实例 → 库 → schema → 表 | 实例 → 库 → 表 | 实例 → 用户(=schema) → 表 |
| 跨库查询 | ❌ **不能**（必须 FDW/dblink） | ✅ `db.table` | ❌（同实例内可 `schema.table`） |
| schema | ✅ 真正的命名空间 | ❌（库即 schema） | ✅（用户即 schema） |
| 用户与 schema | 分离（role 与 namespace 独立） | 分离 | 绑定 |

> 🔥 **"PG 不能跨库 JOIN"是新手第一个坑**：MySQL 里 `db1.t1 JOIN db2.t2` 很常见，PG 里必须用 `postgres_fdw` 或应用层拆两次查询。

**物理结构：**

| 层级 | 说明 |
|---|---|
| 表空间（tablespace） | 逻辑容器，映射到文件系统目录（`pg_default`、`pg_global`） |
| 关系文件（relfilenode） | 每个表/索引对应 `base/<dboid>/<relfilenode>` 一个（或分段）文件 |
| 段（segment） | 单文件默认 1GB，超过则切成 `<relfilenode>.1`、`.2`… |
| 页面（page/block） | **8KB**（编译期定死，不可改） |
| 元组（tuple/行） | 行版本，MVCC 的基本单位，由 `ctid = (block, offset)` 定位 |

### 2.4 MVCC：理解 PG 的第一把钥匙

PG 的 MVCC 是**追加式（append-only）**的：

```sql
UPDATE orders SET status = 'paid' WHERE id = 1;
```

实际发生的是：

1. 在页面上**写入一个新版本的行**（新 `xmin` = 当前事务号，旧行的 `xmax` = 当前事务号）；
2. 旧版本不删除，成为**死元组（dead tuple）**，直到 VACUUM 回收；
3. 索引项通常**也要新增一条**指向新版本（HOT 更新除外，见第 9 章）。

**由此推导出 PG 的三大特征：**

| 特征 | 后果 |
|---|---|
| 更新不原地改，而是写新行 | 频繁更新的表会**膨胀**，必须 VACUUM |
| 每行有 `xmin/xmax` | 事务号是 32 位循环使用，**必须 freeze**，否则事务号回卷（第 21 章） |
| 索引指向旧版本 | 需要 VACUUM 清理索引中的死项；`index-only scan` 还依赖 **visibility map** |

> 对比：MySQL InnoDB 是"原地更新 + undo log 回滚"，Oracle 是"undo 段"，膨胀问题都比 PG 轻。**PG 把膨胀治理交给了 VACUUM，这是 PG DBA 最核心的技能。**

### 2.5 一条 SELECT 的生命周期

```
客户端发送 SQL
   ↓
postmaster accept → fork backend
   ↓
Parser（词法/语法分析）→ 语法树
   ↓
Analyzer（语义分析）→ 查询树（Query）
   ↓
Rewriter（规则/视图展开）
   ↓
Planner/Optimizer（CBO：生成计划、算代价）
   ↓
Executor（拉取式模型：ExecProcNode 逐行取）
   ↓
Buffer Manager（读 shared_buffers，未命中读磁盘）
   ↓
返回结果（libpq 协议 RowDescription + DataRow）
```

**执行器的"拉取模型"**：上层节点向上层要一行（`ExecProcNode`），所以 `LIMIT` 可以提前终止整个计划——这一点理解透了，很多"为什么加 LIMIT 就快"的问题就明白了。

> 计划缓存：PG 对 **prepared statement** 会缓存计划，前 5 次用自定义计划（custom plan），之后可能切到通用计划（generic plan）。如果通用计划选错了，可能出现"绑定变量后变慢"。解决办法见第 23 章。

### 2.6 与 MySQL/Oracle 的架构对照

| 维度 | PostgreSQL | MySQL (InnoDB) | Oracle |
|---|---|---|---|
| 进程/线程 | **多进程** | 单进程多线程 | 多进程 |
| 连接成本 | 高（fork + 进程内存） | 低（线程） | 中 |
| 表组织 | 堆表（无序） | **聚簇索引**（主键即表） | 堆表 |
| MVCC | 追加新行（旧行留原地） | undo log + 回滚段 | undo 段 |
| 清理机制 | **VACUUM**（必需） | purge 线程（自动） | SMON（自动） |
| 缓存 | shared_buffers + OS page cache | buffer pool（自己管） | buffer cache（自己管） |
| 事务号 | 32 位 xid，需 freeze | 无（用 trx id + undo） | SCN |
| 日志 | WAL（物理） | redo（物理）+ binlog（逻辑） | redo + archivelog |
| 默认隔离级别 | **Read Committed** | Repeatable Read | Read Committed |
| 跨库查询 | ❌ | ✅ | ❌ |

---

## 3. 数据类型

### 3.1 数值类型

| 类型 | 存储 | 范围 | 说明 |
|---|---|---|---|
| `smallint` | 2 字节 | -32768 ~ 32767 | |
| `integer` / `int` | 4 字节 | ±21 亿 | 最常用 |
| `bigint` | 8 字节 | ±9.2×10^18 | 主键推荐 |
| `numeric(p,s)` / `decimal` | 变长 | 任意精度 | **金额必用**，精确 |
| `real` | 4 字节 | 6 位有效数字 | 浮点，有误差 |
| `double precision` | 8 字节 | 15 位有效数字 | 浮点 |
| `serial` / `bigserial` | 4/8 字节 | 自增（隐式创建序列） | **旧写法**，见下 |
| `smallserial` | 2 字节 | | |

```sql
-- 金额：numeric 是精确十进制，insert 0.1 + 0.2 = 0.3
CREATE TABLE account (
  id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- 推荐：SQL 标准写法
  balance numeric(18,2) NOT NULL DEFAULT 0 CHECK (balance >= 0)
);
```

**`serial` vs `IDENTITY`：**

| 写法 | 说明 |
|---|---|
| `id serial` | 隐式创建序列 + `DEFAULT nextval(...)` + `NOT NULL`；**序列权限问题多、不是 SQL 标准** |
| `id int GENERATED ALWAYS AS IDENTITY` | SQL 标准（PG 10+），推荐；`ALWAYS` 禁止手动插入，`BY DEFAULT` 允许 |
| `id bigint GENERATED BY DEFAULT AS IDENTITY` | 迁移场景常用（允许带 ID 导入） |

> ⚠️ **`serial` 的经典坑**：用 `COPY` 或 `INSERT ... OVERRIDING SYSTEM VALUE` 导入带 ID 的数据后，序列没跟着涨，下次插入主键冲突。修：
> ```sql
> SELECT setval(pg_get_serial_sequence('orders','id'), (SELECT max(id) FROM orders));
> ```

### 3.2 字符类型

| 类型 | 说明 |
|---|---|
| `char(n)` / `character(n)` | 定长，不足补空格（**查询时补，存储时补，比较时忽略**，容易踩坑） |
| `varchar(n)` / `character varying(n)` | 变长，超长报错 |
| `varchar` / `text` | **变长无上限，性能完全相同**（PG 的 varchar 和 text 底层一样） |
| `citext` | 大小写不敏感（需 `CREATE EXTENSION citext`） |
| `name` | 系统内部用的 64 字节标识符 |

> **实践建议：字符串一律用 `text`**（或 `varchar` 不指定长度），需要长度约束时用 `CHECK (length(x) <= n)`。PG 里 `varchar(n)` 和 `text` 没有任何性能差异，加长度上限反而会触发截断报错。

### 3.3 日期时间类型

| 类型 | 存储 | 说明 |
|---|---|---|
| `date` | 4 字节 | 日期，无时间 |
| `time` / `time with time zone` | 8/12 字节 | 时分秒（**含时区的 time 基本不要用**） |
| `timestamp` | 8 字节 | 日期+时间，**不带时区**（存"墙上时间"） |
| `timestamptz` / `timestamp with time zone` | 8 字节 | **存 UTC，按会话时区显示**（推荐！） |
| `interval` | 16 字节 | 时间间隔 |

```sql
SET timezone = 'Asia/Shanghai';

SELECT now();                          -- 2025-06-01 10:00:00+08
SELECT current_timestamp;              -- 同上（事务开始时间）
SELECT clock_timestamp();              -- 语句执行的真实时刻（会变）
SELECT now() - interval '7 days';      -- 时间运算
SELECT date_trunc('month', now());     -- 月初
SELECT age(now(), '2020-01-01');       -- interval 形式
SELECT extract(year FROM now());
SELECT to_char(now(), 'YYYY-MM-DD HH24:MI:SS');
```

> 🔥 **`timestamp` vs `timestamptz` 是 PG 最容易犯错的地方**：
> - `timestamptz` 并不是"存储时区"，而是"输入时按会话时区转 UTC 存，输出时转回会话时区"。
> - 业务时间（创建时间、支付时间）**一律用 `timestamptz`**；只有"生日""营业日"这种纯日历概念才用 `date`。
> - 从 MySQL 迁过来时，MySQL 的 `DATETIME` 语义对应 PG 的 `timestamp`，`TIMESTAMP` 语义对应 `timestamptz`——但如果原库依赖"按会话时区自动转换"，要迁成 `timestamptz`。

### 3.4 布尔、枚举、UUID

```sql
-- 布尔：真正的 boolean 类型（MySQL 只有 tinyint(1)）
CREATE TABLE task (id bigint PRIMARY KEY, done boolean NOT NULL DEFAULT false);
SELECT * FROM task WHERE done;            -- 不需要 = true
SELECT * FROM task WHERE NOT done;

-- 枚举（带顺序，可比较）
CREATE TYPE order_status AS ENUM ('created','paid','shipped','closed');
CREATE TABLE orders (id bigint PRIMARY KEY, status order_status NOT NULL DEFAULT 'created');
-- 加值：ALTER TYPE order_status ADD VALUE 'refunded';   注意：加值在事务中有限制（12+ 允许，但不能在同事务使用）
SELECT enum_range(NULL::order_status);

-- UUID
SELECT gen_random_uuid();                  -- PG 13+ 内置，无需扩展
SELECT uuidv7();                            -- PG 18+（时间有序，索引友好）
CREATE TABLE t (id uuid PRIMARY KEY DEFAULT gen_random_uuid());
```

### 3.5 数组

```sql
CREATE TABLE article (
  id    bigint PRIMARY KEY,
  tags  text[],
  scores int[]
);

INSERT INTO article VALUES
  (1, ARRAY['pg','db'], '{90,85,88}'),
  (2, '{sql,index}', NULL);

SELECT * FROM article WHERE tags @> ARRAY['pg'];     -- 包含
SELECT * FROM article WHERE tags && ARRAY['db','oracle'];  -- 有交集
SELECT unnest(tags) FROM article;                     -- 展开成行
SELECT array_agg(t ORDER BY t) FROM unnest(ARRAY['b','a']) t;

-- 二维数组
SELECT ARRAY[[1,2],[3,4]];
```

**数组适合的场景**：标签、多值属性、小规模集合。**不适合**：需要频繁更新单个元素、需要对元素建索引（用 GIN 可以，但要注意膨胀）。

### 3.6 JSON 与 JSONB

| 类型 | 存储 | 特点 |
|---|---|---|
| `json` | 文本原样保存 | 保留空格/键序/重复键，写入快，查询慢（每次解析） |
| `jsonb` | 二进制解析后 | **去重键、无空白、可建 GIN 索引**，查询快，写入稍慢 |

> **结论：除非要保留原始格式，一律用 `jsonb`。**

```sql
CREATE TABLE event (
  id      bigserial PRIMARY KEY,
  payload jsonb NOT NULL,
  created_at timestamptz DEFAULT now()
);

INSERT INTO event (payload) VALUES
  ('{"user":1,"action":"login","ip":"10.0.0.1","tags":["a","b"]}');

-- 取值
SELECT payload -> 'user'            FROM event;   -- jsonb
SELECT payload ->> 'user'           FROM event;   -- text
SELECT payload #>> '{tags,0}'       FROM event;   -- 路径取 text
SELECT payload -> 'tags' -> 0      FROM event;

-- 判断与筛选
SELECT * FROM event WHERE payload @> '{"action":"login"}';
SELECT * FROM event WHERE payload ? 'ip';                      -- 键存在
SELECT * FROM event WHERE payload ->> 'action' = 'login';

-- 修改
SELECT jsonb_set(payload, '{user}', '2');
UPDATE event SET payload = payload || '{"verified":true}' WHERE id = 1;
UPDATE event SET payload = payload - 'ip' WHERE id = 1;

-- 展开
SELECT id, key, value FROM event, jsonb_each_text(payload);

-- 聚合
SELECT jsonb_agg(payload) FROM event;
SELECT jsonb_object_agg(id, payload) FROM event;

-- 索引（GIN 是 jsonb 的主力）
CREATE INDEX idx_event_payload ON event USING gin (payload jsonb_path_ops);
-- 或只为某个键建表达式索引
CREATE INDEX idx_event_action ON event ((payload ->> 'action'));
```

**PG 17+ 的 `json_table()`** 可以把 JSON 摊平成关系表（类似 Oracle 的 `JSON_TABLE`）：

```sql
SELECT * FROM json_table(
  '[{"id":1,"name":"a"},{"id":2,"name":"b"}]', '$[*]'
  COLUMNS (id int PATH '$.id', name text PATH '$.name')
) AS t;
```

### 3.7 范围类型与排除约束

```sql
-- 范围类型：int4range / int8range / numrange / tsrange / tstzrange / daterange
SELECT '[2025-01-01, 2025-02-01)'::daterange;
SELECT daterange('2025-01-01','2025-02-01','[)') @> '2025-01-15'::date;  -- true

-- 典型用途：会议室预订不能重叠
CREATE TABLE booking (
  id     bigserial PRIMARY KEY,
  room   int NOT NULL,
  period tstzrange NOT NULL,
  EXCLUDE USING gist (room WITH =, period WITH &&)   -- 同房间时间段不能重叠
);

INSERT INTO booking (room, period) VALUES
  (1, '[2025-06-01 09:00, 2025-06-01 10:00)');
-- 再插重叠的会报错：conflicting key value violates exclusion constraint

-- 范围操作符
SELECT upper_inf(period), lower(period), upper(period) FROM booking;
```

> **`EXCLUDE` 约束是 PG 独有的杀手锏**，MySQL/Oracle 都没有。凡是"同一维度下时间段/区间不能重叠"的需求（排班、预订、费率有效期），一条约束搞定，不用写应用层校验。

### 3.8 其他类型

| 类型 | 用途 | 示例 |
|---|---|---|
| `bytea` | 二进制 | `'\xDEADBEEF'::bytea` |
| `bit(n)` / `bit varying(n)` | 位串 | `B'1010'` |
| `inet` / `cidr` / `macaddr` | 网络地址 | `'192.168.1.0/24'::cidr` |
| `point` / `line` / `polygon` / `circle` | 几何（内置，简单） | 复杂 GIS 用 PostGIS |
| `tsvector` / `tsquery` | 全文检索 | `to_tsvector('simple','hello world')` |
| `xml` | XML | `xmlparse(document '<a/>')` |
| 复合类型 | 自定义结构 | `CREATE TYPE addr AS (city text, zip text)` |
| 域（DOMAIN） | 带约束的类型 | `CREATE DOMAIN positive_int AS int CHECK (VALUE > 0)` |

```sql
-- 域：一次定义，多处复用
CREATE DOMAIN email AS text CHECK (VALUE ~ '^[^@]+@[^@]+\.[^@]+$');
CREATE TABLE users (id bigint PRIMARY KEY, mail email NOT NULL);

-- 复合类型
CREATE TYPE addr AS (city text, zip text);
CREATE TABLE person (id bigint PRIMARY KEY, home addr);
SELECT (home).city FROM person;
```

### 3.9 类型转换

```sql
SELECT '123'::int;
SELECT CAST('123' AS int);
SELECT 1::text || 'abc';
SELECT '2025-01-01'::date;

-- 隐式转换规则：PG 比 MySQL 严格得多
SELECT 1 = '1';          -- 可以（字符串字面量被推断为 int）
SELECT 1 = 'abc';        -- 报错：invalid input syntax for type integer
SELECT '1' = 1;          -- 同上
```

> ⚠️ **PG 不做 MySQL 那种"能转就转"的隐式转换**。`WHERE varchar_col = 123` 会报错（不是全表扫描，是直接报错），必须先显式转换。好处是少了很多隐式转换导致的索引失效，坏处是从 MySQL 迁过来要改 SQL。

---

## 4. DDL 与约束

### 4.1 数据库与 schema

```sql
-- 建库（模板、编码、排序规则、连接限制）
CREATE DATABASE shop
  WITH OWNER = app_owner
       ENCODING = 'UTF8'
       LC_COLLATE = 'zh_CN.UTF-8'      -- 或 'C' / 'C.UTF-8'（性能更好，排序按字节）
       LC_CTYPE = 'zh_CN.UTF-8'
       TEMPLATE = template0
       CONNECTION LIMIT = 200;

-- 修改（16+ 可以改 collation 版本）
ALTER DATABASE shop SET timezone = 'Asia/Shanghai';
ALTER DATABASE shop SET statement_timeout = '30s';

-- schema
CREATE SCHEMA app AUTHORIZATION app_owner;
GRANT USAGE ON SCHEMA app TO app_user;
```

**`search_path`：** 决定不加 schema 前缀时去哪里找对象。

```sql
SHOW search_path;                        -- "$user", public
SET search_path = app, public;
ALTER ROLE app_user SET search_path = app, public;
```

> 🔥 **`search_path` 安全问题**：如果应用账号的 `search_path` 把可写 schema 放在前面，攻击者可以在里面建同名函数/表来劫持调用（CVE 常见成因）。**数据库账号一律设置 `search_path` 只包含受控 schema**，并给 `public` 收回 CREATE 权限（PG 15 已默认收回）。

### 4.2 建表

```sql
CREATE TABLE app.orders (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  order_no     varchar(32)   NOT NULL UNIQUE,
  customer_id  bigint        NOT NULL REFERENCES app.customer(id) ON DELETE RESTRICT,
  amount       numeric(18,2) NOT NULL CHECK (amount >= 0),
  status       app.order_status NOT NULL DEFAULT 'created',
  items        jsonb         NOT NULL DEFAULT '[]'::jsonb,
  remark       text,
  created_at   timestamptz   NOT NULL DEFAULT now(),
  updated_at   timestamptz   NOT NULL DEFAULT now(),
  period       tstzrange,                                    -- 有效期
  CONSTRAINT chk_updated CHECK (updated_at >= created_at),
  CONSTRAINT uq_no UNIQUE (order_no),
  CONSTRAINT ex_period EXCLUDE USING gist (customer_id WITH =, period WITH &&)
)
WITH (fillfactor = 90, autovacuum_vacuum_scale_factor = 0.05);

COMMENT ON TABLE app.orders IS '订单主表';
COMMENT ON COLUMN app.orders.amount IS '订单金额，单位元';
```

### 4.3 常用表选项

| 选项 | 说明 | 常用值 |
|---|---|---|
| `fillfactor` | 页预留空间，留给 HOT 更新 | 高频更新表 70–90，默认 100 |
| `autovacuum_*` | 表级覆盖 autovacuum 参数 | 大表 `scale_factor=0.01` |
| `parallel_workers` | 表级并行度 | 大表 2–4 |
| `toast_tuple_target` | 触发行外存储的阈值 | 一般不动 |
| `storage`（列级） | `PLAIN/MAIN/EXTERNAL/EXTENDED` | 大文本 `EXTERNAL` 可避免压缩开销 |

```sql
ALTER TABLE app.orders SET (autovacuum_vacuum_scale_factor = 0.01,
                            autovacuum_vacuum_threshold = 1000);
ALTER TABLE app.orders ALTER COLUMN remark SET STORAGE EXTERNAL;
```

### 4.4 约束类型全表

| 约束 | 语法 | 说明 |
|---|---|---|
| 主键 | `PRIMARY KEY` | 隐含 `NOT NULL` + 唯一索引；**一个表只能一个** |
| 唯一 | `UNIQUE` | 允许 NULL（多个 NULL 不冲突）；PG 15+ 支持 `NULLS NOT DISTINCT` |
| 外键 | `REFERENCES t(c) ON DELETE CASCADE/SET NULL/RESTRICT/NO ACTION` | 必须给被引用列建唯一约束/索引 |
| 检查 | `CHECK (expr)` | 只允许不可变表达式（不能 `now()`） |
| 非空 | `NOT NULL` | PG 18 起可作为可命名约束挂在 catalog 里 |
| 排除 | `EXCLUDE USING gist (...)` | 区间/数组重叠禁止 |
| 延迟 | `DEFERRABLE INITIALLY DEFERRED` | 只在事务提交时检查（外键/唯一） |

```sql
-- 可延迟约束：批量导入/循环引用时非常有用
CREATE TABLE dept (id int PRIMARY KEY, mgr_id int REFERENCES emp(id) DEFERRABLE INITIALLY DEFERRED);
```

### 4.5 修改表结构

```sql
ALTER TABLE app.orders ADD COLUMN source varchar(20);
ALTER TABLE app.orders ADD COLUMN source2 varchar(20) DEFAULT 'web' NOT NULL;  -- 11+ 秒级完成
ALTER TABLE app.orders DROP COLUMN source;
ALTER TABLE app.orders ALTER COLUMN remark TYPE text;
ALTER TABLE app.orders ALTER COLUMN amount SET DEFAULT 0;
ALTER TABLE app.orders RENAME COLUMN source2 TO channel;
ALTER TABLE app.orders RENAME TO orders_v2;

-- 加约束（会全表扫描验证，大表要小心）
ALTER TABLE app.orders ADD CONSTRAINT chk_amt CHECK (amount < 100000000);
-- 先加不验证的约束，再验证（减少锁时间，11+）
ALTER TABLE app.orders ADD CONSTRAINT chk_amt CHECK (amount < 100000000) NOT VALID;
ALTER TABLE app.orders VALIDATE CONSTRAINT chk_amt;    -- 只加 SHARE UPDATE EXCLUSIVE 锁

-- 删约束
ALTER TABLE app.orders DROP CONSTRAINT chk_amt;

-- 加索引（并发建索引，不阻塞写）
CREATE INDEX CONCURRENTLY idx_orders_customer ON app.orders(customer_id);
```

**DDL 锁表时长清单（运维重点）：**

| 操作 | 锁级别 | 是否会阻塞读写 | 备注 |
|---|---|---|---|
| `ADD COLUMN`（无默认/常量默认） | ACCESS EXCLUSIVE（瞬时） | 短暂阻塞 | 11+ 常量默认不重写表 |
| `ADD COLUMN ... DEFAULT now()` | ACCESS EXCLUSIVE + 重写 | **长时间阻塞** | 变默认值会重写整表 |
| `ALTER COLUMN TYPE` | ACCESS EXCLUSIVE + 重写 | 长时间阻塞 | int→bigint 也会重写（10+ 部分可免） |
| `ADD CONSTRAINT ... NOT VALID` | ACCESS EXCLUSIVE（瞬时） | 短暂 | 推荐 |
| `VALIDATE CONSTRAINT` | SHARE UPDATE EXCLUSIVE | 不阻塞 DML | 推荐 |
| `CREATE INDEX` | SHARE（阻塞写） | 阻塞写 | 用 `CONCURRENTLY` |
| `CREATE INDEX CONCURRENTLY` | SHARE UPDATE EXCLUSIVE | 不阻塞 | 耗时更长，失败会留 invalid 索引 |
| `VACUUM`（普通） | SHARE UPDATE EXCLUSIVE | 不阻塞 | |
| `VACUUM FULL` | ACCESS EXCLUSIVE | **全表阻塞** | 用 pg_repack 替代 |
| `TRUNCATE` | ACCESS EXCLUSIVE | 阻塞 | |

> 🔥 **生产 DDL 铁律**：先 `SET lock_timeout = '3s'`，再执行；拿不到锁就失败重试，**绝不能排在一个长事务后面把整张表卡死**。

### 4.6 表空间

```sql
CREATE TABLESPACE fast_ssd LOCATION '/data/pg_fast';
CREATE TABLE big_log (id bigserial, msg text) TABLESPACE fast_ssd;
ALTER TABLE big_log SET TABLESPACE archive_hdd;
CREATE INDEX idx_msg ON big_log(msg) TABLESPACE fast_ssd;

SELECT spcname, pg_tablespace_location(oid) FROM pg_tablespace;
```

**用途：** 冷热分离（热表放 SSD，历史表放 HDD）、把索引和表分到不同磁盘、把 WAL 分到独立盘。

### 4.7 继承（了解即可）

```sql
CREATE TABLE city (id bigint, name text);
CREATE TABLE capital (state text) INHERITS (city);
-- 查询父表会默认包含子表（除非 ONLY）
SELECT * FROM ONLY city;
```

> **继承已被声明式分区取代**（第 15 章）。新项目不要再用继承做分区，它没有分区裁剪优化、约束不继承、维护麻烦。

---

## 5. DML 与数据操作

### 5.1 INSERT

```sql
-- 基本
INSERT INTO app.orders (order_no, customer_id, amount) VALUES ('A001', 1, 99.00);

-- 多行（PG 支持一条语句多行，推荐批量）
INSERT INTO app.orders (order_no, customer_id, amount) VALUES
  ('A002', 1, 10), ('A003', 2, 20), ('A004', 3, 30);

-- 从查询插入
INSERT INTO orders_archive SELECT * FROM app.orders WHERE created_at < '2024-01-01';

-- RETURNING：拿回插入的值（自增 ID、默认值）
INSERT INTO app.orders (order_no, customer_id, amount)
VALUES ('A005', 1, 50)
RETURNING id, created_at;

-- ON CONFLICT（upsert）
INSERT INTO app.orders (order_no, customer_id, amount)
VALUES ('A001', 1, 120)
ON CONFLICT (order_no) DO UPDATE
  SET amount = EXCLUDED.amount, updated_at = now();

ON CONFLICT DO NOTHING;                      -- 忽略冲突

-- OVERRIDING SYSTEM VALUE：对 GENERATED ALWAYS 列强制写入
INSERT INTO app.orders (id, order_no, customer_id, amount)
OVERRIDING SYSTEM VALUE VALUES (100, 'A100', 1, 1);

-- 默认值
INSERT INTO t DEFAULT VALUES;
INSERT INTO t (a) VALUES (DEFAULT);
```

> **upsert 注意**：`ON CONFLICT` 的目标必须有唯一索引/约束；并发下的 upsert 可能报 `could not serialize access due to concurrent update`（在 RR/Serializable 下），重试即可。

### 5.2 UPDATE / DELETE

```sql
UPDATE app.orders SET status = 'paid', updated_at = now() WHERE order_no = 'A001';

-- UPDATE ... FROM（关联更新，MySQL 里是 UPDATE ... JOIN）
UPDATE app.orders o
SET amount = o.amount * 0.9
FROM app.customer c
WHERE o.customer_id = c.id AND c.vip = true;

-- UPDATE 带 RETURNING
UPDATE app.orders SET status = 'shipped'
WHERE id IN (1,2,3)
RETURNING id, status;

-- DELETE
DELETE FROM app.orders WHERE created_at < '2024-01-01';

-- DELETE ... USING（关联删除）
DELETE FROM app.orders o
USING app.customer c
WHERE o.customer_id = c.id AND c.status = 'deleted';

-- DELETE 带 RETURNING（做归档的经典用法）
WITH moved AS (
  DELETE FROM app.orders WHERE created_at < '2024-01-01' RETURNING *
)
INSERT INTO orders_archive SELECT * FROM moved;
```

### 5.3 MERGE（PG 15+）

```sql
MERGE INTO app.orders AS t
USING staging.orders_new AS s ON t.order_no = s.order_no
WHEN MATCHED AND s.amount <> t.amount THEN
  UPDATE SET amount = s.amount, updated_at = now()
WHEN MATCHED THEN
  DELETE
WHEN NOT MATCHED THEN
  INSERT (order_no, customer_id, amount) VALUES (s.order_no, s.customer_id, s.amount);

-- PG 17+ 支持 RETURNING
MERGE INTO ... RETURNING merge_action(), t.*;
```

### 5.4 数据加载：COPY

`COPY` 是 PG 里**最快的批量加载方式**，比 `INSERT` 快一个数量级。

```sql
-- 服务端 COPY（需要超级用户或 pg_read_server_files 角色，文件在服务器上）
COPY app.orders (order_no, customer_id, amount) FROM '/tmp/orders.csv'
  WITH (FORMAT csv, HEADER true, DELIMITER ',', NULL '');

COPY app.orders TO '/tmp/orders_out.csv' WITH (FORMAT csv, HEADER true);

-- 客户端 COPY（psql 元命令 \copy，走客户端文件，权限要求低）
\copy app.orders FROM 'orders.csv' WITH (FORMAT csv, HEADER true)

-- 二进制格式（最快，但不可跨版本读）
COPY t TO '/tmp/t.bin' WITH (FORMAT binary);
```

**提速技巧：**

| 技巧 | 效果 |
|---|---|
| 导入前 `ALTER TABLE t SET (autovacuum_enabled = false)` | 避免导入时 autovacuum 抢 I/O |
| 导入前删索引/约束，导完重建 | 大批量时快 5–10 倍 |
| 导入时 `SET synchronous_commit = off` | 少等 WAL 落盘 |
| `COPY FREEZE`（表在**同一事务**内创建/TRUNCATE 时可用） | 导入的数据直接标记为 frozen，免一次 VACUUM |
| 用 `FORMAT binary` 或 `csv` 而不是 `text` | 解析更快 |
| 多进程分段导入（每个进程一个文件/分区） | 并行 |

```sql
BEGIN;
CREATE TABLE t_new (LIKE t INCLUDING ALL);
COPY t_new FROM '/tmp/t.csv' WITH (FORMAT csv, FREEZE);
COMMIT;
```

### 5.5 DML 性能与陷阱

| 陷阱 | 现象 | 对策 |
|---|---|---|
| 无索引 UPDATE/DELETE | 全表扫描 + 大量行锁 | 确保 WHERE 走索引；分批处理 |
| 大事务 | WAL 暴涨、复制延迟、锁持有久、膨胀大 | 分批提交（每批 1k–1w 行） |
| 频繁小事务 | WAL fsync 成为瓶颈 | 用 `synchronous_commit = off`（可容忍丢少量）或批量提交 |
| 更新同一行 | HOT 更新失效、膨胀快、锁竞争 | 拆表、减少热点行、`fillfactor` 调低 |
| `UPDATE` 全表 | 所有行都产生新版本 | 只更新变化行（`WHERE` 加条件） |
| 批量删除后不 VACUUM | 表和索引膨胀 | 及时 `VACUUM`，或按分区 `DROP PARTITION` |

**分批删除模板：**

```sql
-- 一次删 1 万行，循环直到删完（避免长事务与锁膨胀）
DO $$
DECLARE n int;
BEGIN
  LOOP
    WITH del AS (
      DELETE FROM big_log WHERE id IN (
        SELECT id FROM big_log WHERE created_at < '2024-01-01' LIMIT 10000
      ) RETURNING 1
    )
    SELECT count(*) INTO n FROM del;
    EXIT WHEN n = 0;
    COMMIT;
    PERFORM pg_sleep(0.1);
  END LOOP;
END $$;
```

---

## 6. 查询

### 6.1 SELECT 的逻辑执行顺序

```
FROM → JOIN → WHERE → GROUP BY → HAVING → 窗口函数 → SELECT → DISTINCT → ORDER BY → LIMIT/OFFSET
```

> 记住这个顺序能解释很多问题：`WHERE` 里不能用 `SELECT` 的别名（因为还没算），`ORDER BY` 可以（用了别名），`HAVING` 在分组后（可以用聚合），窗口函数在 `HAVING` 之后 `ORDER BY` 之前。

### 6.2 JOIN

```sql
-- INNER
SELECT o.id, c.name FROM app.orders o JOIN app.customer c ON c.id = o.customer_id;

-- LEFT / RIGHT / FULL
SELECT * FROM a LEFT JOIN b ON a.id = b.a_id;
SELECT * FROM a FULL JOIN b ON a.id = b.a_id;

-- CROSS JOIN
SELECT * FROM a CROSS JOIN b;

-- USING（简化同名列）
SELECT * FROM a JOIN b USING (id);

-- NATURAL JOIN（不推荐，隐式按同名列表连接，容易出错）
```

**LATERAL：** 允许右侧子查询引用左侧的列（类似 Oracle 的 `CROSS APPLY`）。

```sql
-- 每个客户取最近 3 个订单
SELECT c.id, c.name, o.order_no, o.amount
FROM app.customer c
CROSS JOIN LATERAL (
  SELECT order_no, amount
  FROM app.orders
  WHERE customer_id = c.id
  ORDER BY created_at DESC
  LIMIT 3
) o;

-- LEFT JOIN LATERAL ... ON true：即使右侧没数据也保留左行
```

### 6.3 聚合与分组

```sql
SELECT customer_id, count(*), sum(amount), avg(amount), min(created_at), max(created_at)
FROM app.orders
GROUP BY customer_id
HAVING sum(amount) > 1000
ORDER BY sum(amount) DESC;

-- 聚合的 FILTER（比 CASE WHEN 更清晰）
SELECT
  count(*)                                    AS total,
  count(*) FILTER (WHERE status = 'paid')     AS paid,
  count(*) FILTER (WHERE status = 'created')  AS created,
  sum(amount) FILTER (WHERE status = 'paid')  AS paid_amount
FROM app.orders;

-- GROUPING SETS / ROLLUP / CUBE
SELECT customer_id, status, sum(amount)
FROM app.orders
GROUP BY GROUPING SETS ((customer_id), (status), ());

SELECT customer_id, sum(amount) FROM app.orders GROUP BY ROLLUP (customer_id);

-- GROUPING() 判断该列是否为小计行
SELECT customer_id, status, sum(amount), GROUPING(customer_id, status)
FROM app.orders GROUP BY ROLLUP (customer_id, status);

-- 字符串聚合：string_agg
SELECT customer_id, string_agg(order_no, ',' ORDER BY created_at) FROM app.orders GROUP BY 1;

-- 数组聚合
SELECT customer_id, array_agg(order_no) FROM app.orders GROUP BY 1;

-- 布尔聚合
SELECT bool_and(paid), bool_or(shipped) FROM app.orders;

-- 统计聚合（PG 独有，很实用）
SELECT stddev(amount), variance(amount), percentile_cont(0.5) WITHIN GROUP (ORDER BY amount),
       percentile_disc(0.95) WITHIN GROUP (ORDER BY amount), mode() WITHIN GROUP (ORDER BY status)
FROM app.orders;
```

### 6.4 窗口函数

```sql
SELECT
  order_no, customer_id, amount, created_at,
  row_number()   OVER (PARTITION BY customer_id ORDER BY created_at DESC) AS rn,
  rank()         OVER (PARTITION BY customer_id ORDER BY amount DESC)     AS rk,
  dense_rank()   OVER (ORDER BY amount DESC)                              AS drk,
  ntile(4)       OVER (ORDER BY amount)                                   AS quartile,
  lag(amount, 1) OVER (PARTITION BY customer_id ORDER BY created_at)      AS prev_amount,
  lead(amount,1) OVER (PARTITION BY customer_id ORDER BY created_at)      AS next_amount,
  first_value(order_no) OVER (PARTITION BY customer_id ORDER BY created_at) AS first_order,
  last_value(order_no)  OVER (PARTITION BY customer_id ORDER BY created_at
                              ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_order,
  nth_value(amount, 2)  OVER (PARTITION BY customer_id ORDER BY created_at
                              ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS second_amount,
  sum(amount) OVER (PARTITION BY customer_id ORDER BY created_at
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
  avg(amount) OVER (PARTITION BY customer_id) AS customer_avg,
  count(*) OVER () AS total_rows
FROM app.orders;
```

**常用窗口帧：**

| 帧 | 含义 |
|---|---|
| `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | 累计到当前行（累计和） |
| `ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING` | 滑动窗口（移动平均） |
| `RANGE BETWEEN INTERVAL '7 days' PRECEDING AND CURRENT ROW` | 按时间滑动 |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` | 全分区（`last_value` 必须这样写才对） |

**经典用法：**

```sql
-- 分组取 Top N
WITH ranked AS (
  SELECT *, row_number() OVER (PARTITION BY customer_id ORDER BY amount DESC) rn
  FROM app.orders
)
SELECT * FROM ranked WHERE rn <= 3;

-- 去重（保留每个 customer 最新一条）
SELECT DISTINCT ON (customer_id) *
FROM app.orders
ORDER BY customer_id, created_at DESC;
```

> **`DISTINCT ON` 是 PG 独有语法**，比 `row_number()` 子查询更简洁，但必须配合 `ORDER BY` 且 `ORDER BY` 第一列 = `DISTINCT ON` 的列。

### 6.5 分页

```sql
-- 传统 OFFSET 分页（深翻页慢：要扫过前面所有行）
SELECT * FROM app.orders ORDER BY id LIMIT 20 OFFSET 100000;

-- 游标/keyset 分页（推荐，恒定速度）
SELECT * FROM app.orders WHERE id > 100000 ORDER BY id LIMIT 20;

-- 也可用 created_at + id 复合游标
SELECT * FROM app.orders
WHERE (created_at, id) > ('2025-01-01 10:00:00+08', 1000)
ORDER BY created_at, id LIMIT 20;

-- 窗口函数分页（需要总数时）
SELECT *, count(*) OVER () AS total FROM app.orders ORDER BY id LIMIT 20 OFFSET 40;
```

> 🔥 **深翻页是 PG（和所有库）的经典性能坑**：`OFFSET 1000000` 要扫过并丢弃 100 万行。**接口分页一律改成 keyset（游标）分页**，前端传 `last_id` 而不是 `page`。

### 6.6 子查询与 CTE

```sql
-- 标量子查询
SELECT id, (SELECT count(*) FROM app.orders o WHERE o.customer_id = c.id) AS cnt
FROM app.customer c;

-- IN / EXISTS / NOT EXISTS
SELECT * FROM app.customer c
WHERE EXISTS (SELECT 1 FROM app.orders o WHERE o.customer_id = c.id);

-- ⚠️ NOT IN 遇到 NULL 会返回空集
SELECT * FROM c WHERE id NOT IN (SELECT customer_id FROM orders);  -- customer_id 有 NULL 时全空
-- 改：
SELECT * FROM c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);

-- CTE（WITH）——可读性更好，PG 12+ 会自动内联（非递归、无副作用时）
WITH vip AS (
  SELECT id FROM app.customer WHERE vip
)
SELECT o.* FROM app.orders o JOIN vip v ON v.id = o.customer_id;

-- 强制物化（避免重复计算）
WITH x AS MATERIALIZED (SELECT ... ) SELECT ...;
-- 强制内联
WITH x AS NOT MATERIALIZED (SELECT ...) SELECT ...;

-- 递归 CTE（树形/图遍历）
WITH RECURSIVE tree AS (
  SELECT id, parent_id, name, 1 AS depth, name::text AS path
  FROM category WHERE parent_id IS NULL
  UNION ALL
  SELECT c.id, c.parent_id, c.name, t.depth + 1, t.path || ' > ' || c.name
  FROM category c JOIN tree t ON c.parent_id = t.id
  WHERE t.depth < 10                       -- 防止环
)
SELECT * FROM tree ORDER BY path;

-- 数据修改型 CTE（一条语句完成"删了再插到归档表"）
WITH moved AS (
  DELETE FROM app.orders WHERE created_at < '2024-01-01' RETURNING *
)
INSERT INTO orders_archive SELECT * FROM moved;
```

### 6.7 集合运算

```sql
SELECT id FROM a UNION     SELECT id FROM b;   -- 去重
SELECT id FROM a UNION ALL SELECT id FROM b;   -- 不去重（快）
SELECT id FROM a INTERSECT SELECT id FROM b;
SELECT id FROM a EXCEPT SELECT id FROM b;      -- 差集（Oracle 是 MINUS）
```

### 6.8 行比较与技巧

```sql
-- 行构造器比较（配合 keyset 分页、多列过滤）
SELECT * FROM t WHERE (a, b) > (1, 2);
SELECT * FROM t WHERE (a, b) IN ((1,2),(3,4));

-- 生成序列（不依赖表）
SELECT generate_series(1, 10);
SELECT generate_series('2025-01-01'::date, '2025-12-01'::date, '1 month');

-- 展开数组
SELECT unnest(ARRAY['a','b','c']);
SELECT t.id, x FROM t, unnest(t.tags) x;

-- 生成日期维度表（报表常用）
SELECT d::date AS day FROM generate_series('2025-01-01'::date,'2025-12-31'::date,'1 day') d;

-- 表函数
SELECT * FROM jsonb_to_recordset('[{"a":1},{"a":2}]') AS x(a int);
```

---

## 7. 内置函数与操作符

### 7.1 字符串

| 函数 | 说明 | 示例 |
|---|---|---|
| `length(s)` | 字符数 | `length('你好')` → 2 |
| `octet_length(s)` | 字节数 | `octet_length('你好')` → 6 |
| `char_length(s)` | 同 length | |
| `upper/lower/initcap` | 大小写 | |
| `substring(s, start, len)` / `substr` | 截取 | `substring('abcdef',2,3)` → 'bcd' |
| `left(s,n)` / `right(s,n)` | 左右截取 | |
| `trim/ltrim/rtrim` | 去空白 | `trim(both ' ' from s)` |
| `replace(s, from, to)` | 替换 | |
| `position(sub in s)` / `strpos(s,sub)` | 查找位置 | `strpos('abc','b')` → 2 |
| `concat(a,b,...)` / `a \|\| b` | 拼接（`\|\|` 遇 NULL 结果为 NULL） | |
| `concat_ws(sep, a,b)` | 带分隔拼接（跳过 NULL） | |
| `split_part(s, sep, n)` | 按分隔取第 n 段 | `split_part('a,b,c',',',2)` → 'b' |
| `string_to_array(s, sep)` | 拆成数组 | |
| `array_to_string(arr, sep)` | 数组拼字符串 | |
| `lpad/rpad(s, n, fill)` | 补齐 | `lpad('7',3,'0')` → '007' |
| `md5(s)` / `sha256(bytea)` | 哈希 | |
| `encode/decode` | base64/hex | |
| `format('%s-%s', a, b)` | 格式化 | |
| `quote_ident/quote_literal` | 安全转义（动态 SQL 必用） | |
| `regexp_replace(s, pat, rep, 'g')` | 正则替换 | |
| `regexp_matches(s, pat, 'g')` | 正则匹配（返回集合） | |
| `regexp_split_to_array/table` | 正则拆分 | |
| `similar to` | SQL 正则 | `s SIMILAR TO '%(a\|b)%'` |
| `~` / `~*` / `!~` | 正则匹配 / 忽略大小写 / 不匹配 | `s ~ '^A'` |

```sql
SELECT 'Hello' || ' ' || 'PG';           -- Hello PG
SELECT concat('a', NULL, 'b');           -- ab（concat 忽略 NULL）
SELECT 'a' || NULL;                      -- NULL
SELECT format('%s 有 %s 个订单', '张三', 5);
SELECT regexp_replace('2025-06-01', '-', '', 'g');  -- 20250601
SELECT regexp_matches('a1b2', '\d', 'g');
SELECT substring('2025-06-01' from '\d{4}');        -- 2025
```

### 7.2 数值

| 函数 | 说明 |
|---|---|
| `abs/ceil/ceiling/floor/round/trunc` | 取整 |
| `round(x, n)` | 四舍五入到 n 位 |
| `trunc(x, n)` | 截断（**PG 有 `trunc`，MySQL 是 `truncate`**） |
| `mod(a,b)` / `a % b` | 取余 |
| `power(a,b)` / `sqrt` / `cbrt` | 幂/根 |
| `exp/ln/log/log10` | 对数 |
| `random()` | 0–1 随机 |
| `width_bucket(x, low, high, count)` | 分桶（做直方图很方便） |

### 7.3 日期时间

| 函数 | 说明 |
|---|---|
| `now()` / `current_timestamp` / `transaction_timestamp()` | 事务开始时间 |
| `clock_timestamp()` | 当前真实时间 |
| `statement_timestamp()` | 语句开始时间 |
| `current_date` / `current_time` | 日期/时间 |
| `date_trunc('hour'\|'day'\|'week'\|'month'\|'year', ts)` | 截断 |
| `extract(field FROM ts)` / `date_part('field', ts)` | 取字段 |
| `age(ts1, ts2)` | 间隔 |
| `make_date/make_time/make_timestamp/make_interval` | 构造 |
| `to_char(ts, fmt)` | 格式化 |
| `to_date(s, fmt)` / `to_timestamp(s, fmt)` | 解析 |
| `+ interval '1 day'` | 运算 |
| `timezone('UTC', ts)` / `ts AT TIME ZONE 'UTC'` | 时区转换 |
| `justify_interval/justify_days/justify_hours` | 规整间隔 |

```sql
SELECT date_trunc('month', now());
SELECT now() - interval '30 days';
SELECT extract(dow FROM now());                    -- 0=周日
SELECT to_char(now(), 'YYYY-MM-DD HH24:MI:SS');
SELECT now() AT TIME ZONE 'UTC';
SELECT (now() AT TIME ZONE 'Asia/Shanghai')::date;
SELECT date_part('epoch', now());                  -- Unix 时间戳（秒）
SELECT to_timestamp(1717200000);                    -- 秒 → timestamptz
```

### 7.4 条件与空值

| 表达式 | 说明 |
|---|---|
| `CASE WHEN ... THEN ... ELSE ... END` | 标准 |
| `COALESCE(a,b,c)` | 第一个非 NULL |
| `NULLIF(a,b)` | 相等返回 NULL |
| `GREATEST/LEAST` | 最大最小（**注意 PG 里遇到 NULL 返回 NULL**） |
| `IS NULL` / `IS NOT NULL` | |
| `IS DISTINCT FROM` | NULL 安全比较（`1 IS DISTINCT FROM NULL` → true） |
| `a = ANY(array)` / `a != ALL(array)` | 数组比较 |
| `IS TRUE / IS FALSE / IS UNKNOWN` | 布尔三值 |

```sql
SELECT COALESCE(remark, '无') FROM app.orders;
SELECT NULLIF(amount, 0);
SELECT 1 IS DISTINCT FROM NULL;         -- true
SELECT id FROM t WHERE id = ANY(ARRAY[1,2,3]);
```

> ⚠️ **PG 的 `GREATEST/LEAST` 遇到 NULL 返回 NULL**，而 MySQL 会忽略 NULL。要忽略 NULL 用 `GREATEST` 前先 `COALESCE` 或改用 `unnest + max`。

### 7.5 JSON 函数

| 函数/操作符 | 说明 |
|---|---|
| `jsonb_build_object('k',v,...)` | 构造对象 |
| `jsonb_build_array(...)` | 构造数组 |
| `->` / `->>` | 取 JSON / 取文本 |
| `#>` / `#>>` | 按路径取 |
| `@>` / `<@` | 包含/被包含 |
| `?` / `?|` / `?&` | 键/任意键/所有键存在 |
| `jsonb_set(target, path, val)` | 设置 |
| `jsonb_insert` | 插入 |
| `-` / `#-` | 删键/删路径 |
| `||` | 合并 |
| `jsonb_each / jsonb_each_text` | 展开键值 |
| `jsonb_array_elements / _text` | 展开数组 |
| `jsonb_typeof` | 类型 |
| `jsonb_path_query / jsonb_path_exists` | JSONPath（12+） |
| `jsonb_pretty` | 美化 |
| `jsonb_array_length` | 数组长度 |
| `json_agg / jsonb_agg` | 聚合 |
| `jsonb_object_agg` | 键值聚合 |

### 7.6 数组函数

| 函数 | 说明 |
|---|---|
| `array_append/array_prepend/array_cat` | 追加/前插/连接 |
| `array_length(arr, dim)` | 长度 |
| `array_position(arr, x)` | 位置 |
| `array_remove(arr, x)` | 删除元素 |
| `array_replace(arr, from, to)` | 替换元素 |
| `array_dims(arr)` | 维度 |
| `unnest(arr)` | 展开为行 |
| `array_agg(x)` | 聚合为数组 |
| `@>` / `&&` / `<@` | 包含/交集/被包含 |

### 7.7 聚合函数

| 函数 | 说明 |
|---|---|
| `count(*) / count(col) / count(distinct col)` | 计数 |
| `sum/avg/min/max` | |
| `bool_and/bool_or` | 布尔聚合 |
| `string_agg(expr, sep ORDER BY ...)` | 字符串拼接 |
| `array_agg(expr ORDER BY ...)` | 数组 |
| `jsonb_agg/jsonb_object_agg` | JSON |
| `stddev/stddev_pop/variance/var_pop` | 统计 |
| `percentile_cont(p) WITHIN GROUP (ORDER BY x)` | 连续百分位（插值） |
| `percentile_disc(p) WITHIN GROUP (ORDER BY x)` | 离散百分位 |
| `mode() WITHIN GROUP (ORDER BY x)` | 众数 |
| `corr(x,y) / regr_*` | 相关性/回归 |
| `every(cond)` | 同 bool_and |

### 7.8 系统信息函数（运维必备）

| 函数 | 说明 |
|---|---|
| `version()` | 版本 |
| `current_user / session_user / current_database()` | 身份 |
| `pg_backend_pid()` | 当前后端 PID |
| `pg_size_pretty(bytes)` | 人类可读大小 |
| `pg_database_size(name) / pg_relation_size(oid) / pg_total_relation_size(oid)` | 大小 |
| `pg_table_size / pg_indexes_size` | 表/索引大小 |
| `pg_relation_filepath(oid)` | 物理文件路径 |
| `pg_stat_file(path)` | 文件状态 |
| `pg_is_in_recovery()` | 是否备库 |
| `pg_current_wal_lsn()` / `pg_wal_lsn_diff(a,b)` | WAL 位点与差值 |
| `txid_current()` | 当前事务号 |
| `pg_blocking_pids(pid)` | 谁挡住了这个会话 |
| `pg_terminate_backend(pid)` / `pg_cancel_backend(pid)` | 杀会话（前者断开，后者取消语句） |
| `pg_get_expr / pg_get_viewdef / pg_get_indexdef` | 看定义 |
| `pg_get_serial_sequence(t, col)` | 序列名 |
| `set_config(name, value, is_local)` | 会话内设参数 |

### 7.9 自定义函数（简述，详见第 14 章）

```sql
CREATE FUNCTION add_tax(amount numeric, rate numeric DEFAULT 0.13)
RETURNS numeric
LANGUAGE sql
IMMUTABLE
AS $$
  SELECT round(amount * (1 + rate), 2);
$$;

SELECT add_tax(100);            -- 113.00
SELECT add_tax(100, 0.06);      -- 106.00
```

---

## 8. 事务与并发控制

### 8.1 事务基础

```sql
BEGIN;                       -- 或 START TRANSACTION
UPDATE account SET balance = balance - 100 WHERE id = 1;
UPDATE account SET balance = balance + 100 WHERE id = 2;
COMMIT;                      -- 或 END

-- 回滚
BEGIN;
DELETE FROM app.orders;
ROLLBACK;                    -- 也可以 ROLLBACK TO SAVEPOINT

-- 保存点
BEGIN;
INSERT INTO app.orders (order_no, customer_id, amount) VALUES ('B1',1,10);
SAVEPOINT sp1;
INSERT INTO app.orders (order_no, customer_id, amount) VALUES ('B2',1,20);
ROLLBACK TO SAVEPOINT sp1;
RELEASE SAVEPOINT sp1;
COMMIT;                      -- 只有 B1 提交

-- 只读事务（报表/备份用，避免误写）
BEGIN READ ONLY;
```

**autocommit：** libpq/psql 默认每条语句自动提交（等价于 MySQL 的 `autocommit=1`）。在 psql 里可以用 `\set AUTOCOMMIT off` 关闭。

### 8.2 隔离级别

PG **不支持 Read Uncommitted**（设置了也等同于 Read Committed）。

| 级别 | PG 的实现 | 脏读 | 不可重复读 | 幻读 | 写偏斜 |
|---|---|---|---|---|---|
| `READ COMMITTED`（默认） | 每条语句取新快照 | ❌ | ✅ 可能 | ✅ 可能 | ✅ 可能 |
| `REPEATABLE READ` | **快照隔离**（事务内一个快照） | ❌ | ❌ | ❌（PG 的 RR 无幻读） | ✅ 可能 |
| `SERIALIZABLE` | **SSI**（可串行化快照隔离，谓词锁） | ❌ | ❌ | ❌ | ❌ |

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
-- 或
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SET default_transaction_isolation = 'repeatable read';
```

> 🔥 **PG 的 RR 比 SQL 标准的 RR 更强**：它是快照隔离，事务内所有语句看到同一个快照，**不会出现幻读**。但仍可能出现**写偏斜（write skew）**——两个事务各读一部分、各写一部分，单独看都合法，合起来违反业务约束。需要绝对正确时用 `SERIALIZABLE`。

### 8.3 MVCC 的实现细节

每一行有隐藏列：

| 隐藏列 | 含义 |
|---|---|
| `xmin` | 创建该行版本的事务号 |
| `xmax` | 删除/更新该行版本的事务号（0 表示未删） |
| `cmin/cmax` | 命令编号（同一事务内多次修改） |
| `ctid` | 物理位置 (block, offset)，**会变**（更新后指向新版本） |

```sql
SELECT xmin, xmax, ctid, * FROM app.orders LIMIT 5;
```

**判断可见性的条件（简化）：** `xmin` 已提交且早于快照 → 可见；`xmax` 未提交或晚于快照 → 仍可见。所以：

- 一个 `UPDATE` 会让旧行 `xmax` = 当前事务，新行 `xmin` = 当前事务。
- 长事务会"钉住"旧快照，导致 VACUUM 无法回收旧版本 → **膨胀 + xid 回卷风险**。

> ⚠️ **长事务是 PG 的头号杀手**：`idle in transaction` 超过几分钟，就能让 autovacuum 完全失效。必须配 `idle_in_transaction_session_timeout`（14+ 可用，建议 5–10 分钟）。

### 8.4 SERIALIZABLE 与 SSI

PG 的 Serializable 用 **SSI（Serializable Snapshot Isolation）** 实现：在快照隔离的基础上跟踪读-写依赖，发现可能破坏可串行化时**主动 abort 一个事务**，报：

```
ERROR: could not serialize access due to read/write dependencies among transactions
SQLSTATE: 40001
```

**应用必须捕获 40001 并重试整个事务**，否则就是"偶发失败"。

```sql
-- 应用层重试伪代码
for (int i = 0; i < 3; i++) {
  try {
    BEGIN ISOLATION LEVEL SERIALIZABLE;
    ...
    COMMIT;
    break;
  } catch (SQLState 40001) {   // serialization_failure
    // sleep 随机毫秒后重试
  }
}
```

**SSI 的代价**：需要跟踪谓词锁（`max_pred_locks_per_transaction`），高并发写场景下重试率会上升。**不要无脑全局开 Serializable**，只在确有需要的业务上开。

### 8.5 显式锁（详见第 12 章）

```sql
-- 行锁（悲观锁）
BEGIN;
SELECT * FROM account WHERE id = 1 FOR UPDATE;        -- 排他行锁
SELECT * FROM account WHERE id = 1 FOR NO KEY UPDATE;  -- 不阻塞外键引用的更弱行锁
SELECT * FROM account WHERE id = 1 FOR SHARE;          -- 共享行锁
SELECT * FROM account WHERE id = 1 FOR KEY SHARE;      -- 最弱，只锁键

-- 跳过已锁行（做队列/抢单）
SELECT * FROM job WHERE status = 'pending' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;

-- 不等待，拿不到就报错
SELECT * FROM job WHERE id = 1 FOR UPDATE NOWAIT;

-- 表锁
LOCK TABLE app.orders IN ACCESS EXCLUSIVE MODE;
LOCK TABLE app.orders IN SHARE MODE;
```

### 8.6 咨询锁（Advisory Lock）

不锁表，而是锁一个"业务 ID"，用于应用层分布式互斥。

```sql
-- 会话级（断开自动释放）
SELECT pg_try_advisory_lock(12345);       -- 返回 true/false，不阻塞
SELECT pg_advisory_lock(12345);           -- 阻塞等待
SELECT pg_advisory_unlock(12345);
SELECT pg_advisory_unlock_all();

-- 事务级（提交/回滚自动释放）
SELECT pg_try_advisory_xact_lock(12345);

-- 带两个 int 参数的版本（可用 namespace + id）
SELECT pg_try_advisory_lock(1, 1001);

-- 查看当前持有的咨询锁
SELECT * FROM pg_locks WHERE locktype = 'advisory';
```

> **适用场景**：定时任务防并发执行、同一订单串行处理、轻量分布式锁。**注意**：会话级咨询锁在连接池（transaction 模式 pgbouncer）下不可靠，会被复用到别的会话——这种场景要用事务级锁或外部锁（Redis/etcd）。

### 8.7 事务相关参数

| 参数 | 说明 | 建议 |
|---|---|---|
| `statement_timeout` | 单条语句超时 | 30s–60s（OLTP） |
| `lock_timeout` | 等锁超时 | 3s–10s（DDL 必设） |
| `idle_in_transaction_session_timeout` | 事务内空闲超时 | 5–10 分钟 |
| `idle_session_timeout` | 会话空闲超时（14+） | 30 分钟 |
| `transaction_timeout` | 整个事务超时（17+） | 按业务 |
| `synchronous_commit` | 提交是否等 WAL 落盘 | `on`（默认，最安全） |
| `commit_delay` / `commit_siblings` | 组提交优化 | 高并发写入可调 |
| `deadlock_timeout` | 死锁检测等待 | 1s（默认） |

### 8.8 两阶段提交

```sql
BEGIN;
UPDATE account SET balance = balance - 100 WHERE id = 1;
PREPARE TRANSACTION 'tx_001';         -- 进入 prepared 状态，尚未提交
-- 另一个会话：
COMMIT PREPARED 'tx_001';
-- 或
ROLLBACK PREPARED 'tx_001';

SELECT * FROM pg_prepared_xacts;
```

> ⚠️ **prepared transaction 是运维噩梦**：它会持有锁并阻塞 VACUUM，一旦应用崩溃没提交，必须人工介入。**除非做 XA 分布式事务，否则不要用**；用了就必须配监控（`pg_prepared_xacts` 中超过 1 分钟的必须告警）。

### 8.9 事务使用建议

| 原则 | 说明 |
|---|---|
| 事务要短 | 别在事务里做 HTTP 调用、发消息、等用户输入 |
| 只锁需要的行 | `SELECT ... FOR UPDATE` 要带精确 `WHERE` 走索引 |
| 加超时 | `statement_timeout` + `lock_timeout` + `idle_in_transaction_session_timeout` |
| 捕获 40001/40P01 | Serializable 的序列化失败、死锁都必须重试 |
| 大批量分事务 | 每批 1k–1w 行提交一次，避免膨胀和复制延迟 |
| 避免 prepared transaction | 除非 XA |
| 读多写少用 RC 即可 | 默认 Read Committed 能满足 90% 场景 |

---

# 第 2 部分：进阶

## 9. 物理存储结构

### 9.1 页面（Page/Block）

PG 的 I/O 单位是 **8KB 的页**，由 `initdb` 编译期决定，**不能改**（MySQL 的 `innodb_page_size` 可以改）。

```
┌──────────────────────────────────────────────┐
│ PageHeaderData (24 字节)                      │
│  pd_lsn / pd_checksum / pd_flags / pd_lower   │
│  pd_upper / pd_special / pd_pagesize_version  │
├──────────────────────────────────────────────┤
│ ItemIdData（行指针数组，每个 4 字节）           │
│  → 指向下面的元组                              │
├──────────────────────────────────────────────┤
│                    ↓ 空闲空间 ↑               │
├──────────────────────────────────────────────┤
│ 元组 1  │ 元组 2 │ 元组 3 │ ...（从页尾往前长） │
└──────────────────────────────────────────────┘
```

| 字段 | 作用 |
|---|---|
| `pd_lsn` | 该页最后一次修改的 WAL 位点（用于 crash recovery 的幂等判断） |
| `pd_checksum` | 页校验和（`initdb -k` 开启，可用 `pg_checksums` 检查） |
| `pd_lower / pd_upper` | 空闲空间起点/终点（`pd_upper - pd_lower` = 页内可用空间） |
| `pd_special` | 特殊区域起点（索引页用） |

**行指针（ItemId）**：每行在页内有一个 4 字节的指针，所以**行会移动，指针不变**（HOT 更新就靠这个）。`ctid` 就是 (block, item offset)。

### 9.2 堆表（Heap）

PG 的表就是"无序的页面堆"：

- 插入 → 找一个有空闲空间的页（靠 **FSM** 找），追加元组；
- 没有聚簇索引（MySQL 的主键即数据），**主键索引也是独立的 B-tree**；
- 表数据文件的文件名 = `pg_class.relfilenode`，路径 `base/<dboid>/<relfilenode>`。

```sql
SELECT c.relname, c.relfilenode, pg_relation_filepath(c.oid)
FROM pg_class c WHERE c.relname = 'orders';
-- orders | 16384 | base/16385/16384
```

**段文件：** 单个文件超过 1GB 会切成 `16384`、`16384.1`、`16384.2`…（`--with-segsize` 可改，默认 1GB）。

### 9.3 TOAST（大字段行外存储）

当一行超过约 **2KB**（页面 1/4）时，PG 会把大字段压缩/挪到单独的 TOAST 表：

| 策略 | 说明 |
|---|---|
| `PLAIN` | 不压缩、不行外（适合短字段） |
| `EXTENDED`（默认） | 先压缩，不行再切块行外 |
| `EXTERNAL` | 不压缩，直接行外（适合已压缩的二进制，避免二次压缩开销） |
| `MAIN` | 尽量留在行内，不压缩 |

```sql
SELECT relname, reltoastrelid::regclass AS toast_table
FROM pg_class WHERE relname = 'orders';

-- 改列存储策略
ALTER TABLE orders ALTER COLUMN content SET STORAGE EXTERNAL;

-- 压缩算法：pglz（默认）/ lz4（14+，更快）
ALTER TABLE orders ALTER COLUMN content SET COMPRESSION lz4;
```

> **TOAST 的影响**：大字段查询会多一次 TOAST 表访问（多读页）；`SELECT *` 把大字段都取出来会明显变慢，**列表查询只查需要的列**。

### 9.4 FSM 与 VM

| 文件 | 全称 | 作用 |
|---|---|---|
| `<relfilenode>_fsm` | Free Space Map | 记录每个页有多少空闲空间，插入时快速找页 |
| `<relfilenode>_vm` | Visibility Map | 记录每页是否"全部可见"，是 **index-only scan** 和 **VACUUM** 的关键 |

- `VACUUM` 会把清理干净的页标记为 all-visible（VM 置位）；
- **index-only scan 只能跳过那些 VM 标记为全可见的页**，如果表刚大批量更新过而没 VACUUM，index-only scan 会退化。

```sql
-- 查看 VM 状态（PG 13+）
SELECT * FROM pg_visibility_map('orders') LIMIT 5;
```

### 9.5 HOT 更新

**HOT（Heap-Only Tuple）**：如果更新**没有修改任何带索引的列**，且**同一页内有空闲空间**，新版本就直接放在同页，索引**不需要新增条目**，旧版本由页内链指针连接。

| 条件 | 说明 |
|---|---|
| 不更新索引列 | 否则每个索引都要插新项 |
| 同页有空闲空间 | 靠 `fillfactor < 100` 预留 |
| 非并发更新 | |

```sql
-- 高频更新的表，预留 20% 空间，提高 HOT 命中率
ALTER TABLE account SET (fillfactor = 80);
```

```sql
-- 统计 HOT 比例
SELECT relname, n_tup_upd, n_tup_hot_upd,
       round(100.0 * n_tup_hot_upd / nullif(n_tup_upd,0), 2) AS hot_pct
FROM pg_stat_user_tables ORDER BY n_tup_upd DESC LIMIT 10;
```

> **HOT 比例低 = 索引膨胀快**。如果一张表更新量很大但 HOT 比例 < 50%，优先检查：`fillfactor` 是否 100、是否更新了带索引的列（比如 `updated_at` 上有索引却每次更新都变）。

### 9.6 表空间与文件布局

```
PGDATA/
├── base/
│   ├── 1/          # template1
│   ├── 16385/      # 某个业务库（OID）
│   │   ├── 16384       # 表的 relfilenode
│   │   ├── 16384.1     # 第二个段
│   │   ├── 16384_fsm
│   │   ├── 16384_vm
│   │   └── ...
├── pg_wal/         # WAL 段（默认 16MB 一个，000000010000000000000001 这种命名）
└── pg_tblspc/<oid> -> /data/tablespace_dir
```

### 9.7 膨胀（Bloat）的本质

删除/更新只标记死元组，**物理空间不还给操作系统**（除非 `VACUUM FULL`/`pg_repack`）。

| 现象 | 说明 |
|---|---|
| 表大小只涨不跌 | 正常，VACUUM 只能复用空间给新行，不缩文件 |
| 索引膨胀 | 死索引项要等 VACUUM 清理，B-tree 会留下空洞 |
| 查询变慢 | 同样行数扫更多页（页内死行多、有效密度低） |

```sql
-- 快速看表/索引大小
SELECT relname,
       pg_size_pretty(pg_total_relation_size(oid)) AS total,
       pg_size_pretty(pg_relation_size(oid))       AS heap,
       pg_size_pretty(pg_indexes_size(oid))        AS indexes,
       n_live_tup, n_dead_tup
FROM pg_class c JOIN pg_stat_user_tables s ON s.relid = c.oid
WHERE c.relkind = 'r'
ORDER BY pg_total_relation_size(oid) DESC LIMIT 20;
```

膨胀治理见 **第 21 章**。

---

## 10. 索引

### 10.1 索引类型

| 类型 | 适用 | 支持操作符 | 说明 |
|---|---|---|---|
| **B-tree**（默认） | 等值、范围、排序、前缀匹配 | `= < > <= >= BETWEEN IN IS NULL`、`LIKE 'abc%'` | 90% 场景用它 |
| **Hash** | 仅等值 | `=` | 比 B-tree 小，但**不支持范围/排序**；10+ 才 WAL 安全 |
| **GIN** | 多值：数组、jsonb、全文检索 | `@> <@ && ? @@` | 写入慢，查询快；有 pending list |
| **GiST** | 几何、范围、全文、最近邻 | `&& @> <->` | 可扩展，支持 KNN |
| **SP-GiST** | 点、前缀树、象限树 | 依实现 | 适合非平衡数据结构 |
| **BRIN** | **超大且物理有序**的表（时间序列） | `= < >` | 极小（几 MB），按块范围摘要 |

```sql
CREATE INDEX idx_orders_customer ON app.orders (customer_id);                  -- B-tree
CREATE INDEX idx_orders_no     ON app.orders USING hash (order_no);
CREATE INDEX idx_orders_items  ON app.orders USING gin (items);
CREATE INDEX idx_orders_remark ON app.orders USING gin (to_tsvector('simple', remark));
CREATE INDEX idx_log_created   ON big_log USING brin (created_at) WITH (pages_per_range = 128);
```

### 10.2 B-tree 细节

```
        根页
       /    \
   内部页    内部页
   /   \     /   \
 叶子  叶子 叶子  叶子   ← 叶子间双向链表，支持范围扫描和 ORDER BY
```

- 每个索引项 = `(键值, ctid/堆 TID)`；**索引不存行数据**（除 INCLUDE 列）；
- PG 13+ 支持**索引去重**（同一页内重复键只存一次后缀），显著减小低基数列索引；
- `fillfactor` 默认 90，留给新插入项；
- 索引页也是 8KB。

**index-only scan（覆盖索引效果）：**

```sql
CREATE INDEX idx_orders_cust_no ON app.orders (customer_id) INCLUDE (order_no);

-- 只查索引列 + INCLUDE 列，且 VM 标记可见 → 不回表
EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id, order_no FROM app.orders WHERE customer_id = 1;
-- Index Only Scan using idx_orders_cust_no ...
```

> ⚠️ **PG 没有真正的"聚簇索引"**，`CLUSTER` 命令只是按索引顺序**重写一次**表，之后新数据不会再保持有序。想要"主键即数据"的物理聚集，只能靠 `CLUSTER` 定期重排或 `pg_repack`。

### 10.3 高级索引形态

**（1）部分索引（Partial Index）**

```sql
-- 只为"未完成订单"建索引，索引小、维护成本低
CREATE INDEX idx_orders_pending ON app.orders (customer_id)
WHERE status IN ('created','paid');

-- 只查这部分数据时才会用到（WHERE 条件必须能推出索引谓词）
```

**（2）表达式索引（Expression Index）**

```sql
CREATE INDEX idx_orders_month ON app.orders (date_trunc('month', created_at));
CREATE INDEX idx_user_lower_email ON app.users (lower(email));

-- 查询要写成同样的表达式才会命中
SELECT * FROM app.orders WHERE date_trunc('month', created_at) = '2025-06-01';
SELECT * FROM app.users WHERE lower(email) = 'a@b.com';
```

**（3）唯一索引与 NULL**

```sql
-- 默认：多个 NULL 不冲突（NULL != NULL）
CREATE UNIQUE INDEX uq_code ON t (code);
INSERT INTO t(code) VALUES (NULL),(NULL);   -- 成功

-- PG 15+：NULL 也视为相同
CREATE UNIQUE INDEX uq_code2 ON t (code) NULLS NOT DISTINCT;

-- 部分唯一索引（只对有效行唯一，软删除常用）
CREATE UNIQUE INDEX uq_active_email ON app.users (email) WHERE deleted_at IS NULL;
```

**（4）多列索引顺序**

原则：**等值条件列在前，范围/排序列在后**。

```sql
-- 查询：WHERE tenant_id = ? AND status = ? AND created_at > ?
CREATE INDEX idx ON app.orders (tenant_id, status, created_at);
-- 最左前缀可用：(tenant_id)、(tenant_id,status)、(tenant_id,status,created_at)
-- 单用 (status) 用不上这个索引
```

### 10.4 并发建索引

```sql
-- 不阻塞读写（但耗时长，且不能在事务块里执行）
CREATE INDEX CONCURRENTLY idx_orders_created ON app.orders (created_at);

-- 并发重建
REINDEX INDEX CONCURRENTLY idx_orders_created;   -- 12+
REINDEX TABLE CONCURRENTLY app.orders;           -- 14+
```

**`CONCURRENTLY` 的坑：**

| 问题 | 说明 |
|---|---|
| 不能在 `BEGIN ... COMMIT` 里 | 报 `CREATE INDEX CONCURRENTLY cannot run inside a transaction block` |
| 失败会留**无效索引** | `indisvalid = false`，会拖慢写入，必须删掉重建 |
| 耗时长 | 要扫两遍表 + 等所有事务结束 |
| 会等待长事务 | 有长事务/长查询时可能永久卡住 |

```sql
-- 查无效索引
SELECT c.relname AS index_name, t.relname AS table_name
FROM pg_index i
JOIN pg_class c ON c.oid = i.indexrelid
JOIN pg_class t ON t.oid = i.indrelid
WHERE NOT i.indisvalid;

-- 清理
DROP INDEX CONCURRENTLY idx_bad;
```

### 10.5 索引失效/不被使用的原因

| 原因 | 例子 | 对策 |
|---|---|---|
| 函数/表达式不匹配 | `WHERE upper(name)='A'` 而索引建在 `name` | 建表达式索引，或改写 SQL |
| 类型不匹配 | `WHERE bigint_col = '1'`（其实能推）但 `varchar_col = 123` 报错 | 显式转换 |
| 隐式类型转换 | `WHERE int_col = 1.5` | 用正确类型 |
| `LIKE '%abc'` 前缀通配 | B-tree 用不上 | 用 `pg_trgm` GIN 索引 |
| `OR` 混合条件 | 优化器可能选择全表扫 | 改 `UNION ALL` 或确保各分支有索引 |
| 统计信息过期 | 选择率估错 | `ANALYZE`，提高 `default_statistics_target` |
| 表太小 | 全表扫更快 | 正常现象，不必优化 |
| 返回行占比太高 | 超过约 5%–10% 全表扫更优 | 正常现象 |
| 参数化查询通用计划 | prepared statement 的 generic plan 选错 | `plan_cache_mode = force_custom_plan` |
| 排序需求 | `ORDER BY` 与索引顺序不一致 | 建匹配的索引 |

```sql
-- 强制/禁用索引（会话级，仅用于排查）
SET enable_indexscan = off;
SET enable_seqscan = off;      -- 注意：只是"提高代价"，并不真正禁用
RESET ALL;
```

### 10.6 索引维护与监控

```sql
-- 索引使用统计（idx_scan = 0 表示从没被用过）
SELECT relname AS table, indexrelname AS index, idx_scan, idx_tup_read, idx_tup_fetch,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
ORDER BY idx_scan ASC, pg_relation_size(indexrelid) DESC;

-- 索引膨胀估算（需要 pgstattuple 扩展）
CREATE EXTENSION IF NOT EXISTS pgstattuple;
SELECT * FROM pgstatindex('idx_orders_created');

-- 表膨胀
SELECT * FROM pgstattuple('app.orders');

-- 重建索引
REINDEX INDEX idx_orders_created;
```

> **索引维护三原则**：
> 1. `idx_scan = 0` 且存活超过一个业务周期 → 考虑删除；
> 2. 重复索引（前缀相同/完全覆盖）→ 删多余的；
> 3. 大量更新后索引膨胀 → `REINDEX CONCURRENTLY`（12+）。

---

## 11. 视图与物化视图

### 11.1 普通视图

```sql
CREATE VIEW app.v_order_summary AS
SELECT c.id AS customer_id, c.name,
       count(o.id) AS order_cnt,
       coalesce(sum(o.amount), 0) AS total_amount
FROM app.customer c
LEFT JOIN app.orders o ON o.customer_id = c.id
GROUP BY c.id, c.name;

-- 替换（列定义要兼容）
CREATE OR REPLACE VIEW app.v_order_summary AS ...;

-- 带检查选项：通过视图插入/更新的行必须满足视图的 WHERE
CREATE VIEW app.v_paid_orders AS
SELECT * FROM app.orders WHERE status = 'paid'
WITH CHECK OPTION;
-- INSERT 一条 status='created' 会报错

-- 安全屏障视图（防止函数下推泄露行，RLS 场景用）
CREATE VIEW app.v_secure WITH (security_barrier = true) AS
SELECT * FROM app.orders WHERE tenant_id = current_setting('app.tenant_id')::int;
```

**可更新视图的条件**（自动可更新）：

- 只有一个 `FROM` 项（或可合并的 JOIN）；
- 不含 `DISTINCT`、`GROUP BY`、`HAVING`、`UNION`、窗口函数、聚合、`WITH`；
- 不含 `LIMIT/OFFSET`（PG 里带 LIMIT 的视图不可自动更新）。

不满足条件的视图要更新，就写 `INSTEAD OF` 触发器：

```sql
CREATE OR REPLACE FUNCTION fn_v_order_upd() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE app.orders SET amount = NEW.amount WHERE id = NEW.id;
  RETURN NEW;
END $$;

CREATE TRIGGER trg_v_order_upd
INSTEAD OF UPDATE ON app.v_order_summary
FOR EACH ROW EXECUTE FUNCTION fn_v_order_upd();
```

### 11.2 物化视图

```sql
CREATE MATERIALIZED VIEW app.mv_daily_sales AS
SELECT date_trunc('day', created_at) AS day,
       customer_id,
       count(*) AS cnt,
       sum(amount) AS amount
FROM app.orders
GROUP BY 1, 2
WITH DATA;

-- 刷新（阻塞查询！）
REFRESH MATERIALIZED VIEW app.mv_daily_sales;

-- 并发刷新（需要先在物化视图上建唯一索引；不阻塞读，但更慢）
CREATE UNIQUE INDEX uq_mv_daily ON app.mv_daily_sales (day, customer_id);
REFRESH MATERIALIZED VIEW CONCURRENTLY app.mv_daily_sales;

-- 查询
SELECT * FROM app.mv_daily_sales WHERE day >= '2025-06-01';
SELECT * FROM pg_matviews;
```

**物化视图的限制（和 Oracle 比差很多）：**

| 能力 | PostgreSQL | Oracle |
|---|---|---|
| 全量刷新 | ✅ `REFRESH` | ✅ |
| 并发刷新（不阻塞读） | ✅ `CONCURRENTLY`（需唯一索引） | ✅ `REFRESH ... ON COMMIT` |
| **增量刷新（fast refresh）** | ❌ **没有** | ✅ 物化视图日志 |
| 按需自动刷新 | ❌ 只能定时任务（pg_cron） | ✅ `ON COMMIT` / `START WITH ... NEXT` |
| 查询重写（自动用物化视图替查询） | ❌ | ✅ `ENABLE QUERY REWRITE` |

> 🔥 **PG 的物化视图只有全量刷新**。数据量大时 `REFRESH CONCURRENTLY` 很慢（要扫全量并比对），常见替代方案：
> - **增量汇总表**：自己维护 `INSERT ... ON CONFLICT DO UPDATE` 的增量逻辑；
> - **分区 + 只刷新最近分区**；
> - 用 `pg_cron` 定时刷新，接受延迟。

```sql
-- 定时刷新（需要 pg_cron 扩展）
SELECT cron.schedule('refresh-mv', '0 3 * * *',
  $$REFRESH MATERIALIZED VIEW CONCURRENTLY app.mv_daily_sales$$);
```

### 11.3 规则系统（了解）

`CREATE RULE` 是 PG 早期实现"视图"和"语句改写"的机制，现在**不推荐用于 DML**（容易和触发器混淆、行为难预测）。

```sql
CREATE RULE r_log_insert AS ON INSERT TO app.orders
DO ALSO INSERT INTO app.orders_log(order_no, at) VALUES (NEW.order_no, now());
```

> **实践**：DML 逻辑一律用触发器（第 13 章），视图用 `CREATE VIEW`。规则只在极少数场景（如让 `SELECT` 自动改写）使用。

---

## 12. 锁机制

### 12.1 表级锁（8 种）

| 模式 | 获取时机 | 说明 |
|---|---|---|
| `ACCESS SHARE` | `SELECT` | 最弱，只与 ACCESS EXCLUSIVE 冲突 |
| `ROW SHARE` | `SELECT FOR UPDATE/SHARE` | |
| `ROW EXCLUSIVE` | `INSERT/UPDATE/DELETE` | 默认 DML 锁 |
| `SHARE UPDATE EXCLUSIVE` | `VACUUM`、`ANALYZE`、`CREATE INDEX CONCURRENTLY`、`ALTER TABLE ... VALIDATE` | 与自身冲突（同一表只能一个） |
| `SHARE` | `CREATE INDEX`（非并发） | 阻塞写，不阻塞读 |
| `SHARE ROW EXCLUSIVE` | 少见（`CREATE TRIGGER` 等） | |
| `EXCLUSIVE` | 少见 | 阻塞除 ACCESS SHARE 外的一切 |
| `ACCESS EXCLUSIVE` | `ALTER TABLE`、`DROP TABLE`、`TRUNCATE`、`VACUUM FULL`、`REINDEX`（非并发）、`CLUSTER` | 最强，阻塞一切 |

**冲突矩阵（✗ = 冲突）：**

| 请求 \ 已有 | ACCESS SHARE | ROW SHARE | ROW EXCL | SHARE UPDATE EXCL | SHARE | SHARE ROW EXCL | EXCLUSIVE | ACCESS EXCL |
|---|---|---|---|---|---|---|---|---|
| ACCESS SHARE | | | | | | | | ✗ |
| ROW SHARE | | | | | | | ✗ | ✗ |
| ROW EXCLUSIVE | | | | | ✗ | ✗ | ✗ | ✗ |
| SHARE UPDATE EXCLUSIVE | | | | ✗ | ✗ | ✗ | ✗ | ✗ |
| SHARE | | | ✗ | ✗ | | ✗ | ✗ | ✗ |
| SHARE ROW EXCLUSIVE | | | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| EXCLUSIVE | | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| ACCESS EXCLUSIVE | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |

**这张表要背下来的三行：**

1. `ALTER TABLE` 要 `ACCESS EXCLUSIVE` → **它必须等所有正在跑的 SELECT 结束**（哪怕只是 `ACCESS SHARE`）。
2. `CREATE INDEX` 要 `SHARE` → 阻塞 INSERT/UPDATE/DELETE，不阻塞 SELECT。
3. `VACUUM`/`CREATE INDEX CONCURRENTLY` 要 `SHARE UPDATE EXCLUSIVE` → 不阻塞 DML，但**两个同类操作互斥**。

### 12.2 行级锁（4 种）

| 模式 | 语句 | 冲突对象 |
|---|---|---|
| `FOR KEY SHARE` | 外键检查时自动加 | 只与 `FOR UPDATE` 冲突 |
| `FOR SHARE` | `SELECT ... FOR SHARE` | 与 `FOR NO KEY UPDATE`、`FOR UPDATE` 冲突 |
| `FOR NO KEY UPDATE` | `UPDATE`（不改键列）自动加 | 除 `FOR KEY SHARE` 外都冲突 |
| `FOR UPDATE` | `SELECT ... FOR UPDATE`、`UPDATE`（改键列） | 全部冲突 |

**行锁冲突矩阵：**

| 请求 \ 已有 | FOR KEY SHARE | FOR SHARE | FOR NO KEY UPDATE | FOR UPDATE |
|---|---|---|---|---|
| FOR KEY SHARE | | | | ✗ |
| FOR SHARE | | | ✗ | ✗ |
| FOR NO KEY UPDATE | | ✗ | ✗ | ✗ |
| FOR UPDATE | ✗ | ✗ | ✗ | ✗ |

> ⚠️ **PG 没有间隙锁（Gap Lock）**，这是和 MySQL 最大的锁差异：
> - MySQL 在 RR 下用 next-key lock（行锁 + 间隙锁）防幻读；
> - PG 的 RR 靠 **MVCC 快照**防幻读，`SELECT ... FOR UPDATE` **只锁已存在的行，不锁不存在的行**。
> - 所以 PG 里"`SELECT ... FOR UPDATE` 查不到行 → 以为安全 → 另一个事务插入了同一行"是可能发生的。**防这一类冲突要用 `SERIALIZABLE`（SSI）或唯一约束，不能靠间隙锁。**

### 12.3 排查锁等待与死锁

```sql
-- 当前所有锁
SELECT l.pid, l.locktype, l.relation::regclass, l.mode, l.granted,
       a.state, a.query, a.query_start
FROM pg_locks l
JOIN pg_stat_activity a ON a.pid = l.pid
WHERE NOT l.granted
ORDER BY a.query_start;

-- 谁挡住了谁（9.6+ 神器）
SELECT pid, pg_blocking_pids(pid) AS blocking, state, wait_event_type, wait_event,
       now() - query_start AS dur, left(query, 80) AS q
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;

-- 被阻塞的会话 + 阻塞者完整信息
SELECT w.pid AS waiter, b.pid AS blocker,
       w.query AS waiter_query, b.query AS blocker_query,
       w.state AS waiter_state, b.state AS blocker_state,
       now() - b.xact_start AS blocker_xact_age
FROM pg_stat_activity w
JOIN pg_stat_activity b ON b.pid = ANY(pg_blocking_pids(w.pid));

-- 行锁等待（14+，会显示具体行和等待者）
SELECT * FROM pg_locks WHERE locktype = 'tuple';

-- 死锁日志在 PostgreSQL 日志里，形如：
-- ERROR: deadlock detected
-- DETAIL: Process 123 waits for ShareLock on transaction 456; blocked by process 789.
```

**关键参数：**

| 参数 | 默认 | 说明 |
|---|---|---|
| `deadlock_timeout` | 1s | 等锁超过这个时间才做死锁检测（太小则 CPU 升高） |
| `lock_timeout` | 0（无限） | 建议 DDL/批处理前设为 3–10s |
| `log_lock_waits` | off | 开启后记录超过 `deadlock_timeout` 的锁等待 |
| `log_min_duration_statement` | -1 | 配合慢日志 |

### 12.4 DDL 与锁的实战套路

```sql
-- 安全的在线 DDL 模板
BEGIN;
SET LOCAL lock_timeout = '3s';          -- 拿不到锁 3 秒后放弃
SET LOCAL statement_timeout = '30s';
ALTER TABLE app.orders ADD COLUMN channel varchar(20) DEFAULT 'web';
COMMIT;

-- 失败后重试（应用层循环），绝不能无限等待
```

> 🔥 **最危险的场景**：一个 `idle in transaction` 的会话持着表锁不释放，后面排队一个 `ALTER TABLE`，所有新来的 SELECT 都被这个 `ALTER TABLE` 的锁请求挡住 → **整张表雪崩**。这就是必须设 `lock_timeout` + `idle_in_transaction_session_timeout` 的原因。

### 12.5 咨询锁与连接池

```sql
-- 事务级咨询锁（推荐，随事务自动释放）
SELECT pg_try_advisory_xact_lock(hashtext('order:12345'));

-- 在应用里实现"幂等消费"
BEGIN;
SELECT pg_try_advisory_xact_lock(hashtext('job:' || id)) AS got;
-- 没拿到就跳过
COMMIT;
```

> ⚠️ **pgbouncer 的 `pool_mode=transaction` 下，会话级咨询锁会错乱**（连接被复用给别的客户端）。这种场景只能用事务级咨询锁，或用外部锁服务。

---

## 13. 触发器与规则

### 13.1 触发器基础

```sql
-- 1) 触发器函数：必须返回 trigger
CREATE OR REPLACE FUNCTION trg_set_updated_at() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;                 -- BEFORE 触发器返回 NEW 才会写入修改
END $$;

-- 2) 绑定
CREATE TRIGGER set_updated_at
BEFORE UPDATE ON app.orders
FOR EACH ROW
EXECUTE FUNCTION trg_set_updated_at();
```

**触发器的四种组合：**

| 时机 | 行级（FOR EACH ROW） | 语句级（FOR EACH STATEMENT） |
|---|---|---|
| `BEFORE` | 可修改 `NEW`，可阻止操作（返回 NULL） | 常用于校验/日志，不能改行 |
| `AFTER` | 常用于级联写、审计 | 常用于统计、通知 |
| `INSTEAD OF` | 只能用于视图 | — |

```sql
-- BEFORE：数据校验/规整
CREATE OR REPLACE FUNCTION trg_normalize() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.order_no := upper(trim(NEW.order_no));
  IF NEW.amount < 0 THEN
    RAISE EXCEPTION 'amount must be >= 0, got %', NEW.amount
      USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER normalize_order
BEFORE INSERT OR UPDATE ON app.orders
FOR EACH ROW EXECUTE FUNCTION trg_normalize();

-- AFTER：审计日志
CREATE TABLE audit_log (
  id bigserial PRIMARY KEY,
  tbl text, op text, row_id bigint, old_data jsonb, new_data jsonb,
  changed_by text DEFAULT current_user, changed_at timestamptz DEFAULT now()
);

CREATE OR REPLACE FUNCTION trg_audit() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO audit_log(tbl, op, row_id, old_data, new_data)
  VALUES (TG_TABLE_NAME, TG_OP, coalesce(NEW.id, OLD.id),
          to_jsonb(OLD), to_jsonb(NEW));
  RETURN NULL;                -- AFTER 触发器返回值被忽略
END $$;

CREATE TRIGGER audit_orders
AFTER INSERT OR UPDATE OR DELETE ON app.orders
FOR EACH ROW EXECUTE FUNCTION trg_audit();
```

**触发器函数里的特殊变量：**

| 变量 | 含义 |
|---|---|
| `NEW` / `OLD` | 新/旧行（行级触发器；INSERT 无 OLD，DELETE 无 NEW） |
| `TG_OP` | `INSERT`/`UPDATE`/`DELETE`/`TRUNCATE` |
| `TG_TABLE_NAME` / `TG_TABLE_SCHEMA` | 表名/schema |
| `TG_WHEN` | `BEFORE`/`AFTER`/`INSTEAD OF` |
| `TG_LEVEL` | `ROW`/`STATEMENT` |
| `TG_NARGS` / `TG_ARGV[]` | 触发器参数 |

### 13.2 语句级 + 转换表（Transition Tables，PG 10+）

批量操作时，行级触发器会逐行执行，**性能很差**。用语句级 + 转换表：

```sql
CREATE OR REPLACE FUNCTION trg_bulk_audit() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO audit_log(tbl, op, row_id, new_data)
  SELECT 'orders', TG_OP, id, to_jsonb(n) FROM new_rows n;
  RETURN NULL;
END $$;

CREATE TRIGGER bulk_audit
AFTER UPDATE ON app.orders
REFERENCING NEW TABLE AS new_rows OLD TABLE AS old_rows
FOR EACH STATEMENT EXECUTE FUNCTION trg_bulk_audit();
```

> **性能对比（10 万行批量更新）**：行级触发器约数秒到数十秒；语句级 + 转换表通常 < 1 秒。

### 13.3 触发器的坑

| 坑 | 说明 | 对策 |
|---|---|---|
| 触发顺序不可控 | 同一时机多个触发器按**名称字母序**执行 | 命名加前缀（`01_`、`02_`），或合并逻辑 |
| 递归触发 | 触发器里又更新本表 → 无限递归 | `pg_trigger_depth()` 判断，或改写逻辑 |
| 批量操作慢 | 行级触发器逐行调用 | 用语句级 + 转换表 |
| 复制不触发 | 逻辑复制默认**不触发行级触发器**（`session_replication_role`） | 显式处理，或用逻辑复制外的方式 |
| 异常导致整个语句失败 | 触发器 `RAISE EXCEPTION` 会回滚整条语句 | 明确业务语义，谨慎抛错 |
| 触发器里做重活 | 每次 DML 都付出成本 | 把重活放异步队列 |

```sql
-- 防止递归
IF pg_trigger_depth() > 1 THEN RETURN NULL; END IF;
```

### 13.4 事件触发器（Event Trigger）

监控/管控 DDL 操作（`CREATE`/`ALTER`/`DROP`）：

```sql
CREATE OR REPLACE FUNCTION trg_ddl_audit() RETURNS event_trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE NOTICE 'DDL executed: % by % at %', tg_tag, current_user, now();
  INSERT INTO ddl_log(tag, usr, at) VALUES (tg_tag, current_user, now());
END $$;

CREATE EVENT TRIGGER log_ddl
ON ddl_command_end
EXECUTE FUNCTION trg_ddl_audit();

-- 只针对特定命令
CREATE EVENT TRIGGER log_drop
ON sql_drop
WHEN TAG IN ('DROP TABLE','DROP INDEX')
EXECUTE FUNCTION trg_ddl_audit();
```

### 13.5 规则（Rule）

```sql
-- 让 INSERT 自动分流到分区（规则系统的经典用法，现在被分区表取代）
CREATE RULE r_insert_2025 AS ON INSERT TO app.orders_all
WHERE (NEW.created_at >= '2025-01-01')
DO INSTEAD INSERT INTO app.orders_2025 VALUES (NEW.*);
```

> **不建议新项目用规则**：规则在 `EXPLAIN` 里看不到、和触发器语义混淆、`RETURNING` 行为诡异。**分区用声明式分区，DML 逻辑用触发器。**

---

## 14. 函数、存储过程与扩展

### 14.1 函数基础

```sql
-- SQL 函数（最简单，能被内联，性能好）
CREATE OR REPLACE FUNCTION app.add_tax(amount numeric, rate numeric DEFAULT 0.13)
RETURNS numeric
LANGUAGE sql
IMMUTABLE
AS $$ SELECT round(amount * (1 + rate), 2) $$;

-- PL/pgSQL 函数
CREATE OR REPLACE FUNCTION app.order_total(p_customer bigint, p_from date DEFAULT '2020-01-01')
RETURNS numeric
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
  v_total numeric;
BEGIN
  SELECT coalesce(sum(amount), 0) INTO v_total
  FROM app.orders
  WHERE customer_id = p_customer AND created_at >= p_from;
  RETURN v_total;
END $$;

SELECT app.order_total(1);
```

**返回类型：**

```sql
-- 返回单值
RETURNS numeric

-- 返回多行（SETOF）
CREATE FUNCTION app.orders_of(cid bigint) RETURNS SETOF app.orders
LANGUAGE sql STABLE AS $$ SELECT * FROM app.orders WHERE customer_id = cid $$;
SELECT * FROM app.orders_of(1);

-- 返回表（带列名）
CREATE FUNCTION app.order_stat(cid bigint)
RETURNS TABLE(order_cnt bigint, total numeric)
LANGUAGE sql STABLE AS $$
  SELECT count(*), coalesce(sum(amount),0) FROM app.orders WHERE customer_id = cid
$$;

-- 返回 record / 复合类型
CREATE TYPE app.stat AS (cnt bigint, amt numeric);
```

**参数模式：**

```sql
CREATE FUNCTION app.calc(a int, OUT sum int, OUT diff int)
LANGUAGE sql AS $$ SELECT a+1, a-1 $$;
SELECT * FROM app.calc(10);      -- sum=11, diff=9

CREATE FUNCTION app.f(VARIADIC nums int[]) RETURNS int
LANGUAGE sql AS $$ SELECT sum(x) FROM unnest(nums) x $$;
SELECT app.f(1,2,3);
```

### 14.2 函数属性（非常重要）

| 属性 | 含义 | 影响 |
|---|---|---|
| `IMMUTABLE` | 同样输入永远同样输出（不读表/序列/时间） | 可用于索引表达式、可被常量折叠 |
| `STABLE` | 同一语句内结果不变（读表可以） | 默认合理选择 |
| `VOLATILE`（默认） | 每次调用都重新计算 | 不能用于索引表达式 |
| `STRICT` | 参数有 NULL 直接返回 NULL（不执行函数体） | 性能优化 |
| `SECURITY DEFINER` | 以**创建者**权限执行 | ⚠️ 必须固定 `search_path`，否则有提权风险 |
| `SECURITY INVOKER`（默认） | 以调用者权限执行 | |
| `PARALLEL SAFE/RESTRICTED/UNSAFE` | 能否并行执行 | 乱设会让并行查询出错 |
| `COST` | 估算执行成本（默认 1/100） | 影响计划选择 |
| `ROWS` | 估算返回行数（SETOF 函数） | 影响计划选择 |

```sql
-- SECURITY DEFINER 的正确写法
CREATE FUNCTION app.get_secret() RETURNS text
LANGUAGE sql
SECURITY DEFINER
SET search_path = app, pg_catalog     -- 必须固定！
AS $$ SELECT value FROM app.secret_table LIMIT 1 $$;

REVOKE ALL ON FUNCTION app.get_secret() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.get_secret() TO app_user;
```

### 14.3 PL/pgSQL 语法

```sql
CREATE OR REPLACE FUNCTION app.demo(p int) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE
  v_cnt int := 0;
  v_row record;
  rec   app.orders%ROWTYPE;      -- 行类型引用
  v_name text;
BEGIN
  -- IF / ELSIF / ELSE
  IF p > 100 THEN
    RETURN 'big';
  ELSIF p > 10 THEN
    RETURN 'medium';
  ELSE
    RETURN 'small';
  END IF;

  -- CASE
  CASE p
    WHEN 1 THEN v_name := 'one';
    ELSE v_name := 'other';
  END CASE;

  -- 循环
  FOR i IN 1..10 LOOP
    v_cnt := v_cnt + i;
    CONTINUE WHEN i = 5;
    EXIT WHEN i = 8;
  END LOOP;

  WHILE v_cnt > 0 LOOP
    v_cnt := v_cnt - 1;
  END LOOP;

  LOOP
    EXIT WHEN v_cnt = 0;
  END LOOP;

  -- 遍历查询结果
  FOR v_row IN SELECT id, order_no FROM app.orders WHERE customer_id = p LOOP
    RAISE NOTICE 'id=% no=%', v_row.id, v_row.order_no;
  END LOOP;

  -- FOUND 与 GET DIAGNOSTICS
  UPDATE app.orders SET status = 'paid' WHERE id = 1;
  IF FOUND THEN
    GET DIAGNOSTICS v_cnt = ROW_COUNT;
  END IF;

  RETURN v_cnt::text;
END $$;
```

**异常处理：**

```sql
CREATE OR REPLACE FUNCTION app.safe_insert(p_no text) RETURNS text
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO app.orders(order_no, customer_id, amount) VALUES (p_no, 1, 1);
  RETURN 'ok';
EXCEPTION
  WHEN unique_violation THEN            -- SQLSTATE 23505
    RETURN 'duplicate';
  WHEN foreign_key_violation THEN       -- 23503
    RETURN 'bad_customer';
  WHEN OTHERS THEN
    RAISE WARNING 'unexpected: % / %', SQLSTATE, SQLERRM;
    RETURN 'error';
END $$;
```

**常用异常名：**

| 条件名 | SQLSTATE | 场景 |
|---|---|---|
| `unique_violation` | 23505 | 唯一键冲突 |
| `foreign_key_violation` | 23503 | 外键 |
| `check_violation` | 23514 | CHECK 约束 |
| `not_null_violation` | 23502 | 非空 |
| `serialization_failure` | 40001 | 可串行化冲突（要重试） |
| `deadlock_detected` | 40P01 | 死锁 |
| `lock_not_available` | 55P03 | `NOWAIT` 拿不到锁 |
| `too_many_connections` | 53300 | 连接满 |
| `division_by_zero` | 22012 | 除零 |

**动态 SQL：**

```sql
CREATE OR REPLACE FUNCTION app.count_rows(p_table text) RETURNS bigint
LANGUAGE plpgsql AS $$
DECLARE v bigint;
BEGIN
  -- 必须用 quote_ident 防注入
  EXECUTE format('SELECT count(*) FROM %I', p_table) INTO v;
  RETURN v;
END $$;

-- 带参数（$1/$2 占位，避免拼接）
EXECUTE 'SELECT count(*) FROM app.orders WHERE customer_id = $1' INTO v USING cid;
```

### 14.4 存储过程（PG 11+）

```sql
CREATE OR REPLACE PROCEDURE app.transfer(
  p_from bigint, p_to bigint, p_amount numeric
)
LANGUAGE plpgsql AS $$
DECLARE v_balance numeric;
BEGIN
  SELECT balance INTO v_balance FROM app.account WHERE id = p_from FOR UPDATE;
  IF v_balance < p_amount THEN
    RAISE EXCEPTION 'insufficient balance: % < %', v_balance, p_amount;
  END IF;

  UPDATE app.account SET balance = balance - p_amount WHERE id = p_from;
  UPDATE app.account SET balance = balance + p_amount WHERE id = p_to;

  COMMIT;               -- ✅ 过程中可以控制事务（函数不行）
END $$;

CALL app.transfer(1, 2, 100);

-- 带 OUT 参数
CREATE PROCEDURE app.transfer2(p_from bigint, p_to bigint, p_amount numeric, OUT ok boolean)
...
CALL app.transfer2(1,2,10, NULL);
```

**函数 vs 过程：**

| 维度 | 函数 FUNCTION | 过程 PROCEDURE |
|---|---|---|
| 调用 | `SELECT fn()` | `CALL proc()` |
| 事务控制 | ❌ 不能 COMMIT/ROLLBACK | ✅ 可以 |
| 返回值 | 必须有 | 可无（或 OUT 参数） |
| 能否用于查询 | ✅（表函数/表达式） | ❌ |
| 自动提交 | 随外层语句 | 可以自行提交 |

> **实践**：能写成函数就写函数（可组合、可用于查询）；需要事务控制（分批提交、长流程）才用过程。

### 14.5 匿名块 DO

```sql
DO $$
DECLARE i int;
BEGIN
  FOR i IN 1..10 LOOP
    INSERT INTO app.log(msg) VALUES ('row ' || i);
  END LOOP;
END $$;
```

### 14.6 扩展（CREATE EXTENSION）

PG 的王牌能力：**一条语句装一个"数据库插件"**。

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS pgstattuple;

SELECT * FROM pg_available_extensions WHERE name LIKE 'pg%';
SELECT extname, extversion FROM pg_extension;
```

**常用扩展清单：**

| 扩展 | 作用 | 生产必备 |
|---|---|---|
| `pg_stat_statements` | SQL 级统计（耗时/次数/行数） | ✅ 必装 |
| `auto_explain` | 自动记录慢 SQL 的执行计划 | ✅ 推荐 |
| `pg_trgm` | 三元组模糊匹配（`LIKE '%x%'` 也能走索引） | ✅ 推荐 |
| `pgcrypto` | 加密、哈希、随机 UUID（老版本） | ✅ |
| `pgstattuple` | 表/索引膨胀精确统计 | ✅ 排查用 |
| `pg_repack` | 在线重建表/索引（替代 VACUUM FULL） | ✅ 大表必备 |
| `pg_partman` | 分区自动创建/清理 | ✅ 分区表必备 |
| `pg_cron` | 库内定时任务 | ✅ |
| `pg_hint_plan` | 执行计划 hint | ⚠️ 应急用 |
| `pgaudit` | 审计 | 合规场景 |
| `postgis` | 地理空间 | GIS 场景 |
| `pgvector` | 向量检索（AI 场景） | 新场景 |
| `postgres_fdw` / `dblink` | 跨库访问 | 迁移/联邦查询 |
| `wal2json` / `decoderbufs` | 逻辑解码（CDC） | 数据同步 |
| `hstore` | 键值类型（jsonb 之前的老方案） | 兼容用 |
| `uuid-ossp` | UUID 生成（13+ 已内置 `gen_random_uuid`） | 可选 |

### 14.7 自定义聚合

```sql
CREATE AGGREGATE app.median(numeric) (
  SFUNC = array_append,
  STYPE = numeric[],
  FINALFUNC = app._median_final,
  INITCOND = '{}'
);
```

> 实际上 PG 内置了 `percentile_cont(0.5) WITHIN GROUP (ORDER BY x)` 直接算中位数，**不需要自己写**。

### 14.8 外部语言

```sql
CREATE EXTENSION plpython3u;
CREATE FUNCTION app.py_upper(s text) RETURNS text
LANGUAGE plpython3u AS $$
  return s.upper()
$$;
```

> 生产环境谨慎：Python/Perl/JS 等非信任语言以 `u`（untrusted）结尾，**以数据库进程权限执行**，有安全风险。能用 SQL/PLpgSQL 就别用外部语言。

---

## 15. 分区表

### 15.1 声明式分区（PG 10+）

```sql
-- 范围分区（最常用：按时间）
CREATE TABLE app.orders (
  id         bigint GENERATED ALWAYS AS IDENTITY,
  order_no   varchar(32) NOT NULL,
  customer_id bigint NOT NULL,
  amount     numeric(18,2) NOT NULL,
  created_at timestamptz NOT NULL,
  PRIMARY KEY (id, created_at)            -- 分区键必须包含在主键里
) PARTITION BY RANGE (created_at);

CREATE TABLE app.orders_2025_01 PARTITION OF app.orders
  FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE TABLE app.orders_2025_02 PARTITION OF app.orders
  FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');

-- 默认分区（11+）：兜住所有不匹配的值
CREATE TABLE app.orders_default PARTITION OF app.orders DEFAULT;
```

```sql
-- 列表分区
CREATE TABLE app.region_sales (
  id bigint, region text NOT NULL, amount numeric
) PARTITION BY LIST (region);

CREATE TABLE app.region_sales_east PARTITION OF app.region_sales FOR VALUES IN ('east','shanghai');
CREATE TABLE app.region_sales_west PARTITION OF app.region_sales FOR VALUES IN ('west','chengdu');

-- 哈希分区
CREATE TABLE app.session (
  id bigint, user_id bigint NOT NULL, data jsonb
) PARTITION BY HASH (user_id);

CREATE TABLE app.session_0 PARTITION OF app.session FOR VALUES WITH (MODULUS 4, REMAINDER 0);
CREATE TABLE app.session_1 PARTITION OF app.session FOR VALUES WITH (MODULUS 4, REMAINDER 1);
CREATE TABLE app.session_2 PARTITION OF app.session FOR VALUES WITH (MODULUS 4, REMAINDER 2);
CREATE TABLE app.session_3 PARTITION OF app.session FOR VALUES WITH (MODULUS 4, REMAINDER 3);

-- 子分区（组合）
CREATE TABLE app.metrics (
  id bigint, region text NOT NULL, ts timestamptz NOT NULL, value numeric
) PARTITION BY LIST (region);

CREATE TABLE app.metrics_east PARTITION OF app.metrics FOR VALUES IN ('east')
  PARTITION BY RANGE (ts);
CREATE TABLE app.metrics_east_2025 PARTITION OF app.metrics_east
  FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');
```

### 15.2 分区维护

```sql
-- 追加分区（提前建好未来分区！）
CREATE TABLE app.orders_2025_03 PARTITION OF app.orders
  FOR VALUES FROM ('2025-03-01') TO ('2025-04-01');

-- 卸下分区（14+ 可以 CONCURRENTLY，不阻塞查询）
ALTER TABLE app.orders DETACH PARTITION app.orders_2024_01 CONCURRENTLY;
-- 分离后它变成独立表，可以归档/删除

-- 重新挂载
ALTER TABLE app.orders ATTACH PARTITION app.orders_2024_01
  FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

-- 删除过期分区（秒级，不产生膨胀）
DROP TABLE app.orders_2024_01;

-- 清空分区
TRUNCATE app.orders_2024_01;

-- 查看分区
SELECT * FROM pg_partition_tree('app.orders');
SELECT relname, pg_size_pretty(pg_total_relation_size(oid)) FROM pg_class
WHERE relname LIKE 'orders_%' ORDER BY relname;
```

**自动建分区（推荐 pg_partman）：**

```sql
CREATE EXTENSION IF NOT EXISTS pg_partman;

SELECT partman.create_parent(
  p_parent_table => 'app.orders',
  p_control      => 'created_at',
  p_interval     => '1 month',
  p_premake      => 3                    -- 预建 3 个未来分区
);

-- 定时维护（pg_cron 每天跑）
SELECT cron.schedule('partman-maintain', '0 1 * * *',
  $$SELECT partman.run_maintenance('app.orders')$$);
```

> 🔥 **没有默认分区且没有未来分区时，插入会直接报错**：`no partition of relation "orders" found for row`。**上线前必须预建未来 3–12 个月的分区，并监控分区边界。**

### 15.3 分区裁剪（Partition Pruning）

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM app.orders WHERE created_at >= '2025-02-01' AND created_at < '2025-03-01';
-- Append
--   ->  Seq Scan on orders_2025_02   ← 只扫一个分区

-- 检查裁剪结果（12+）
SET plan_cache_mode = auto;
EXPLAIN (COSTS OFF) SELECT ...;
```

**能裁剪的条件：**

| 条件 | 是否裁剪 |
|---|---|
| `WHERE created_at >= '2025-02-01'` 直接比较分区键 | ✅ |
| `WHERE date_trunc('month', created_at) = '2025-02-01'` | ❌ **不能**（函数包裹） |
| `WHERE created_at::date = '2025-02-01'` | ❌ 不能 |
| 参数化查询 `WHERE created_at >= $1` | ✅ 运行时裁剪（需 generic plan 支持，注意 prepared statement） |

> ⚠️ **分区键上套函数/类型转换会彻底废掉裁剪**，查询会扫所有分区。这是分区表最常见的性能事故。

### 15.4 分区索引

- 分区表上建的索引是 **分区本地索引（local index）**，每个分区一个独立索引；
- **PG 没有全局索引（global index）**——按非分区键查询无法裁剪时，要扫**所有分区的索引**；
- **唯一约束/主键必须包含分区键**（否则无法保证跨分区唯一）。

```sql
CREATE INDEX idx_orders_customer ON app.orders (customer_id);   -- 自动在每个分区建
CREATE INDEX idx_orders_2025_01_no ON app.orders_2025_01 (order_no);  -- 单分区索引

-- 分区表上的主键必须包含分区键
PRIMARY KEY (id, created_at)   -- 若只写 PRIMARY KEY (id) 会报错
```

> **用非分区键查询是分区表最大的性能陷阱**：`WHERE id = 12345`（id 不含分区键）→ 扫描 12 个分区的索引。如果业务大量按非时间键查询，**要么不分区，要么把该键也纳入分区键，要么接受多分区扫描**。

### 15.5 分区限制与建议

| 限制 | 说明 |
|---|---|
| 分区键不能随意更新 | 11+ 支持"更新分区键 → 行自动迁移"，但代价高（等于跨分区搬行） |
| 不支持全局索引 | 见上 |
| 外键 | 分区表**可以**有外键（引用别的表），但别的表引用分区表需要 12+ 且有限制 |
| 分区数过多 | 每个分区都有文件描述符和计划开销，建议**同表分区数 < 1000**，超大规模改用子分区 |
| `DEFAULT` 分区 | 有默认分区时，插入可能落到默认分区导致后续 `ATTACH` 失败（需要先清理） |
| 分区键 NULL | 11+ 支持 NULL 进 `DEFAULT` 分区 |
| 统计信息 | 分区多时 `ANALYZE` 慢，可只分析最近分区 |

**继承 vs 声明式分区：**

| 维度 | 继承（旧） | 声明式（推荐） |
|---|---|---|
| 建分区 | `INHERITS` + 触发器/规则路由 | `PARTITION OF` 自动路由 |
| 裁剪 | 需手动 `constraint_exclusion` | 自动 |
| 维护 | 手工维护约束 | `DETACH/ATTACH` 一句话 |
| 索引 | 手动建 | 自动继承 |

---

## 16. 复制与高可用

### 16.1 WAL 基础

PG 所有持久化变更先写 **WAL（Write-Ahead Log）**，再写数据页。

| 概念 | 说明 |
|---|---|
| WAL 段文件 | 默认 **16MB** 一个，`pg_wal/000000010000000000000001`（时间线+日志序+段号） |
| LSN | Log Sequence Number，WAL 位点，形如 `0/1A2B3C4` |
| 检查点 | 把内存脏页刷盘并记录"到此为止的数据已落盘"，之后旧 WAL 可回收 |
| `wal_level` | `minimal`（不支持复制）/ `replica`（默认，物理复制）/ `logical`（逻辑复制） |
| 归档 | 把写满的 WAL 段复制到归档目录，用于 PITR |

```sql
SELECT pg_current_wal_lsn();
SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '0/0') AS bytes;
SELECT * FROM pg_stat_wal;                      -- 14+
SELECT pg_size_pretty(sum(size)) FROM pg_ls_waldir();
```

### 16.2 物理流复制（Streaming Replication）

**原理：** 备库连上主库，主库把 WAL 流式发送，备库的 `startup` 进程不断回放 → **物理完全一致**（块级）。

**主库配置：**

```ini
# postgresql.conf
wal_level = replica
max_wal_senders = 10
wal_keep_size = 1GB                 # 或用复制槽
hot_standby = on                    # 备库也需要
archive_mode = on
archive_command = 'cp %p /archive/%f'
```

```
# pg_hba.conf
host replication repl_user 10.0.0.0/24 scram-sha-256
```

```sql
CREATE ROLE repl_user WITH REPLICATION LOGIN PASSWORD 'Repl#2024';
```

**搭建备库：**

```bash
# 主库上：用 pg_basebackup 拉基础备份
pg_basebackup -h 10.0.0.1 -U repl_user -D /var/lib/postgresql/16/main \
  -Fp -Xs -P -R
# -X stream：同时流式传 WAL
# -R：自动写 standby.signal 和 primary_conninfo
# -P：显示进度

# 备库上：直接启动
pg_ctl -D /var/lib/postgresql/16/main start
```

**备库关键配置：**

```ini
# postgresql.auto.conf（-R 自动生成）
primary_conninfo = 'host=10.0.0.1 port=5432 user=repl_user password=Repl#2024'
# standby.signal 文件存在即表示这是备库

hot_standby = on
hot_standby_feedback = on           # 防止主库清理掉备库还在读的行（但会导致主库膨胀）
```

**监控复制延迟：**

```sql
-- 备库上看
SELECT * FROM pg_stat_wal_receiver;

-- 主库上看（每个备库一行）
SELECT client_addr, state, sent_lsn, write_lsn, flush_lsn, replay_lsn,
       pg_wal_lsn_diff(sent_lsn, replay_lsn) AS replay_lag_bytes,
       write_lag, flush_lag, replay_lag
FROM pg_stat_replication;

-- 备库回放进度（12+）
SELECT * FROM pg_stat_recovery_prefetch;   -- 15+
```

### 16.3 同步复制

```ini
# 主库
synchronous_standby_names = 'FIRST 1 (standby1, standby2)'   # 至少 1 个备库确认
# 或 'ANY 1 (...)'  任一副本确认即可；'*' 所有
synchronous_commit = on            # on / remote_write / remote_apply / local / off
```

| `synchronous_commit` | 含义 | 数据安全 | 性能 |
|---|---|---|---|
| `off` | 不等 WAL 落盘（可能丢最近几百毫秒） | ⚠️ 可能丢 | 最快 |
| `local` | 只等本地 WAL 落盘 | 本地安全，备库可能丢 | 快 |
| `on`（默认） | 等备库写入 OS 缓存（flush 到磁盘） | 单机安全 | 中 |
| `remote_write` | 等备库**收到** WAL（写 OS 缓存） | 备库宕不丢 | 中 |
| `remote_apply` | 等备库**回放完成** | 备库可读一致性 | 最慢 |

> ⚠️ **同步复制的坑**：`synchronous_standby_names` 配置的备库全部失联时，主库的写事务会**一直挂起**（不是降级为异步）。要么配 `FIRST 1 (a,b,c)` 留冗余，要么接受"挂起"语义（保证不丢但可能不可写）。
> PG 17 增加了 `synchronous_standby_names` 与 failover 相关的改进，但核心语义不变。

### 16.4 复制槽（Replication Slot）

**作用**：防止主库把备库/订阅者还没收到的 WAL 删掉。

```sql
-- 物理复制槽（pg_basebackup -R -C 也会建）
SELECT * FROM pg_create_physical_replication_slot('standby1_slot');

-- 逻辑复制槽
SELECT * FROM pg_create_logical_replication_slot('app_slot', 'pgoutput');

-- 查看与占用
SELECT slot_name, slot_type, active, restart_lsn,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained_wal
FROM pg_replication_slots;

-- 删除（备库下线后不删会撑爆磁盘！）
SELECT pg_drop_replication_slot('standby1_slot');
```

> 🔥 **复制槽是磁盘打满的头号原因**：备库/订阅者挂了，槽还在，WAL 就无限堆积。必须监控 `pg_replication_slots` 的 `retained_wal`，并设置 `max_slot_wal_keep_size`（13+）做兜底。

### 16.5 逻辑复制

**原理：** 主库把 WAL 解码成**行级变更**（INSERT/UPDATE/DELETE），订阅端按表重放 → 可以跨版本、跨平台、只复制部分表。

**发布端（publisher）：**

```ini
wal_level = logical
max_replication_slots = 10
max_wal_senders = 10
```

```sql
CREATE PUBLICATION pub_orders FOR TABLE app.orders, app.customer;
-- 15+ 支持行过滤与列列表
CREATE PUBLICATION pub_orders_2025 FOR TABLE app.orders
  WHERE (created_at >= '2025-01-01');

-- 所有表
CREATE PUBLICATION pub_all FOR ALL TABLES;
```

**订阅端（subscriber）：**

```sql
CREATE SUBSCRIPTION sub_orders
CONNECTION 'host=10.0.0.1 port=5432 dbname=shop user=repl_user password=xxx'
PUBLICATION pub_orders;

SELECT * FROM pg_stat_subscription;
SELECT * FROM pg_subscription_rel;      -- 每张表的同步状态
```

**逻辑复制的限制（必须知道）：**

| 限制 | 说明 |
|---|---|
| **不复制 DDL** | 加字段要在订阅端手动加（表结构必须兼容） |
| **不复制序列** | `GENERATED ... IDENTITY` 的序列不会同步 → 切主后主键冲突（用 `setval` 或逻辑复制序列，17+ 有改进） |
| 不复制 `TRUNCATE`（旧版本） | 11+ 支持复制 TRUNCATE |
| 不复制大对象 | LOB 不支持 |
| 冲突处理弱 | 订阅端有主键冲突会一直报错阻塞（需要跳过或人工处理） |
| 不支持双向 | 除非自己处理冲突（PG 16+ 有部分支持，但仍需谨慎） |
| 表必须有主键或 `REPLICA IDENTITY` | 否则 UPDATE/DELETE 无法定位行 |

```sql
-- 无主键表要设置 replica identity
ALTER TABLE app.log REPLICA IDENTITY FULL;   -- 用整行定位（慢）
ALTER TABLE app.log REPLICA IDENTITY USING INDEX idx_unique;  -- 用唯一索引
```

### 16.6 逻辑解码与 CDC

```sql
-- 内置 test_decoding（调试用）
SELECT * FROM pg_create_logical_replication_slot('test_slot', 'test_decoding');
SELECT * FROM pg_logical_slot_get_changes('test_slot', NULL, NULL);

-- 生产用 pgoutput（Debezium/自研消费者）
-- 或用 wal2json 扩展
```

**常见 CDC 链路：** PG → Debezium（读 pgoutput）→ Kafka → 数仓/搜索/缓存。

### 16.7 高可用与故障切换

| 方案 | 说明 | 适用 |
|---|---|---|
| **Patroni**（推荐） | 基于 etcd/Consul/ZooKeeper 的自动故障切换，支持 REST API、`pg_rewind`、备库重建 | 生产主流 |
| **repmgr** | 轻量，基于 PostgreSQL 官方组件 | 中小规模 |
| **pg_auto_failover** | 微软开源，monitor + keeper 架构 | 简单场景 |
| **pgpool-II** | 连接池 + 负载均衡 + 自动切换（但自身可能成为单点） | 老方案 |
| **云托管** | RDS/Aurora/Cloud SQL 自带多可用区 | 省心 |

**Patroni 架构：**

```
        ┌────────── etcd 集群（3 节点，选主与配置存储）──────────┐
        │                    │                    │             │
    Patroni(主)          Patroni(备1)         Patroni(备2)
        │                    │                    │
   PostgreSQL(primary)  PostgreSQL(replica)  PostgreSQL(replica)
        │
   HAProxy / VIP（应用连这里，指向当前 primary）
```

**故障切换后必做：**

1. 检查新主的数据完整性（是否追平）；
2. 旧主用 `pg_rewind` 回退后重新加入（不能直接启动，会脑裂）；
3. 检查复制槽、序列、逻辑订阅状态；
4. 检查 `pg_stat_replication` 是否恢复。

```bash
# pg_rewind：让旧主"变成备库"
pg_rewind --target-pgdata=/var/lib/postgresql/16/main \
          --source-server="host=new_primary port=5432 user=repl"
```

### 16.8 连接池（pgbouncer）

PG 一个连接一个进程，**高并发必须池化**。

```ini
; pgbouncer.ini
[databases]
shop = host=127.0.0.1 port=5432 dbname=shop

[pgbouncer]
listen_port = 6432
pool_mode = transaction          ; session / transaction / statement
max_client_conn = 1000
default_pool_size = 25
reserve_pool_size = 5
server_idle_timeout = 60
```

| 模式 | 说明 | 注意 |
|---|---|---|
| `session` | 客户端连接期间独占一个服务端连接 | 兼容性最好，池化效果差 |
| `transaction`（推荐） | 每个事务借还一次连接 | ⚠️ 会话级状态（`SET`、临时表、会话级咨询锁、`LISTEN`）不可用 |
| `statement` | 每条语句借还 | 几乎不能用于事务型业务 |

> ⚠️ **`pool_mode=transaction` 的三个坑**：会话级 `SET` 不生效（用 `SET LOCAL` 或连参）、临时表不可用、会话级 advisory lock 会串会话。

### 16.9 版本升级

| 方式 | 说明 | 停机时间 |
|---|---|---|
| `pg_upgrade`（--link 硬链接） | 官方工具，速度快，大版本升级主流 | 分钟级 |
| `pg_upgrade`（copy 模式） | 需要双倍磁盘 | 分钟级 |
| 逻辑复制升级 | 新版本建订阅，追平后切换 | 接近零停机（推荐核心业务） |
| `pg_dumpall` + 导入 | 最慢，小库用 | 小时级 |

```bash
# pg_upgrade 典型流程
/usr/lib/postgresql/16/bin/pg_upgrade \
  --old-datadir=/var/lib/postgresql/15/main \
  --new-datadir=/var/lib/postgresql/16/main \
  --old-bindir=/usr/lib/postgresql/15/bin \
  --new-bindir=/usr/lib/postgresql/16/bin \
  --link \
  --check                       # 先 --check 预检
```

> ⚠️ `pg_upgrade` **不升级大对象以外的数据格式问题**，但会：
> - 需要重跑 `ANALYZE`（统计信息不迁移）；
> - 扩展必须在新版本可用（先检查 `pg_available_extensions`）；
> - `--link` 之后**旧集群不可用**（硬链接），回滚只能从备份恢复。

---

## 17. 备份与恢复

### 17.1 逻辑备份

```bash
# 单库（最常用）
pg_dump -h 127.0.0.1 -U postgres -Fc -d shop -f shop.dump
# -Fc 自定义格式（支持并行恢复、压缩、选择性恢复）
# -Fd 目录格式（可 -j 并行）
# -Fp 纯 SQL 文本
# -Ft tar

# 并行导出（目录格式）
pg_dump -h 127.0.0.1 -U postgres -Fd -j 8 -d shop -f /backup/shop_dir

# 全实例（含角色、表空间定义）
pg_dumpall -h 127.0.0.1 -U postgres -f /backup/all.sql
pg_dumpall -h 127.0.0.1 -U postgres --globals-only -f /backup/globals.sql

# 只导表结构 / 只导数据 / 指定表
pg_dump -s -d shop -f schema.sql
pg_dump -a -d shop -f data.sql
pg_dump -t app.orders -d shop -f orders.sql

# 恢复
pg_restore -h 127.0.0.1 -U postgres -d shop_new -j 8 --clean --if-exists shop.dump
psql -h 127.0.0.1 -U postgres -d shop_new -f all.sql
```

**逻辑备份的一致性：** `pg_dump` 默认在一个可重复读事务里导出（`--snapshot`），保证数据一致；加 `--no-synchronized-snapshots` 会破坏一致性。

### 17.2 物理备份：pg_basebackup

```bash
# 在线全量备份（plain 格式，可直接启动）
pg_basebackup -h 10.0.0.1 -U repl_user -D /backup/base \
  -Fp -Xs -P -R -c fast

# tar + gzip
pg_basebackup -h 10.0.0.1 -U repl_user -D /backup/base.tar.gz \
  -Ft -z -Xs -P

# 备份期间的一致性：pg_basebackup 会做一次 CHECKPOINT
```

**PG 17+ 增量备份：**

```bash
pg_basebackup -h 10.0.0.1 -U repl_user -D /backup/inc1 \
  -Fp -Xs -P --incremental=/backup/base/backup_manifest
```

> 增量备份需要父备份的 `backup_manifest`。恢复时按链依次 `pg_combinebackup`。

### 17.3 WAL 归档

```ini
# postgresql.conf
wal_level = replica
archive_mode = on
archive_command = 'test ! -f /archive/%f && cp %p /archive/%f'
# 或 archive_library（PG 15+，用共享库）
archive_timeout = 300          # 最多 5 分钟强切一个 WAL 段（低写入量时保证 RPO）
```

```sql
-- 归档状态
SELECT * FROM pg_stat_archiver;
-- failed_count 持续增长 = 归档失败 = WAL 堆积 = 磁盘报警

-- 手动归档（测试）
SELECT pg_switch_wal();
```

> 🔥 **归档失败的连锁反应**：`archive_command` 失败 → WAL 不能删 → `pg_wal` 暴涨 → 磁盘满 → 数据库只读/崩溃。**必须监控 `pg_stat_archiver.failed_count` 和 `pg_wal` 大小。**

### 17.4 PITR（时间点恢复）

**场景：** 10:30 误删了一张表，需要恢复到 10:29:59。

**步骤：**

```bash
# 1) 停库，清空数据目录（保留备份）
pg_ctl stop -m fast
mv /var/lib/postgresql/16/main /var/lib/postgresql/16/main_broken

# 2) 恢复基础备份
cp -r /backup/base /var/lib/postgresql/16/main
chown -R postgres:postgres /var/lib/postgresql/16/main

# 3) 配置恢复目标
cat >> /var/lib/postgresql/16/main/postgresql.auto.conf <<'EOF'
restore_command = 'cp /archive/%f %p'
recovery_target_time = '2025-06-01 10:29:59+08'
recovery_target_action = 'promote'
EOF

# 4) 创建恢复信号文件（12+）
touch /var/lib/postgresql/16/main/recovery.signal

# 5) 启动（会回放 WAL 到目标时间点后自动 promote）
pg_ctl -D /var/lib/postgresql/16/main start
```

```sql
-- 6) 验证
SELECT now(), pg_is_in_recovery();      -- 应为 false
SELECT count(*) FROM app.orders WHERE created_at < '2025-06-01 10:30:00';
```

**恢复目标参数：**

| 参数 | 说明 |
|---|---|
| `recovery_target_time` | 时间点（最常用） |
| `recovery_target_lsn` | WAL 位点（最精确） |
| `recovery_target_xid` | 事务号 |
| `recovery_target_name` | 恢复点名称（`pg_create_restore_point('before_migration')`） |
| `recovery_target_inclusive` | 是否包含目标点（默认 true） |
| `recovery_target_action` | `pause`（暂停，可检查）、`promote`（提升为主）、`shutdown`（关闭） |

```sql
-- 打恢复点（做危险操作前必打）
SELECT pg_create_restore_point('before_2025_migration');
```

### 17.5 备份工具对比

| 工具 | 类型 | 增量 | 并行 | 云对象存储 | 说明 |
|---|---|---|---|---|---|
| `pg_dump` | 逻辑 | ❌ | `-Fd -j` | ❌ | 单库、跨版本 |
| `pg_dumpall` | 逻辑 | ❌ | ❌ | ❌ | 全实例 |
| `pg_basebackup` | 物理 | 17+ | ❌ | ❌ | 简单可靠 |
| **pgBackRest** | 物理 | ✅ | ✅ | ✅ S3/Azure/GCS | **生产首选** |
| **Barman** | 物理 | ✅ | ✅ | ✅ | 企业常用，支持异地 |
| `wal-g` | 物理 | ✅ | ✅ | ✅ | 云原生，轻量 |
| `pg_probackup` | 物理 | ✅ | ✅ | ❌ | Postgres Pro 出品 |

```bash
# pgBackRest 典型流程
pgbackrest --stanza=main --type=full backup
pgbackrest --stanza=main --type=incr backup
pgbackrest --stanza=main info
pgbackrest --stanza=main --type=time "--target=2025-06-01 10:29:59+08" restore
```

### 17.6 备份策略模板

| 项 | 建议 |
|---|---|
| 全备 | 每周一次（pgBackRest full） |
| 增量 | 每天一次（incr/diff） |
| WAL 归档 | 持续（RPO 取决于 `archive_timeout`，一般 1–5 分钟） |
| 保留 | 全备 4 周 + 月备 12 个月 + WAL 至少覆盖最老全备 |
| 异地 | 至少一份异地/对象存储 |
| 验证 | 每月做一次**真实恢复演练**（恢复到临时实例并跑校验 SQL） |
| 校验 | `pg_verifybackup`（13+）校验备份完整性；`pg_checksums` 校验页校验和 |

```bash
# 备份完整性校验
pg_verifybackup /backup/base

# 页校验和（initdb -k 才有）
pg_checksums -D /var/lib/postgresql/16/main --check
```

> **备份三问**（每次演练都要回答）：
> 1. 从备份恢复到可用状态要多久？（RTO 实测）
> 2. 最坏情况丢多少数据？（RPO 实测）
> 3. 恢复出来的数据对不对？（业务校验 SQL）

---

# 第 3 部分：运维

## 18. 安装与核心参数配置

### 18.1 配置文件的优先级

```
postgresql.auto.conf   ← ALTER SYSTEM 写入，优先级最高
       ↓
postgresql.conf        ← 主配置
       ↓
命令行参数（pg_ctl -o / postmaster -c）
       ↓
内置默认值（pg_settings.boot_val / reset_val）
```

> 排查"参数为什么不生效"，第一件事就是查 `postgresql.auto.conf` 和 `pg_settings.source`。

```sql
-- 看参数当前值、默认值、来源、是否需要重启
SELECT name, setting, unit, boot_val, reset_val, source, sourcefile, pending_restart
FROM pg_settings
WHERE name IN ('shared_buffers','work_mem','max_connections','wal_level');
```

`source` 的取值：`default` / `configuration file` / `environment variable` / `command line` / `database` / `user` / `client` / `override` / `session`。

### 18.2 参数的生效方式

| 类型 | 生效方式 | 例子 |
|---|---|---|
| `postmaster` | **必须重启** | `shared_buffers`、`max_connections`、`wal_level`、`max_wal_senders` |
| `sighup` | `reload` 即可 | `work_mem`、`log_min_duration_statement`、`archive_command` |
| `user` / `superuser` | 会话内 `SET` 立即生效 | `search_path`、`statement_timeout`、`work_mem` |

```sql
-- 判断某个参数需要怎么改
SELECT name, context, pending_restart FROM pg_settings WHERE name = 'shared_buffers';
-- context: postmaster / sighup / backend / superuser / user

-- 在线修改并持久化
ALTER SYSTEM SET work_mem = '64MB';
SELECT pg_reload_conf();          -- sighup 参数重载
SHOW work_mem;

-- 改回默认
ALTER SYSTEM RESET work_mem;
SELECT pg_reload_conf();

-- 会话级/事务级
SET work_mem = '256MB';
SET LOCAL work_mem = '256MB';     -- 仅当前事务（连接池友好）
```

### 18.3 pg_hba.conf

**格式：** `类型 数据库 用户 地址 认证方式 [选项]`

```
# TYPE  DATABASE        USER            ADDRESS                 METHOD
local   all             postgres                                peer          # 本机 unix socket
local   all             all                                     scram-sha-256
host    all             all             127.0.0.1/32            scram-sha-256
host    all             all             10.0.0.0/24             scram-sha-256
host    replication     repl_user       10.0.0.0/24             scram-sha-256
hostssl all             app_user        0.0.0.0/0               scram-sha-256
host    all             all             0.0.0.0/0               reject        # 兜底拒绝
```

| 认证方式 | 说明 |
|---|---|
| `trust` | 不验证（只用于本地开发，**生产禁止**） |
| `peer` | 用操作系统用户名匹配数据库用户（仅 unix socket） |
| `ident` | 通过 ident 服务映射（少用） |
| `scram-sha-256` | **推荐**（PG 10+，14 起为默认） |
| `md5` | 老方式，不安全，建议淘汰 |
| `cert` | 客户端证书认证 |
| `ldap` / `radius` / `pam` | 外部认证 |
| `gss` / `sspi` | Kerberos/Windows 域认证 |

改完 `pg_hba.conf` 执行 `SELECT pg_reload_conf();`（不需要重启）。

> ⚠️ **`pg_hba.conf` 的顺序是从上到下匹配，第一条命中即生效**。把 `host all all 0.0.0.0/0 trust` 写在最前面，等于给全世界开了后门。

### 18.4 核心参数表

**内存与连接：**

| 参数 | 默认 | 建议 | 说明 |
|---|---|---|---|
| `shared_buffers` | 128MB | 内存 × 25%（8–32GB 常见） | PG 自己的缓存 |
| `effective_cache_size` | 4GB | 内存 × 50%–75% | 只影响优化器估算 |
| `work_mem` | 4MB | 64–256MB | 每个排序/哈希节点 |
| `maintenance_work_mem` | 64MB | 1–2GB | VACUUM/建索引 |
| `max_connections` | 100 | 200–500（配合 pgbouncer） | 每连接约 5–10MB |
| `temp_buffers` | 8MB | 32–64MB | 临时表缓存 |
| `wal_buffers` | -1（自动） | 16MB | |

**WAL 与检查点：**

| 参数 | 默认 | 建议 | 说明 |
|---|---|---|---|
| `wal_level` | replica | replica / logical | 逻辑复制要 logical |
| `max_wal_size` | 1GB | 4–16GB | 太小 → checkpoint 频繁；太大 → 恢复慢 |
| `min_wal_size` | 80MB | 1–2GB | |
| `checkpoint_timeout` | 5min | 15–30min | |
| `checkpoint_completion_target` | 0.9 | 0.9 | 平滑刷脏 |
| `wal_compression` | off | on（或 lz4，15+） | 减少 WAL 体积 |
| `synchronous_commit` | on | on | 性能敏感可 off（可能丢数据） |
| `full_page_writes` | on | on | **不要关**，否则崩溃可能坏页 |

**查询规划器：**

| 参数 | 默认 | 建议（SSD） | 说明 |
|---|---|---|---|
| `random_page_cost` | 4.0 | **1.1** | SSD 随机读接近顺序读，必须调低 |
| `seq_page_cost` | 1.0 | 1.0 | |
| `effective_io_concurrency` | 1（16 起 16） | SSD 200 | 预读并发 |
| `default_statistics_target` | 100 | 100–500 | 统计精度 |
| `enable_partition_pruning` | on | on | |
| `jit` | on（11+ 且 cost 高时） | 短查询建议 `off` | 短查询开 JIT 反而慢 |
| `max_parallel_workers_per_gather` | 2 | 2–4 | 并行度 |

**自动清理：**

| 参数 | 默认 | 建议 | 说明 |
|---|---|---|---|
| `autovacuum` | on | on | **绝对不能关** |
| `autovacuum_max_workers` | 3 | 4–8（大表多时） | |
| `autovacuum_naptime` | 1min | 30s–1min | |
| `autovacuum_vacuum_scale_factor` | 0.2 | 0.05（大表） | 死行占比达 20% 触发 |
| `autovacuum_vacuum_threshold` | 50 | 1000 | |
| `autovacuum_vacuum_cost_limit` | 200 | 1000–2000 | 提高清理速度 |
| `autovacuum_freeze_max_age` | 2 亿 | 4 亿（谨慎） | |

**日志：**

| 参数 | 建议 |
|---|---|
| `logging_collector` | on |
| `log_min_duration_statement` | 500ms–1s（OLTP） |
| `log_checkpoints` | on |
| `log_lock_waits` | on |
| `log_autovacuum_min_duration` | 1s |
| `log_temp_files` | 10MB（发现磁盘排序） |
| `log_line_prefix` | `'%m [%p] %q%u@%d/%a '` |

### 18.5 配置模板（按规格）

**8 核 / 32GB / SSD：**

```ini
shared_buffers = 8GB
effective_cache_size = 24GB
work_mem = 64MB
maintenance_work_mem = 2GB
max_connections = 300
wal_buffers = 16MB
max_wal_size = 8GB
min_wal_size = 2GB
checkpoint_timeout = 15min
checkpoint_completion_target = 0.9
random_page_cost = 1.1
effective_io_concurrency = 200
default_statistics_target = 200
autovacuum_max_workers = 6
autovacuum_vacuum_cost_limit = 2000
log_min_duration_statement = 800ms
log_checkpoints = on
log_lock_waits = on
log_line_prefix = '%m [%p] %q%u@%d/%a '
shared_preload_libraries = 'pg_stat_statements'
pg_stat_statements.max = 10000
pg_stat_statements.track = all
```

---

## 19. 用户权限与安全

### 19.1 角色模型

PG 里 **用户（user）= 可以登录的角色（role）**，统一叫 role。

```sql
-- 建用户
CREATE ROLE app_user LOGIN PASSWORD 'App#2024' CONNECTION LIMIT 50;
-- 建组角色（不能登录）
CREATE ROLE app_read NOLOGIN;
CREATE ROLE app_write NOLOGIN;

-- 加入组
GRANT app_read TO app_user;
GRANT app_write TO app_user;

-- 角色属性
ALTER ROLE app_user SET search_path = app, public;
ALTER ROLE app_user SET statement_timeout = '30s';
ALTER ROLE app_user SET idle_in_transaction_session_timeout = '5min';
```

**角色属性：**

| 属性 | 说明 |
|---|---|
| `SUPERUSER` / `NOSUPERUSER` | 超级用户（绕过所有权限检查，**生产严格控制**） |
| `CREATEDB` / `NOCREATEDB` | 能建库 |
| `CREATEROLE` / `NOCREATEROLE` | 能建角色（15+ 引入 `ADMIN` 权限细分） |
| `REPLICATION` | 能做复制 |
| `BYPASSRLS` | 绕过行级安全 |
| `INHERIT` / `NOINHERIT` | 是否自动继承组权限 |
| `LOGIN` / `NOLOGIN` | 能否登录 |
| `VALID UNTIL` | 过期时间 |
| `CONNECTION LIMIT` | 并发连接上限 |

```sql
-- 查看角色
SELECT rolname, rolsuper, rolcreatedb, rolcanlogin, rolconnlimit FROM pg_roles;
\du
```

### 19.2 权限层级

```
实例
└── 数据库（CONNECT / CREATE / TEMPORARY）
    └── schema（USAGE / CREATE）
        └── 表（SELECT / INSERT / UPDATE / DELETE / TRUNCATE / REFERENCES / TRIGGER）
        │   └── 列（SELECT(col) / UPDATE(col) / INSERT(col)）
        ├── 序列（USAGE / SELECT / UPDATE）
        ├── 函数（EXECUTE）
        ├── 类型（USAGE）
        └── schema 内对象
```

```sql
-- 数据库级
GRANT CONNECT ON DATABASE shop TO app_user;

-- schema 级
GRANT USAGE ON SCHEMA app TO app_user;
GRANT CREATE ON SCHEMA app TO app_owner;

-- 表级
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA app TO app_user;
GRANT SELECT ON app.orders TO report_user;

-- 序列
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA app TO app_user;

-- 函数
GRANT EXECUTE ON FUNCTION app.add_tax(numeric, numeric) TO app_user;

-- 列级权限（细粒度，敏感字段）
GRANT SELECT (id, order_no, amount) ON app.orders TO report_user;
-- 此时 SELECT * 会报错，必须列名显式列出

-- 撤销
REVOKE DELETE ON app.orders FROM app_user;
REVOKE ALL ON app.orders FROM PUBLIC;
```

### 19.3 默认权限（ALTER DEFAULT PRIVILEGES）

**问题**：`GRANT SELECT ON ALL TABLES` 只对**已存在**的表生效，新建的表没权限。

```sql
-- 让 app_owner 以后新建的表自动授权给 app_user
ALTER DEFAULT PRIVILEGES FOR ROLE app_owner IN SCHEMA app
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_user;

ALTER DEFAULT PRIVILEGES FOR ROLE app_owner IN SCHEMA app
  GRANT USAGE, SELECT ON SEQUENCES TO app_user;

-- 注意：只对"执行这条命令的角色所建的对象"生效（FOR ROLE 指定）
```

### 19.4 public schema 的变化（PG 15）

- **PG 14 及以前**：任何用户都能在 `public` schema 里建对象（`CREATE` 授给了 `PUBLIC`）；
- **PG 15 起**：默认**收回** `PUBLIC` 的 `CREATE` 权限，只有数据库属主能建。

```sql
-- 如果确实需要（不建议）
GRANT CREATE ON SCHEMA public TO app_user;

-- 建议：业务对象一律放独立 schema，public 只留给扩展
CREATE SCHEMA app OWNER app_owner;
```

### 19.5 行级安全（RLS）

多租户场景的杀手锏：**同一条 SQL，不同用户只看到自己的数据**。

```sql
ALTER TABLE app.orders ENABLE ROW LEVEL SECURITY;

-- 策略：租户隔离
CREATE POLICY p_tenant ON app.orders
  USING (tenant_id = current_setting('app.tenant_id')::bigint)
  WITH CHECK (tenant_id = current_setting('app.tenant_id')::bigint);

-- 应用连接时设置租户
SET app.tenant_id = '42';
SELECT * FROM app.orders;       -- 只返回 tenant_id = 42 的行

-- 允许特定角色看全部
CREATE POLICY p_admin ON app.orders FOR ALL TO admin_user USING (true);

-- 强制表属主也受策略约束（默认属主绕过 RLS）
ALTER TABLE app.orders FORCE ROW LEVEL SECURITY;
```

> ⚠️ **RLS 的两个坑**：
> 1. **表属主默认绕过 RLS**，要用 `FORCE ROW LEVEL SECURITY`；
> 2. **超级用户和 `BYPASSRLS` 角色永远绕过**，应用账号绝不能给这两个属性。

### 19.6 密码与认证

```sql
-- 密码加密方式（14+ 默认 scram-sha-256）
SHOW password_encryption;                 -- scram-sha-256
SET password_encryption = 'scram-sha-256';
ALTER ROLE app_user PASSWORD 'NewPwd#2025';

-- 密码有效期
ALTER ROLE app_user VALID UNTIL '2026-01-01';

-- 查看密码加密方式（pg_authid 需超级用户）
SELECT rolname, substr(rolpassword, 1, 14) FROM pg_authid WHERE rolname = 'app_user';
-- SCRAM-SHA-256$...
```

**SSL/TLS：**

```ini
ssl = on
ssl_cert_file = '/etc/postgresql/server.crt'
ssl_key_file  = '/etc/postgresql/server.key'
ssl_min_protocol_version = 'TLSv1.2'
```

```bash
psql "host=db.example.com dbname=shop user=app_user sslmode=verify-full sslrootcert=/etc/ca.crt"
```

| `sslmode` | 说明 |
|---|---|
| `disable` | 不加密 |
| `require` | 加密但不验证证书 |
| `verify-ca` | 验证 CA |
| `verify-full` | **验证 CA + 主机名（推荐）** |

### 19.7 审计

```sql
-- pgaudit 扩展（需要 shared_preload_libraries）
CREATE EXTENSION pgaudit;
```

```ini
shared_preload_libraries = 'pgaudit'
pgaudit.log = 'write, ddl'          # read, write, function, role, ddl, misc
pgaudit.log_relation = on
pgaudit.log_catalog = off
```

**轻量替代方案**（不用扩展）：

```sql
-- 记录所有 DDL
ALTER DATABASE shop SET log_statement = 'ddl';
-- 记录慢语句（含参数）
ALTER SYSTEM SET log_min_duration_statement = '1s';
-- 事件触发器记录 DDL 到表里（第 13 章）
```

### 19.8 安全基线清单

| 项 | 要求 |
|---|---|
| 认证 | `scram-sha-256`，禁用 `trust`/`md5` |
| 网络 | `listen_addresses` 只监听内网；`pg_hba.conf` 白名单，末尾 `reject` |
| 超级用户 | 只保留 1 个（`postgres`），日常运维用有权限的普通角色 |
| 应用账号 | **不给 SUPERUSER / CREATEDB / CREATEROLE / BYPASSRLS** |
| `search_path` | 固定为受控 schema，禁止包含可写 schema 在前 |
| 密码 | 强密码 + 定期更换 + `VALID UNTIL` |
| 传输 | TLS（`verify-full`） |
| 静态 | 磁盘/云盘加密；敏感列用 `pgcrypto` 加密 |
| 备份 | 加密存储；恢复环境隔离 |
| 补丁 | 跟随小版本（每季度），关注 CVE |
| 审计 | DDL + 敏感表 DML（pgaudit 或触发器） |
| 权限最小化 | 列级权限控制敏感字段；RLS 做租户隔离 |

---

## 20. 日志与诊断体系

### 20.1 日志配置

```ini
logging_collector = on
log_directory = 'log'                 # 相对 PGDATA，或绝对路径
log_filename = 'postgresql-%Y-%m-%d_%H%M%S.log'
log_rotation_age = 1d
log_rotation_size = 100MB
log_truncate_on_rotation = on

log_line_prefix = '%m [%p] %q%u@%d/%a '
# %m 时间戳  %p pid  %q 会话结束  %u 用户  %d 库  %a 应用名  %h 客户端IP  %l 会话行号

log_min_duration_statement = 800ms     # 慢 SQL
log_statement = 'none'                  # none/ddl/mod/all（all 性能影响大）
log_checkpoints = on
log_lock_waits = on
log_temp_files = 10MB
log_autovacuum_min_duration = 1000
log_error_verbosity = default
log_connections = on
log_disconnections = on
```

**CSV 日志**（方便导入分析）：

```ini
log_destination = 'csvlog'
logging_collector = on
```

```sql
-- 从日志文件建外部表分析（需要 file_fdw）
CREATE EXTENSION file_fdw;
CREATE FOREIGN TABLE pg_log (
  log_time timestamptz, user_name text, database_name text, process_id int,
  connection_from text, session_id text, session_line_num bigint,
  command_tag text, session_start_time timestamptz, virtual_transaction_id text,
  transaction_id bigint, error_severity text, sql_state_code text,
  message text, detail text, hint text, internal_query text,
  internal_query_pos int, context text, query text, query_pos int,
  location text, application_name text
) SERVER log_srv OPTIONS (filename 'log/postgresql.csv', format 'csv');
```

### 20.2 auto_explain（自动记录慢计划）

```ini
shared_preload_libraries = 'auto_explain'
auto_explain.log_min_duration = '1s'
auto_explain.log_analyze = on
auto_explain.log_buffers = on
auto_explain.log_timing = on
auto_explain.log_nested_statements = on
```

> **这是 PG 排查慢 SQL 的神器**：不需要复现，日志里直接有带 `ANALYZE` 的执行计划。

### 20.3 pg_stat_statements

```ini
shared_preload_libraries = 'pg_stat_statements'
pg_stat_statements.max = 10000
pg_stat_statements.track = all          # top（默认）/ all（含嵌套）
pg_stat_statements.track_utility = on
```

```sql
CREATE EXTENSION pg_stat_statements;

-- Top 10 按总耗时
SELECT round(total_exec_time::numeric, 2) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       calls,
       round(100.0 * total_exec_time / sum(total_exec_time) OVER (), 2) AS pct,
       rows,
       left(query, 100) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;

-- 按平均耗时
SELECT round(mean_exec_time::numeric,2) AS mean_ms, calls, left(query,100)
FROM pg_stat_statements WHERE calls > 10
ORDER BY mean_exec_time DESC LIMIT 10;

-- 按 I/O
SELECT shared_blks_read, shared_blks_hit, temp_blks_written, left(query,80)
FROM pg_stat_statements ORDER BY shared_blks_read DESC LIMIT 10;

-- 重置
SELECT pg_stat_statements_reset();
```

| 字段 | 含义 |
|---|---|
| `calls` | 执行次数 |
| `total_exec_time` / `mean_exec_time` | 总/平均执行时间（ms） |
| `rows` | 返回/影响行数 |
| `shared_blks_hit/read` | 共享缓冲区命中/读盘块数 |
| `temp_blks_written` | 临时文件写入（说明 work_mem 不够） |
| `wal_bytes` | 产生的 WAL 量 |

### 20.4 会话与实时诊断

```sql
-- 当前所有会话（排除自己）
SELECT pid, usename, application_name, client_addr, state,
       now() - xact_start AS xact_age,
       now() - query_start AS query_age,
       wait_event_type, wait_event,
       left(query, 100) AS query
FROM pg_stat_activity
WHERE backend_type = 'client backend'
ORDER BY query_start;

-- 会话状态说明
-- active                  正在执行
-- idle                    空闲（连接挂着）
-- idle in transaction     ⚠️ 事务中空闲（最危险，阻止 vacuum）
-- idle in transaction (aborted)
-- fastpath function call
-- disabled

-- 长事务（> 5 分钟）
SELECT pid, usename, state, now() - xact_start AS age, left(query,80)
FROM pg_stat_activity
WHERE xact_start IS NOT NULL AND now() - xact_start > interval '5 minutes'
ORDER BY age DESC;

-- 杀掉（先 cancel 再 terminate）
SELECT pg_cancel_backend(12345);
SELECT pg_terminate_backend(12345);

-- 按状态统计连接数
SELECT state, count(*) FROM pg_stat_activity GROUP BY state;
```

### 20.5 进度视图（12+）

```sql
SELECT * FROM pg_stat_progress_vacuum;          -- VACUUM 进度
SELECT * FROM pg_stat_progress_create_index;    -- 建索引进度
SELECT * FROM pg_stat_progress_copy;            -- COPY 进度（14+）
SELECT * FROM pg_stat_progress_basebackup;      -- 备份进度（13+）
SELECT * FROM pg_stat_progress_cluster;         -- CLUSTER/VACUUM FULL 进度
SELECT * FROM pg_stat_progress_analyze;         -- ANALYZE 进度（13+）
```

### 20.6 其他诊断工具

| 工具/视图 | 用途 |
|---|---|
| `pg_stat_io`（16+） | 按后端类型/对象统计 I/O（读、写、扩展、fsync） |
| `pg_stat_wal`（14+） | WAL 生成速率 |
| `pg_stat_bgwriter` / `pg_stat_checkpointer`（17+） | 检查点与刷脏统计 |
| `pg_wait_events`（17+） | 等待事件说明字典 |
| `pg_locks` + `pg_blocking_pids()` | 锁与阻塞 |
| `pg_stat_replication` | 复制状态 |
| `pg_stat_archiver` | 归档状态 |
| `pg_stat_user_tables` | 表的读写/死行/autovacuum 时间 |
| `pg_stat_user_indexes` | 索引使用率 |
| `pg_waldump` | 解析 WAL（排查逻辑复制/恢复问题） |
| `pgBadger` | 日志分析报告（HTML） |
| `pgmetrics` / `pgcenter` | 一键采集指标 |
| `pg_activity` / `pg_top` | 类 top 的实时监控 |

---

## 21. VACUUM 与膨胀治理

> **这一章是 PostgreSQL 运维的核心。** PG 的 MVCC 决定了很多运维动作都围绕 VACUUM 展开。

### 21.1 VACUUM 到底做什么

| 动作 | 说明 |
|---|---|
| 回收死元组 | 把死行占用的空间标记为可用（**不还给操作系统**） |
| 清理索引死项 | 索引里的死指针也要清，否则索引膨胀、扫得更慢 |
| 更新可见性映射（VM） | 把干净页标记 all-visible，让 index-only scan 生效 |
| 冻结（freeze） | 把老事务号标记为 frozen，防止 xid 回卷 |
| 更新统计信息（`VACUUM ANALYZE`） | 让优化器有准确估算 |

```sql
VACUUM app.orders;                    -- 普通清理（在线，不阻塞读写）
VACUUM ANALYZE app.orders;            -- 清理 + 收集统计
VACUUM FULL app.orders;               -- ⚠️ 重写整表，ACCESS EXCLUSIVE 锁，磁盘要双倍
VACUUM FREEZE app.orders;             -- 强制冻结
VACUUM (VERBOSE, ANALYZE) app.orders;
```

### 21.2 autovacuum 参数

| 参数 | 默认 | 说明 |
|---|---|---|
| `autovacuum` | on | **绝不能关**（关了必然膨胀 + xid 回卷） |
| `autovacuum_max_workers` | 3 | 同时清理的表数 |
| `autovacuum_naptime` | 1min | 调度间隔 |
| `autovacuum_vacuum_threshold` | 50 | 死行数下限 |
| `autovacuum_vacuum_scale_factor` | 0.2 | 死行比例（大表要调小！） |
| `autovacuum_analyze_threshold` | 50 | |
| `autovacuum_analyze_scale_factor` | 0.1 | |
| `autovacuum_vacuum_insert_threshold` / `_scale_factor`（13+） | 1000 / 0.2 | 只插入的表也要清理（否则 VM 不更新） |
| `autovacuum_vacuum_cost_delay` | 2ms | 每次 I/O 后休眠（越大越慢越温和） |
| `autovacuum_vacuum_cost_limit` | 200 | 每轮可用的 I/O "预算" |
| `autovacuum_freeze_max_age` | 2 亿 | 超过后强制 autovacuum freeze |
| `autovacuum_multixact_freeze_max_age` | 4 亿 | 多事务冻结阈值 |

**autovacuum 何时触发一张表：**

```
死行数 > autovacuum_vacuum_threshold + autovacuum_vacuum_scale_factor × 表行数
```

> 🔥 **大表（1 亿行）用默认 0.2，要死 2000 万行才触发** —— 这期间表已经膨胀得不像样了。**大表必须按表设置**：
> ```sql
> ALTER TABLE big_table SET (autovacuum_vacuum_scale_factor = 0.01,
>                            autovacuum_vacuum_threshold = 10000,
>                            autovacuum_analyze_scale_factor = 0.005);
> ```

### 21.3 长事务为什么阻止 VACUUM

```
事务 A（RR，快照 xid=1000）还在跑
事务 B 删除了 100 万行（xid=2000）
VACUUM 想回收这些死行 → 但事务 A 的快照可能还要看到它们 → 不能回收
```

**"最老快照"之后的所有死行都无法清理。** 所以：

| 现象 | 后果 |
|---|---|
| `idle in transaction` 挂几小时 | 全库死行都无法回收 → 全库膨胀 |
| 逻辑复制槽未推进 | WAL 堆积（另一类问题） |
| 长查询（大报表） | 同上 |

```sql
-- 找出"最老事务"（决定全库 VACUUM 水位）
SELECT pid, usename, state, backend_xmin,
       now() - xact_start AS age, left(query, 80)
FROM pg_stat_activity
WHERE backend_xmin IS NOT NULL
ORDER BY age DESC LIMIT 10;

-- 查看有活跃快照的槽（复制槽也会钉住 xmin）
SELECT slot_name, active, restart_lsn,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots;

-- 必备参数
ALTER SYSTEM SET idle_in_transaction_session_timeout = '10min';
ALTER SYSTEM SET statement_timeout = '300s';       -- 按业务调整
```

### 21.4 膨胀测量

**方法一：粗略估算（不装扩展）**

```sql
-- 表膨胀率估算
SELECT relname,
       n_live_tup, n_dead_tup,
       round(100.0 * n_dead_tup / nullif(n_live_tup + n_dead_tup, 0), 2) AS dead_pct,
       pg_size_pretty(pg_relation_size(relid)) AS heap_size,
       pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
       last_vacuum, last_autovacuum, last_analyze
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC LIMIT 20;
```

**方法二：精确（pgstattuple 扩展）**

```sql
CREATE EXTENSION pgstattuple;

-- 表的真实膨胀
SELECT * FROM pgstattuple('app.orders');
-- tuple_count / tuple_len / dead_tuple_count / dead_tuple_len / free_space / table_len

SELECT table_len, tuple_len, dead_tuple_len, free_space,
       round(100.0 * dead_tuple_len / nullif(table_len,0), 2) AS dead_pct,
       round(100.0 * free_space / nullif(table_len,0), 2)    AS free_pct
FROM pgstattuple('app.orders');

-- 索引膨胀
SELECT * FROM pgstatindex('idx_orders_created');
-- avg_leaf_density 低于 50% 就该重建了
```

> `pgstattuple` 会**全表扫描**，大表很慢。用 `pgstattuple_launch_procs` 或采样版本 `pgstatginindex`，或只在排查时用。

### 21.5 膨胀治理手段

| 手段 | 锁 | 停机 | 适用 |
|---|---|---|---|
| `VACUUM` | 无（SHARE UPDATE EXCLUSIVE） | 不停机 | 日常，回收空间给新行复用 |
| `VACUUM FULL` | **ACCESS EXCLUSIVE** | **全表阻塞** | 小表、可停机窗口 |
| `CLUSTER` | ACCESS EXCLUSIVE | 阻塞 | 顺带按索引重排 |
| **`pg_repack --table`** | 短暂锁 | **几乎不停机** | **生产大表首选** |
| `pg_squeeze` | 短锁 | 不停机 | 另一种在线重组 |
| 分区表 `DROP PARTITION` | 无 | 秒级 | **历史数据清理最优解** |
| 调 `fillfactor` + 加强 autovacuum | 无 | 无 | 预防 |

```bash
# pg_repack 在线重建
pg_repack -h 127.0.0.1 -U postgres -d shop --table app.orders --no-superuser-check
pg_repack -h 127.0.0.1 -U postgres -d shop --index idx_orders_created
```

```sql
-- VACUUM FULL 的正确用法（小表或维护窗口）
BEGIN;
SET LOCAL lock_timeout = '5s';        -- 拿不到锁就放弃，别把表锁死
VACUUM FULL app.small_table;
COMMIT;
```

> ⚠️ `VACUUM FULL` 需要**约等于表大小的额外磁盘空间**（重写整个表），磁盘紧张时不要做。

### 21.6 事务号回卷（XID Wraparound）

**原理：** 事务号是 32 位，约 21 亿个，循环使用。PG 通过"冻结"老事务号来避免混淆。如果冻结跟不上，事务号用完，PG 会**强制进入只读模式保护数据**。

```sql
-- 关键监控：数据库的冻结年龄
SELECT datname, age(datfrozenxid) AS xid_age,
       round(100.0 * age(datfrozenxid) / 2000000000, 2) AS pct_to_wraparound,
       mxid_age(relfrozenxid)  -- 这里不对，多事务要看 pg_database
FROM pg_database
ORDER BY age(datfrozenxid) DESC;

-- 多事务年龄
SELECT datname, mxid_age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;

-- 最老的表
SELECT c.relname, s.n_live_tup, age(c.relfrozenxid) AS xid_age
FROM pg_class c JOIN pg_stat_user_tables s ON s.relid = c.oid
WHERE c.relkind = 'r'
ORDER BY age(c.relfrozenxid) DESC LIMIT 20;
```

| 阈值 | 状态 | 处理 |
|---|---|---|
| < 10 亿 | 正常 | |
| 15 亿（`1,500,000,000`） | ⚠️ 告警 | 检查 autovacuum 是否正常工作、是否有长事务 |
| 18–20 亿 | 🔴 危险 | 手工 `VACUUM FREEZE` 大表（分批） |
| 20 亿+ | 接近 21 亿 | PG 开始拒绝新事务：`database is not accepting commands to avoid wraparound data loss` |
| 超过 2^31 | 💀 停机 | 只能单用户模式 `postgres --single` 手工 VACUUM（极危险，可能需从备份恢复） |

**紧急处理（进入危险区间）：**

```bash
# 停掉所有应用连接，进单用户模式
pg_ctl stop -m fast
postgres --single -D /var/lib/postgresql/16/main shop
# 在单用户模式里：
VACUUM FREEZE;
```

```sql
-- 更安全的做法：提前分批冻结大表
VACUUM FREEZE app.huge_table_2023;
VACUUM FREEZE app.huge_table_2024;
```

> 🔥 **xid 回卷是 PG 唯一会导致"整库不可写"的内置故障**，必须监控（这是每个 PG DBA 的必修课）。根因 99% 是：**长事务阻塞 vacuum** 或 **autovacuum 被关/参数太保守**。

### 21.7 膨胀治理检查清单

- [ ] `autovacuum` 是否开启？`autovacuum_max_workers` 够不够？
- [ ] 大表是否按表覆盖了 `scale_factor`（0.01–0.05）？
- [ ] 是否有 `idle in transaction`？（`idle_in_transaction_session_timeout`）
- [ ] 是否有长查询/长事务钉住 `backend_xmin`？
- [ ] 是否有复制槽未推进？
- [ ] `pg_stat_user_tables.last_autovacuum` 是否长时间为空/太旧？
- [ ] 高更新表 `fillfactor` 是否合适（80–90）？
- [ ] 索引 `avg_leaf_density` 是否 < 50%？
- [ ] 历史数据是否能按分区 `DROP` 而不是 `DELETE`？

---

## 22. 监控与日常巡检

### 22.1 每日巡检 10 条 SQL

```sql
-- 1) 版本与运行状态
SELECT version(), pg_postmaster_start_time(), now() - pg_postmaster_start_time() AS uptime;

-- 2) 连接数与使用率
SELECT count(*) AS total,
       count(*) FILTER (WHERE state = 'active') AS active,
       count(*) FILTER (WHERE state = 'idle in transaction') AS idle_in_tx,
       current_setting('max_connections')::int AS max_conn
FROM pg_stat_activity;

-- 3) 长事务 / 长时间空闲事务
SELECT pid, state, now() - xact_start AS xact_age, left(query, 80)
FROM pg_stat_activity
WHERE xact_start IS NOT NULL AND now() - xact_start > interval '5 minutes';

-- 4) 锁等待与阻塞
SELECT pid, pg_blocking_pids(pid) AS blockers, wait_event_type, wait_event,
       now() - query_start AS dur, left(query, 80)
FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0;

-- 5) 复制延迟
SELECT client_addr, state,
       pg_wal_lsn_diff(sent_lsn, replay_lsn) AS replay_lag_bytes,
       replay_lag
FROM pg_stat_replication;

-- 6) 归档状态
SELECT archived_count, failed_count, last_archived_time, last_failed_time
FROM pg_stat_archiver;

-- 7) WAL 占用与复制槽
SELECT pg_size_pretty(sum(size)) AS wal_total FROM pg_ls_waldir();
SELECT slot_name, active,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots;

-- 8) 事务号年龄
SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY 2 DESC LIMIT 5;

-- 9) 膨胀 Top 10
SELECT relname, n_live_tup, n_dead_tup,
       round(100.0*n_dead_tup/nullif(n_live_tup+n_dead_tup,0),1) AS dead_pct,
       pg_size_pretty(pg_total_relation_size(relid)) AS size,
       last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC LIMIT 10;

-- 10) 慢 SQL Top 10
SELECT round(total_exec_time::numeric,1) AS total_ms, calls,
       round(mean_exec_time::numeric,1) AS mean_ms, left(query, 100)
FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;
```

### 22.2 健康指标与阈值

| 指标 | 健康值 | 告警阈值 | 采集方式 |
|---|---|---|---|
| 缓冲区命中率 | > 99% | < 95% | `pg_stat_database.blks_hit / (hit+read)` |
| 连接使用率 | < 70% | > 85% | `pg_stat_activity` vs `max_connections` |
| `idle in transaction` | 0 | > 1 个持续 5 分钟 | `pg_stat_activity` |
| 事务号年龄 | < 10 亿 | > 15 亿 | `age(datfrozenxid)` |
| 复制延迟 | < 1s | > 10s | `pg_stat_replication` |
| 归档失败 | 0 | > 0 持续 | `pg_stat_archiver.failed_count` |
| WAL 目录大小 | < 20% 磁盘 | > 40% | `pg_ls_waldir()` |
| 死行比例 | < 10% | > 30% | `pg_stat_user_tables` |
| checkpoint 频率（`req`） | 少见 | 频繁 | `pg_stat_bgwriter` |
| 临时文件写入 | 0 | 持续增长 | `pg_stat_database.temp_bytes` |
| 磁盘使用率 | < 70% | > 85% | 系统监控 |

```sql
-- 缓存命中率
SELECT datname,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 2) AS hit_pct,
       xact_commit, xact_rollback,
       round(100.0 * xact_rollback / nullif(xact_commit + xact_rollback,0), 3) AS rollback_pct,
       tup_inserted, tup_updated, tup_deleted
FROM pg_stat_database
WHERE datname NOT IN ('template0','template1');
```

### 22.3 监控栈

**主流方案：**

```
PostgreSQL
   ├── postgres_exporter ──▶ Prometheus ──▶ Grafana（仪表盘 + 告警）
   ├── pg_stat_statements ──▶ 慢 SQL 分析
   ├── 日志 ──▶ pgBadger / Loki
   └── 云监控（RDS 自带）
```

```bash
# postgres_exporter 启动（需要监控账号）
CREATE ROLE monitor LOGIN PASSWORD 'xxx' CONNECTION LIMIT 3;
GRANT pg_monitor TO monitor;

DATA_SOURCE_NAME="postgresql://monitor:xxx@localhost:5432/postgres?sslmode=disable" \
  ./postgres_exporter --web.listen-address=:9187
```

**必备 Grafana 面板（社区有现成的 PostgreSQL dashboard）：**

- QPS / TPS（`xact_commit + xact_rollback`）
- 连接数（总量、按状态）
- 缓冲区命中率
- 复制延迟
- 事务号年龄
- 表/索引膨胀 Top
- 慢查询数（`log_min_duration_statement` 触发次数）
- checkpoint 请求数与写入量
- 磁盘与 WAL 大小

### 22.4 告警规则建议（Prometheus 风格）

| 告警 | 表达式思路 | 级别 |
|---|---|---|
| 实例宕机 | `pg_up == 0` | P0 |
| 连接快满 | `pg_stat_activity_count / max_connections > 0.85` | P1 |
| 长事务 | `pg_stat_activity_max_tx_duration > 300` | P1 |
| 复制延迟 | `pg_replication_lag_seconds > 10` | P1 |
| 事务号回卷 | `pg_database_xid_age > 1.5e9` | P0 |
| 归档失败 | `pg_stat_archiver_failed_count > 0` | P1 |
| 磁盘使用率 | `disk_used_percent > 85` | P1 |
| 死行比例 | 自定义 SQL 导出 | P2 |
| 锁等待 | `pg_locks_count{granted="false"} > 0` 持续 1 分钟 | P2 |

---

## 23. 性能诊断与优化

### 23.1 诊断七步法

```
1. 确认现象：是所有查询慢，还是某一条？是一直慢，还是突然慢？
2. 看全局：pg_stat_activity（连接/长事务）、pg_stat_database（TPS/缓存）、系统指标（CPU/IO/内存）
3. 看等待：wait_event（IO? Lock? LWLock? Client?）
4. 找 SQL：pg_stat_statements 按 total_exec_time / mean_exec_time 排序
5. 看计划：EXPLAIN (ANALYZE, BUFFERS, WAL, SETTINGS)
6. 定位根因：缺索引 / 统计过期 / work_mem 不足 / 膨胀 / 锁 / 参数
7. 验证：改完再跑同一个 EXPLAIN，对比 A-Rows 与 Buffers
```

### 23.2 EXPLAIN 详解

```sql
EXPLAIN SELECT ...;                                        -- 只估算，不执行
EXPLAIN (ANALYZE) SELECT ...;                              -- 真实执行（会真写/真删！）
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;                     -- 最常用：看实际行数与 I/O
EXPLAIN (ANALYZE, BUFFERS, TIMING) SELECT ...;
EXPLAIN (ANALYZE, VERBOSE, BUFFERS, FORMAT JSON) SELECT ...;
EXPLAIN (ANALYZE, WAL, SETTINGS) SELECT ...;               -- 14+：看 WAL 量与生效参数
```

**读计划的四个关键点：**

```
                                             ① 节点类型与预估
                                             ② 估算行数 (rows=...)
                                             ③ 实际行数 (actual rows=...)
                                             ④ 缓冲区 (Buffers: shared hit=.. read=..)
```

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.name, sum(o.amount)
FROM app.orders o JOIN app.customer c ON c.id = o.customer_id
WHERE o.created_at >= '2025-01-01'
GROUP BY c.name
ORDER BY 2 DESC LIMIT 10;

-- 输出示例：
-- Limit  (cost=... rows=10 width=...) (actual time=... rows=10 loops=1)
--   ->  Sort  (cost=... rows=...) (actual time=... rows=...)
--         Sort Key: (sum(o.amount)) DESC
--         Sort Method: top-N heapsort  Memory: 25kB
--         ->  HashAggregate  (...)
--               Group Key: c.name
--               ->  Hash Join  (...)
--                     Hash Cond: (o.customer_id = c.id)
--                     ->  Index Scan using idx_orders_created on orders o
--                           Index Cond: (created_at >= '2025-01-01'::timestamptz)
--                     ->  Hash  (...)
--                           ->  Seq Scan on customer c
-- Planning Time: 0.5 ms
-- Execution Time: 12.3 ms
```

**常见节点：**

| 节点 | 含义 | 关注点 |
|---|---|---|
| `Seq Scan` | 全表顺序扫 | 大表出现要注意（除非确实要读大部分行） |
| `Index Scan` | 走索引 + 回表 | `rows removed by filter` 高说明索引选择性差 |
| `Index Only Scan` | 只读索引 | 看 `Heap Fetches`，高说明 VM 没更新（该 VACUUM 了） |
| `Bitmap Index Scan` + `Bitmap Heap Scan` | 位图索引扫描 | 适合中等选择率 |
| `Nested Loop` | 嵌套循环 | 内表没索引会爆炸 |
| `Hash Join` | 哈希连接 | 大表连接首选；内存不足会落盘 |
| `Merge Join` | 归并连接 | 两边都有序时最优 |
| `Sort` | 排序 | `Sort Method: external merge Disk:` 说明 work_mem 不足 |
| `HashAggregate` / `GroupAggregate` | 聚合 | |
| `Gather` / `Gather Merge` | 并行收集 | 看 workers planned/launched |
| `Append` | 分区/继承扫描 | 看是否只扫了需要的分区 |

**三个最重要的对比：**

1. **估算 vs 实际**：`rows=100 (actual rows=100000)` → 统计信息不准，JIT/连接方式选错；
2. **Buffers: shared hit/read**：`read` 高说明缓存没命中，检查 `shared_buffers` 或数据量；
3. **Sort Method**：出现 `external merge` → `work_mem` 不足。

### 23.3 代价参数调优

```ini
# SSD 环境（必调，否则优化器偏爱全表扫）
random_page_cost = 1.1
effective_io_concurrency = 200

# 机械盘 / 云盘（随机读慢）
random_page_cost = 4.0
effective_io_concurrency = 2
```

> ⚠️ **`random_page_cost` 不调是 PG 最常见的"索引不生效"原因**：默认 4.0 是机械盘时代的值，SSD 上随机读几乎和顺序读一样快，不调低优化器会认为"全表扫更便宜"。

### 23.4 统计信息

```sql
ANALYZE app.orders;                        -- 手动收集
ANALYZE;                                   -- 全库

-- 精度（列级）
ALTER TABLE app.orders ALTER COLUMN customer_id SET STATISTICS 500;
SHOW default_statistics_target;            -- 默认 100

-- 扩展统计（多列相关性，10+）
CREATE STATISTICS st_orders_dep (dependencies)
  ON status, customer_id FROM app.orders;
ANALYZE app.orders;

-- 查看统计
SELECT * FROM pg_stats WHERE tablename = 'orders' AND attname = 'status';
```

**什么时候必须 ANALYZE：**

- 大批量导入/删除后；
- 新建索引后（`CREATE INDEX` 不收集统计）；
- 表从很小涨到很大；
- 升级 / `pg_upgrade` 后（统计信息不迁移）；
- 发现估算行数与实际差几个数量级。

### 23.5 计划缓存与 generic plan

```sql
-- 现象：prepared statement 第一次快，后面突然慢
SET plan_cache_mode = force_custom_plan;     -- 每次重新规划（避免 generic plan 选错）
```

| 模式 | 说明 |
|---|---|
| `auto`（默认） | 前 5 次 custom plan，之后视情况切 generic |
| `force_custom_plan` | 永远重新规划（参数差异大时用） |
| `force_generic_plan` | 永远用通用计划（参数敏感度低时省解析开销） |

> **判断是不是 generic plan 的锅**：`pg_prepared_statements` 里 `generic_plans` 次数增长 + 该 SQL 突然变慢。

### 23.6 并行查询

```ini
max_worker_processes = 8
max_parallel_workers = 8
max_parallel_workers_per_gather = 2
min_parallel_table_scan_size = 8MB
min_parallel_index_scan_size = 512kB
parallel_setup_cost = 1000
parallel_tuple_cost = 0.1
```

```sql
-- 强制并行（调试）
SET parallel_setup_cost = 0;
SET parallel_tuple_cost = 0;
SET min_parallel_table_scan_size = 0;
SET max_parallel_workers_per_gather = 4;
```

> 并行不是越多越好：**OLTP 短查询开并行反而更慢**（启动 worker 的开销）。`max_parallel_workers_per_gather` 一般 2–4。

### 23.7 常见慢因与对策

| 现象（执行计划特征） | 根因 | 对策 |
|---|---|---|
| 大表 `Seq Scan` + 过滤后行数很少 | 缺索引 / 统计过期 | 建索引 / `ANALYZE` |
| `rows=100 (actual rows=500000)` | 统计信息不准 | `ANALYZE`，提高 `statistics_target`，建扩展统计 |
| `Sort Method: external merge Disk: 500MB` | `work_mem` 不足 | 调大 `work_mem` 或优化 SQL（减少排序量） |
| `Nested Loop` + 内表 `Seq Scan` | 内表缺索引 | 内表连接列建索引 |
| `Bitmap Heap Scan` + `Rows Removed by Filter` 很大 | 索引选择性差 | 建复合/部分索引 |
| `Index Only Scan` + `Heap Fetches: 1000000` | VM 未更新（没 VACUUM） | `VACUUM` 该表 |
| 计划正确但执行慢 | 锁等待 / IO 瓶颈 | 看 `wait_event`、`pg_stat_io` |
| 同 SQL 时快时慢 | generic plan / 缓存 / 数据倾斜 | `plan_cache_mode`、`ANALYZE` |
| 所有查询都慢 | 膨胀 / 内存不足 / 磁盘 IO 饱和 | 膨胀治理（第 21 章）、扩容 |
| 分区表扫了所有分区 | 分区键上套了函数 | 改写 SQL 让分区键裸用 |

### 23.8 SQL 优化技巧

```sql
-- 1) 避免 SELECT *（尤其有大字段/TOAST 列时）
SELECT id, order_no FROM app.orders WHERE ...;

-- 2) EXISTS 通常优于 IN（尤其子查询有大结果集）
SELECT * FROM c WHERE EXISTS (SELECT 1 FROM o WHERE o.cid = c.id);

-- 3) 深分页改 keyset
SELECT * FROM orders WHERE id > :last_id ORDER BY id LIMIT 20;

-- 4) 批量插入而不是逐条
INSERT INTO t (...) VALUES (...),(...),(...);

-- 5) 减少函数包裹索引列
-- ❌ WHERE date(created_at) = '2025-06-01'
-- ✅ WHERE created_at >= '2025-06-01' AND created_at < '2025-06-02'

-- 6) 大事务拆批
-- 每 5000 行提交一次

-- 7) 用 COPY 代替 INSERT（批量导入）

-- 8) 避免隐式类型转换（PG 会直接报错，但也别写多余转换）

-- 9) 聚合先过滤再连接
SELECT c.name, x.cnt FROM c JOIN (
  SELECT customer_id, count(*) cnt FROM orders WHERE created_at >= '2025-01-01'
  GROUP BY customer_id
) x ON x.customer_id = c.id;

-- 10) 统计类大查询走只读备库
```

### 23.9 应急：hint 与强制计划

```sql
-- PG 没有原生 hint，用 pg_hint_plan 扩展
CREATE EXTENSION pg_hint_plan;

/*+ IndexScan(orders idx_orders_customer) */
SELECT * FROM app.orders WHERE customer_id = 1;

/*+ NestLoop(c o) */
SELECT * FROM customer c JOIN orders o ON o.customer_id = c.id;
```

> **原则**：hint 是**止血**，不是治疗。用完要回头查为什么优化器选错了（统计信息？参数？SQL 写法？）。

---

## 24. 常见故障与错误码

### 24.1 SQLSTATE 错误码速查

| SQLSTATE | 名称 | 含义 | 处理 |
|---|---|---|---|
| `23505` | unique_violation | 唯一键冲突 | 业务处理/upsert |
| `23503` | foreign_key_violation | 外键冲突 | 检查数据 |
| `23502` | not_null_violation | 非空约束 | |
| `23514` | check_violation | CHECK 约束 | |
| `23P01` | exclusion_violation | 排除约束（区间重叠） | |
| `40001` | serialization_failure | 可串行化冲突 | **必须重试** |
| `40P01` | deadlock_detected | 死锁 | 重试 + 优化加锁顺序 |
| `55P03` | lock_not_available | `NOWAIT`/`lock_timeout` 拿不到锁 | 重试/减少事务 |
| `57014` | query_canceled | 语句被取消（超时/手动） | 看 `statement_timeout` |
| `57P01` | admin_shutdown | 管理员关闭连接 | |
| `53300` | too_many_connections | 连接数满 | 加池/调 `max_connections` |
| `53100` | disk_full | 磁盘满 | 清 WAL/日志/归档 |
| `53200` | out_of_memory | 内存不足 | 调 `work_mem` / 加内存 |
| `42P01` | undefined_table | 表不存在 | 检查 `search_path` |
| `42703` | undefined_column | 列不存在 | |
| `42501` | insufficient_privilege | 权限不足 | 检查 GRANT / RLS |
| `22001` | string_data_right_truncation | 字符串超长 | 改类型/截断 |
| `22012` | division_by_zero | 除零 | SQL 里 `NULLIF` |
| `28P01` | invalid_password | 密码错误 | |
| `3D000` | invalid_catalog_name | 数据库不存在 | |
| `XX000` | internal_error | 内部错误 | 看日志/报 bug |
| `XX001` | data_corrupted | 数据损坏 | 从备份/备库恢复 |

### 24.2 故障场景手册

**（1）连接数打满：`FATAL: sorry, too many clients already`**

```sql
-- 查谁在占连接
SELECT usename, application_name, client_addr, state, count(*)
FROM pg_stat_activity GROUP BY 1,2,3,4 ORDER BY 5 DESC;

-- 找空闲连接（可清理）
SELECT pid, usename, state, now() - state_change AS idle_time
FROM pg_stat_activity
WHERE state = 'idle' AND now() - state_change > interval '30 minutes';

SELECT pg_terminate_backend(pid) FROM pg_stat_activity
WHERE state = 'idle' AND now() - state_change > interval '30 minutes'
  AND pid <> pg_backend_pid();
```

| 根因 | 对策 |
|---|---|
| 应用没关连接/连接泄漏 | 修应用，加 `idle_session_timeout` |
| 连接池配置过大 | 降 `default_pool_size` |
| 突发流量 | 上 pgbouncer，调 `max_connections` |
| 备用 `superuser_reserved_connections` | 预留 3 个给超级用户救急 |

**（2）磁盘满：`could not extend file ... No space left on device`**

```sql
-- 找大对象
SELECT relname, pg_size_pretty(pg_total_relation_size(oid))
FROM pg_class WHERE relkind IN ('r','i') ORDER BY pg_total_relation_size(oid) DESC LIMIT 20;

-- WAL 占用
SELECT pg_size_pretty(sum(size)) FROM pg_ls_waldir();

-- 复制槽占用（常见元凶）
SELECT slot_name, active,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots ORDER BY 3 DESC;

-- 日志
SELECT pg_size_pretty(sum(size)) FROM pg_ls_logdir();
```

| 元凶 | 处理 |
|---|---|
| 复制槽未推进 | 修复备库或 `pg_drop_replication_slot` |
| WAL 堆积（归档失败） | 修复 `archive_command`，必要时临时手动归档 |
| 日志暴涨 | 清日志、调 `log_min_duration_statement` |
| 表/索引膨胀 | `pg_repack`，历史分区 `DROP` |
| 临时文件 | 查 `log_temp_files`，调 `work_mem` |

> PG 磁盘满后可能**直接 crash**（无法写 WAL），必须预留空间并监控。**`pg_wal` 至少要留 20% 磁盘**。

**（3）死锁：`ERROR: deadlock detected`**

```
DETAIL: Process 123 waits for ShareLock on transaction 456; blocked by process 789.
HINT: See server log for query details.
```

处理：

- 应用捕获 `40P01` **自动重试**；
- 根因通常是**加锁顺序不一致**（A 先锁 1 后锁 2，B 先锁 2 后锁 1）→ **统一加锁顺序**；
- 缩短事务、减少一次事务里锁的行数。

**（4）事务号回卷警告**

```
WARNING: database "shop" must be vacuumed within 1500000 transactions
HINT: To avoid a database shutdown, execute a database-wide VACUUM.
```

处理见 21.6。**这是 P0 级故障，必须立刻处理。**

**（5）数据库进入恢复模式/只读**

```sql
SELECT pg_is_in_recovery();     -- true 表示备库或还在恢复
```

| 场景 | 说明 |
|---|---|
| 备库 | 正常，只读 |
| 崩溃恢复中 | 看日志 `redo starts at ...`，等恢复完成 |
| `pg_control` 损坏 | 可能需要 `pg_resetwal`（**最后手段，会丢数据**） |

**（6）启动失败：`could not open file "pg_wal/xxx"`**

- WAL 文件丢失/损坏（归档被误删、磁盘故障）；
- 有备份：从基础备份 + 归档恢复到一致点；
- 无备份：灾难性，只能尝试 `pg_resetwal`（**会丢数据，且需要确认**）。

**（7）逻辑复制中断**

```sql
SELECT * FROM pg_stat_subscription;
SELECT * FROM pg_replication_slots WHERE slot_type = 'logical';
-- 订阅端日志会显示：
-- ERROR: duplicate key value violates unique constraint ...
```

| 原因 | 处理 |
|---|---|
| 订阅端有冲突数据 | 清理冲突行，或跳过该事务（`pg_replication_origin_advance`，12+） |
| 表结构不一致 | 在订阅端补 DDL |
| 复制槽丢失 | 重建订阅（`CREATE SUBSCRIPTION ... WITH (copy_data=false)`） |
| 序列不同步 | `setval` 修正 |

**（8）索引/表损坏**

```
ERROR: invalid page in block 1234 of relation base/16385/16384
```

| 步骤 | 说明 |
|---|---|
| 1. 确认范围 | `pg_amcheck`（14+）/ `pgstattuple` |
| 2. 索引损坏 | `REINDEX INDEX CONCURRENTLY idx` |
| 3. 表损坏 | 从备份/备库恢复该表（`pg_dump -t` 从备库导） |
| 4. 无法恢复 | `SET zero_damaged_pages = on` 跳过坏页（**丢数据**） |

> 预防：`initdb -k` 开页校验和 + 定期 `pg_checksums --check` + 磁盘 RAID/云盘冗余。

**（9）autovacuum 不工作**

```sql
-- 是否被长事务挡住
SELECT pid, state, backend_xmin, now() - xact_start AS age
FROM pg_stat_activity WHERE backend_xmin IS NOT NULL ORDER BY age DESC;

-- 是否 worker 不够
SHOW autovacuum_max_workers;
SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'autovacuum worker';

-- 是否被表级参数关掉
SELECT relname, reloptions FROM pg_class WHERE reloptions::text LIKE '%autovacuum%';
```

**（10）CPU 100% 排查**

```sql
-- 看活跃查询
SELECT pid, usename, state, wait_event, now() - query_start AS dur, left(query, 120)
FROM pg_stat_activity WHERE state = 'active' ORDER BY dur DESC;

-- 看是不是全表扫
SELECT query, calls, mean_exec_time, shared_blks_read
FROM pg_stat_statements ORDER BY shared_blks_read DESC LIMIT 10;

-- 系统层
-- top -H -p $(pgrep -f 'postgres:.*backend')
```

---

## 25. 容量规划与变更管理

### 25.1 连接与内存规划

**连接数：**

```
应用实例数 × 每实例连接池大小 + 运维连接 + 预留 ≤ max_connections
```

例：4 个应用实例 × 20 连接 = 80，加运维 10，加 `superuser_reserved_connections` 3 → 100 以内，`max_connections = 200` 有余量。

**内存规划（单机）：**

```
total = shared_buffers + sum(per_backend) + OS + 预留
per_backend ≈ work_mem × 并发排序节点数 + temp_buffers + 其他(~10MB)
```

经验值（32GB 机器）：

| 项 | 值 |
|---|---|
| `shared_buffers` | 8GB |
| `work_mem` × 并发 | 64MB × 50 = 3.2GB（峰值可能更高） |
| `maintenance_work_mem` | 2GB |
| OS page cache | 剩余（约 18GB） |
| 预留 | 2GB |

### 25.2 存储规划

```sql
-- 当前库大小
SELECT datname, pg_size_pretty(pg_database_size(datname)) FROM pg_database ORDER BY 2 DESC;

-- 增长趋势（需要历史采集，或用 pg_total_relation_size 定期记录）
SELECT relname, pg_size_pretty(pg_total_relation_size(oid)) FROM pg_class
WHERE relkind = 'r' ORDER BY pg_total_relation_size(oid) DESC LIMIT 20;
```

**估算公式：**

```
磁盘需求 = 数据量 × (1 + 膨胀系数 20%~50%) 
         + 索引大小（约数据量的 20%~50%）
         + WAL（max_wal_size + 归档缓冲）
         + 备份空间（全备 × 保留份数 + 增量）
         + 磁盘预留 20%
```

| 项 | 经验 |
|---|---|
| WAL 占用 | `max_wal_size` × 1.5 + 复制槽滞留 |
| 归档 | 每天 WAL 量 × 保留天数（WAL 生成率可从 `pg_stat_wal` 算） |
| 膨胀 | 高频更新表 30%–100%，只读历史表 5% |
| 临时文件 | 预留 10%–20%（大排序/建索引） |

### 25.3 变更管理

**在线 DDL 检查清单：**

- [ ] 是否用了 `lock_timeout`？（必须）
- [ ] 会不会重写表？（`ADD COLUMN ... DEFAULT now()`、改类型）
- [ ] 大表加约束是否用 `NOT VALID` + `VALIDATE`？
- [ ] 建索引是否用 `CONCURRENTLY`？失败是否有清理方案？
- [ ] 是否在业务低峰执行？
- [ ] 有没有回滚脚本？
- [ ] 变更后是否 `ANALYZE`？

**版本升级流程：**

```
1. 阅读 release notes（不兼容变更、废弃特性）
2. 在测试环境完整演练（含扩展兼容性检查）
3. 备份（全备 + 归档）并验证可恢复
4. 预检：pg_upgrade --check
5. 停应用 → 停库 → pg_upgrade（--link 快，copy 安全）
6. 启动新版本 → ANALYZE → 验证业务
7. 观察 24h（性能、错误日志、复制）
8. 旧集群保留一段时间（--copy 模式）再删除
```

**危险操作清单（必须走审批）：**

| 操作 | 风险 |
|---|---|
| `DROP TABLE/DATABASE` | 不可恢复（无回收站） |
| `TRUNCATE` | 不可恢复 |
| `UPDATE/DELETE` 无 `WHERE` | 全表 |
| `VACUUM FULL` | 全表锁 + 双倍磁盘 |
| `ALTER TABLE ... TYPE` | 重写表 + 长锁 |
| `REINDEX`（非并发） | 阻塞写 |
| `pg_terminate_backend` 批量 | 影响业务 |
| `DROP EXTENSION ... CASCADE` | 级联删对象 |
| `pg_resetwal` | 可能丢数据 |

### 25.4 高可用与容灾选型

| 场景 | 方案 |
|---|---|
| 单机开发/测试 | 无 |
| 生产最小可用 | 主 + 1 同步备 + Patroni + pgbouncer |
| 读写分离 | 主 + N 异步备 + HAProxy（读流量分摊） |
| 跨机房容灾 | 同城同步备 + 异地异步备（或级联） |
| 零停机升级 | 逻辑复制双写切换 |
| 云上 | 托管多可用区（最省心） |

**RPO/RTO 参考：**

| 方案 | RPO | RTO |
|---|---|---|
| 单机 + 备份 | 到上次备份（分钟–小时） | 小时级 |
| 主备异步 + Patroni | 秒级（可能丢最后几个事务） | 30s–2min |
| 主备同步（`remote_apply`） | 0 | 30s–2min |
| 云托管多可用区 | ≈0 | 分钟级 |

### 25.5 许可与支持

| 项 | 说明 |
|---|---|
| 许可证 | PostgreSQL License（类 BSD），**免费商用、可闭源分发** |
| 商业支持 | EDB、Crunchy Data、Percona、云厂商 |
| 托管服务 | AWS RDS/Aurora、Azure、GCP Cloud SQL、阿里云、腾讯云 |
| 社区 | 邮件列表、Slack、Stack Overflow、每年 PGConf |

---

# 附录

## 附录 A：命令与系统视图速查

### A.1 运维命令

```bash
# 实例管理
pg_ctl -D $PGDATA start|stop -m fast|smart|immediate|reload|status|promote
pg_ctlcluster 16 main start            # Debian 系
systemctl {start|stop|reload|status} postgresql-16

# 连接
psql -h host -p 5432 -U user -d db
psql "host=x dbname=y user=z sslmode=verify-full"

# 备份恢复
pg_dump / pg_dumpall / pg_restore
pg_basebackup -D dir -Fp -Xs -P -R
pgbackrest --stanza=main backup
pg_verifybackup dir

# 维护
vacuumdb -d shop --analyze --verbose
reindexdb -d shop --concurrently
pg_repack -d shop --table app.orders
pg_checksums -D $PGDATA --check
pg_waldump pg_wal/000000010000000000000001

# 升级
pg_upgrade --old-datadir=... --new-datadir=... --old-bindir=... --new-bindir=... --check
pg_rewind --target-pgdata=... --source-server=...

# 切换
pg_ctl promote -D $PGDATA
```

### A.2 系统视图分类

| 分类 | 视图 |
|---|---|
| 活动会话 | `pg_stat_activity`、`pg_stat_replication`、`pg_stat_wal_receiver`、`pg_stat_subscription` |
| 数据库统计 | `pg_stat_database`、`pg_stat_database_conflicts`、`pg_stat_bgwriter`、`pg_stat_archiver`、`pg_stat_wal`、`pg_stat_io`（16+） |
| 表/索引统计 | `pg_stat_user_tables`、`pg_stat_user_indexes`、`pg_statio_user_tables`、`pg_statio_user_indexes` |
| 锁 | `pg_locks`、`pg_stat_activity`（wait_event） |
| 进度 | `pg_stat_progress_vacuum`、`_create_index`、`_copy`、`_basebackup`、`_cluster`、`_analyze` |
| 复制槽 | `pg_replication_slots` |
| 预写日志 | `pg_ls_waldir()`、`pg_current_wal_lsn()`、`pg_walfile_name()` |
| 对象定义 | `pg_class`、`pg_attribute`、`pg_index`、`pg_constraint`、`pg_proc`、`pg_namespace`、`pg_type` |
| 权限 | `pg_roles`、`pg_authid`、`pg_auth_members`、`has_table_privilege()` |
| 统计信息 | `pg_stats`、`pg_statistic_ext`（扩展统计） |
| 配置 | `pg_settings`、`pg_file_settings`、`pg_hba_file_rules` |
| 扩展 | `pg_extension`、`pg_available_extensions` |
| 事务 | `pg_prepared_xacts`、`pg_locks`、`pg_stat_activity.backend_xid/xmin` |
| 大小 | `pg_database_size()`、`pg_relation_size()`、`pg_total_relation_size()`、`pg_size_pretty()` |

### A.3 高频运维 SQL

```sql
-- 库/表/索引大小 Top
SELECT relname, pg_size_pretty(pg_total_relation_size(oid)) AS total,
       pg_size_pretty(pg_indexes_size(oid)) AS indexes,
       n_live_tup, n_dead_tup
FROM pg_class c LEFT JOIN pg_stat_user_tables s ON s.relid = c.oid
WHERE c.relkind = 'r' ORDER BY pg_total_relation_size(oid) DESC LIMIT 20;

-- 未使用的索引
SELECT relname AS table, indexrelname AS index, idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;

-- 表膨胀（估算）
SELECT relname, n_live_tup, n_dead_tup,
       round(100.0*n_dead_tup/nullif(n_live_tup+n_dead_tup,0),1) AS dead_pct,
       last_autovacuum, last_autoanalyze
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 20;

-- 缓存命中率
SELECT datname, round(100.0*blks_hit/nullif(blks_hit+blks_read,0),2) AS hit_pct
FROM pg_stat_database WHERE datname IS NOT NULL;

-- 当前锁等待
SELECT a.pid, a.state, a.wait_event, pg_blocking_pids(a.pid) AS blockers,
       now()-a.query_start AS dur, left(a.query,80)
FROM pg_stat_activity a WHERE cardinality(pg_blocking_pids(a.pid)) > 0;

-- 复制状态
SELECT client_addr, state, sync_state,
       pg_wal_lsn_diff(sent_lsn, replay_lsn) AS lag_bytes, replay_lag
FROM pg_stat_replication;

-- 事务号年龄
SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY 2 DESC;

-- 表/索引定义
SELECT pg_get_indexdef('idx_orders_customer'::regclass);
SELECT pg_get_viewdef('app.v_order_summary'::regclass, true);
SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = 'app.orders'::regclass;
```

---

## 附录 B：高频面试题

### B.1 基础（12 题）

1. PostgreSQL 和 MySQL 的架构主要区别是什么？（多进程 vs 多线程、堆表 vs 聚簇索引）
2. 什么是 MVCC？PG 的 MVCC 是怎么实现的？（xmin/xmax/ctid，追加式）
3. `VACUUM` 的作用是什么？不 VACUUM 会怎样？
4. `timestamp` 和 `timestamptz` 的区别？业务时间该用哪个？
5. `json` 和 `jsonb` 的区别？
6. PG 的默认隔离级别？`REPEATABLE READ` 在 PG 里有什么特别？
7. 为什么 PG 不能跨库 JOIN？怎么解决？
8. `serial` 和 `IDENTITY` 的区别？
9. PG 里 `varchar(n)` 和 `text` 有性能区别吗？
10. `''` 和 `NULL` 在 PG 里是一回事吗？（不是，别和 Oracle 搞混）
11. `ILIKE` 和 `LIKE` 的区别？
12. `count(*)`、`count(1)`、`count(col)` 的区别？

### B.2 进阶（18 题）

13. B-tree 索引的叶子节点存什么？什么是 index-only scan？它依赖什么？
14. 为什么 `CREATE INDEX CONCURRENTLY` 不能在事务里执行？失败了怎么办？
15. 什么是 HOT 更新？怎么提高 HOT 比例？
16. 部分索引和表达式索引分别解决什么问题？
17. `EXCLUDE` 约束能做什么？举一个业务场景。
18. PG 有哪些索引类型？GIN 和 GiST 分别适合什么？
19. 为什么 PG 没有间隙锁？`SELECT FOR UPDATE` 能防幻读吗？
20. 表级锁有几种？`ALTER TABLE` 会拿什么锁？为什么会阻塞 SELECT？
21. 什么是膨胀？如何测量和治理？
22. 什么是 xid 回卷？如何监控和避免？
23. 声明式分区和继承分区的区别？分区裁剪失效的常见原因？
24. 逻辑复制和物理复制的区别？逻辑复制有哪些限制？
25. 复制槽有什么用？为什么会导致磁盘满？
26. 同步复制下 `synchronous_commit` 各取值的含义？
27. 函数里 `VOLATILE`/`STABLE`/`IMMUTABLE` 的区别？标错了会怎样？
28. `SECURITY DEFINER` 函数的风险是什么？
29. 物化视图 `REFRESH CONCURRENTLY` 需要什么条件？PG 为什么不支持增量刷新？
30. PITR 的原理和步骤？`recovery_target_action` 有哪些取值？

### B.3 运维（10 题）

31. 生产环境 PG 的核心参数怎么配？（`shared_buffers`/`work_mem`/`random_page_cost`）
32. 连接数打满怎么排查和处理？
33. 一条 SQL 突然变慢，你的排查步骤？
34. `random_page_cost` 为什么在 SSD 上要调低？
35. `work_mem` 设置不当会有什么后果？
36. 如何做在线 DDL？`ALTER TABLE` 会重写表的操作有哪些？
37. 备份策略怎么设计？如何验证备份可用？
38. 主备切换的完整流程？`pg_rewind` 是做什么的？
39. 磁盘满了怎么处理？元凶通常有哪些？
40. 如何监控 PG？至少说出 8 个关键指标。

---

## 附录 C：练习与资源

### C.1 三阶段练习

**阶段一：基础（1–2 周）**

- [ ] 用 Docker 起一个 PG 16，用 psql 建库建表
- [ ] 建三张关联表（customer/orders/order_item），插入 10 万行（用 `generate_series`）
- [ ] 写 10 条查询：JOIN、子查询、CTE、窗口函数、`DISTINCT ON`、递归 CTE、`GROUPING SETS`
- [ ] 用 `EXPLAIN (ANALYZE, BUFFERS)` 看每条的执行计划，找出全表扫描的
- [ ] 给慢的查询建索引，再对比计划
- [ ] 演示事务回滚、保存点、隔离级别（开两个会话观察）

**阶段二：进阶（2–3 周）**

- [ ] 实现一个按月的分区表，用 `pg_partman` 自动建分区
- [ ] 演示分区裁剪：对比 `WHERE created_at >= ...` 和 `WHERE date_trunc(...)` 的计划差异
- [ ] 建一个 `EXCLUDE` 约束做会议室预订冲突检测
- [ ] 写一个审计触发器（行级）+ 一个批量审计触发器（语句级 + 转换表），对比 10 万行的性能
- [ ] 用 PL/pgSQL 写一个有事务控制的存储过程（转账）
- [ ] 用 RLS 实现多租户隔离，验证不同租户只能看到自己的数据
- [ ] 搭一主一备流复制，测同步/异步差异，模拟主库宕机做切换

**阶段三：运维（2–4 周）**

- [ ] 制造膨胀：更新 100 万行，观察 `n_dead_tup` 变化，手动 `VACUUM` 后再观察
- [ ] 用 `pgstattuple` 量化膨胀，用 `pg_repack` 在线重建
- [ ] 制造长事务，观察 autovacuum 被阻塞（`pg_stat_activity.backend_xmin`）
- [ ] 做一次完整的 PITR（全备 + 归档 + 恢复到指定时间）
- [ ] 配置 `pg_stat_statements` + `auto_explain`，找出 Top 10 慢 SQL 并优化
- [ ] 搭 Prometheus + postgres_exporter + Grafana，配 5 条告警
- [ ] 演练：连接数打满、磁盘满、死锁、复制中断，各写一份处理手册
- [ ] 用 `pg_upgrade` 从 15 升到 16（测试环境）

### C.2 学习资源

**官方：**

- 官方文档（中文有社区翻译版）：https://www.postgresql.org/docs/
- Wiki：https://wiki.postgresql.org/
- 邮件列表：pgsql-general、pgsql-performance

**书籍：**

- 《PostgreSQL 修炼之道：从小工到专家》
- 《PostgreSQL 技术内幕：事务处理深度探索》
- 《PostgreSQL 14 从入门到精通》
- *The Art of PostgreSQL*（Laurenz Albe 的博客也强烈推荐）
- *PostgreSQL 14 Internals*（Egor Rogov，免费在线）

**博客/站点：**

- CYBERTEC 博客（Laurenz Albe）：https://www.cybertec-postgresql.com/en/blog/
- depesz（Hubert Lubaczewski）：https://www.depesz.com/
- pganalyze 博客：https://pganalyze.com/blog
- PG  weekly news：https://postgresweekly.com/

**工具：**

- pgAdmin / DBeaver / DataGrip
- pgBadger、pgmetrics、pgcenter、pg_activity
- pgBackRest、Patroni、pgbouncer

---

## 附录 D：与 MySQL、Oracle 的关键差异

> 详细的逐项对照见配套文档《Oracle与MySQL差异对比.md》，这里只列 PG 特有的部分。

### D.1 架构与存储

| 维度 | PostgreSQL | MySQL (InnoDB) | Oracle |
|---|---|---|---|
| 进程模型 | 多进程 | 单进程多线程 | 多进程 |
| 表组织 | 堆表（无序） | 聚簇索引（主键即表） | 堆表 |
| 跨库查询 | ❌ 不能 | ✅ | ❌ |
| 数据库层级 | 实例→库→schema→表 | 实例→库→表 | 实例→用户→表 |
| 主键索引 | 独立 B-tree | 就是表本身 | 独立索引 |
| 页大小 | 8KB（不可改） | 16KB（可改） | 8KB（可改） |
| 清理机制 | **VACUUM（必需）** | purge（自动） | SMON（自动） |
| 膨胀风险 | **高（必须治理）** | 中 | 低 |
| 事务号 | 32 位 xid，**需 freeze** | 无回卷概念 | SCN |

### D.2 SQL 与类型

| 项 | PostgreSQL | MySQL | Oracle |
|---|---|---|---|
| 字符串拼接 | `\|\|` 或 `concat()` | `CONCAT()` | `\|\|` |
| 空串 | `''` 是空串（≠ NULL） | `''` 是空串 | **`''` = NULL** |
| 布尔 | 原生 `boolean` | `tinyint(1)` | `NUMBER(1)` |
| 自增 | `IDENTITY` / `serial` | `AUTO_INCREMENT` | `IDENTITY` / 序列 |
| Upsert | `ON CONFLICT` | `ON DUPLICATE KEY UPDATE` | `MERGE` |
| 分页 | `LIMIT/OFFSET` | `LIMIT/OFFSET` | `ROWNUM` / `FETCH FIRST` |
| 返回插入值 | `RETURNING` | `LAST_INSERT_ID()` | `RETURNING INTO` |
| 递归查询 | `WITH RECURSIVE` | `WITH RECURSIVE`（8.0） | `CONNECT BY` |
| 日期时间 | `timestamptz`（推荐） | `DATETIME` / `TIMESTAMP` | `DATE`（含时分秒） |
| 隐式转换 | **严格**（类型不符直接报错） | 宽松 | 中等 |
| 标识符大小写 | 未加引号→**转小写** | 取决于 `lower_case_table_names` | 未加引号→转大写 |

### D.3 事务与锁

| 项 | PostgreSQL | MySQL | Oracle |
|---|---|---|---|
| 默认隔离级别 | Read Committed | **Repeatable Read** | Read Committed |
| RR 的实现 | 快照隔离（无幻读） | 快照读 + next-key lock | 快照 |
| Serializable | **SSI**（40001 需重试） | 加锁读 | 快照隔离 |
| 间隙锁 | ❌ **没有** | ✅ next-key lock | ❌ |
| 锁粒度 | 行锁基于行版本 | 行锁 + 间隙锁 | 行锁 |
| DDL 锁 | ACCESS EXCLUSIVE | metadata lock | DDL lock |
| 两阶段提交 | `PREPARE TRANSACTION` | XA | `PREPARE` |

### D.4 索引

| 项 | PostgreSQL | MySQL | Oracle |
|---|---|---|---|
| 索引类型 | B-tree/Hash/GIN/GiST/SP-GiST/BRIN | B-tree/全文/空间 | B-tree/位图/函数/反向键 |
| 聚簇索引 | ❌（`CLUSTER` 只是一次性重排） | ✅ 主键即聚簇 | ❌ |
| 部分索引 | ✅ `WHERE` | ❌ | ❌ |
| 表达式索引 | ✅ | 8.0 函数索引 | ✅ |
| 覆盖索引 | `INCLUDE` | 联合索引隐含覆盖 | 索引组织/覆盖 |
| 并发建索引 | ✅ `CONCURRENTLY` | 8.0 Online DDL | `ONLINE` |
| 全局索引（分区表） | ❌ | ❌ | ✅ |

### D.5 运维

| 项 | PostgreSQL | MySQL | Oracle |
|---|---|---|---|
| 物理备份 | `pg_basebackup`/pgBackRest | XtraBackup | RMAN |
| 逻辑备份 | `pg_dump` | `mysqldump` | `expdp` |
| PITR | WAL 归档 + `recovery_target_time` | binlog 重放 | RMAN + archivelog |
| 复制 | 物理流复制 + 逻辑复制 | binlog 主从 | Data Guard + GoldenGate |
| 高可用 | Patroni / repmgr | MGR / InnoDB Cluster | RAC / DG |
| 连接池 | **必须**（pgbouncer） | 可选 | 可选 |
| 慢日志 | `log_min_duration_statement` + pg_stat_statements | slow_query_log | AWR / SQL Monitor |
| 监控 | postgres_exporter + Grafana | exporter + Grafana | OEM / AWR |

### D.6 迁移要点（MySQL/Oracle → PG）

| 源 | 要点 |
|---|---|
| MySQL | `AUTO_INCREMENT`→`IDENTITY`；`DATETIME`→`timestamp`（**若原本依赖时区转换则用 `timestamptz`**）；`ON DUPLICATE KEY`→`ON CONFLICT`；`GROUP_CONCAT`→`string_agg`；反引号→双引号或不加；**大小写敏感差异**（MySQL 表名常不敏感） |
| Oracle | `NVL`→`COALESCE`；`''`→NULL 需清洗；`DATE`→`timestamp`；`ROWNUM`→`LIMIT`；`CONNECT BY`→递归 CTE；序列→`IDENTITY`；`MERGE` 兼容（PG 15+）；`DECODE`→`CASE` |
| 通用 | 隐式转换更严格，SQL 要显式转换；检查 `search_path`；**必须规划 VACUUM/膨胀治理**（MySQL/Oracle 迁移过来最容易忽略的一点） |

---

**文档版本**：基于 PostgreSQL 16 编写，涉及 12/13/14/15/17/18 的差异处已标注。

**免责声明**：生产环境的参数调整、DDL、升级、故障切换请在测试环境完整演练后再执行；本文示例中的密码、路径仅为演示，请替换为实际值。



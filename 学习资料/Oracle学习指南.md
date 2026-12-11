# Oracle 学习指南：从基础到进阶与运维

> **版本基准**：Oracle Database 19c（长期支持版），21c / 23ai 的新特性单独标注。
> **定位**：与 MySQL 学习文档同一套结构，便于对照学习。基础篇打地基，进阶篇讲原理，运维篇讲生产落地。
> **约定**：`sql` 代码块可直接在 SQL*Plus / SQL Developer 执行；`bash` 为 Shell 命令；`sqlplus` 为 SQL*Plus 专有命令。

---

## 目录

**第一部分 基础**
1. [学习路线与环境准备](#1-学习路线与环境准备)
2. [Oracle 架构总览](#2-oracle-架构总览)
3. [数据类型与选型](#3-数据类型与选型)
4. [DDL 与约束](#4-ddl-与约束)
5. [DML：增删改与 MERGE](#5-dml增删改与-merge)
6. [查询（DQL）](#6-查询dql)
7. [内置函数](#7-内置函数)
8. [事务与一致性读](#8-事务与一致性读)

**第二部分 进阶**
9. [存储结构与表类型](#9-存储结构与表类型)
10. [索引](#10-索引)
11. [视图与物化视图](#11-视图与物化视图)
12. [锁](#12-锁)
13. [触发器](#13-触发器)
14. [PL/SQL：过程、函数、包](#14-plsql过程函数包)
15. [分区表](#15-分区表)
16. [高可用架构](#16-高可用架构)
17. [优化器与执行计划](#17-优化器与执行计划)

**第三部分 运维**
18. [安装与参数配置](#18-安装与参数配置)
19. [用户权限与安全](#19-用户权限与安全)
20. [日志与诊断体系](#20-日志与诊断体系)
21. [备份与恢复](#21-备份与恢复)
22. [监控与日常巡检](#22-监控与日常巡检)
23. [性能诊断与优化](#23-性能诊断与优化)
24. [常见故障与 ORA 错误](#24-常见故障与-ora-错误)
25. [容量规划与变更管理](#25-容量规划与变更管理)

**附录**
- [A. 命令与数据字典速查](#附录-a命令与数据字典速查)
- [B. 高频面试题](#附录-b高频面试题)
- [C. 练习与资源](#附录-c练习与资源)

---

# 第一部分 基础

## 1. 学习路线与环境准备

### 1.1 版本怎么选

| 版本 | 状态 | 建议 |
|---|---|---|
| 11g | 早已停止支持 | 只维护存量，不学习新特性 |
| 12c | 引入多租户（CDB/PDB） | 存量系统较多，可了解 |
| **19c** | **长期支持版**，最主流的稳定版本 | **首选**，文档与生态最全 |
| 21c | 创新版（短期支持） | 不建议生产 |
| 23ai | 最新长期支持，AI 向量检索 | 新项目可评估 |

选择 19c 的理由：长期支持、多租户成熟、自动索引/实时统计（部分需 EE 选项）、JSON 完善、稳定性经过大规模验证。

### 1.2 快速起一个实验环境

```bash
# 官方免费版（23ai Free）：2 CPU / 2GB 内存 / 12GB 用户数据
docker run -d --name oracle-free \
  -p 1521:1521 -p 5500:5500 \
  -e ORACLE_PWD='Oracle@123' \
  container-registry.oracle.com/database/free:latest

# 查看启动日志（首次启动要建库，约 2~5 分钟）
docker logs -f oracle-free
```

连接方式（关键：`服务名` 不是 SID）：

```bash
# 免密本地登录（容器内）
docker exec -it oracle-free sqlplus / as sysdba

# 远程连接，服务名 FREEPDB1（可插拔数据库）
sqlplus sys/Oracle@123@localhost:1521/FREEPDB1 as sysdba

# 普通用户
sqlplus hr/hr@localhost:1521/FREEPDB1
```

> **易错点**：`localhost:1521/orcl` 里的 `orcl` 是**服务名（SERVICE_NAME）**；而 `SID` 是实例名。TNS 连接串、JDBC URL（`jdbc:oracle:thin:@//host:1521/service`）都使用服务名。

### 1.3 客户端工具

| 工具 | 说明 |
|---|---|
| SQL*Plus | 命令行，随数据库安装，任何环境都有 |
| SQLcl | 现代命令行，支持补全、格式化（`sql` 命令） |
| SQL Developer | 官方免费图形化工具 |
| DBeaver / Navicat / DataGrip | 通用工具 |
| PL/SQL Developer | 老牌 PL/SQL 开发工具（Windows） |

### 1.4 学习路线

| 阶段 | 内容 | 达标标准 |
|---|---|---|
| 入门（1 周） | 数据类型、DDL、DML、单表查询 | 能建表、写增删改查 |
| 进阶（2 周） | 多表连接、分析函数、层次查询、事务 | 能写复杂报表 SQL |
| 原理（3 周） | 体系结构、索引、锁、执行计划、分区 | 看到慢 SQL 能读执行计划 |
| 运维（持续） | RMAN、Data Guard、AWR、故障处理 | 能独立完成备份恢复演练 |

### 1.5 示例用户与练习库

Oracle 自带示例 schema（HR、OE、SH、SCOTT），需要单独安装示例脚本（`$ORACLE_HOME/demo/schema`）。手写一个等效的业务库：

```sql
-- 以 DBA 身份创建用户（Oracle 中"用户"即"schema"）
CREATE USER shop IDENTIFIED BY "Shop@123"
  DEFAULT TABLESPACE users
  TEMPORARY TABLESPACE temp
  QUOTA UNLIMITED ON users;

GRANT CONNECT, RESOURCE TO shop;
GRANT CREATE VIEW, CREATE SEQUENCE, CREATE TRIGGER TO shop;

-- 切换到 shop 用户后建表
CREATE TABLE customer (
  id         NUMBER(19)      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name       VARCHAR2(50)    NOT NULL,
  phone      CHAR(11)        NOT NULL,
  city       VARCHAR2(30)    DEFAULT '北京',
  balance    NUMBER(12,2)    DEFAULT 0 NOT NULL,
  created_at DATE            DEFAULT SYSDATE NOT NULL,
  CONSTRAINT uk_customer_phone UNIQUE (phone)
);

CREATE TABLE product (
  id       NUMBER(19) GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  title    VARCHAR2(100) NOT NULL,
  price    NUMBER(10,2)  NOT NULL,
  stock    NUMBER(10)    DEFAULT 0 NOT NULL,
  category VARCHAR2(30)  NOT NULL
);

CREATE TABLE orders (
  id          NUMBER(19) GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id NUMBER(19) NOT NULL,
  amount      NUMBER(12,2) NOT NULL,
  status      NUMBER(1) DEFAULT 0 NOT NULL,
  created_at  DATE DEFAULT SYSDATE NOT NULL
);

CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_created  ON orders(created_at);

COMMENT ON TABLE customer IS '客户表';
```

---

## 2. Oracle 架构总览

### 2.1 实例（Instance）与数据库（Database）

这是 Oracle 与其他数据库**最大的概念差异**：

- **实例 = 内存（SGA + PGA）+ 后台进程**，是"运行时的软件"。
- **数据库 = 磁盘上的物理文件**（数据文件、控制文件、redo log）。
- 一个实例**只能**挂载一个数据库（RAC 例外：多实例挂同一个库）；一个数据库可以被多个实例同时打开（RAC）。

```
实例（内存 + 进程）
   ├── SGA：共享池 / 数据缓冲区 / redo 日志缓冲区 / 大池 / Java 池
   ├── PGA：排序区 / 哈希区 / 会话私有内存
   └── 后台进程：DBWn / LGWR / CKPT / SMON / PMON / ARCn ...

数据库（物理文件）
   ├── 数据文件（.dbf）
   ├── 控制文件（.ctl）
   ├── 联机重做日志（redo log）
   ├── 归档日志（archivelog）
   ├── 参数文件（spfile/pfile）
   ├── 密码文件（orapw）
   └── 告警日志 / 跟踪文件
```

```sql
SELECT instance_name, status FROM v$instance;
SELECT name, open_mode, database_role FROM v$database;
```

### 2.2 内存结构

**SGA（System Global Area，所有会话共享）**：

| 组件 | 作用 | 相关参数 |
|---|---|---|
| Database Buffer Cache | 缓存数据块（默认 8KB） | `db_cache_size`、`db_block_size` |
| Shared Pool | 共享 SQL 区、数据字典缓存、库缓存 | `shared_pool_size` |
| Redo Log Buffer | 缓存 redo 记录 | `log_buffer` |
| Large Pool | RMAN 备份、共享服务器、并行查询 | `large_pool_size` |
| Java Pool | JVM 相关 | `java_pool_size` |
| Streams Pool | 数据泵、GoldenGate | `streams_pool_size` |

**PGA（Program Global Area，每个会话私有）**：排序区（SORT_AREA_SIZE 自动管理）、哈希连接区、位图合并区、会话变量。

```sql
SHOW PARAMETER sga_target;
SHOW PARAMETER pga_aggregate_target;
SELECT * FROM v$sgainfo;        -- SGA 各组件实际大小
SELECT * FROM v$pgastat;        -- PGA 使用统计
```

**内存管理方式**：

```sql
-- 方式 1：ASMM（自动共享内存管理）——只设 SGA 和 PGA 目标
ALTER SYSTEM SET sga_target = 4G SCOPE=SPFILE;
ALTER SYSTEM SET pga_aggregate_target = 2G SCOPE=SPFILE;

-- 方式 2：AMM（自动内存管理）——SGA+PGA 统一托管（需 /dev/shm 足够大）
ALTER SYSTEM SET memory_target = 6G SCOPE=SPFILE;
ALTER SYSTEM SET memory_max_target = 6G SCOPE=SPFILE;
```

> AMM 在容器的 `/dev/shm` 太小时会报错，生产更常用 **ASMM**。

### 2.3 后台进程

| 进程 | 职责 |
|---|---|
| **DBWn** | 数据库写进程，把脏块写入数据文件 |
| **LGWR** | 日志写进程，把 redo 从缓冲区写入联机日志（**提交时必须先落 redo**） |
| **CKPT** | 检查点进程，更新控制文件与数据文件头 |
| **SMON** | 系统监控，实例恢复、清理临时段 |
| **PMON** | 进程监控，清理异常终止的会话 |
| **ARCn** | 归档进程（归档模式下把 redo 拷贝成归档日志） |
| **MMON/MMNL** | 管理可管理性，采集 AWR/ASH 数据 |
| **CJQ0/Jnnn** | 作业队列（`DBMS_SCHEDULER`） |
| **RVWR** | 闪回日志写进程（开启闪回数据库时） |

```sql
SELECT name, description FROM v$bgprocess WHERE paddr <> '00';
```

### 2.4 逻辑结构：表空间 → 段 → 区 → 块

```
数据库
 └── 表空间（TABLESPACE）        逻辑存储单元，对应一个或多个数据文件
      └── 段（SEGMENT）            一张表/一个索引 = 一个段
           └── 区（EXTENT）        连续的数据块，分配的最小单位
                └── 数据块（BLOCK） 最小的 I/O 单位，默认 8KB
```

```sql
-- 查看表空间
SELECT tablespace_name, status, contents FROM dba_tablespaces;

-- 表空间使用率
SELECT d.tablespace_name,
       ROUND(d.total_mb, 2)                 AS total_mb,
       ROUND(d.total_mb - NVL(f.free_mb,0), 2) AS used_mb,
       ROUND((d.total_mb - NVL(f.free_mb,0)) / d.total_mb * 100, 2) AS used_pct
FROM (SELECT tablespace_name, SUM(bytes)/1024/1024 total_mb
      FROM dba_data_files GROUP BY tablespace_name) d
LEFT JOIN (SELECT tablespace_name, SUM(bytes)/1024/1024 free_mb
           FROM dba_free_space GROUP BY tablespace_name) f
  ON d.tablespace_name = f.tablespace_name
ORDER BY used_pct DESC;
```

**常见表空间**：`SYSTEM`（数据字典）、`SYSAUX`（辅助组件）、`UNDOTBS1`（回滚）、`TEMP`（临时）、`USERS`（用户数据）。

### 2.5 物理结构

| 文件 | 作用 | 丢失后果 |
|---|---|---|
| 数据文件 `.dbf` | 存数据 | 视文件而定，需 RMAN 恢复 |
| 控制文件 `.ctl` | 记录数据库结构、SCN、检查点 | 实例无法打开（需备份或 `CREATE CONTROLFILE`） |
| 联机重做日志 `redo0*.log` | 循环写的重做记录 | 丢当前日志组 → 可能丢数据 |
| 归档日志 | redo 的离线归档 | 无法做时间点恢复 |
| 参数文件 `spfile<SID>.ora` | 启动参数（二进制） | 用备份或 pfile 重建 |
| 密码文件 `orapw<SID>` | 远程 SYSDBA 认证 | 重建即可 |
| 告警日志 `alert_<SID>.log` | 启动/错误/告警 | 排查问题的第一现场 |

```sql
SELECT name FROM v$datafile;
SELECT name FROM v$controlfile;
SELECT group#, member, status FROM v$logfile;
SELECT name FROM v$archived_log WHERE rownum <= 5;
SHOW PARAMETER spfile;
```

### 2.6 一条 SQL 的执行流程

```
客户端 → 监听器（1521）→ 服务器进程
  → 语法分析 → 语义分析（对象/权限）→ 共享池查找（软解析命中？）
  → 未命中则优化器生成执行计划（硬解析）→ 存入库缓存
  → 执行计划逐行取数（数据块 → Buffer Cache → 磁盘）
  → 返回结果
```

关键概念：

- **硬解析**：需要优化器重新生成执行计划，消耗 CPU 与共享池，高并发下可能引发 `library cache` 争用。
- **软解析**：SQL 文本与执行计划已在共享池，直接复用。
- **绑定变量**：使用 `:1` 等占位符可提升软解析率，但可能引发"绑定变量窥探"导致的计划劣化。
- **游标（Cursor）**：会话级的执行上下文，`open_cursors` 限制。

```sql
SELECT sql_id, child_number, executions, parse_calls, plan_hash_value
FROM v$sql
WHERE sql_text LIKE '%FROM orders%' AND sql_text NOT LIKE '%v$sql%';
```

### 2.7 多租户（12c+）

- **CDB（Container Database）**：根容器 `CDB$ROOT` + 种子 `PDB$SEED` + 多个 **PDB**。
- **PDB（Pluggable Database）**：可插拔数据库，相当于一个独立的"小数据库"，有自己的用户、表空间、数据字典视图。

```sql
-- 查看容器
SHOW CON_NAME;
SELECT con_id, name, open_mode FROM v$pdbs;

-- 切换容器
ALTER SESSION SET CONTAINER = pdb1;

-- 创建 PDB（从种子克隆）
CREATE PLUGGABLE DATABASE pdb2 ADMIN USER pdbadmin IDENTIFIED BY "Pdb@123"
  FILE_NAME_CONVERT = ('/pdbseed/', '/pdb2/');
ALTER PLUGGABLE DATABASE pdb2 OPEN;
ALTER PLUGGABLE DATABASE pdb2 SAVE STATE;   -- 随 CDB 自动启动
```

> 19c 的应用通常连的是 **PDB 服务名**（如 `FREEPDB1`），而不是 CDB 根。

### 2.8 连接方式

| 方式 | 说明 |
|---|---|
| 专用服务器（Dedicated） | 一个连接一个服务器进程，最常用 |
| 共享服务器（Shared） | 连接池，进程复用，适合海量短连接 |
| 本地免密 | `sqlplus / as sysdba`，依赖 OS 认证 |

监听与服务配置：

```bash
lsnrctl status          # 查看监听
lsnrctl start
tnsping ORCL            # 测试 TNS 解析
```

`tnsnames.ora` 示例：

```
ORCL =
  (DESCRIPTION =
    (ADDRESS = (PROTOCOL = TCP)(HOST = 192.168.1.10)(PORT = 1521))
    (CONNECT_DATA =
      (SERVER = DEDICATED)
      (SERVICE_NAME = ORCLPDB1)
    )
  )
```

---

## 3. 数据类型与选型

### 3.1 字符类型

| 类型 | 说明 | 场景 |
|---|---|---|
| `CHAR(n)` | 定长，不足补空格，最大 2000 字节 | 定长编码：手机号、性别 |
| `VARCHAR2(n)` | 变长，**最大 4000 字节**（`MAX_STRING_SIZE=EXTENDED` 时 32767） | 绝大多数文本 |
| `NVARCHAR2(n)` | 国家字符集（AL32UTF8） | 多语言 |
| `CLOB` | 字符大对象，最大 4G（受限于 `db_block_size`） | 长文本、JSON、日志 |
| `NCLOB` | 国家字符集大对象 | 多语言长文本 |
| `RAW(n)` | 二进制，最大 2000 字节 | 哈希值、加密串 |
| `BLOB` | 二进制大对象 | 图片、文件 |

```sql
name     VARCHAR2(50)   NOT NULL
phone    CHAR(11)       NOT NULL
content  CLOB
```

> **坑 1**：`VARCHAR2(50)` 中的 50 默认是**字节**（`VARCHAR2(50 BYTE)`），中文 UTF-8 占 3 字节，只能存 16 个汉字。需要按字符算时写 `VARCHAR2(50 CHAR)`。
> **坑 2**：`VARCHAR2` 最大 4000 字节，超长会报 `ORA-12899: value too large for column`，要用 `CLOB`。
> **坑 3**：**空字符串 `''` 就是 NULL**。`INSERT INTO t VALUES ('')` 存的是 NULL，`WHERE name = ''` 永远查不到数据，判空必须用 `IS NULL`。

### 3.2 数值类型

| 类型 | 说明 |
|---|---|
| `NUMBER(p,s)` | 定点数，p 总位数（1~38），s 小数位 |
| `NUMBER` | 不指定精度，最大 38 位有效数字，可存极大/极小值 |
| `INTEGER` / `INT` | `NUMBER(38)` 的别名 |
| `BINARY_FLOAT` | 32 位浮点（IEEE 754） |
| `BINARY_DOUBLE` | 64 位浮点，比 NUMBER 运算快 |
| `FLOAT(n)` | 二进制精度，n 为位数 |

```sql
price   NUMBER(10,2)     -- 金额，精确
qty     NUMBER(10)       -- 数量
ratio   BINARY_DOUBLE    -- 科学计算
```

> Oracle **没有** `DECIMAL` 之外的整型（`TINYINT/SMALLINT` 等都不存在），只有 `NUMBER` 系列。用 `NUMBER(1)` 存状态、`NUMBER(19)` 存大 ID。
> 金额用 `NUMBER(p,2)`，绝不用 `BINARY_DOUBLE`（二进制浮点有精度误差）。

### 3.3 日期与时间

| 类型 | 精度 | 时区 | 存储 |
|---|---|---|---|
| `DATE` | 年到秒（**含时分秒**） | 无 | 7 字节 |
| `TIMESTAMP` | 年到纳秒（默认 6 位小数秒） | 无 | 11 字节 |
| `TIMESTAMP WITH TIME ZONE` | 带时区偏移 | 有 | 13 字节 |
| `TIMESTAMP WITH LOCAL TIME ZONE` | 存 UTC，按会话时区显示 | 有 | 11 字节 |
| `INTERVAL YEAR TO MONTH` | 年月间隔 | - | - |
| `INTERVAL DAY TO SECOND` | 日时分秒间隔 | - | - |

**与 MySQL 最大的认知差异**：Oracle 的 `DATE` **自带时分秒**，`DATE` 就是"日期时间"；MySQL 的 `DATE` 只有年月日，时间要 `DATETIME`。

```sql
created_at  DATE           DEFAULT SYSDATE NOT NULL
updated_at  TIMESTAMP      DEFAULT SYSTIMESTAMP NOT NULL
tz_time     TIMESTAMP WITH TIME ZONE
```

```sql
SELECT SYSDATE, SYSTIMESTAMP FROM dual;          -- 数据库服务器时间
SELECT CURRENT_DATE, CURRENT_TIMESTAMP FROM dual; -- 会话时区时间
SELECT TO_CHAR(SYSDATE, 'YYYY-MM-DD HH24:MI:SS') FROM dual;
```

> **坑**：`NLS_DATE_FORMAT` 默认 `DD-MON-RR`，`SELECT SYSDATE` 显示成 `01-5月-24`。生产统一设 `ALTER SESSION SET NLS_DATE_FORMAT='YYYY-MM-DD HH24:MI:SS'`，或永远用 `TO_CHAR` 显式格式化。
> **`RR` 与 `YY`**：`RR` 有世纪推断规则（当前年份 00-49 视为本世纪，50-99 视为上世纪），`YY` 直接截断。写死 `YYYY` 最安全。

### 3.4 其他类型

| 类型 | 用途 |
|---|---|
| `ROWID` | 行的物理地址（最快定位单行） |
| `UROWID` | 通用行标识（IOT 表用） |
| `XMLTYPE` | XML 存储与查询 |
| `JSON`（21c+） | 原生 JSON 类型；19c 用 `VARCHAR2`/`CLOB` + `IS JSON` 约束 |
| `SDO_GEOMETRY` | 空间数据（需 Spatial 选项） |
| `VECTOR`（23ai） | 向量检索 |

```sql
-- 19c 校验 JSON
payload CLOB CHECK (payload IS JSON)

-- 21c+ 原生
payload JSON
```

### 3.5 选型原则

1. **字符集统一 `AL32UTF8`**（建库时定，后期改代价极高）。
2. **`VARCHAR2(n CHAR)`** 明确按字符计算，避免中文截断。
3. **金额 `NUMBER(p,2)`**，ID `NUMBER(19)` 或 `NUMBER`。
4. **时间用 `DATE` 还是 `TIMESTAMP`**：只需要秒级用 `DATE`（省空间、函数丰富），需要毫秒/纳秒或时区用 `TIMESTAMP`。
5. **大文本用 `CLOB`**，不要用 `VARCHAR2` 硬撑。
6. **避免隐式转换**：`WHERE phone = 13800138000`（phone 是 VARCHAR2）会触发 `TO_NUMBER(phone)`，索引失效并可能报 `ORA-01722`。

---

## 4. DDL 与约束

### 4.1 用户与 Schema

> **Oracle 中用户即 Schema**：`CREATE USER shop` 就创建了 `shop` 这个 schema，用户登录后默认操作自己的对象，访问其他 schema 的对象要加前缀 `hr.employees` 或建同义词。

```sql
CREATE USER app IDENTIFIED BY "App@123"
  DEFAULT TABLESPACE users
  TEMPORARY TABLESPACE temp
  QUOTA 1G ON users
  PROFILE default
  ACCOUNT UNLOCK;

GRANT CONNECT, RESOURCE TO app;
ALTER USER app IDENTIFIED BY "NewPwd@1";
DROP USER app CASCADE;      -- 连带删除其所有对象
```

### 4.2 表操作

```sql
CREATE TABLE t_user (
  id         NUMBER(19)   GENERATED ALWAYS AS IDENTITY,
  name       VARCHAR2(50 CHAR) NOT NULL,
  email      VARCHAR2(100 CHAR),
  age        NUMBER(3),
  status     NUMBER(1)    DEFAULT 1 NOT NULL,
  created_at DATE         DEFAULT SYSDATE NOT NULL,
  CONSTRAINT pk_t_user PRIMARY KEY (id),
  CONSTRAINT uk_t_user_email UNIQUE (email),
  CONSTRAINT ck_t_user_age CHECK (age BETWEEN 0 AND 150),
  CONSTRAINT ck_t_user_status CHECK (status IN (0, 1))
);

COMMENT ON TABLE  t_user      IS '用户表';
COMMENT ON COLUMN t_user.name IS '姓名';
```

改表：

```sql
ALTER TABLE t_user ADD (city VARCHAR2(30 CHAR) DEFAULT '北京');
ALTER TABLE t_user MODIFY (name VARCHAR2(64 CHAR));
ALTER TABLE t_user MODIFY (city NOT NULL);
ALTER TABLE t_user RENAME COLUMN city TO city_name;
ALTER TABLE t_user DROP COLUMN city_name;
ALTER TABLE t_user RENAME TO t_user_v2;
ALTER TABLE t_user ADD CONSTRAINT uk_city UNIQUE (city_name);
ALTER TABLE t_user DROP CONSTRAINT uk_city;
TRUNCATE TABLE t_user;
DROP TABLE t_user PURGE;      -- PURGE 不进回收站
```

> Oracle 有**回收站**（Recycle Bin）：`DROP TABLE` 只是重命名放入回收站，可以 `FLASHBACK TABLE t_user TO BEFORE DROP` 找回。`PURGE` 才是真删。

### 4.3 五类约束

| 约束 | 关键字 | 说明 |
|---|---|---|
| 主键 | `PRIMARY KEY` | 唯一 + 非空，**自动创建唯一索引** |
| 唯一 | `UNIQUE` | 允许多个 NULL（Oracle 唯一索引不索引全 NULL 行） |
| 非空 | `NOT NULL` | 本质是 `CHECK (col IS NOT NULL)` |
| 检查 | `CHECK` | 值域校验，**立即生效**（不像 MySQL 5.7 空转） |
| 外键 | `FOREIGN KEY` | 引用完整性，可级联 |

```sql
CREATE TABLE account (
  id      NUMBER(19) GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id NUMBER(19) NOT NULL,
  type    NUMBER(2)  NOT NULL,
  amount  NUMBER(12,2) NOT NULL,
  CONSTRAINT fk_acc_user FOREIGN KEY (user_id) REFERENCES t_user(id)
    ON DELETE CASCADE,
  CONSTRAINT ck_acc_amount CHECK (amount >= 0)
);
```

外键动作：`ON DELETE CASCADE`（级联删）、`ON DELETE SET NULL`（置空）、默认 `NO ACTION`（拒绝）。

### 4.4 约束状态（Oracle 特色）

约束有两个正交属性：

- `ENABLE` / `DISABLE`：是否对**新数据**校验。
- `VALIDATE` / `NOVALIDATE`：是否校验**已有数据**。

| 组合 | 含义 |
|---|---|
| `ENABLE VALIDATE` | 默认，新旧数据都校验 |
| `ENABLE NOVALIDATE` | 新数据校验，旧数据不管（常用于数据修复后快速启用） |
| `DISABLE VALIDATE` | 不允许任何 DML，但保留索引（用于数据仓库的只读表） |
| `DISABLE NOVALIDATE` | 完全不校验（批量导入前临时关闭） |

```sql
ALTER TABLE orders DISABLE CONSTRAINT fk_orders_customer;
-- 批量导入
ALTER TABLE orders ENABLE NOVALIDATE CONSTRAINT fk_orders_customer;
-- 校验历史数据后再升级为 VALIDATE
ALTER TABLE orders ENABLE VALIDATE CONSTRAINT fk_orders_customer;
```

### 4.5 延迟约束（DEFERRABLE）

Oracle 支持把约束检查推迟到 `COMMIT` 时——这对"先插子表再插父表"或循环引用非常有用，MySQL 的外键是**不支持**延迟的。

```sql
ALTER TABLE account MODIFY CONSTRAINT fk_acc_user DEFERRABLE INITIALLY DEFERRED;

SET CONSTRAINT fk_acc_user IMMEDIATE;   -- 临时立即检查
SET CONSTRAINT ALL DEFERRED;
```

### 4.6 序列与自增

```sql
-- 传统方式：显式序列（11g 及以前唯一选择）
CREATE SEQUENCE seq_orders_id
  START WITH 1 INCREMENT BY 1
  CACHE 20          -- 缓存到内存，提升并发；实例崩溃会跳号
  NOORDER NOCYCLE;

INSERT INTO orders (id, customer_id, amount)
VALUES (seq_orders_id.NEXTVAL, 1, 100);

SELECT seq_orders_id.CURRVAL FROM dual;   -- 当前会话最后一次取值

-- 12c+：IDENTITY 列（内部仍用序列）
id NUMBER(19) GENERATED ALWAYS AS IDENTITY
id NUMBER(19) GENERATED BY DEFAULT AS IDENTITY   -- 允许显式插入
```

> **跳号是正常的**：`CACHE` + 实例重启/回滚都会导致序列不连续。业务不能假设 ID 连续（否则对账会出错）。

### 4.7 临时表

Oracle 的临时表是**永久定义 + 会话/事务级数据**，与 MySQL 的 `CREATE TEMPORARY TABLE`（会话结束即删表）不同。

```sql
CREATE GLOBAL TEMPORARY TABLE tmp_items (
  id NUMBER, name VARCHAR2(50)
) ON COMMIT DELETE ROWS;      -- 事务结束清空（默认）
-- 或 ON COMMIT PRESERVE ROWS（会话结束清空）
```

数据写临时表空间，不产生 redo（`NOLOGGING` 效果），适合中间结果。

### 4.8 外部表

把操作系统文件当只读表查询（需 `ORACLE_DIRECTORY`）：

```sql
CREATE OR REPLACE DIRECTORY ext_dir AS '/data/ext';
GRANT READ ON DIRECTORY ext_dir TO shop;

CREATE TABLE ext_sales (
  order_id NUMBER, amount NUMBER, order_date DATE
) ORGANIZATION EXTERNAL (
  TYPE ORACLE_LOADER
  DEFAULT DIRECTORY ext_dir
  ACCESS PARAMETERS (
    RECORDS DELIMITED BY NEWLINE
    FIELDS TERMINATED BY ','
    (order_id, amount, order_date DATE 'YYYY-MM-DD')
  )
  LOCATION ('sales.csv')
);
```

常用于 ETL 数据加载、日志分析，配合 `EXTERNAL TABLE` + `INSERT INTO ... SELECT` 高速导入。

---

## 5. DML：增删改与 MERGE

### 5.1 INSERT

```sql
INSERT INTO product (title, price, stock, category)
VALUES ('机械键盘', 399.00, 100, '数码');

-- 多行插入：Oracle 9i 起支持
INSERT ALL
  INTO product (title, price, stock, category) VALUES ('鼠标', 99, 200, '数码')
  INTO product (title, price, stock, category) VALUES ('水杯', 29.9, 500, '家居')
SELECT * FROM dual;

-- 条件多表插入
INSERT FIRST
  WHEN amount > 1000 THEN INTO big_orders (id, amount) VALUES (id, amount)
  WHEN amount > 100  THEN INTO mid_orders (id, amount) VALUES (id, amount)
  ELSE                 INTO small_orders (id, amount) VALUES (id, amount)
SELECT id, amount FROM orders;

-- 查询插入
INSERT INTO product_backup SELECT * FROM product WHERE category = '数码';

-- RETURNING INTO：拿回自增 ID
DECLARE
  v_id NUMBER;
BEGIN
  INSERT INTO product (title, price, stock, category)
  VALUES ('耳机', 199, 50, '数码')
  RETURNING id INTO v_id;
  DBMS_OUTPUT.PUT_LINE('new id = ' || v_id);
END;
/
```

### 5.2 UPDATE

```sql
UPDATE product SET stock = stock - 1 WHERE id = 1;

-- 子查询更新
UPDATE product p
SET price = (SELECT AVG(price) FROM product)
WHERE category = '数码';

-- 带 EXISTS 的相关更新
UPDATE orders o
SET status = 1
WHERE EXISTS (SELECT 1 FROM payment p WHERE p.order_id = o.id AND p.status = 1);

COMMIT;
```

### 5.3 DELETE

```sql
DELETE FROM orders WHERE id = 100;
DELETE FROM log WHERE created_at < ADD_MONTHS(SYSDATE, -6);

-- 删除重复数据保留最小 id
DELETE FROM orders o1
WHERE o1.rowid > (SELECT MIN(o2.rowid) FROM orders o2
                  WHERE o1.customer_id = o2.customer_id);
COMMIT;
```

> `DELETE` 产生 undo 与 redo，大表删除要做**分批 + 提交**，否则 undo 表空间暴涨、`ORA-01555` 快照过旧。清空整表用 `TRUNCATE`（DDL，不产生 undo，不可回滚，重置高水位线 HWM）。

### 5.4 MERGE（Upsert 的标准写法）

MySQL 用 `INSERT ... ON DUPLICATE KEY UPDATE` / `REPLACE`；Oracle 用 `MERGE`：

```sql
MERGE INTO product p
USING (SELECT 1 AS id, '机械键盘' AS title, 359 AS price, 80 AS stock, '数码' AS category
       FROM dual) s
ON (p.id = s.id)
WHEN MATCHED THEN
  UPDATE SET p.price = s.price, p.stock = s.stock
WHEN NOT MATCHED THEN
  INSERT (id, title, price, stock, category)
  VALUES (s.id, s.title, s.price, s.stock, s.category);
```

> `MERGE` 是**单条语句**，原子性由语句保证；比"先查再决定 insert/update"的两步写法更安全（后者在并发下有竞态）。

### 5.5 闪回查询（误更新救星）

```sql
-- 查询 10 分钟前的数据（依赖 undo 保留时间）
SELECT * FROM orders AS OF TIMESTAMP (SYSTIMESTAMP - INTERVAL '10' MINUTE)
WHERE id = 100;

-- 按 SCN 查
SELECT * FROM orders AS OF SCN 12345678 WHERE id = 100;

-- 版本查询：看这行被改过哪些版本
SELECT versions_starttime, versions_operation, amount
FROM orders VERSIONS BETWEEN TIMESTAMP
     (SYSTIMESTAMP - INTERVAL '1' HOUR) AND SYSTIMESTAMP
WHERE id = 100;
```

**用闪回查询恢复误更新**：

```sql
-- 1) 确认旧值
SELECT * FROM orders AS OF TIMESTAMP (SYSTIMESTAMP - INTERVAL '30' MINUTE) WHERE id = 100;
-- 2) 用旧值回写
UPDATE orders SET amount = 888
WHERE id = 100
  AND amount <> (SELECT amount FROM orders AS OF TIMESTAMP (SYSTIMESTAMP - INTERVAL '30' MINUTE) WHERE id = 100);
```

> 前提：`undo_retention` 足够大、undo 表空间没被覆盖。这是 Oracle 相比 MySQL 的**杀手级特性**——MySQL 只能靠 binlog 解析工具恢复。

### 5.6 事务控制

```sql
COMMIT;
ROLLBACK;
SAVEPOINT sp1;
ROLLBACK TO SAVEPOINT sp1;
```

> Oracle **没有** `START TRANSACTION` / `BEGIN TRANSACTION`。事务在第一条 DML 时**隐式开始**，`COMMIT`/`ROLLBACK`/DDL 结束。DDL 会自动提交前后的 DML（隐式提交）。

---

## 6. 查询（DQL）

### 6.1 基本查询

```sql
SELECT id, title, price, price * 0.8 AS discount_price
FROM product
WHERE category = '数码'
  AND price BETWEEN 100 AND 2000
  AND title LIKE '机%'
ORDER BY price DESC, id ASC;
```

`LIKE` 通配符：`%` 任意多字符，`_` 单字符。注意 Oracle 的 `LIKE` **区分大小写**（取决于 `NLS_COMP`/`NLS_SORT` 设置），需要不敏感时用 `UPPER(col) LIKE UPPER('%xx%')` 或 `REGEXP_LIKE(..., 'i')`。

### 6.2 分页：ROWNUM 与 FETCH FIRST

**ROWNUM 的坑**：`ROWNUM` 在 `ORDER BY` **之前**分配，所以下面这条是错的：

```sql
-- ❌ 取到的是随机 10 行，再排序
SELECT * FROM orders WHERE ROWNUM <= 10 ORDER BY amount DESC;
```

正确写法（三层嵌套）：

```sql
-- ✅ 11g 及以前的标准写法
SELECT * FROM (
  SELECT a.*, ROWNUM rn FROM (
    SELECT * FROM orders ORDER BY amount DESC
  ) a WHERE ROWNUM <= 20
) WHERE rn > 10;
```

12c+ 语法（推荐，与标准 SQL 一致）：

```sql
SELECT * FROM orders ORDER BY amount DESC
OFFSET 10 ROWS FETCH NEXT 10 ROWS ONLY;

-- 取前 10 行
SELECT * FROM orders ORDER BY amount DESC FETCH FIRST 10 ROWS ONLY;

-- 按比例取（前 10%）
SELECT * FROM orders ORDER BY amount DESC FETCH FIRST 10 PERCENT ROWS ONLY;

-- 并列也取（WITH TIES）
SELECT * FROM orders ORDER BY amount DESC FETCH FIRST 10 ROWS WITH TIES;
```

> 分页也可以直接用分析函数 `ROW_NUMBER() OVER (ORDER BY ...)`，语义更清晰，但需要子查询包裹。

### 6.3 聚合与分组

```sql
SELECT category,
       COUNT(*)      AS cnt,
       SUM(stock)    AS total_stock,
       AVG(price)    AS avg_price,
       MAX(price)    AS max_price
FROM product
GROUP BY category
HAVING COUNT(*) >= 2
ORDER BY total_stock DESC;

-- ROLLUP：生成小计与总计
SELECT category, COUNT(*) FROM product GROUP BY ROLLUP(category);

-- CUBE：所有维度组合
SELECT category, city, COUNT(*) FROM product GROUP BY CUBE(category, city);

-- GROUPING SETS：指定需要的组合
SELECT category, city, COUNT(*) FROM product
GROUP BY GROUPING SETS ((category), (city), ());

-- LISTAGG：组内拼接（对应 MySQL 的 GROUP_CONCAT）
SELECT customer_id,
       LISTAGG(id, ',') WITHIN GROUP (ORDER BY id DESC) AS order_ids
FROM orders GROUP BY customer_id;

-- KEEP：取每组第一/最后一条的某列（"分组 Top1"神器）
SELECT category,
       MAX(price) KEEP (DENSE_RANK FIRST ORDER BY price DESC) AS max_price_title
FROM product GROUP BY category;

-- GROUPING()：判断某列是否为 ROLLUP 生成的小计行
SELECT category, GROUPING(category) AS is_subtotal, COUNT(*)
FROM product GROUP BY ROLLUP(category);
```

### 6.4 多表连接

```sql
-- ANSI 内连接
SELECT o.id, c.name, o.amount
FROM orders o
JOIN customer c ON o.customer_id = c.id;

-- ANSI 左外连接
SELECT c.id, c.name, COUNT(o.id) AS order_cnt
FROM customer c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name;

-- 老式 (+) 外连接语法（存量代码里大量存在）
SELECT c.id, c.name, o.amount
FROM customer c, orders o
WHERE c.id = o.customer_id(+);      -- (+) 在"可能为空"的一侧

-- 全外连接
SELECT * FROM a FULL OUTER JOIN b ON a.id = b.id;

-- 自连接
SELECT a.name, b.name
FROM customer a JOIN customer b
  ON a.city = b.city AND a.balance < b.balance;
```

> `(+)` 只能用于外连接，且不能与 ANSI 语法混用；**方向容易写反**：`(+)` 放在"需要补 NULL 的表"那一侧。

### 6.5 子查询

```sql
-- 标量子查询
SELECT title, price, (SELECT AVG(price) FROM product) AS avg_all FROM product;

-- IN / NOT IN
SELECT * FROM customer
WHERE id IN (SELECT customer_id FROM orders WHERE amount > 1000);

-- EXISTS（大表优先）
SELECT * FROM customer c
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);

-- 相关子查询
SELECT * FROM product p
WHERE price > (SELECT AVG(price) FROM product WHERE category = p.category);

-- 内联视图（FROM 子查询）
SELECT t.category, t.cnt
FROM (SELECT category, COUNT(*) cnt FROM product GROUP BY category) t
WHERE t.cnt > 1;

-- WITH 子查询因子化（提升可读性，也可加 /*+ MATERIALIZE */ 物化）
WITH paid AS (
  SELECT customer_id, SUM(amount) total
  FROM orders WHERE status = 1 GROUP BY customer_id
)
SELECT c.name, p.total
FROM customer c JOIN paid p ON p.customer_id = c.id
WHERE p.total > 1000;
```

> `NOT IN` 子查询结果含 `NULL` 时整体返回空（与 MySQL 相同的坑）。**优先用 `NOT EXISTS` 或 `MINUS`**。

### 6.6 集合运算

```sql
SELECT id FROM orders WHERE status = 1
UNION            -- 去重 + 排序
SELECT id FROM orders WHERE amount > 500;

SELECT id FROM orders WHERE status = 1
UNION ALL        -- 不去重，性能好
SELECT id FROM orders WHERE amount > 500;

SELECT id FROM orders WHERE status = 1
MINUS            -- 差集（MySQL 没有，用 NOT EXISTS 模拟）
SELECT id FROM orders WHERE amount > 500;

INTERSECT        -- 交集
```

### 6.7 分析函数（Oracle 的强项）

Oracle 从 8i 就支持分析函数，比 MySQL 早十几年，功能也更全。

```sql
-- 排名三兄弟
SELECT title, category, price,
       ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC) AS rn,
       RANK()       OVER (PARTITION BY category ORDER BY price DESC) AS rk,
       DENSE_RANK() OVER (PARTITION BY category ORDER BY price DESC) AS drk
FROM product;

-- 每组 Top1（最常用）
SELECT * FROM (
  SELECT p.*, ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC) rn
  FROM product p
) WHERE rn = 1;

-- 上下行比较
SELECT id, amount,
       LAG(amount, 1, 0)  OVER (ORDER BY id) AS prev_amount,
       LEAD(amount, 1, 0) OVER (ORDER BY id) AS next_amount,
       amount - LAG(amount) OVER (ORDER BY id) AS diff
FROM orders;

-- 累计与移动平均
SELECT id, amount,
       SUM(amount) OVER (ORDER BY id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
       AVG(amount) OVER (ORDER BY id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS ma3,
       SUM(amount) OVER () AS grand_total,
       RATIO_TO_REPORT(amount) OVER () AS pct
FROM orders;

-- 首末值
SELECT id, amount,
       FIRST_VALUE(amount) OVER (PARTITION BY customer_id ORDER BY id) AS first_amt,
       LAST_VALUE(amount)  OVER (PARTITION BY customer_id ORDER BY id
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_amt
FROM orders;

-- 分桶
SELECT id, amount, NTILE(4) OVER (ORDER BY amount) AS quartile FROM orders;
```

### 6.8 层次查询（CONNECT BY）

MySQL 8.0 才用递归 CTE 实现，Oracle 从 9i 就有专门语法：

```sql
SELECT LEVEL, LPAD(' ', (LEVEL-1)*2) || name AS tree_name,
       SYS_CONNECT_BY_PATH(name, '/') AS path,
       CONNECT_BY_ROOT name AS root_name,
       CONNECT_BY_ISLEAF AS is_leaf
FROM dept
START WITH parent_id IS NULL
CONNECT BY PRIOR id = parent_id
ORDER SIBLINGS BY name;
```

- `PRIOR id = parent_id`：向下递归（父 → 子）。
- `NOCYCLE`：防止环导致死循环，配合 `CONNECT_BY_ISCYCLE`。
- 11g+ 也可以用递归 `WITH`（`WITH ... (SELECT ... UNION ALL SELECT ... FROM cte JOIN ...)`）。

### 6.9 PIVOT / UNPIVOT

```sql
-- 行转列
SELECT * FROM (
  SELECT category, status FROM orders
)
PIVOT (
  COUNT(*) FOR status IN (0 AS unpaid, 1 AS paid, 2 AS canceled)
);

-- 列转行
SELECT * FROM pivot_table
UNPIVOT (
  cnt FOR status IN (unpaid, paid, canceled)
);
```

### 6.10 其他常用子句

```sql
-- 外连接 + 空值处理
SELECT NVL(o.amount, 0) FROM customer c LEFT JOIN orders o ON ...;

-- CASE 表达式（行转列的另一种写法）
SELECT customer_id,
       SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS unpaid,
       SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS paid
FROM orders GROUP BY customer_id;

-- MODEL 子句（电子表格式计算，报表场景偶尔用）
-- 采样查询
SELECT * FROM orders SAMPLE(10);

-- 闪回查询
SELECT * FROM orders AS OF TIMESTAMP (SYSTIMESTAMP - INTERVAL '5' MINUTE);
```

---

## 7. 内置函数

### 7.1 字符函数

```sql
SELECT 'a' || 'b' || 'c' FROM dual;              -- abc（Oracle 用 || 拼接，不是 CONCAT 多参）
SELECT CONCAT('a', 'b') FROM dual;               -- ab（只支持两个参数）
SELECT LENGTH('张三') FROM dual;                  -- 2（字符数）
SELECT LENGTHB('张三') FROM dual;                 -- 6（字节数）
SELECT SUBSTR('abcdef', 2, 3) FROM dual;         -- bcd（Oracle 下标从 1 开始）
SELECT INSTR('abcdef', 'cd') FROM dual;          -- 3
SELECT INSTR('a.b.c', '.', 1, 2) FROM dual;      -- 3（第 2 次出现）
SELECT LPAD('7', 3, '0') FROM dual;              -- 007
SELECT RPAD('ab', 5, '*') FROM dual;             -- ab***
SELECT TRIM('  x  ') FROM dual;                  -- x
SELECT TRIM(BOTH 'x' FROM 'xxaxx') FROM dual;    -- a
SELECT REPLACE('a-b-c', '-', '_') FROM dual;     -- a_b_c
SELECT TRANSLATE('abc', 'abc', 'xyz') FROM dual; -- xyz（逐字符映射）
SELECT UPPER('ab'), LOWER('AB'), INITCAP('hello world') FROM dual;
SELECT REVERSE('abc') FROM dual;                 -- cba
SELECT ASCII('A'), CHR(65) FROM dual;            -- 65 / A
```

> Oracle 的 `SUBSTR/INSTR` 下标从 **1** 开始（MySQL 也是 1，但很多语言是 0）；`SUBSTR(str, 0, 3)` 会被当作 1。

### 7.2 数值函数

```sql
SELECT ROUND(3.14159, 2) FROM dual;     -- 3.14
SELECT TRUNC(3.14159, 2) FROM dual;     -- 3.14（截断，不是四舍五入）
SELECT CEIL(3.1), FLOOR(3.9) FROM dual; -- 4 / 3
SELECT ABS(-5), MOD(10, 3) FROM dual;   -- 5 / 1
SELECT POWER(2, 10), SQRT(16) FROM dual;-- 1024 / 4
SELECT DBMS_RANDOM.VALUE(1, 100) FROM dual;  -- 随机数
SELECT DBMS_RANDOM.STRING('U', 8) FROM dual; -- 随机大写串
```

### 7.3 日期函数

```sql
SELECT SYSDATE FROM dual;                                  -- 当前时间
SELECT SYSTIMESTAMP FROM dual;                             -- 带时区的时间戳
SELECT ADD_MONTHS(SYSDATE, 1) FROM dual;                   -- 一个月后
SELECT MONTHS_BETWEEN(SYSDATE, DATE '2024-01-01') FROM dual;
SELECT LAST_DAY(SYSDATE) FROM dual;                        -- 当月最后一天
SELECT NEXT_DAY(SYSDATE, '星期一') FROM dual;               -- 下一个周一
SELECT TRUNC(SYSDATE) FROM dual;                           -- 今天 00:00:00
SELECT TRUNC(SYSDATE, 'MM') FROM dual;                     -- 本月 1 日
SELECT TRUNC(SYSDATE, 'YYYY') FROM dual;                   -- 本年 1 月 1 日
SELECT EXTRACT(YEAR FROM SYSDATE), EXTRACT(MONTH FROM SYSDATE) FROM dual;
SELECT TO_CHAR(SYSDATE, 'YYYY-MM-DD HH24:MI:SS DAY') FROM dual;
SELECT TO_DATE('2024-05-01 10:30:00', 'YYYY-MM-DD HH24:MI:SS') FROM dual;

-- 日期加减用 INTERVAL 或数字（数字单位是天）
SELECT SYSDATE + 1 FROM dual;                        -- 明天
SELECT SYSDATE + 1/24 FROM dual;                     -- 1 小时后
SELECT SYSDATE + INTERVAL '1' HOUR FROM dual;
SELECT SYSDATE + INTERVAL '2' MONTH FROM dual;

-- 日期差
SELECT SYSDATE - DATE '2024-01-01' AS days FROM dual;        -- 天数（含小数）
SELECT ROUND((SYSDATE - DATE '2024-01-01') * 24) AS hours FROM dual;
```

> **坑**：`WHERE TRUNC(created_at) = DATE '2024-05-01'` 会导致**索引失效**（列上运算）。正确写法是范围：
> ```sql
> WHERE created_at >= DATE '2024-05-01'
>   AND created_at <  DATE '2024-05-02'
> ```

### 7.4 转换函数

```sql
SELECT TO_CHAR(1234.5678, 'FM9999.99') FROM dual;       -- 1234.57
SELECT TO_CHAR(SYSDATE, 'YYYY"年"MM"月"DD"日"') FROM dual;
SELECT TO_NUMBER('1,234.5', '9,999.99') FROM dual;
SELECT TO_DATE('2024-05-01', 'YYYY-MM-DD') FROM dual;
SELECT CAST('123' AS NUMBER) FROM dual;
SELECT CAST(SYSDATE AS TIMESTAMP) FROM dual;
```

**隐式转换规则**：`字符串 ↔ 数字`（`'1' + 1 = 2`）、`字符串 ↔ 日期`（依赖 `NLS_DATE_FORMAT`）。隐式转换是索引失效与 `ORA-01722: invalid number` 的头号元凶。

### 7.5 空值函数

```sql
SELECT NVL(NULL, 'default') FROM dual;           -- default
SELECT NVL2(NULL, 'notnull', 'isnull') FROM dual;-- isnull
SELECT COALESCE(NULL, NULL, 'x') FROM dual;      -- x（可多参数，标准 SQL）
SELECT NULLIF(1, 1) FROM dual;                   -- NULL

-- DECODE：Oracle 特有的等值判断（类似 CASE，但用等值）
SELECT DECODE(status, 0, '待支付', 1, '已支付', 2, '已取消', '未知') FROM orders;

-- CASE 表达式（标准 SQL）
SELECT CASE WHEN amount > 1000 THEN '高' WHEN amount > 100 THEN '中' ELSE '低' END FROM orders;
```

> **`NVL` vs `COALESCE`**：`NVL` 只有两个参数且会做类型转换；`COALESCE` 是标准 SQL、支持多参数、短路求值。新代码优先 `COALESCE`。
> **`DECODE` 的坑**：`DECODE(col, NULL, 'x')` 永远返回 NULL（因为 `NULL = NULL` 不成立），判空必须用 `NVL`。

### 7.6 聚合与分析

```sql
COUNT(*), COUNT(col), SUM(), AVG(), MAX(), MIN()
LISTAGG(expr, ',') WITHIN GROUP (ORDER BY ...)
MEDIAN()
STDDEV(), VARIANCE()
MAX(...) KEEP (DENSE_RANK FIRST ORDER BY ...)
```

### 7.7 正则函数

```sql
SELECT REGEXP_LIKE('abc123', '^[a-z]+\d+$') FROM dual;        -- TRUE
SELECT REGEXP_SUBSTR('abc123def', '\d+') FROM dual;           -- 123
SELECT REGEXP_REPLACE('a1b2c3', '\d', '') FROM dual;          -- abc
SELECT REGEXP_INSTR('abc123', '\d') FROM dual;                -- 4
SELECT REGEXP_COUNT('a1b2c3', '\d') FROM dual;                -- 3

-- 按分隔符拆分（对应 MySQL 的 SUBSTRING_INDEX）
SELECT REGEXP_SUBSTR('a,b,c', '[^,]+', 1, 2) FROM dual;       -- b
```

### 7.8 JSON 函数（12c+）

```sql
SELECT JSON_VALUE('{"a":1,"b":{"c":2}}', '$.b.c') FROM dual;  -- 2
SELECT JSON_QUERY('{"a":[1,2]}', '$.a') FROM dual;            -- [1,2]
SELECT JSON_EXISTS('{"a":1}', '$.a') FROM dual;               -- TRUE

-- 建表时校验
CREATE TABLE t (payload CLOB CHECK (payload IS JSON));

-- 12c+ 简化语法（点号访问）
SELECT t.payload.a FROM t;                 -- 需对象为 JSON 类型或加 IS JSON 约束
```

21c+ 有原生 `JSON` 类型与 `JSON_TABLE` 更强支持；23ai 还支持 `JSON-Relational Duality` 视图。

---

## 8. 事务与一致性读

### 8.1 ACID 在 Oracle 中的实现

| 特性 | Oracle 的机制 |
|---|---|
| 原子性 | undo 段（回滚段），`ROLLBACK` 恢复旧值 |
| 一致性 | undo + SCN 实现**语句级一致性读** |
| 隔离性 | 默认 **Read Committed**，无脏读，读不加锁 |
| 持久性 | redo log + `COMMIT` 时 LGWR 落盘 |

**Oracle 最核心的机制：一致性读（Consistent Read）**

- 每个数据块头都有 **SCN**；每次查询开始时记录一个 SCN。
- 若数据块 SCN 晚于查询 SCN，Oracle 从 undo 构造出"查询开始时刻"的版本 → **读不阻塞写，写不阻塞读**（这是 Oracle 并发能力强的根源）。
- 因此 Oracle **永远不会脏读**，也不需要在读时加共享锁（MySQL 的 MyISAM 表锁、甚至 InnoDB 的间隙锁在 Oracle 里都不存在对应物）。

### 8.2 事务控制

```sql
-- 隐式开始（第一条 DML）
INSERT INTO orders (customer_id, amount) VALUES (1, 100);
SAVEPOINT s1;
UPDATE customer SET balance = balance - 100 WHERE id = 1;
ROLLBACK TO s1;      -- 只回滚 UPDATE
COMMIT;              -- 提交 INSERT
```

**隐式提交**：DDL（CREATE/ALTER/DROP/TRUNCATE）、`GRANT`、`REVOKE`、正常退出 SQL*Plus（`EXIT` 默认提交，`EXIT ROLLBACK` 才是回滚）。

### 8.3 隔离级别

Oracle 只支持 **两种**：

```sql
-- 默认：语句级读一致性（每条语句看到语句开始时刻的快照）
ALTER SESSION SET ISOLATION_LEVEL = READ COMMITTED;

-- 事务级读一致性（整个事务看到事务开始时刻的快照）
ALTER SESSION SET ISOLATION_LEVEL = SERIALIZABLE;

-- 只读事务（报表用）
SET TRANSACTION READ ONLY;
```

| 级别 | 说明 | 幻读 |
|---|---|---|
| READ COMMITTED（默认） | 每条语句一个快照 | 可能（同一事务两次查询结果不同） |
| SERIALIZABLE | 整个事务一个快照 + 冲突检测 | 不会（冲突时报 `ORA-08177`） |
| READ ONLY | 事务内不允许 DML | 不会（但只读） |

> **与 MySQL 的差异**：MySQL 有 4 种隔离级别且默认 RR；Oracle 只有 READ COMMITTED 和 SERIALIZABLE，默认 RC，**没有 RR**。Oracle 的 SERIALIZABLE 相当于"用乐观并发控制模拟串行"，冲突时让事务失败重试，而不是加锁阻塞。

### 8.4 锁与并发

- 行级锁：`SELECT ... FOR UPDATE` 手动加锁，或 DML 自动加 `TX` 锁。
- **没有读锁**：普通 `SELECT` 不加任何锁。
- 等待用 `NOWAIT` 或 `WAIT n` 避免无限等待：

```sql
SELECT * FROM orders WHERE id = 1 FOR UPDATE NOWAIT;    -- 拿不到立刻报 ORA-00054
SELECT * FROM orders WHERE id = 1 FOR UPDATE WAIT 5;    -- 等 5 秒
SELECT * FROM orders WHERE id = 1 FOR UPDATE SKIP LOCKED; -- 跳过被锁行（队列消费神器）
```

### 8.5 快照过旧（ORA-01555）

一致性读依赖 undo，若查询需要的旧版本已被覆盖：

```
ORA-01555: snapshot too old: rollback segment number X with name "..." too small
```

**原因**：长查询 + 高 DML 并发 + `undo_retention` 太小 + undo 表空间不足。

**处理**：

```sql
SHOW PARAMETER undo_retention;          -- 默认 900 秒
ALTER SYSTEM SET undo_retention = 10800 SCOPE=BOTH;   -- 3 小时
ALTER TABLESPACE undotbs1 RETENTION GUARANTEE;        -- 保证不被覆盖（有风险，会撑爆 undo）
```

> 根治：缩短查询、错峰跑批、加大 undo 表空间。

### 8.6 自治事务

PL/SQL 中独立于主事务提交/回滚的子事务，典型用于**日志记录**（主事务回滚了，日志也要留下）：

```sql
CREATE OR REPLACE PROCEDURE log_error(p_msg VARCHAR2) IS
  PRAGMA AUTONOMOUS_TRANSACTION;
BEGIN
  INSERT INTO error_log(msg, created_at) VALUES (p_msg, SYSDATE);
  COMMIT;      -- 只提交自己的
END;
/
```

### 8.7 分布式事务

- **两阶段提交（2PC）**：`COMMIT COMMENT '...'` 协调多个数据库，用 `DBA_2PC_PENDING` 查未决事务。
- 补偿：`COMMIT FORCE` / `ROLLBACK FORCE` 手工裁决。
- 现代架构更倾向：消息最终一致、Saga、Seata。

### 8.8 事务最佳实践

1. 事务要短，不要在事务里做网络调用、等用户输入。
2. 大批量 DML 分批提交（每批 1000~5000 行），避免 undo 暴涨。
3. 避免在事务中 DDL（隐式提交会打断事务）。
4. 热点行用 `UPDATE ... WHERE id = ?` 走主键，减少锁范围。
5. 需要"先查后改"时用 `SELECT ... FOR UPDATE` 或 `MERGE` 保证原子。
6. 长查询与批量 DML 错峰，避免 `ORA-01555`。

---

# 第二部分 进阶

## 9. 存储结构与表类型

### 9.1 表空间管理

**本地管理表空间（LMT）** 是现代标准（9i 起默认，10g 起唯一），用位图管理区分配，避免字典表空间争用。

```sql
-- 创建数据表空间（自动扩展）
CREATE TABLESPACE app_data
  DATAFILE '/u01/app/oracle/oradata/ORCL/app_data01.dbf'
  SIZE 1G AUTOEXTEND ON NEXT 256M MAXSIZE 20G
  EXTENT MANAGEMENT LOCAL
  SEGMENT SPACE MANAGEMENT AUTO      -- ASSM，推荐
  DEFAULT COMPRESS FOR OLTP;         -- 可选：Advanced Compression 选项

-- 创建临时表空间
CREATE TEMPORARY TABLESPACE app_temp
  TEMPFILE '/u01/app/oracle/oradata/ORCL/app_temp01.dbf'
  SIZE 1G AUTOEXTEND ON NEXT 256M MAXSIZE 10G;

-- 创建 undo 表空间
CREATE UNDO TABLESPACE undotbs2
  DATAFILE '/u01/app/oracle/oradata/ORCL/undotbs02.dbf' SIZE 2G AUTOEXTEND ON;

-- 给表空间加数据文件（扩容）
ALTER TABLESPACE app_data
  ADD DATAFILE '/u01/app/oracle/oradata/ORCL/app_data02.dbf' SIZE 4G AUTOEXTEND ON;

-- 迁移表到新表空间
ALTER TABLE orders MOVE TABLESPACE app_data;
ALTER INDEX idx_orders_customer REBUILD TABLESPACE app_idx;
```

**ASSM（自动段空间管理）**：用位图管理块内空闲空间，替代手工 `PCTFREE/PCTUSED`。建表空间时 `SEGMENT SPACE MANAGEMENT AUTO` 即开启。

**区（EXTENT）分配**：本地管理表空间默认 `AUTOALLOCATE`，由 Oracle 按 64K → 1M → 8M → 64M 逐步放大，适合不确定增长的表。

### 9.2 高水位线（HWM）

- **HWM** 是段"曾经用到的最高位置"，`TRUNCATE`/`MOVE` 后才下降。
- `DELETE` 全表数据后，HWM 不变，全表扫描仍要扫到 HWM → 查询依旧慢，段空间也不释放。
- 解决办法：`ALTER TABLE t SHRINK SPACE` 或 `ALTER TABLE t MOVE` 重建（要重建索引）。

```sql
-- 查看表实际占用
SELECT segment_name, bytes/1024/1024 AS mb, blocks
FROM user_segments WHERE segment_name = 'ORDERS';

-- 段收缩（在线，需行移动）
ALTER TABLE orders ENABLE ROW MOVEMENT;
ALTER TABLE orders SHRINK SPACE CASCADE;
```

### 9.3 表类型

| 表类型 | 说明 | 场景 |
|---|---|---|
| **堆表（Heap）** | 默认，数据无序存放，全表扫描按 HWM | 绝大多数表 |
| **索引组织表（IOT）** | 数据按主键顺序存在 B*Tree 叶子上 | 主键查询密集、行小 |
| **簇表（Cluster）** | 多个表共享同一数据块，按簇键聚簇 | 主从表经常一起查（如订单+明细） |
| **分区表** | 按规则切分到多个段 | 大表（详见第 15 章） |
| **外部表** | 数据在 OS 文件里 | ETL 导入导出 |
| **全局临时表（GTT）** | 定义永久、数据临时 | 中间结果集 |

**IOT 示例**（省一次回表，主键即数据）：

```sql
CREATE TABLE dept_iot (
  dept_id   NUMBER(4) PRIMARY KEY,
  dept_name VARCHAR2(30),
  loc       VARCHAR2(30)
) ORGANIZATION INDEX;
```

**簇表示例**：

```sql
CREATE CLUSTER order_cluster (customer_id NUMBER(19))
  SIZE 1024 HASHKEYS 100;

CREATE TABLE cluster_orders (
  id NUMBER(19), customer_id NUMBER(19), amount NUMBER(12,2)
) CLUSTER order_cluster (customer_id);
```

> 堆表 vs IOT 的取舍：IOT 适合"只按主键访问、行较短"的表；若经常全表扫描或按非主键查询，IOT 反而更慢。

### 9.4 回滚段与 undo

| 概念 | 说明 |
|---|---|
| undo 表空间 | 存储回滚数据的表空间（自动管理，AUM） |
| undo 段 | Oracle 自动创建/回收，无需手工管理 |
| `undo_retention` | undo 数据最短保留时间（秒） |
| `RETENTION GUARANTEE` | 强制保证保留，宁可 undo 满报错也不覆盖 |

```sql
SELECT segment_name, status, tablespace_name FROM dba_rollback_segs;
SELECT BEGIN_TIME, END_TIME, UNDOBLKS, TUNED_UNDORETENTION
FROM v$undostat ORDER BY BEGIN_TIME DESC FETCH FIRST 10 ROWS ONLY;

SHOW PARAMETER undo_tablespace;
SHOW PARAMETER undo_retention;
```

### 9.5 redo 与归档

```sql
-- 联机重做日志组（至少 2 组，通常 3 组，每组至少 2 个成员做镜像）
SELECT group#, sequence#, bytes/1024/1024 MB, members, status, archived
FROM v$log;

SELECT group#, member FROM v$logfile;

-- 增加日志组 / 成员
ALTER DATABASE ADD LOGFILE GROUP 4
  ('/u01/.../redo04a.log', '/u02/.../redo04b.log') SIZE 512M;

-- 切换与检查点
ALTER SYSTEM SWITCH LOGFILE;
ALTER SYSTEM CHECKPOINT;
```

**归档模式**（生产必须开启）：

```sql
SHUTDOWN IMMEDIATE;
STARTUP MOUNT;
ALTER DATABASE ARCHIVELOG;
ALTER DATABASE OPEN;

ARCHIVE LOG LIST;                    -- 查看归档状态
ALTER SYSTEM ARCHIVE LOG CURRENT;    -- 手动归档当前日志
```

---

## 10. 索引

### 10.1 B*Tree 索引原理

- Oracle 的默认索引是 **B*Tree**（平衡树，所有叶子在同一层）。
- 叶子节点存 `键值 + ROWID`；ROWID 是行的物理地址，**回表一次即可**（不像 InnoDB 要再走一次聚簇索引）。
- 索引高度通常是 2~3 层，千万级表 3 次 I/O 定位。
- 支持**范围扫描、等值、排序**（`ORDER BY 索引列` 可免排序）。

> 与 MySQL 的 B+Tree 差异：InnoDB 的二级索引叶子存主键（回表要走聚簇索引，多一次查找），Oracle 存 ROWID（直接定位块），所以 Oracle 的"回表"成本更低。

### 10.2 索引类型

```sql
-- 普通 B*Tree
CREATE INDEX idx_orders_customer ON orders(customer_id);

-- 唯一索引
CREATE UNIQUE INDEX uk_customer_phone ON customer(phone);

-- 联合索引（列顺序影响可用性）
CREATE INDEX idx_orders_cust_status ON orders(customer_id, status);

-- 函数索引（解决"列上运算导致索引失效"）
CREATE INDEX idx_upper_name ON customer(UPPER(name));
SELECT * FROM customer WHERE UPPER(name) = 'TOM';   -- 用得上

-- 位图索引（低基数、数据仓库、只读/批量场景）
CREATE BITMAP INDEX bmp_orders_status ON orders(status);

-- 反向键索引（缓解 RAC/序列递增插入的右侧热点）
CREATE INDEX idx_rev_id ON orders(id) REVERSE;

-- 降序索引
CREATE INDEX idx_price_desc ON product(price DESC);

-- 压缩索引（重复值多的前缀列省空间）
CREATE INDEX idx_comp ON orders(status, customer_id) COMPRESS 1;

-- 不可见索引（11g+，安全删除前的灰度）
CREATE INDEX idx_tmp ON orders(amount) INVISIBLE;
ALTER INDEX idx_tmp VISIBLE;

-- 索引组织表的主键即 IOT
```

> **位图索引的坑**：不适合 OLTP（DML 会锁大范围位图），只用于低基数、批处理、数据仓库；一张表上的位图索引不要超过几个。

### 10.3 联合索引与最左前缀

```sql
CREATE INDEX idx_a_b_c ON t(a, b, c);
```

| WHERE 条件 | 是否用索引 |
|---|---|
| `a = 1` | ✅ |
| `a = 1 AND b = 2` | ✅ |
| `a = 1 AND b = 2 AND c = 3` | ✅ |
| `b = 2` | ❌（除非索引跳跃扫描/skip scan） |
| `a = 1 AND c = 3` | ⚠️ 用 a，c 作为过滤 |
| `a > 1 AND b = 2` | ⚠️ 范围后的 b 不能用于定位 |

> Oracle 12c+ 有 **Index Skip Scan**，当 a 的基数很低时，`b = 2` 也可能用上索引。19c 的自动索引（需 EE 选项）也会自动补索引。

### 10.4 索引失效的常见原因

```sql
-- 1) 列上运算/函数
WHERE TRUNC(created_at) = DATE '2024-05-01'      -- ❌
WHERE created_at >= DATE '2024-05-01' AND created_at < DATE '2024-05-02' -- ✅

-- 2) 隐式类型转换
WHERE phone = 13800138000        -- ❌ phone 是 VARCHAR2，触发 TO_NUMBER
WHERE phone = '13800138000'      -- ✅
WHERE id = '123'                 -- ⚠️ 数字列 vs 字符串，可能转换后仍可用（视版本）

-- 3) 前导模糊
WHERE name LIKE '%张'            -- ❌
WHERE name LIKE '张%'            -- ✅

-- 4) NOT / != / IS NULL / IS NOT NULL（视数据分布，可能全表）
WHERE status != 1

-- 5) 联合索引不满足最左前缀
WHERE b = 2                      -- ❌（索引 (a,b)）

-- 6) 统计信息过期导致 CBO 选错计划 → 全表扫描
-- 解决：DBMS_STATS.GATHER_TABLE_STATS

-- 7) 数据类型/字符集不一致（隐式转换）
-- 8) 使用了绑定变量窥探导致计划劣化
```

### 10.5 索引设计原则

1. **区分度高**的列优先；低基数列（性别、状态）单独建 B*Tree 收益低时考虑位图（仅 DW）。
2. **联合索引**覆盖高频查询，列顺序：等值列在前、范围列在后、排序列最后。
3. **函数索引**解决列上运算的失效问题。
4. **控制数量**：每个索引都增加 DML 成本与空间；一般单表 ≤ 5~6 个。
5. **主键用小类型**（`NUMBER(19)` 而非 `VARCHAR2(36)`），所有索引都更小。
6. **定期检查**未使用索引（`V$OBJECT_USAGE`）与冗余索引。
7. **大表建索引**用 `ONLINE`（减少锁）与 `NOLOGGING`（减少 redo）：`CREATE INDEX ... ONLINE NOLOGGING`。

### 10.6 查看与维护索引

```sql
-- 索引信息
SELECT index_name, index_type, uniqueness, status, blevel, leaf_blocks, distinct_keys
FROM user_indexes WHERE table_name = 'ORDERS';

SELECT index_name, column_name, column_position
FROM user_ind_columns WHERE table_name = 'ORDERS' ORDER BY index_name, column_position;

-- 索引使用情况（需先开启监控）
ALTER INDEX idx_orders_customer MONITORING USAGE;
SELECT * FROM v$object_usage;

-- 重建索引（碎片整理 / 修改表空间）
ALTER INDEX idx_orders_customer REBUILD ONLINE;
ALTER INDEX idx_orders_customer REBUILD TABLESPACE app_idx ONLINE;
ALTER INDEX idx_orders_customer COALESCE;     -- 只合并叶子块，更轻量
ALTER INDEX idx_orders_customer SHRINK SPACE;

-- 统计信息
BEGIN
  DBMS_STATS.GATHER_INDEX_STATS('SHOP', 'IDX_ORDERS_CUSTOMER');
END;
/
```

> `REBUILD` 是重活（尤其大表），`COALESCE` 更便宜；11g+ 的 `ALTER INDEX ... SHRINK SPACE` 需要 `ENABLE ROW MOVEMENT`。

### 10.7 执行计划

```sql
-- 方式 1：EXPLAIN PLAN（不真正执行）
EXPLAIN PLAN FOR
SELECT * FROM orders WHERE customer_id = 1;
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY);

-- 方式 2：查看游标的真实执行计划（已执行过的 SQL）
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR('sql_id', NULL, 'ALLSTATS LAST'));

-- 方式 3：AUTOTRACE（SQL*Plus，真实执行并给统计）
SET AUTOTRACE ON EXPLAIN STATISTICS
SELECT * FROM orders WHERE customer_id = 1;
SET AUTOTRACE OFF
```

**执行计划关键列**：

| 列 | 含义 |
|---|---|
| `Id` | 执行步骤序号，配合缩进看父子关系 |
| `Operation` | TABLE ACCESS FULL / INDEX RANGE SCAN / NESTED LOOPS / HASH JOIN |
| `Name` | 对象名 |
| `Rows` | CBO 预估行数（**准不准很关键**） |
| `Bytes` | 预估字节 |
| `Cost` | 代价（CPU + IO） |
| `Time` | 预估耗时 |

**访问路径从好到坏**：

```
INDEX UNIQUE SCAN > INDEX RANGE SCAN > INDEX FULL SCAN
> TABLE ACCESS BY INDEX ROWID > TABLE ACCESS FULL
```

**连接方式**：

| 方式 | 适用 |
|---|---|
| NESTED LOOPS | 驱动表小、被驱动表有索引 |
| HASH JOIN | 大表关联、无索引、等值连接 |
| SORT MERGE JOIN | 非等值连接、已排序数据 |
| CARTESIAN | 笛卡尔积（通常是漏了连接条件，必须消灭） |

---

## 11. 视图与物化视图

### 11.1 普通视图

```sql
CREATE OR REPLACE VIEW v_order_detail AS
SELECT o.id, o.amount, o.status, o.created_at,
       c.name AS customer_name, c.city
FROM orders o JOIN customer c ON c.id = o.customer_id;

SELECT * FROM v_order_detail WHERE city = '北京';

-- 带检查选项：通过视图做的 DML 必须满足视图定义条件
CREATE OR REPLACE VIEW v_paid AS
SELECT * FROM orders WHERE status = 1
WITH CHECK OPTION CONSTRAINT ck_v_paid;

-- 只读视图
CREATE OR REPLACE VIEW v_readonly AS
SELECT * FROM orders WITH READ ONLY;

DROP VIEW v_order_detail;
```

> 与 MySQL 不同，Oracle 视图没有 `ALGORITHM=MERGE/TEMPTABLE` 的概念，由 CBO 决定是否**视图合并（View Merging）**；复杂视图（含 `GROUP BY`/`DISTINCT`/聚合/`ROWNUM`）默认不合并，谓词无法下推 → 性能差。可加 hint `/*+ MERGE(v) */` 或 `/*+ NO_MERGE(v) */` 控制。

### 11.2 物化视图（Materialized View）

这是 Oracle 的**重要杀器**，MySQL 没有原生等价物。

```sql
-- 基础物化视图（刷新时全量重算）
CREATE MATERIALIZED VIEW mv_order_sum
REFRESH COMPLETE ON DEMAND
AS
SELECT customer_id, COUNT(*) cnt, SUM(amount) total
FROM orders GROUP BY customer_id;

-- 快速刷新（需要物化视图日志 + 满足可快速刷新条件）
CREATE MATERIALIZED VIEW LOG ON orders
  WITH ROWID, SEQUENCE (customer_id, amount, status) INCLUDING NEW VALUES;

CREATE MATERIALIZED VIEW mv_order_sum
REFRESH FAST ON COMMIT
ENABLE QUERY REWRITE
AS
SELECT customer_id, COUNT(*) cnt, SUM(amount) total
FROM orders GROUP BY customer_id;

-- 手动刷新
BEGIN
  DBMS_MVIEW.REFRESH('MV_ORDER_SUM', 'C');   -- C=COMPLETE, F=FAST, ?=自动
END;
/

-- 定时刷新（配合作业）
BEGIN
  DBMS_SCHEDULER.CREATE_JOB (
    job_name   => 'JOB_REFRESH_MV',
    job_type   => 'PLSQL_BLOCK',
    job_action => 'BEGIN DBMS_MVIEW.REFRESH(''MV_ORDER_SUM'', ''C''); END;',
    start_date => SYSTIMESTAMP,
    repeat_interval => 'FREQ=HOURLY',
    enabled    => TRUE);
END;
/
```

**刷新方式**：

| 方式 | 说明 |
|---|---|
| `ON COMMIT` | 基表提交时刷新（实时，开销大） |
| `ON DEMAND` | 手动/定时刷新（常用） |
| `COMPLETE` | 重算全部数据 |
| `FAST` | 增量刷新（依赖物化视图日志） |
| `FORCE` | 优先 FAST，不行则 COMPLETE |

**查询重写（Query Rewrite）**：开启后，即使 SQL 查的是基表，优化器也会自动改写成查物化视图 → 报表直接受益。

```sql
ALTER SESSION SET QUERY_REWRITE_ENABLED = TRUE;
SELECT /*+ REWRITE(mv_order_sum) */ ...;
```

> 物化视图的代价：额外存储、刷新开销、`ON COMMIT` 会拖慢基表 DML。适合**读多写少**的统计场景。

### 11.3 视图 vs 物化视图

| 维度 | 视图 | 物化视图 |
|---|---|---|
| 存储数据 | 否 | 是 |
| 查询性能 | 取决于基表 | 快（已物化） |
| 数据新鲜度 | 实时 | 取决于刷新策略 |
| 索引 | 不能建 | 可以建 |
| 维护成本 | 低 | 高（刷新、日志） |

---

## 12. 锁

### 12.1 锁的分类

```
按粒度：行级锁（TX）→ 表级锁（TM）→ 系统级（library cache / 数据字典）
按模式：共享 S / 排他 X
按来源：DML 锁（自动）、DDL 锁（自动）、显式锁（SELECT FOR UPDATE / LOCK TABLE）
```

**Oracle 与 MySQL 的最大锁差异**：**Oracle 的普通 SELECT 不加任何锁**（靠 undo 做一致性读），所以"读不阻塞写、写不阻塞读"。MySQL InnoDB 的快照读也不加锁，但当前读与范围查询会加 next-key lock；Oracle 根本没有间隙锁。

### 12.2 TX 锁（事务锁）

- 行级锁，加在**数据行**上（不是索引上）。
- 存储在数据块头部（ITL 槽），用 `XID` 标识。
- 只有 DML 或 `SELECT ... FOR UPDATE` 才加。

```sql
-- 显式加行锁
SELECT * FROM orders WHERE id = 1 FOR UPDATE;

-- 不等待
SELECT * FROM orders WHERE id = 1 FOR UPDATE NOWAIT;

-- 等待 n 秒
SELECT * FROM orders WHERE id = 1 FOR UPDATE WAIT 5;

-- 跳过被锁的行（11g+，队列消费）
SELECT * FROM orders WHERE status = 0 AND ROWNUM <= 10 FOR UPDATE SKIP LOCKED;
```

### 12.3 TM 锁（表级锁）

DML 时自动加 `TM` 锁（模式 3 = RX，行级排他），防止并发 DDL。模式：

| 模式 | 名称 | 冲突 |
|---|---|---|
| 0 | None | 无 |
| 1 | Null | 无 |
| 2 | RS（行共享） | 与 X 冲突 |
| 3 | RX（行排他） | 与 S/X 冲突 |
| 4 | S（共享） | 与 X 冲突 |
| 5 | SRX（共享行排他） | 与 RX/S/X 冲突 |
| 6 | X（排他） | 全冲突 |

```sql
-- 显式表锁
LOCK TABLE orders IN EXCLUSIVE MODE NOWAIT;
LOCK TABLE orders IN SHARE MODE;
```

### 12.4 查看锁与阻塞

```sql
-- 当前所有锁
SELECT sid, type, id1, id2, lmode, request, block
FROM v$lock WHERE type IN ('TX', 'TM') ORDER BY block DESC;

-- 谁阻塞了谁（11g+ 内置视图）
SELECT * FROM dba_blockers;
SELECT * FROM dba_waiters;

-- 完整阻塞链
SELECT s.sid, s.serial#, s.username, s.status, s.sql_id,
       s.event, s.seconds_in_wait, s.blocking_session, s.blocking_session_status
FROM v$session s
WHERE s.blocking_session IS NOT NULL OR s.sid IN (SELECT blocking_session FROM v$session);

-- 锁住的表
SELECT object_name, object_type FROM dba_objects
WHERE object_id IN (SELECT object_id FROM v$locked_object);

-- 杀会话
ALTER SYSTEM KILL SESSION 'sid,serial#' IMMEDIATE;
```

### 12.5 死锁

Oracle 自动检测死锁（`_deadlock_detection` 参数，默认立即检测），回滚其中一个语句并报：

```
ORA-00060: deadlock detected while waiting for resource
```

死锁详情写入**跟踪文件**（`user_dump_dest` / ADR 下的 `trace/*.trc`），可用 `DBMS_WORKLOAD_REPOSITORY` 或 `V$DEADLOCK`（需事件）查看。

**避免死锁**（与 MySQL 相同）：

1. 按固定顺序访问多表/多行。
2. 事务短小。
3. 更新走索引（Oracle 行锁在行上，但全表扫描仍会逐行锁）。
4. 大批量更新分批提交。
5. 需要时用 `SKIP LOCKED` 让并发任务互不等待。

### 12.6 乐观锁与悲观锁

```sql
-- 悲观锁：SELECT ... FOR UPDATE
SELECT amount FROM orders WHERE id = 1 FOR UPDATE;

-- 乐观锁：版本号
UPDATE orders SET amount = 100, version = version + 1
WHERE id = 1 AND version = 5;      -- SQL%ROWCOUNT = 0 表示冲突

-- 分布式锁：DBMS_LOCK
DECLARE
  l_handle VARCHAR2(128);
  l_rc     NUMBER;
BEGIN
  l_rc := DBMS_LOCK.ALLOCATE_UNIQUE('ORDER_LOCK', l_handle);
  l_rc := DBMS_LOCK.REQUEST(l_handle, DBMS_LOCK.X_MODE, 10, FALSE);  -- 等 10 秒
  IF l_rc = 0 THEN
    -- 持有锁，执行业务
    DBMS_LOCK.RELEASE(l_handle);
  END IF;
END;
/
```

> 多实例场景（RAC）下 `DBMS_LOCK` 只在实例内有效，跨实例要用 `DBMS_LOCK` + `REQUEST` 或外部协调（Redis/ZK）。

### 12.7 锁相关的常见等待事件

```sql
SELECT event, total_waits, time_waited FROM v$system_event
WHERE event LIKE 'enq:%' OR event LIKE 'latch%' ORDER BY time_waited DESC;
```

| 事件 | 含义 |
|---|---|
| `enq: TX - row lock contention` | 行锁等待（最常见） |
| `enq: TM - contention` | 表锁等待（DDL 冲突） |
| `enq: TX - index contention` | 索引块争用 |
| `enq: HW - contention` | 高水位线争用（并发插入） |
| `enq: US - contention` | undo 段争用 |
| `latch: cache buffers chains` | 缓存块并发热点 |

---

## 13. 触发器

### 13.1 DML 触发器

```sql
CREATE OR REPLACE TRIGGER trg_orders_after_insert
AFTER INSERT ON orders
FOR EACH ROW
DECLARE
  v_balance NUMBER(12,2);
BEGIN
  UPDATE customer
  SET balance = balance - :NEW.amount
  WHERE id = :NEW.customer_id
  RETURNING balance INTO v_balance;

  INSERT INTO order_log(order_id, action, created_at)
  VALUES (:NEW.id, 'INSERT', SYSDATE);
END;
/

CREATE OR REPLACE TRIGGER trg_orders_before_update
BEFORE UPDATE OF status ON orders
FOR EACH ROW
WHEN (NEW.status = 1 AND OLD.status = 0)      -- WHEN 中不能写 :OLD/:NEW
BEGIN
  INSERT INTO order_log(order_id, action, created_at)
  VALUES (:NEW.id, 'PAID', SYSDATE);
END;
/
```

- `:OLD` / `:NEW`：伪记录，`AFTER` 触发器中的 `:NEW` 只读。
- `BEFORE` 触发器可以修改 `:NEW` 的值（`BEGIN :NEW.amount := 0; END;`），`AFTER` 不行。
- `BEFORE/AFTER INSERT OR UPDATE OR DELETE`，配合 `IF INSERTING / UPDATING / DELETING THEN` 分支。

### 13.2 触发器类型

| 类型 | 说明 |
|---|---|
| 行级（FOR EACH ROW） | 每行触发一次 |
| 语句级 | 每条语句一次（没有 `FOR EACH ROW`） |
| INSTEAD OF | 用于**视图**（让不可更新视图可写） |
| 复合触发器（11g+） | 一个触发器覆盖 4 个时机，解决"变体表"问题 |
| 系统触发器 | `AFTER LOGON ON DATABASE`、`BEFORE SHUTDOWN` 等 |

**INSTEAD OF 触发器**：

```sql
CREATE OR REPLACE TRIGGER trg_v_order_ins
INSTEAD OF INSERT ON v_order_detail
FOR EACH ROW
BEGIN
  INSERT INTO orders(id, customer_id, amount, status, created_at)
  VALUES (:NEW.id, :NEW.customer_id, :NEW.amount, :NEW.status, SYSDATE);
END;
/
```

**复合触发器**（解决 ORA-04091 变体表错误）：

```sql
CREATE OR REPLACE TRIGGER trg_compound_orders
FOR INSERT OR UPDATE ON orders
COMPOUND TRIGGER
  TYPE t_ids IS TABLE OF NUMBER;
  g_ids t_ids := t_ids();

  AFTER EACH ROW IS
  BEGIN
    g_ids.EXTEND;
    g_ids(g_ids.LAST) := :NEW.id;
  END AFTER EACH ROW;

  AFTER STATEMENT IS
  BEGIN
    FORALL i IN 1..g_ids.COUNT
      INSERT INTO audit_log(id, ts) VALUES (g_ids(i), SYSDATE);
  END AFTER STATEMENT;
END;
/
```

### 13.3 触发器的限制

- **变体表错误**（ORA-04091）：行级触发器里不能查询**正在被修改的同一张表**（复合触发器/语句级可绕过）。
- 触发器里不能 `COMMIT`/`ROLLBACK`（除非 `PRAGMA AUTONOMOUS_TRANSACTION`）。
- 触发器执行失败会导致语句回滚。
- 一个表每类事件每时机只能有一个触发器（11g+ 可用 `FOLLOWS`/`PRECEDES` 控制多个触发器的顺序）。
- 启用/禁用：`ALTER TRIGGER trg DISABLE;`、`ALTER TABLE orders DISABLE ALL TRIGGERS;`
- 递归触发有 32 层上限（`open_cursors` 类似）。

### 13.4 使用建议

**适合**：审计日志、自动维护冗余字段（小流量）、强制复杂校验、限制 DDL 变更（系统触发器）。

**反模式**：业务逻辑塞触发器（隐式调用、难调试、性能不可控）、触发器链式调用、大批量 DML 时逐行触发。

> 与 MySQL 的差异：Oracle 触发器更强大（INSTEAD OF、复合、系统触发器），但同样**不建议承载核心业务逻辑**。

---

## 14. PL/SQL：过程、函数、包

### 14.1 匿名块

```sql
SET SERVEROUTPUT ON
DECLARE
  v_cnt NUMBER;
BEGIN
  SELECT COUNT(*) INTO v_cnt FROM orders WHERE status = 1;
  DBMS_OUTPUT.PUT_LINE('已支付订单数: ' || v_cnt);
EXCEPTION
  WHEN OTHERS THEN
    DBMS_OUTPUT.PUT_LINE('出错: ' || SQLERRM);
END;
/
```

### 14.2 存储过程

```sql
CREATE OR REPLACE PROCEDURE sp_transfer(
  p_from   IN  NUMBER,
  p_to     IN  NUMBER,
  p_amount IN  NUMBER,
  p_result OUT VARCHAR2
) IS
  v_balance NUMBER(12,2);
BEGIN
  SELECT balance INTO v_balance
  FROM customer WHERE id = p_from FOR UPDATE;

  IF v_balance < p_amount THEN
    p_result := 'INSUFFICIENT';
    ROLLBACK;
  ELSE
    UPDATE customer SET balance = balance - p_amount WHERE id = p_from;
    UPDATE customer SET balance = balance + p_amount WHERE id = p_to;
    COMMIT;
    p_result := 'OK';
  END IF;
EXCEPTION
  WHEN NO_DATA_FOUND THEN
    ROLLBACK;
    p_result := 'USER_NOT_FOUND';
  WHEN OTHERS THEN
    ROLLBACK;
    p_result := 'ERROR: ' || SQLERRM;
END;
/

-- 调用
DECLARE
  v_result VARCHAR2(100);
BEGIN
  sp_transfer(1, 2, 100, v_result);
  DBMS_OUTPUT.PUT_LINE(v_result);
END;
/
```

参数模式：`IN`（默认）、`OUT`、`IN OUT`。

### 14.3 函数

```sql
CREATE OR REPLACE FUNCTION fn_level(p DECIMAL)
RETURN VARCHAR2
DETERMINISTIC
IS
BEGIN
  RETURN CASE
           WHEN p > 1000 THEN '高'
           WHEN p > 100  THEN '中'
           ELSE '低'
         END;
END;
/

SELECT title, fn_level(price) FROM product;
```

`DETERMINISTIC` 告诉优化器函数对相同输入返回相同结果（可用于函数索引）；`PIPELINED` 可返回结果集函数。

### 14.4 包（Package）

Oracle 特有，把相关过程/函数/变量/游标打包，类似命名空间：

```sql
CREATE OR REPLACE PACKAGE pkg_order AS
  g_tax_rate CONSTANT NUMBER := 0.06;
  PROCEDURE create_order(p_customer_id NUMBER, p_amount NUMBER);
  FUNCTION get_total(p_customer_id NUMBER) RETURN NUMBER;
END pkg_order;
/

CREATE OR REPLACE PACKAGE BODY pkg_order AS
  PROCEDURE create_order(p_customer_id NUMBER, p_amount NUMBER) IS
  BEGIN
    INSERT INTO orders(customer_id, amount) VALUES (p_customer_id, p_amount * (1 + g_tax_rate));
  END;

  FUNCTION get_total(p_customer_id NUMBER) RETURN NUMBER IS
    v_total NUMBER;
  BEGIN
    SELECT NVL(SUM(amount),0) INTO v_total FROM orders WHERE customer_id = p_customer_id;
    RETURN v_total;
  END;
END pkg_order;
/

-- 调用
EXEC pkg_order.create_order(1, 100);
SELECT pkg_order.get_total(1) FROM dual;
```

包的好处：**一次编译多个对象**、支持重载、支持会话级全局变量、权限授予可到包级。

### 14.5 游标

```sql
DECLARE
  CURSOR c_orders IS
    SELECT id, amount FROM orders WHERE status = 0;
  v_id     orders.id%TYPE;
  v_amount orders.amount%TYPE;
BEGIN
  FOR r IN c_orders LOOP          -- 隐式游标，最简洁
    DBMS_OUTPUT.PUT_LINE(r.id || ':' || r.amount);
  END LOOP;

  -- 显式游标
  OPEN c_orders;
  LOOP
    FETCH c_orders INTO v_id, v_amount;
    EXIT WHEN c_orders%NOTFOUND;
    -- 处理
  END LOOP;
  CLOSE c_orders;
END;
/
```

**游标 + FOR UPDATE + WHERE CURRENT OF**：边遍历边更新（行锁保证不丢更新）：

```sql
DECLARE
  CURSOR c IS SELECT id, status FROM orders WHERE status = 0 FOR UPDATE;
BEGIN
  FOR r IN c LOOP
    UPDATE orders SET status = 1 WHERE CURRENT OF c;
  END LOOP;
  COMMIT;
END;
/
```

### 14.6 异常处理

```sql
BEGIN
  ...
EXCEPTION
  WHEN NO_DATA_FOUND THEN ...
  WHEN TOO_MANY_ROWS THEN ...
  WHEN DUP_VAL_ON_INDEX THEN ...
  WHEN OTHERS THEN
    RAISE_APPLICATION_ERROR(-20001, '业务错误: ' || SQLERRM);
END;
/
```

内置异常常用：`NO_DATA_FOUND`、`TOO_MANY_ROWS`、`DUP_VAL_ON_INDEX`、`ZERO_DIVIDE`、`VALUE_ERROR`。

自定义异常：`RAISE_APPLICATION_ERROR(-20000 ~ -20999, 'msg')`。

### 14.7 动态 SQL

```sql
DECLARE
  v_sql  VARCHAR2(1000);
  v_cnt  NUMBER;
BEGIN
  v_sql := 'SELECT COUNT(*) FROM ' || DBMS_ASSERT.SIMPLE_SQL_NAME('orders');
  EXECUTE IMMEDIATE v_sql INTO v_cnt;
  DBMS_OUTPUT.PUT_LINE(v_cnt);
END;
/
```

> 动态 SQL 拼接表名/列名是 SQL 注入高发点，用 `DBMS_ASSERT` 白名单校验。

### 14.8 作业调度（DBMS_SCHEDULER）

```sql
BEGIN
  DBMS_SCHEDULER.CREATE_JOB (
    job_name        => 'JOB_CLEAN_LOG',
    job_type        => 'PLSQL_BLOCK',
    job_action      => 'BEGIN DELETE FROM order_log WHERE created_at < SYSDATE-30; COMMIT; END;',
    start_date      => SYSTIMESTAMP,
    repeat_interval => 'FREQ=DAILY; BYHOUR=3; BYMINUTE=0',
    enabled         => TRUE,
    comments        => '每天凌晨3点清理30天前日志');
END;
/

-- 查看
SELECT job_name, enabled, state, last_start_date, next_run_date FROM dba_scheduler_jobs;
-- 管理
BEGIN DBMS_SCHEDULER.RUN_JOB('JOB_CLEAN_LOG'); END;
/
BEGIN DBMS_SCHEDULER.DISABLE('JOB_CLEAN_LOG'); END;
/

-- 旧式 DBMS_JOB（存量系统常见）
-- DBMS_JOB.SUBMIT / DBMS_JOB.INTERVAL
```

---

## 15. 分区表

### 15.1 分区类型

```sql
-- 范围分区（按时间，最常用）
CREATE TABLE log_range (
  id         NUMBER(19),
  created_at DATE NOT NULL,
  msg        VARCHAR2(200)
)
PARTITION BY RANGE (created_at) (
  PARTITION p2023 VALUES LESS THAN (DATE '2024-01-01'),
  PARTITION p2024 VALUES LESS THAN (DATE '2025-01-01'),
  PARTITION pmax  VALUES LESS THAN (MAXVALUE)
);

-- 间隔分区（11g+，自动按月新建分区，无需手工加）
CREATE TABLE log_interval (
  id NUMBER(19), created_at DATE NOT NULL, msg VARCHAR2(200)
)
PARTITION BY RANGE (created_at)
INTERVAL (NUMTOYMINTERVAL(1, 'MONTH'))
(PARTITION p_init VALUES LESS THAN (DATE '2024-01-01'));

-- 列表分区
CREATE TABLE t_list (
  id NUMBER(19), region NUMBER(2)
)
PARTITION BY LIST (region) (
  PARTITION p_north VALUES (1,2,3),
  PARTITION p_south VALUES (4,5,6)
);

-- 哈希分区
CREATE TABLE t_hash (id NUMBER(19), name VARCHAR2(50))
PARTITION BY HASH (id) PARTITIONS 8;

-- 组合分区（范围 + 哈希 / 范围 + 列表）
CREATE TABLE t_composite (
  id NUMBER(19), created_at DATE NOT NULL, customer_id NUMBER(19)
)
PARTITION BY RANGE (created_at)
SUBPARTITION BY HASH (customer_id) SUBPARTITIONS 4 (
  PARTITION p2024 VALUES LESS THAN (DATE '2025-01-01'),
  PARTITION p2025 VALUES LESS THAN (DATE '2026-01-01')
);

-- 引用分区（子表跟随父表分区，11g+）
CREATE TABLE order_items (
  order_id NUMBER(19) NOT NULL,
  item_id  NUMBER(19) NOT NULL,
  CONSTRAINT fk_oi FOREIGN KEY (order_id) REFERENCES log_orders(id)
) PARTITION BY REFERENCE (fk_oi);
```

### 15.2 分区维护

```sql
-- 添加
ALTER TABLE log_range ADD PARTITION p2025 VALUES LESS THAN (DATE '2026-01-01');

-- 拆分 MAXVALUE
ALTER TABLE log_range SPLIT PARTITION pmax AT (DATE '2026-01-01')
  INTO (PARTITION p2026, PARTITION pmax);

-- 删除（秒级，比 DELETE 快几个数量级）
ALTER TABLE log_range DROP PARTITION p2023;

-- 截断
ALTER TABLE log_range TRUNCATE PARTITION p2023;

-- 合并
ALTER TABLE log_range MERGE PARTITIONS p2023, p2024 INTO PARTITION p_old;

-- 交换分区（把普通表数据瞬移到分区，ETL 神器）
ALTER TABLE log_range EXCHANGE PARTITION p2024 WITH TABLE tmp_log
  INCLUDING INDEXES WITHOUT VALIDATION;

-- 移动分区到其他表空间
ALTER TABLE log_range MOVE PARTITION p2024 TABLESPACE archive_ts;

-- 在线重建分区索引
ALTER INDEX idx_log_range REBUILD PARTITION p2024 ONLINE;
```

### 15.3 分区索引

| 类型 | 说明 | 维护 |
|---|---|---|
| **本地索引（LOCAL）** | 每个分区一个索引分区，与表分区一一对应 | 分区维护自动跟随，**推荐** |
| **全局索引（GLOBAL）** | 一个索引覆盖所有分区 | `DROP PARTITION` 会失效，需 `UPDATE GLOBAL INDEXES` 或重建 |

```sql
-- 本地索引
CREATE INDEX idx_log_created ON log_range(created_at) LOCAL;

-- 全局索引
CREATE INDEX idx_log_id ON log_range(id) GLOBAL;

-- 删除分区时维护全局索引
ALTER TABLE log_range DROP PARTITION p2023 UPDATE GLOBAL INDEXES;
```

> **默认用 LOCAL**：分区维护（drop/truncate/exchange）不会让索引失效，运维成本最低。

### 15.4 分区裁剪（Pruning）

```sql
-- 能裁剪：条件直接作用于分区键
SELECT * FROM log_range WHERE created_at >= DATE '2024-01-01'
                          AND created_at <  DATE '2024-02-01';

-- 不能裁剪（列上函数）——除非分区键就是函数表达式
SELECT * FROM log_range WHERE TRUNC(created_at) = DATE '2024-01-01';
```

用 `EXPLAIN PLAN` 看 `PARTITION` 列（`Pstart`/`Pstop`）确认只扫了目标分区。

### 15.5 分区的价值与限制

**价值**：快速清理历史数据（`DROP PARTITION`）、分区裁剪减少扫描、分区交换做批量加载、冷热分离、按分区并行。

**限制**：

- 分区键必须包含在主键/唯一索引中（否则无法保证全局唯一）。
- 一张表分区数建议不超过几千个（过多导致元数据与解析开销）。
- 12c 之前是**独立收费选项**（Partitioning Option）；19c 起在 EE 中仍需该选项授权，使用前确认许可。
- 分区表上的 DDL 更复杂，`MOVE`/`SPLIT` 有锁与空间代价。

---

## 16. 高可用架构

### 16.1 架构总览

| 方案 | 说明 | RPO | RTO |
|---|---|---|---|
| 单实例 + RMAN 备份 | 基础 | 依赖备份频率 | 小时级 |
| **Data Guard（物理备库）** | redo 实时传输 + 应用 | 接近 0（最大保护）~ 秒级 | 分钟级 |
| **RAC** | 多实例共享存储，双活 | 0 | 秒级 |
| **RAC + Data Guard** | 本地高可用 + 异地容灾 | 0 | 秒级 |
| GoldenGate | 逻辑复制、异构、双活 | 秒级 | 分钟级 |
| 云上（ADB/RDS） | 厂商托管 | 由厂商保证 | 分钟级 |

### 16.2 Data Guard

```sql
-- 主库配置
ALTER SYSTEM SET LOG_ARCHIVE_DEST_2 =
  'SERVICE=standby1 ASYNC VALID_FOR=(ONLINE_LOGFILES,PRIMARY_ROLE) DB_UNIQUE_NAME=standby1'
  SCOPE=BOTH;
ALTER SYSTEM SET LOG_ARCHIVE_DEST_STATE_2 = ENABLE;
ALTER SYSTEM SET LOG_ARCHIVE_CONFIG = 'DG_CONFIG=(primary,standby1)';

-- 备库创建（RMAN 方式，在备库执行）
RMAN> DUPLICATE TARGET DATABASE FOR STANDBY FROM ACTIVE DATABASE;

-- 备库打开
ALTER DATABASE RECOVER MANAGED STANDBY DATABASE DISCONNECT FROM SESSION;

-- 只读打开备库（Active Data Guard，需选项授权）
ALTER DATABASE OPEN READ ONLY;

-- 切换（switchover，主备角色互换）
ALTER DATABASE COMMIT TO SWITCHOVER TO STANDBY WITH SESSION SHUTDOWN;  -- 原主库
ALTER DATABASE COMMIT TO SWITCHOVER TO PRIMARY;                        -- 原备库
```

三种保护模式：

| 模式 | 行为 | RPO |
|---|---|---|
| `MAXIMUM PROTECTION` | 主库等备库确认写盘才提交（同步） | 0 |
| `MAXIMUM AVAILABILITY` | 同步，备库故障时降级为异步 | 0（备库正常时） |
| `MAXIMUM PERFORMANCE` | 异步（默认） | 秒级 |

**DGMGRL** 命令行管理：

```bash
dgmgrl sys/password@primary
DGMGRL> show configuration;
DGMGRL> switchover to standby1;
DGMGRL> show database verbose standby1;
```

### 16.3 RAC

- **共享存储**（ASM 或集群文件系统）+ 多个实例同时打开一个数据库。
- 需要 **Grid Infrastructure**（集群件 + ASM + CRS）。
- 关键组件：**SCAN**（单个主机名负载多个 IP）、**VIP**、**OCR**、**Voting Disk**。
- 缓存融合（Cache Fusion）：实例间通过私有网络交换数据块，避免磁盘读。
- 典型等待事件：`gc buffer busy acquire`、`gc cr block 2-way`。

```sql
SELECT inst_id, instance_name, host_name, status FROM gv$instance;
SELECT inst_id, name, value FROM gv$parameter WHERE name = 'cluster_database';
SELECT * FROM gv$active_instances;
```

> RAC 解决的是**实例故障**（进程/节点挂掉），不解决**存储故障**——所以生产常配 RAC + Data Guard。

### 16.4 ASM（自动存储管理）

```sql
-- 创建磁盘组
CREATE DISKGROUP data_dg EXTERNAL REDUNDANCY DISK '/dev/asm/disk1';

-- 查看
SELECT name, state, type, total_mb, free_mb FROM v$asm_diskgroup;
SELECT name, path FROM v$asm_disk;

-- 数据文件用 ASM 路径
-- +DATA_DG/ORCL/DATAFILE/app_data01.dbf
```

冗余级别：`EXTERNAL`（外部 RAID 保护）、`NORMAL`（双副本）、`HIGH`（三副本）。

### 16.5 闪回技术

| 技术 | 作用 | 依赖 |
|---|---|---|
| 闪回查询 | 查历史数据 | undo |
| 闪回版本查询 | 看一行的多个版本 | undo |
| 闪回事务查询 | 看某事务做了哪些修改 | undo + 补充日志 |
| 闪回表 | 把表恢复到过去某个时刻 | undo |
| 闪回删除 | 从回收站恢复被 DROP 的表 | 回收站 |
| **闪回数据库** | 整个数据库回到过去某时刻 | 闪回日志（需开启） |
| 闪回数据归档（12c） | 长期保留历史，绕开 undo 限制 | FDA 表空间 |

```sql
-- 闪回表
ALTER TABLE orders ENABLE ROW MOVEMENT;
FLASHBACK TABLE orders TO TIMESTAMP (SYSTIMESTAMP - INTERVAL '1' HOUR);

-- 闪回删除
SHOW RECYCLEBIN;
FLASHBACK TABLE t_user TO BEFORE DROP;
PURGE RECYCLEBIN;

-- 闪回数据库
SHUTDOWN IMMEDIATE;
STARTUP MOUNT;
FLASHBACK DATABASE TO TIMESTAMP (SYSTIMESTAMP - INTERVAL '2' HOUR);
ALTER DATABASE OPEN RESETLOGS;

-- 闪回数据库需要先开启
SHUTDOWN IMMEDIATE; STARTUP MOUNT;
ALTER DATABASE FLASHBACK ON;
ALTER SYSTEM SET db_flashback_retention_target = 1440;
```

### 16.6 GoldenGate

逻辑复制方案，基于 redo/归档解析：

- **Extract**（源端抽取）→ **Trail 文件** → **Replicat**（目标端应用）。
- 支持异构（Oracle → MySQL/Kafka）、双活、零停机迁移。
- 需要补充日志（`ALTER DATABASE ADD SUPPLEMENTAL LOG DATA`）。

> 替代方案：Oracle 23ai 的 `GoldenGate Free`，以及开源的 `LogMiner`（只能读，不负责传输）。

---

## 17. 优化器与执行计划

### 17.1 CBO 与统计信息

Oracle 10g 起**只有 CBO（基于代价的优化器）**，RBO 已移除。CBO 依赖统计信息：

```sql
-- 收集表统计信息
BEGIN
  DBMS_STATS.GATHER_TABLE_STATS(
    ownname          => 'SHOP',
    tabname          => 'ORDERS',
    estimate_percent => DBMS_STATS.AUTO_SAMPLE_SIZE,
    method_opt       => 'FOR ALL COLUMNS SIZE AUTO',   -- 自动收集直方图
    cascade          => TRUE,                           -- 含索引
    degree           => 4);
END;
/

-- 收集 schema 全部
BEGIN
  DBMS_STATS.GATHER_SCHEMA_STATS('SHOP', cascade => TRUE);
END;
/

-- 查看统计信息
SELECT table_name, num_rows, last_analyzed, blocks, avg_row_len
FROM user_tables WHERE table_name = 'ORDERS';

SELECT column_name, num_distinct, density, histogram, last_analyzed
FROM user_tab_col_statistics WHERE table_name = 'ORDERS';

-- 锁定统计信息（防止自动收集打乱计划）
BEGIN
  DBMS_STATS.LOCK_TABLE_STATS('SHOP', 'ORDERS');
END;
/
```

**直方图（Histogram）**：当列数据分布倾斜（如 90% 订单 status=1）时，CBO 需要直方图才能算出正确选择率；没有直方图会按平均值估算，导致选错计划。

### 17.2 执行计划阅读

```
SQL> EXPLAIN PLAN FOR SELECT * FROM orders WHERE customer_id = 1;
SQL> SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY);

PLAN_TABLE_OUTPUT
---------------------------------------------------------
Plan hash value: 3167397320

| Id  | Operation                    | Name              | Rows  | Bytes | Cost |
|-----|------------------------------|-------------------|-------|-------|------|
|   0 | SELECT STATEMENT             |                   |    10 |   380 |    4 |
|   1 |  TABLE ACCESS BY INDEX ROWID | ORDERS            |    10 |   380 |    4 |
|*  2 |   INDEX RANGE SCAN           | IDX_ORDERS_CUST   |    10 |       |    2 |
```

阅读顺序：**从内到外、从上到下**，缩进表示父子关系，`Id=2` 先执行，结果喂给 `Id=1`。

```sql
-- 已执行 SQL 的真实计划与运行时统计（最有用）
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST'));

-- 指定 sql_id
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY_AWR('sql_id'));
```

**关键：`E-Rows`（预估）与 `A-Rows`（实际）差异大 → 统计信息不准或绑定变量窥探问题**，这是优化计划的第一入口。

### 17.3 优化器提示（Hints）

```sql
SELECT /*+ INDEX(o idx_orders_customer) */ * FROM orders o WHERE customer_id = 1;
SELECT /*+ FULL(o) */ * FROM orders o;
SELECT /*+ LEADING(c o) USE_NL(o) */ * FROM customer c JOIN orders o ON ...;
SELECT /*+ PARALLEL(o 4) */ * FROM orders o;
SELECT /*+ FIRST_ROWS(10) */ * FROM orders;
SELECT /*+ NO_INDEX(o idx_orders_customer) */ * FROM orders o;
SELECT /*+ MERGE(v) */ * FROM v_order_detail v;
SELECT /*+ MATERIALIZE */ WITH ...;
```

> Hint 只是"建议"，语法错误会被静默忽略。生产上**先修统计信息与 SQL，再考虑 hint**；必须用 hint 时配上 SQL Plan Baseline 固化。

### 17.4 SQL 调优工具

```sql
-- 1) 自动 SQL 调优（SQL Tuning Advisor）
DECLARE
  l_task VARCHAR2(50);
BEGIN
  l_task := DBMS_SQLTUNE.CREATE_TUNING_TASK(sql_id => 'abc123def');
  DBMS_SQLTUNE.EXECUTE_TUNING_TASK(l_task);
END;
/
SELECT DBMS_SQLTUNE.REPORT_TUNING_TASK('TASK_xxx') FROM dual;

-- 2) 实时 SQL 监控（11g+，超过 5 秒的 SQL 自动进入）
SELECT sql_id, status, elapsed_time, cpu_time, buffer_gets
FROM v$sql_monitor WHERE status = 'EXECUTING';

-- 3) SQL Plan Baseline（固化执行计划）
-- 4) SQL 访问顾问（分区/索引/MV 建议）
```

### 17.5 AWR / ASH / ADDM

- **AWR（Automatic Workload Repository）**：每小时采集一次性能快照，默认保留 8 天。
- **ASH（Active Session History）**：每秒采样活跃会话，定位"卡在哪"。
- **ADDM**：自动诊断，给出根因与建议。

```sql
-- 生成 AWR 报告
@$ORACLE_HOME/rdbms/admin/awrrpt.sql

-- 或手动
SELECT * FROM TABLE(DBMS_WORKLOAD_REPOSITORY.AWR_REPORT_HTML(
  dbid, inst_num, begin_snap_id, end_snap_id));

-- ASH 查询：过去 30 分钟谁在等什么
SELECT session_state, event, COUNT(*) 
FROM v$active_session_history
WHERE sample_time > SYSTIMESTAMP - INTERVAL '30' MINUTE
GROUP BY session_state, event ORDER BY COUNT(*) DESC;

-- 手动创建快照
EXEC DBMS_WORKLOAD_REPOSITORY.CREATE_SNAPSHOT;

-- 修改保留期
EXEC DBMS_WORKLOAD_REPOSITORY.MODIFY_SNAPSHOT_SETTINGS(retention => 43200, interval => 60);
```

---

# 第三部分 运维

## 18. 安装与参数配置

### 18.1 安装前检查

| 项 | 要求 |
|---|---|
| OS | RHEL/Oracle Linux 7.9+、8.x；Windows Server 2016+ |
| 内存 | 官方最低 2G，生产建议 ≥ 16G |
| swap | 内存 1~2 倍（或 ≥ 2G） |
| 磁盘 | ORACLE_BASE 至少 50G+；数据按容量规划 |
| 内核参数 | `shmmax`、`shmall`、`semmni`、`ip_local_port_range` |
| 依赖包 | `libaio`、`compat-libstdc++-33`、`gcc`、`make`、`bc`（静默安装） |

```bash
# 内核参数（/etc/sysctl.conf）
fs.aio-max-nr = 1048576
fs.file-max = 6815744
kernel.shmall = 2097152
kernel.shmmax = 4398046511104
kernel.shmmni = 4096
kernel.sem = 250 32000 100 128
net.ipv4.ip_local_port_range = 9000 65500
net.core.rmem_default = 262144
net.core.rmem_max = 4194304
net.core.wmem_default = 262144
net.core.wmem_max = 1048576

# 生效
sysctl -p
```

```bash
# 资源限制（/etc/security/limits.conf）
oracle  soft  nproc   2047
oracle  hard  nproc   16384
oracle  soft  nofile  1024
oracle  hard  nofile  65536
oracle  soft  stack   10240
oracle  hard  stack   32768

# IPv6 可能干扰监听
# net.ipv6.conf.all.disable_ipv6 = 1
```

### 18.2 静默安装（Linux）

```bash
# 1) 创建用户与目录
groupadd oinstall; groupadd dba
useradd -g oinstall -G dba -m oracle
mkdir -p /u01/app/oracle/product/19.0.0/dbhome_1
chown -R oracle:oinstall /u01

# 2) 环境变量（~/.bash_profile）
export ORACLE_BASE=/u01/app/oracle
export ORACLE_HOME=$ORACLE_BASE/product/19.0.0/dbhome_1
export ORACLE_SID=ORCL
export PATH=$ORACLE_HOME/bin:$PATH
export NLS_LANG=AMERICAN_AMERICA.AL32UTF8
export LD_LIBRARY_PATH=$ORACLE_HOME/lib
export TNS_ADMIN=$ORACLE_HOME/network/admin
```

```bash
# 3) 响应文件静默安装
$ORACLE_HOME/runInstaller -silent -responseFile /tmp/db_install.rsp \
  -ignorePrereq -waitforcompletion

# 4) 执行 root 脚本
/u01/app/oraInventory/orainstRoot.sh
/u01/app/oracle/product/19.0.0/dbhome_1/root.sh

# 5) 建库（DBCA 静默）
dbca -silent -createDatabase \
  -templateName General_Purpose.dbc \
  -gdbName ORCL -sid ORCL \
  -characterSet AL32UTF8 \
  -sysPassword 'Sys#2024' -systemPassword 'Sys#2024' \
  -datafileDestination /u01/app/oracle/oradata \
  -memoryPercentage 40 \
  -redoLogFileSize 256 \
  -emConfiguration NONE

# 6) 监听
netca -silent -responseFile /tmp/netca.rsp
lsnrctl status
```

### 18.3 初始化参数

**静态参数**（改后需重启）：`db_name`、`db_block_size`、`sga_max_size`（改需重启）、`control_files`（可动态但推荐重启）、`enable_pluggable_database`。

**动态参数**：其余绝大多数。修改方式：

```sql
ALTER SYSTEM SET open_cursors = 300 SCOPE = BOTH;
-- MEMORY（默认，立即生效，重启丢失）
-- SPFILE（写 spfile，重启后仍生效）
-- BOTH（两者）
ALTER SESSION SET nls_date_format = 'YYYY-MM-DD HH24:MI:SS';
```

```sql
-- 查看参数（注意：不带 SPFILE 前缀看到的是内存值）
SHOW PARAMETER sga;
SELECT name, value, isdefault, isses_modifiable, issys_modifiable
FROM v$parameter WHERE name = 'sga_target';

-- 创建 / 备份 spfile
CREATE SPFILE FROM PFILE;
CREATE PFILE='/tmp/pfile_backup.ora' FROM SPFILE;
```

### 18.4 核心参数

| 参数 | 说明 | 建议 |
|---|---|---|
| `sga_target` | SGA 自动管理目标 | 物理内存 40%~60% |
| `memory_target` | 内存自动管理（SGA+PGA） | 简化管理，但可能抖动 |
| `pga_aggregate_target` | PGA 总计 | 物理内存 10%~20% |
| `db_cache_size` | 数据缓冲区 | 若手动管理则重点 |
| `shared_pool_size` | 共享池（SQL/PLSQL 缓存、字典缓存） | 手动 1~4G |
| `processes` | 最大进程数 | 默认 300，按连接数调 |
| `sessions` | 最大会话数 | 自动 = 1.1 × processes + 5 |
| `open_cursors` | 每会话最大游标数 | 300~1000 |
| `db_block_size` | 数据块大小（静态） | 8K（建库时定，改不了） |
| `undo_retention` | undo 保留秒数 | 900~10800 |
| `cursor_sharing` | 游标共享 | `EXACT` 最安全；`FORCE` 慎用 |
| `optimizer_mode` | 优化器模式 | `ALL_ROWS`（默认）；`FIRST_ROWS_n` 略 |
| `db_files` | 最大数据文件数 | 建库定，扩容需改（受 `MAXDATAFILES` 限制） |

```sql
-- 内存自动管理（AMM，简版）
ALTER SYSTEM SET memory_target = 8G SCOPE = SPFILE;
ALTER SYSTEM SET sga_target = 0 SCOPE = SPFILE;
ALTER SYSTEM SET pga_aggregate_target = 2G SCOPE = SPFILE;

-- ASMM（SGA 自动 + PGA 独立，生产常用）
ALTER SYSTEM SET sga_target = 6G SCOPE = SPFILE;
ALTER SYSTEM SET pga_aggregate_target = 2G SCOPE = SPFILE;

-- SGA 各组件实际大小
SELECT component, current_size/1024/1024 AS mb
FROM v$sga_dynamic_components;
```

### 18.5 网络配置（listener / tnsnames）

```bash
# $ORACLE_HOME/network/admin/listener.ora
LISTENER =
  (DESCRIPTION_LIST =
    (DESCRIPTION =
      (ADDRESS = (PROTOCOL = TCP)(HOST = 192.168.1.10)(PORT = 1521))
    )
  )
```

```
# $ORACLE_HOME/network/admin/tnsnames.ora
ORCL =
  (DESCRIPTION =
    (ADDRESS = (PROTOCOL = TCP)(HOST = 192.168.1.10)(PORT = 1521))
    (CONNECT_DATA =
      (SERVER = DEDICATED)
      (SERVICE_NAME = orcl)
    )
  )
```

```bash
# 服务名与实例
lsnrctl start | stop | status | services
sqlplus sys/password@ORCL as sysdba
```

> 常见错误：`ORA-12514: TNS:listener does not currently know of service` → 监听没注册该服务（`ALTER SYSTEM REGISTER` 或检查 `service_names`）；`ORA-12154` → tnsnames 找不到条目。

### 18.6 启动 / 关闭

```sql
-- 启动
STARTUP;                 -- NOMOUNT → MOUNT → OPEN
STARTUP NOMOUNT;
STARTUP MOUNT;
STARTUP OPEN;
ALTER DATABASE OPEN;

-- 关闭
SHUTDOWN NORMAL;         -- 等所有连接断开
SHUTDOWN TRANSACTIONAL;  -- 等当前事务结束
SHUTDOWN IMMEDIATE;      -- 回滚未提交事务，最常用
SHUTDOWN ABORT;          -- 强制，下次启动需实例恢复
```

```sql
-- 启动阶段
-- NOMOUNT：读参数文件、分配 SGA、启动后台进程（用于建库、恢复控制文件）
-- MOUNT  ：读控制文件，知道数据文件与 redo 位置（用于恢复、改归档模式）
-- OPEN   ：打开数据文件与 redo，可访问数据
```

> 与 MySQL 差异：Oracle 的实例与数据库是**分离**的（Oracle = 实例 + 数据库），MySQL 的实例（mysqld 进程）与数据目录绑定得更紧，没有 Oracle 这种三段式启停。

---

## 19. 用户权限与安全

### 19.1 用户与 schema

Oracle 中**用户 = schema**（一个用户对应一个同名 schema，不能像 MySQL 那样一个用户访问多个库的同名对象而互不冲突）。

```sql
-- 创建用户
CREATE USER app_user
  IDENTIFIED BY "App#2024"
  DEFAULT TABLESPACE app_data
  TEMPORARY TABLESPACE temp
  QUOTA UNLIMITED ON app_data
  PROFILE app_profile
  ACCOUNT UNLOCK;

-- 修改
ALTER USER app_user IDENTIFIED BY "NewPwd#2025";
ALTER USER app_user QUOTA 500M ON app_data;
ALTER USER app_user ACCOUNT LOCK;
ALTER USER app_user PASSWORD EXPIRE;

-- 删除
DROP USER app_user CASCADE;      -- CASCADE 删掉其所有对象
```

### 19.2 权限体系

Oracle 的权限分两类：

- **系统权限**：针对数据库整体操作（`CREATE TABLE`、`CREATE SESSION`、`SELECT ANY TABLE`、`DROP ANY TABLE`）。
- **对象权限**：针对具体对象（`SELECT/INSERT/UPDATE/DELETE/EXECUTE/REFERENCES` on 某表）。

```sql
-- 授予系统权限
GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW TO app_user;
GRANT CREATE ANY TABLE TO app_user;          -- 高危
GRANT SELECT ANY DICTIONARY TO app_user;     -- 只能查字典

-- 授予对象权限
GRANT SELECT, INSERT, UPDATE ON shop.orders TO app_user;
GRANT SELECT ON shop.orders TO app_user WITH GRANT OPTION;  -- 可转授

-- 授予角色
GRANT CONNECT, RESOURCE TO app_user;
GRANT DBA TO app_dba;                        -- 极高危

-- 回收
REVOKE SELECT ON shop.orders FROM app_user;
REVOKE CREATE ANY TABLE FROM app_user;

-- 查看
SELECT * FROM dba_sys_privs WHERE grantee = 'APP_USER';
SELECT * FROM dba_tab_privs WHERE grantee = 'APP_USER';
SELECT * FROM dba_role_privs WHERE grantee = 'APP_USER';
SELECT * FROM session_privs;                 -- 当前会话有效权限
```

**三个内置角色的演变**：

| 角色 | 说明 |
|---|---|
| `CONNECT` | 11g 前含建表等权限；11g 起**只保留 `CREATE SESSION`** |
| `RESOURCE` | 建表/序列/触发器/过程等 |
| `DBA` | 所有系统权限（不含 `SYSDBA` 等管理权限） |

### 19.3 profile 与密码策略

```sql
CREATE PROFILE app_profile LIMIT
  SESSIONS_PER_USER         10
  CPU_PER_SESSION           UNLIMITED
  IDLE_TIME                 30            -- 分钟
  CONNECT_TIME              480
  FAILED_LOGIN_ATTEMPTS     5
  PASSWORD_LOCK_TIME        1             -- 天
  PASSWORD_LIFE_TIME        90            -- 天
  PASSWORD_GRACE_TIME       7
  PASSWORD_REUSE_MAX        5
  PASSWORD_REUSE_TIME       180
  PASSWORD_VERIFY_FUNCTION  ORA12C_STRONG_VERIFY_FUNCTION;

-- 查看
SELECT username, profile, account_status, lock_date, expiry_date FROM dba_users;
SELECT * FROM dba_profiles WHERE profile = 'APP_PROFILE';

-- 解锁被锁用户（超过失败次数）
ALTER USER app_user ACCOUNT UNLOCK;
```

> 11g 默认 profile `DEFAULT` 就有 `FAILED_LOGIN_ATTEMPTS 10`、`PASSWORD_LIFE_TIME 180`，这是"密码突然过期/账号被锁"的高频原因。可用 `ALTER PROFILE DEFAULT LIMIT PASSWORD_LIFE_TIME UNLIMITED;`（生产需评估合规）。

### 19.4 安全加固清单

1. **删掉/锁定无用示例用户**：`scott`、`hr`、`oe`、`sh`、`pm`、`bi`。
2. **改默认密码**：建库时设置强密码，`SYS`/`SYSTEM` 定期更换。
3. **最小权限**：业务用户不给 `DBA`、不给 `* ANY TABLE`；只授予必要对象权限。
4. **禁止 `SYSDBA` 远程登录**：`SQLNET.AUTHENTICATION_SERVICES = (NONE)` 或 `REMOTE_LOGIN_PASSWORDFILE = NONE`。
5. **审计**：统一审计（12c+）或 `AUDIT_TRAIL=DB,EXTENDED`。
6. **数据加密**：TDE（透明数据加密，需 Advanced Security 选项）、`DBMS_CRYPTO` 字段级加密、Data Redaction（12c）。
7. **网络加密**：`SQLNET.ENCRYPTION_SERVER = REQUIRED`（需 Advanced Security 选项）。
8. **打补丁**：CPU/PSU 季度补丁，重点 OJVM 与 DB 补丁。

```sql
-- 统一审计（12c+）
CREATE AUDIT POLICY pol_ddl ACTIONS CREATE TABLE, DROP TABLE, ALTER TABLE;
AUDIT POLICY pol_ddl;

SELECT * FROM unified_audit_trail ORDER BY event_timestamp DESC;

-- 传统审计（需重启）
SHOW PARAMETER audit_trail;
ALTER SYSTEM SET audit_trail = DB, EXTENDED SCOPE = SPFILE;
-- 重启后：
AUDIT SELECT, INSERT, UPDATE, DELETE ON shop.orders BY ACCESS;
SELECT * FROM dba_audit_trail;
```

### 19.5 数据库链接（DBLink）

```sql
CREATE DATABASE LINK remote_db
  CONNECT TO app_user IDENTIFIED BY "Pwd#2024"
  USING 'REMOTE_TNS';

SELECT * FROM orders@remote_db;

DROP DATABASE LINK remote_db;
```

> DBLink 会以**定义者权限**执行，密码明文存在数据字典（`SYS.LINK$`）里，风险较高；能用 GoldenGate/API 就别用 DBLink 做跨库事务。

---

## 20. 日志与诊断体系

### 20.1 四类日志

| 日志 | 位置 | 作用 |
|---|---|---|
| **告警日志 alert log** | `$ORACLE_BASE/diag/rdbms/<db>/<sid>/trace/alert_<sid>.log` | 启动/关闭、ORA 错误、检查点、归档、参数变更 |
| **跟踪文件 trace** | 同上 `trace/*.trc` | 会话级/后台进程详细诊断（死锁、ORA-00600） |
| **重做日志 redo** | `v$logfile` | 崩溃恢复、Data Guard |
| **归档日志 archivelog** | `log_archive_dest` | 介质恢复、DG、闪回 |

```sql
-- 告警日志位置（11g+ 用 ADR）
SELECT value FROM v$diag_info WHERE name = 'Diag Trace';
SELECT value FROM v$diag_info WHERE name = 'Default Trace File';

-- 用 SQL 读告警日志（11g+）
SELECT originating_timestamp, message_text
FROM v$diag_alert_ext
WHERE originating_timestamp > SYSTIMESTAMP - INTERVAL '1' HOUR
ORDER BY originating_timestamp DESC;

-- 归档信息
ARCHIVE LOG LIST;
SELECT name, value FROM v$parameter WHERE name LIKE 'log_archive%';
SELECT * FROM v$archived_log ORDER BY completion_time DESC FETCH FIRST 10 ROWS ONLY;

-- 最近生成的 track 文件
SELECT * FROM v$diag_trace_file ORDER BY change_time DESC;
```

### 20.2 告警日志里的关键信息

**正常启动序列**（应完整出现）：

```
Starting ORACLE instance (normal)
...
Database mounted.
Database opened.
Completed: ALTER DATABASE OPEN
```

**需要关注的信号**：

| 关键字 | 含义 |
|---|---|
| `ORA-00600` / `ORA-07445` | 内部错误/崩溃，必须报 Oracle SR |
| `ORA-01555 snapshot too old` | undo 不足 |
| `ORA-00257 archiver error` | 归档空间满 → 数据库挂起 |
| `ORA-04031` | 共享池不足 |
| `ORA-01652 unable to extend temp segment` | 临时表空间不足 |
| `ORA-01653 unable to extend table` | 表空间不足 |
| `Checkpoint not complete` | redo 组太小/切换太频繁 |
| `Archived Log entry ... added` | 归档正常 |
| `Thread 1 advanced to log sequence` | 日志切换 |
| `LGWR` / `CKPT` / `DBW` 报错 | 严重 |

### 20.3 ADR（自动诊断仓库）

```bash
adrci

# ADR 命令
show homes
set home diag/rdbms/orcl/ORCL
show alert -tail 100
show alert -p "message_text like '%ORA-%'"
show tracefile -t
ips create package problem 1        # 打包诊断信息给 Oracle SR
```

### 20.4 常用诊断视图

```sql
-- 会话与等待
SELECT sid, serial#, username, status, sql_id, event, wait_class,
       seconds_in_wait, blocking_session, machine, program, logon_time
FROM v$session WHERE type = 'USER' ORDER BY last_call_et DESC;

-- 当前正在执行的 SQL
SELECT sid, sql_id, status, elapsed_time/1000000 sec, sql_text
FROM v$sql_monitor WHERE status = 'EXECUTING';

-- 等待事件排行
SELECT event, wait_class, total_waits, time_waited_micro/1000000 sec
FROM v$system_event ORDER BY time_waited_micro DESC FETCH FIRST 20 ROWS ONLY;

-- 段增长（定位大对象）
SELECT owner, segment_name, segment_type, bytes/1024/1024 mb
FROM dba_segments ORDER BY bytes DESC FETCH FIRST 20 ROWS ONLY;

-- 表空间使用率
SELECT d.tablespace_name,
       ROUND(d.total_mb) total_mb,
       ROUND(d.total_mb - NVL(f.free_mb,0)) used_mb,
       ROUND(NVL(f.free_mb,0)) free_mb,
       ROUND((d.total_mb - NVL(f.free_mb,0))/d.total_mb*100, 2) pct_used
FROM (SELECT tablespace_name, SUM(bytes)/1024/1024 total_mb FROM dba_data_files GROUP BY tablespace_name) d
LEFT JOIN (SELECT tablespace_name, SUM(bytes)/1024/1024 free_mb FROM dba_free_space GROUP BY tablespace_name) f
  ON d.tablespace_name = f.tablespace_name
ORDER BY pct_used DESC;
```

### 20.5 性能视图全景

| 视图 | 内容 | 持久性 |
|---|---|---|
| `V$SESSION` | 当前会话 | 实时 |
| `V$SQL` / `V$SQLAREA` | 共享池里已解析的 SQL 与统计 | 内存（LRU 淘汰） |
| `V$SQLSTATS` | 按 SQL 汇总的统计（11g+，更稳定） | 内存 |
| `V$SQL_PLAN` | 执行计划 | 内存 |
| `V$ACTIVE_SESSION_HISTORY` | 活跃会话采样（秒级） | 内存（约 30 分钟） |
| `DBA_HIST_*` | AWR 历史快照 | 磁盘（8 天） |
| `V$SYSTEM_EVENT` / `V$SESSION_EVENT` | 等待事件累计 | 实例启动以来 |
| `V$SYSSTAT` | 系统统计（逻辑读、物理读、redo size） | 实例启动以来 |
| `V$SEGMENT_STATISTICS` | 段级访问统计 | 需 `statistics_level=TYPICAL` |

---

## 21. 备份与恢复

### 21.1 备份类型

| 类型 | 说明 | 特点 |
|---|---|---|
| **逻辑备份** | `expdp` / `impdp`（数据泵），导出对象与数据 | 跨平台、可选择性恢复、慢、不适合大库全备 |
| **物理备份（冷备）** | 停机 cp 数据文件 | 简单、需停机 |
| **物理备份（RMAN 热备）** | 在线备份 + 归档日志 | **生产标准** |
| **增量备份** | RMAN level 0/1 | 省空间、恢复需链式 |
| 归档日志备份 | 保证可恢复到最后时刻 | 必须 |

### 21.2 RMAN 基础

```bash
# 连接（本地）
rman target /

# 配置保留策略（冗余 2 份 或 恢复窗口 7 天）
RMAN> CONFIGURE RETENTION POLICY TO RECOVERY WINDOW OF 7 DAYS;
RMAN> CONFIGURE BACKUP OPTIMIZATION ON;
RMAN> CONFIGURE CONTROLFILE AUTOBACKUP ON;
RMAN> CONFIGURE DEVICE TYPE DISK PARALLELISM 4 BACKUP TYPE TO COMPRESSED BACKUPSET;
```

```sql
-- 归档模式（备份前提）
SHUTDOWN IMMEDIATE; STARTUP MOUNT;
ALTER DATABASE ARCHIVELOG;
ALTER DATABASE OPEN;
ALTER SYSTEM SET db_recovery_file_dest_size = 100G;
ALTER SYSTEM SET db_recovery_file_dest = '/u01/fast_recovery_area';
```

```bash
# 全库备份 + 归档日志
RMAN> BACKUP DATABASE PLUS ARCHIVELOG;

# 增量备份（0 级基线 → 1 级增量）
RMAN> BACKUP INCREMENTAL LEVEL 0 DATABASE PLUS ARCHIVELOG;
RMAN> BACKUP INCREMENTAL LEVEL 1 DATABASE;

# 只备份某个表空间/数据文件
RMAN> BACKUP TABLESPACE app_data;
RMAN> BACKUP DATAFILE 5;

# 校验备份
RMAN> VALIDATE BACKUPSET <bs_key>;
RMAN> RESTORE DATABASE VALIDATE;

# 查看备份
RMAN> LIST BACKUP SUMMARY;
RMAN> REPORT OBSOLETE;   RMAN> DELETE OBSOLETE;
```

### 21.3 恢复场景

```bash
# 场景 1：数据文件损坏 → 介质恢复（数据库 open）
RMAN> RESTORE DATAFILE 5;
RMAN> RECOVER DATAFILE 5;
# 或 SQL 层
SQL> ALTER DATABASE DATAFILE 5 ONLINE;
SQL> RECOVER DATAFILE 5;

# 场景 2：整个数据库还原（restore 到新位置）
RMAN> STARTUP MOUNT;
RMAN> RESTORE DATABASE;
RMAN> RECOVER DATABASE;
RMAN> ALTER DATABASE OPEN;

# 场景 3：时间点恢复（PITR，回到误删之前）
RMAN> STARTUP MOUNT;
RMAN> RUN {
  SET UNTIL TIME "TO_DATE('2025-06-01 10:30:00','YYYY-MM-DD HH24:MI:SS')";
  RESTORE DATABASE;
  RECOVER DATABASE;
}
RMAN> ALTER DATABASE OPEN RESETLOGS;

# 场景 4：只恢复一张表（表空间时间点恢复 TSPITR 或 数据泵）
RMAN> RECOVER TABLE shop.orders
      UNTIL TIME "TO_DATE('2025-06-01 10:30:00','YYYY-MM-DD HH24:MI:SS')"
      AUXILIARY DESTINATION '/tmp/aux'
      DATAPUMP DESTINATION '/tmp/dump'
      DUMP FILE orders_dmp.dmp;
```

**恢复的关键原则**：

- **没有归档日志就只能恢复到最近一次一致性备份**（冷备点）。
- `RESETLOGS` 后原来的归档链断裂，必须做一次**全备**。
- 恢复过程中随时可看 `V$RECOVERY_PROGRESS`、`V$SESSION_LONGOPS`。
- `RECOVER DATABASE UNTIL CANCEL` + `ALTER DATABASE OPEN RESETLOGS` 是 PITR 的标准动作。

### 21.4 数据泵（expdp / impdp）

```bash
# 创建目录对象
sqlplus / as sysdba
CREATE OR REPLACE DIRECTORY dp_dir AS '/u01/dump';
GRANT READ, WRITE ON DIRECTORY dp_dir TO app_user;

# 导出（schema 级）
expdp system/pwd@ORCL \
  schemas=SHOP \
  directory=dp_dir \
  dumpfile=shop_%U.dmp \
  parallel=4 \
  compression=ALL \
  logfile=exp_shop.log

# 导出（表级 + 查询条件）
expdp system/pwd@ORCL tables=SHOP.ORDERS \
  directory=dp_dir dumpfile=orders.dmp \
  query=\"WHERE created_at >= DATE '2025-01-01'\"

# 导入
impdp system/pwd@ORCL \
  schemas=SHOP \
  directory=dp_dir \
  dumpfile=shop_%U.dmp \
  remap_schema=SHOP:SHOP_NEW \
  remap_tablespace=app_data:app_data_new \
  table_exists_action=REPLACE \
  parallel=4 \
  logfile=imp_shop.log
```

> 数据泵是**逻辑备份**，恢复粒度细（表/行），但大库很慢且占 CPU；生产上"RMAN 做兜底 + 数据泵做迁移/单表恢复"是常见组合。

### 21.5 备份策略模板

| 频率 | 内容 | 保留 |
|---|---|---|
| 每天 | 归档日志备份（每 15 分钟一次更好） | 7 天 |
| 每周日 | 全库 level 0 + 归档 | 4 周 |
| 每天 | level 1 增量 | 7 天 |
| 每月 | 全库 level 0 + 归档 + 控制文件 | 12 个月（异地） |
| 每次大变更前 | 手工全备 + 记录 SCN | 至变更验证完 |

**验证备份可恢复性**是备份策略的一部分——没验证过恢复的备份等于没有备份。

---

## 22. 监控与日常巡检

### 22.1 巡检清单（每日）

```sql
-- 1) 实例状态
SELECT instance_name, status, startup_time, host_name FROM v$instance;

-- 2) 告警日志中的 ORA 错误（近 24 小时）
SELECT originating_timestamp, message_text FROM v$diag_alert_ext
WHERE originating_timestamp > SYSTIMESTAMP - 1
  AND message_text LIKE '%ORA-%'
ORDER BY originating_timestamp DESC;

-- 3) 表空间使用率（> 85% 预警）
-- （见 20.4 的查询）

-- 4) 归档空间
SELECT * FROM v$recovery_file_dest;
SELECT * FROM v$flash_recovery_area_usage;

-- 5) 无效对象
SELECT owner, object_name, object_type, status FROM dba_objects
WHERE status = 'INVALID' AND owner NOT IN ('SYS','SYSTEM','PUBLIC');

-- 6) 会话数 / 进程数使用率
SELECT resource_name, current_utilization, limit_value
FROM v$resource_limit WHERE resource_name IN ('processes','sessions');

-- 7) 备份是否成功
SELECT session_key, input_type, status, start_time, end_time
FROM v$rman_backup_job_details
ORDER BY start_time DESC FETCH FIRST 10 ROWS ONLY;

-- 8) 作业执行情况
SELECT owner, job_name, status, actual_start_date, run_duration
FROM dba_scheduler_job_run_details
WHERE actual_start_date > SYSTIMESTAMP - 1 ORDER BY actual_start_date DESC;

-- 9) 等待事件 Top
SELECT event, total_waits, time_waited_micro/1000000 sec
FROM v$system_event ORDER BY time_waited_micro DESC FETCH FIRST 10 ROWS ONLY;

-- 10) 锁阻塞
SELECT * FROM dba_waiters;
```

### 22.2 关键健康指标

| 指标 | 健康值 | 异常含义 |
|---|---|---|
| Buffer Cache 命中率 | > 95% | 内存不足 / 大量全表扫描 |
| Shared Pool 命中率 | > 95% | 硬解析高 / 字面量 SQL |
| 硬解析比例（`parse count (hard)/execute count`） | < 10% | 未用绑定变量 |
| 每条 SQL 逻辑读 | 单次 < 数万块 | 缺索引 / 全表扫描 |
| Sorts (disk)/Sorts (memory) | < 5% | PGA 不足 |
| Redo size | 稳定 | 突增说明大批量写 |
| Session 使用率 | < 80% | 连接泄露 |
| 表空间使用率 | < 85% | 需要扩容 |
| 归档日志生成速度 | 估算 FRA 容量 | 归档满会挂库 |
| 备份是否成功 | 100% | 未备份 = 裸奔 |

```sql
-- Buffer Cache 命中率
SELECT (1 - (physical_reads.value / db_block_gets.value)) * 100 AS hit_pct
FROM (SELECT value FROM v$sysstat WHERE name = 'physical reads') physical_reads,
     (SELECT value FROM v$sysstat WHERE name = 'db block gets') db_block_gets;

-- 共享池/字典缓存命中率（更推荐看下面这个）
SELECT * FROM v$librarycache WHERE namespace IN ('SQL AREA','TABLE/PROCEDURE');

-- 每会话 PGA 使用
SELECT s.sid, s.serial#, p.pga_used_mem/1024/1024 mb, p.pga_alloc_mem/1024/1024 alloc
FROM v$session s JOIN v$process p ON p.addr = s.paddr ORDER BY p.pga_alloc_mem DESC;

-- SGA 各池
SELECT pool, name, bytes/1024/1024 mb FROM v$sgastat ORDER BY bytes DESC;

-- 无效对象、失效索引
SELECT index_name, table_name, status FROM dba_indexes WHERE status = 'UNUSABLE';

-- 自增序列剩余余量
SELECT sequence_owner, sequence_name, last_number, increment_by,
       ROUND(last_number / POWER(10, LENGTH(last_number)-1)) ...
FROM dba_sequences;
```

### 22.3 慢 SQL 与 Top SQL

```sql
-- 按耗时排序的 Top SQL（10g+）
SELECT * FROM (
  SELECT sql_id, executions, ROUND(elapsed_time/1000000,2) sec,
         ROUND(elapsed_time/GREATEST(executions,1)/1000,2) ms_per_exec,
         ROUND(cpu_time/1000000,2) cpu_sec, buffer_gets,
         disk_reads, sql_text
  FROM v$sqlstats ORDER BY elapsed_time DESC
) WHERE ROWNUM <= 20;

-- 按单次执行耗时排序（更贴近慢查询）
SELECT * FROM (
  SELECT sql_id, executions, ROUND(elapsed_time/GREATEST(executions,1)/1000,2) ms,
         sql_text FROM v$sqlstats ORDER BY elapsed_time/GREATEST(executions,1) DESC
) WHERE ROWNUM <= 20;

-- 当前正在跑的慢 SQL
SELECT s.sid, s.sql_id, s.event, s.seconds_in_wait,
       ROUND(s.last_call_et) elapsed, q.sql_text
FROM v$session s JOIN v$sql q ON q.sql_id = s.sql_id
WHERE s.status = 'ACTIVE' AND s.type = 'USER' AND s.last_call_et > 60
ORDER BY s.last_call_et DESC;
```

### 22.4 监控告警体系

- **Oracle Enterprise Manager（OEM / Cloud Control）**：官方图形化监控。
- **指标阈值 + 告警**：表空间、归档、会话、备份失败、ORA-00600/04031/01555。
- **Prometheus + Oracle Exporter**（开源替代，适合现代运维栈）。
- **Zabbix + orabbix 插件**。
- **自建脚本**：`sqlplus` 定时跑巡检 SQL → 输出日报/告警。

---

## 23. 性能诊断与优化

### 23.1 诊断方法论

```
1. 定位现象：整体慢？个别 SQL 慢？高峰期慢？
2. 看等待：v$session / ASH → 谁在等什么（wait_class）
3. 找 SQL：Top SQL / 慢 SQL → 具体 sql_id
4. 看计划：DISPLAY_CURSOR(ALLSTATS LAST) → 访问路径、连接方式、Rows 预估偏差
5. 找根因：统计信息 / 索引缺失 / 隐式转换 / 分区裁剪 / 绑定变量 / 表设计
6. 措施：加索引 / 改写 SQL / 收集统计 / 分区 / hint + baseline / 扩硬件
7. 验证：对比 Before/After 的 AWR 与执行计划
```

### 23.2 常见性能问题与对策

| 现象 | 根因 | 对策 |
|---|---|---|
| 全表扫描大表 | 缺索引 / 索引失效 / 条件选择性差 | 加索引、建函数索引、改写 SQL |
| `db file sequential read` 高 | 索引回表随机 I/O 多 | 覆盖索引（把查询列放进索引）、减少回表 |
| `direct path read/write` 高 | 并行查询/全表扫描/排序溢出 | 调整并行度、加 PGA |
| `log file sync` 高 | 提交太频繁 | 批量提交、redo 调大、SSD |
| `enq: TX - row lock contention` | 并发更新同一行 | 缩短事务、调整业务顺序、`SKIP LOCKED` |
| `latch: cache buffers chains` | 热点块 | 反向键/哈希分区、调整顺序 |
| `enq: HW - contention` | 并发插入同段 | 调大 `_bump_highwatermark_threshold`（慎）/ 预分配 |
| 排序溢出到磁盘 | PGA 不足 / `sort_area_size` 小 | 加 `pga_aggregate_target`、避免大排序 |
| 硬解析高 | 字面量 SQL / 未用绑定 | 改用绑定变量、`cursor_sharing=FORCE`（慎） |
| 执行计划退化 | 统计信息变化 / 绑定变量窥探 | 修统计、SQL Plan Baseline、`_optim_peek_user_binds`（慎） |
| 分区表全扫 | 谓词无法裁剪 | 用分区键直接过滤、避免列上函数 |

### 23.3 统计信息与计划稳定

```sql
-- 1) 收集统计（表 + 索引 + 直方图）
BEGIN
  DBMS_STATS.GATHER_TABLE_STATS('SHOP','ORDERS',
    method_opt => 'FOR ALL COLUMNS SIZE AUTO', cascade => TRUE);
END;
/

-- 2) 直方图（倾斜列）
BEGIN
  DBMS_STATS.GATHER_TABLE_STATS('SHOP','ORDERS',
    method_opt => 'FOR COLUMNS SIZE 254 STATUS');
END;
/

-- 3) 恢复旧统计信息（计划退化时回滚）
SELECT * FROM dba_tab_stats_history WHERE table_name = 'ORDERS';
BEGIN
  DBMS_STATS.RESTORE_TABLE_STATS('SHOP','ORDERS',
    TO_TIMESTAMP('2025-05-01 00:00:00','YYYY-MM-DD HH24:MI:SS'));
END;
/

-- 4) SQL Plan Baseline（固化计划）
DECLARE
  n PLS_INTEGER;
BEGIN
  n := DBMS_SPM.LOAD_PLANS_FROM_CURSOR_CACHE(sql_id => 'abc123');
END;
/
SELECT sql_handle, plan_name, enabled, accepted FROM dba_sql_plan_baselines;

-- 5) 拒绝坏的执行计划（自动捕获）
ALTER SYSTEM SET optimizer_capture_sql_plan_baselines = TRUE;
```

### 23.4 SQL 改写技巧

```sql
-- ❌ 列上函数
SELECT * FROM orders WHERE TO_CHAR(created_at,'YYYY-MM-DD') = '2025-06-01';
-- ✅ 区间
SELECT * FROM orders WHERE created_at >= DATE '2025-06-01'
                     AND created_at <  DATE '2025-06-02';

-- ❌ SELECT *（回表无谓）
SELECT * FROM orders WHERE status = 1;
-- ✅ 只取需要列 + 覆盖索引

-- ❌ OR 导致索引失效（视版本/代价）
WHERE status = 1 OR status = 2
-- ✅ IN 或 UNION ALL

-- ❌ NOT IN（遇 NULL 返回空 + 难用索引）
WHERE id NOT IN (SELECT order_id FROM refunds)
-- ✅ NOT EXISTS / LEFT JOIN ... IS NULL
SELECT * FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM refunds r WHERE r.order_id = o.id);

-- ❌ 大表分页用 OFFSET 深翻
SELECT * FROM orders ORDER BY id OFFSET 100000 ROWS FETCH NEXT 20 ROWS ONLY;
-- ✅ 游标分页（WHERE id > last_id）
SELECT * FROM orders WHERE id > 100000 ORDER BY id FETCH FIRST 20 ROWS ONLY;

-- ❌ 隐式类型转换
WHERE phone = 13800138000   →  WHERE phone = '13800138000'

-- ✅ 大事务拆批
LOOP
  UPDATE orders SET status = 2 WHERE status = 1 AND ROWNUM <= 5000;
  EXIT WHEN SQL%ROWCOUNT = 0;
  COMMIT;
END LOOP;
```

### 23.5 AWR 分析要点

拿到 AWR 报告后按顺序看：

1. **Load Profile**：redo size、logical reads、executes/s、logons/s 是否突增。
2. **Top 10 Foreground Events**：`DB CPU` 占比与主要等待（`db file sequential read`、`log file sync`、`enq: TX`）。
3. **SQL ordered by Elapsed Time / CPU Time / Gets / Physical Reads**：定位罪魁 SQL。
4. **Instance Efficiency Percentages**：Buffer hit%、Library hit%、Soft parse%、Execute to parse%。
5. **Segments by Logical/Physical Reads**：哪张表/索引在被打。
6. **Top 10 SQL by Cluster Wait**（RAC 才看）。

**关键判断**：

- `DB CPU` 高、等待低 → **CPU 瓶颈**（SQL 本身计算多）。
- `db file sequential read` 高 → 索引回表 I/O。
- `log file sync` 高 → 提交频率问题。
- `enq: TX - row lock contention` → 锁冲突。
- 硬解析高 → 字面量 SQL。

### 23.6 在线优化注意事项

- **不要在工作时间做 `ALTER TABLE MOVE` / `REBUILD INDEX`**（大表锁与 I/O 风暴）。
- 建索引用 `CREATE INDEX ... ONLINE NOLOGGING`，但要评估 NOLOGGING 对恢复的影响。
- `DBMS_STATS` 收集统计信息尽量在低峰，并控制 `degree`。
- 变更大表结构（加列）在 11g+ 加带默认值的 `NOT NULL` 列是**元数据操作**（很快）；11g 之前会重写全表。
- 所有 DDL 前先查依赖：`dba_dependencies`、`dba_mviews`。

### 23.7 内存与 I/O 优化

```sql
-- SGA 各组件
SELECT component, current_size/1024/1024 mb FROM v$sga_dynamic_components;

-- Buffer Cache 建议（OLTP 通常 60%~70% SGA）
SHOW PARAMETER db_cache_size;
SHOW PARAMETER db_keep_cache_size;   -- 常驻小表

-- 大表全表扫描走 direct path（绕过 buffer cache），减少污染
-- 临时表空间与排序
SELECT tablespace_name, ROUND(SUM(bytes_used)/1024/1024) used_mb,
       ROUND(SUM(bytes_free)/1024/1024) free_mb
FROM v$temp_space_header GROUP BY tablespace_name;
```

---

## 24. 常见故障与 ORA 错误

### 24.1 高频 ORA 错误速查

| 错误 | 含义 | 处理 |
|---|---|---|
| `ORA-00001` | 唯一约束冲突 | 检查重复值（`GROUP BY ... HAVING COUNT(*)>1`） |
| `ORA-00054` | 资源忙，DDL 拿不到锁 | 查 `dba_waiters`，等或杀会话 |
| `ORA-00060` | 死锁 | 看 trace，按固定顺序访问 |
| `ORA-00257` | 归档空间满 | 清 FRA / 加空间，数据库已挂起 |
| `ORA-00600` | 内部错误 | 捞 trace，报 Oracle SR |
| `ORA-00904` | 无效标识符 | 列名拼错/大小写/权限 |
| `ORA-00942` | 表或视图不存在 | 权限不足或对象名错 |
| `ORA-01017` | 用户名/密码无效 | 大小写（11g 默认区分）、profile 锁定 |
| `ORA-01555` | snapshot too old | 加 undo / 缩短查询时间 / 调 `undo_retention` |
| `ORA-01652` | 临时段无法扩展 | 加临时表空间文件 |
| `ORA-01653` | 表无法扩展 | 表空间满（加数据文件或 `autoextend`） |
| `ORA-04031` | 共享池不足 | 加 `shared_pool_size`、绑定变量、`DBMS_SHARED_POOL.KEEP` |
| `ORA-04091` | 变体表（触发器里查同表） | 改复合触发器 |
| `ORA-12154` | TNS 无法解析服务名 | 检查 tnsnames.ora / `TNS_ADMIN` |
| `ORA-12514` | 监听不认识服务 | `ALTER SYSTEM REGISTER` |
| `ORA-12541` | 无监听 | `lsnrctl start` |
| `ORA-27102` | 内存不足（共享内存） | 检查内核参数 `shmmax`/`shmall` |
| `ORA-28000` | 账户被锁 | `ALTER USER ... ACCOUNT UNLOCK` |
| `ORA-28001` | 密码过期 | `ALTER USER ... IDENTIFIED BY ...` |
| `ORA-30036` | undo 表空间不足 | 扩 undo / 加 `undo_retention` |
| `ORA-39002/39070` | 数据泵错误 | 看 `logfile`，通常是目录权限/空间 |

### 24.2 故障场景处理

**场景 1：归档空间满（ORA-00257），数据库挂起**

```sql
-- 1) 检查
SELECT * FROM v$recovery_file_dest;
SELECT * FROM v$flash_recovery_area_usage;

-- 2) 临时腾空间：删旧归档
RMAN> CROSSCHECK ARCHIVELOG ALL;
RMAN> DELETE ARCHIVELOG ALL COMPLETED BEFORE 'SYSDATE-2';

-- 3) 或调大 db_recovery_file_dest_size
ALTER SYSTEM SET db_recovery_file_dest_size = 200G;

-- 4) 释放后恢复
ALTER SYSTEM ARCHIVE LOG CURRENT;
```

**场景 2：表空间满（ORA-01653）**

```sql
-- 加数据文件
ALTER TABLESPACE app_data
  ADD DATAFILE '/u01/.../app_data03.dbf' SIZE 4G AUTOEXTEND ON NEXT 512M MAXSIZE 32G;

-- 或调已有文件自动扩展
ALTER DATABASE DATAFILE '/u01/.../app_data01.dbf' AUTOEXTEND ON NEXT 512M MAXSIZE 32G;

-- 或迁移大表到其他表空间
ALTER TABLE big_table MOVE TABLESPACE big_ts;
```

**场景 3：临时表空间满（ORA-01652）**

```sql
ALTER TABLESPACE temp ADD TEMPFILE '/u01/.../temp02.dbf' SIZE 4G AUTOEXTEND ON;

-- 查看谁在占用临时段
SELECT s.sid, s.username, u.tablespace, u.blocks*8/1024 mb, s.sql_id
FROM v$sort_usage u JOIN v$session s ON s.saddr = u.session_addr
ORDER BY u.blocks DESC;
```

**场景 4：undo 表空间满（ORA-30036）**

```sql
-- 查看 undo 使用与最长事务
SELECT * FROM v$undostat ORDER BY begin_time DESC FETCH FIRST 6 ROWS ONLY;
SELECT s.sid, s.username, t.used_ublk*8/1024 mb, s.sql_id
FROM v$transaction t JOIN v$session s ON s.saddr = t.ses_addr
ORDER BY t.used_ublk DESC;

-- 加 undo 数据文件
ALTER TABLESPACE undotbs1 ADD DATAFILE '...' SIZE 4G AUTOEXTEND ON;
```

**场景 5：实例起不来**

```sql
-- 1) 看告警日志（最重要）
-- 2) 常见原因：
--    - 参数文件丢失/写错 → STARTUP PFILE='/tmp/pfile.ora'
--    - 控制文件损坏 → 用备份控制文件恢复
--    - 数据文件缺失 → 从备份还原
--    - ORA-27102 → 内存/内核参数
--    - ORA-01078 → spfile 有问题，用 pfile 起

STARTUP PFILE='/tmp/initORCL.ora';
-- 控制文件恢复（有备份）
ALTER DATABASE MOUNT;   -- 会报错
-- 从 autobackup 恢复
RMAN> RESTORE CONTROLFILE FROM AUTOBACKUP;
RMAN> ALTER DATABASE MOUNT;
```

**场景 6：数据库"卡住"不响应**

```sql
-- 1) 看是否有大量会话被阻塞
SELECT * FROM dba_waiters;
SELECT * FROM dba_blockers;

-- 2) 杀阻塞源
ALTER SYSTEM KILL SESSION 'sid,serial#' IMMEDIATE;

-- 3) 如果是归档满/检查点卡住，看告警日志
-- 4) 极端情况 SHUTDOWN ABORT 后重启并做实例恢复
```

### 24.3 变更引发的故障

| 变更 | 风险 | 预防 |
|---|---|---|
| 加索引 | 大表锁表 / I/O 风暴 | `ONLINE NOLOGGING`，低峰执行 |
| 改索引 | 短暂不可用 | `REBUILD ONLINE` |
| `ALTER TABLE MOVE` | 锁表 + 索引失效 | 用 `ONLINE` 或 `DBMS_REDEFINITION` |
| 改表结构（删除列） | 不可逆 | 先 `SET UNUSED` 观察，再 `DROP UNUSED COLUMNS` |
| 收集统计信息 | 计划突变 | 变更前后看 Top SQL，配 baseline |
| 升级补丁 | 计划变化、ORA | 先在备库/测试库验证 |
| 改参数 | 内存/性能抖动 | `SCOPE=MEMORY` 先试，稳定后写 SPFILE |

---

## 25. 容量规划与变更管理

### 25.1 容量评估

**四类容量**：

| 资源 | 估算方式 |
|---|---|
| **磁盘** | 数据量 × (1 + 索引占比 20%~50%) × (1 + 增长 30%) + 归档（每日 redo 量 × 保留天数）+ 备份空间 |
| **内存** | SGA ≈ 物理内存 50%~60%；`db_cache_size` ≈ 热数据集大小 |
| **CPU** | 按 QPS/并发与单 SQL CPU 消耗估算；OLTP 一般 8~32 核 |
| **连接数** | 应用连接池总和 + 监控/备份/运维冗余，`processes` 留 30% 余量 |

```sql
-- 当前数据量
SELECT SUM(bytes)/1024/1024/1024 gb FROM dba_data_files;
SELECT SUM(bytes)/1024/1024/1024 gb FROM dba_segments;

-- 增长趋势（AWR 历史中的段大小）
SELECT snap_id, SUM(space_used_total)/1024/1024/1024 gb
FROM dba_hist_seg_stat GROUP BY snap_id ORDER BY snap_id;

-- 每日 redo 量（估算归档空间）
SELECT TRUNC(completion_time) d, COUNT(*), ROUND(SUM(blocks*block_size)/1024/1024/1024,2) gb
FROM v$archived_log GROUP BY TRUNC(completion_time) ORDER BY d DESC FETCH FIRST 30 ROWS ONLY;

-- 每日归档量也可从 AWR 的 Load Profile 看 "Redo size"
```

### 25.2 扩展策略

- **表空间扩容**：优先 `AUTOEXTEND ON NEXT 512M MAXSIZE`（有上限，避免无限增长打满磁盘）。
- **大文件表空间（Bigfile）**：单个数据文件可达 128TB，简化管理但备份/恢复粒度粗。
- **分区表**：按时间分区，`DROP PARTITION` 秒级清理历史。
- **表空间按业务隔离**：`app_data`、`app_idx`、`archive_ts`，便于备份与配额管理。
- **归档到低端存储**：`ARCHIVELOG DELETION POLICY` + 归档到廉价存储。

### 25.3 变更流程（生产实践）

```
1. 提出变更 → 2. 影响评估（SQL/DDL/锁/回滚） → 3. 测试环境验证
→ 4. 生成回滚方案 → 5. 审批 → 6. 低峰执行 → 7. 验证 → 8. 记录归档
```

**变更检查清单**：

- [ ] 变更前是否做了备份（或至少有归档 + SCN 记录）？
- [ ] DDL 会不会锁表？大表是否用 `ONLINE` / `DBMS_REDEFINITION`？
- [ ] 是否有回滚方案？回滚耗时多久？
- [ ] 统计信息是否需要重新收集？
- [ ] 变更后是否验证了关键 SQL 的执行计划？
- [ ] 是否通知了相关方与监控？
- [ ] 变更窗口是否避开了批处理与备份？

### 25.4 版本演进与升级

| 版本 | 关键变化 / 注意 |
|---|---|
| 11gR2 | 最后的"经典"版本，仍大量存量；RAC/ASM 成熟 |
| 12c | 多租户 CDB/PDB、`FETCH FIRST`、统一审计、In-Memory 选项 |
| 18c | 多租户自动创建、PDB 快照克隆 |
| 19c | **长期支持（LTS）**，目前主流；自动索引（需选项） |
| 21c | 创新版本，JSON 增强、区块链表 |
| 23ai | AI 向量检索、JSON 关系二元性、Raft 复制 |

**升级要点**：

- 用 **AutoUpgrade 工具**（19c+）做批量升级。
- 升级前跑 **preupgrade 脚本** + **Database Upgrade Assistant** 检查。
- 升级后必须重新收集**字典统计信息**与业务统计信息（否则 CBO 计划乱）。
- `COMPATIBLE` 参数决定能否回退：**升级后不要立刻改 COMPATIBLE**，确认稳定后再改。

### 25.5 许可与选项（生产容易踩坑）

| 选项 | 用途 | 没买会用出问题 |
|---|---|---|
| Partitioning | 分区表 | 不允许使用 `PARTITION BY` |
| Advanced Compression | 表/索引压缩 | 不允许 `COMPRESS` |
| Advanced Security | TDE / 网络加密 / Data Redaction | 不允许加密 |
| Active Data Guard | 备库只读查询 | 备库只能 mount |
| In-Memory | 列式内存表 | 不允许 `INMEMORY` |
| Diagnostics/Tuning Pack | AWR/ASH/SQL Monitor/STA | **AWR 与 SQL Monitor 需要 Diagnostics Pack 授权** |
| Real Application Clusters | RAC | 不允许 RAC |

> 现实中最常见的许可问题：**用着 AWR/ASH 报表却没买 Diagnostics Pack**、**用了分区表却没买 Partitioning**。上生产前务必核对 `DBA_FEATURE_USAGE_STATISTICS`。

```sql
SELECT name, detected_usages, currently_used, last_usage_date
FROM dba_feature_usage_statistics
WHERE currently_used = 'TRUE' ORDER BY name;
```

---

# 附录

## 附录 A 命令与数据字典速查

### A.1 命令行工具

```bash
sqlplus / as sysdba                 # 本地 sysdba 登录
sqlplus user/pwd@ORCL               # 普通登录
sqlplus -S user/pwd@ORCL @script.sql # 静默执行脚本

rman target /                       # RMAN
expdp / impdp                       # 数据泵
lsnrctl start|stop|status|services  # 监听
dgmgrl sys/pwd@primary              # Data Guard Broker
adrci                               # 诊断仓库
dbca / netca / runInstaller         # 建库/网络/安装
srvctl status database -d ORCL      # RAC/Grid 管理（11g+ 也用这个管单实例）
crsctl stat res -t                  # 集群资源
asmcmd                              # ASM 文件管理
tnsping ORCL                        # 测试 TNS 解析
oerr ORA 01555                      # 查错误说明
```

### A.2 SQL*Plus 常用命令

```sql
SET LINESIZE 200
SET PAGESIZE 100
SET SERVEROUTPUT ON
SET TIMING ON
SET AUTOTRACE ON EXPLAIN STATISTICS
COLUMN name FORMAT A30
SPOOL /tmp/out.log
@/path/to/script.sql
/
EXIT
```

### A.3 数据字典速查

| 类别 | 视图 |
|---|---|
| 表 | `USER_TABLES` / `ALL_TABLES` / `DBA_TABLES` |
| 列 | `USER_TAB_COLUMNS` / `DBA_TAB_COLUMNS` |
| 索引 | `USER_INDEXES` / `DBA_INDEXES` / `USER_IND_COLUMNS` |
| 约束 | `USER_CONSTRAINTS` / `USER_CONS_COLUMNS` |
| 视图 | `USER_VIEWS` / `DBA_VIEWS` |
| 物化视图 | `USER_MVIEWS` / `DBA_MVIEWS` / `DBA_MVIEW_LOGS` |
| 序列 | `USER_SEQUENCES` / `DBA_SEQUENCES` |
| 触发器 | `USER_TRIGGERS` / `DBA_TRIGGERS` |
| 过程/函数/包 | `USER_PROCEDURES` / `USER_SOURCE`（源码） |
| 表空间 | `DBA_TABLESPACES` / `DBA_DATA_FILES` / `DBA_TEMP_FILES` |
| 段 | `DBA_SEGMENTS` / `DBA_EXTENTS` |
| 用户 | `DBA_USERS` / `DBA_PROFILES` |
| 权限 | `DBA_SYS_PRIVS` / `DBA_TAB_PRIVS` / `DBA_ROLE_PRIVS` |
| 对象 | `DBA_OBJECTS` |
| 依赖 | `DBA_DEPENDENCIES` |
| 分区 | `DBA_TAB_PARTITIONS` / `DBA_IND_PARTITIONS` |
| 统计信息 | `DBA_TAB_STATISTICS` / `DBA_TAB_COL_STATISTICS` |
| 作业 | `DBA_SCHEDULER_JOBS` / `DBA_SCHEDULER_JOB_RUN_DETAILS` |
| 回收站 | `USER_RECYCLEBIN` / `DBA_RECYCLEBIN` |
| 动态性能 | `V$SESSION` / `V$SQL` / `V$SQLSTATS` / `V$LOCK` / `V$SESSION_WAIT` |

> 记忆法：`USER_*`（当前用户拥有的）、`ALL_*`（当前用户能访问的）、`DBA_*`（全部，需权限）、`V$*`（动态性能，内存）。

### A.4 常用运维 SQL 片段

```sql
-- 查看表结构（SQLPlus）
DESC orders;

-- 生成建表语句（PL/SQL）
SELECT DBMS_METADATA.GET_DDL('TABLE','ORDERS','SHOP') FROM dual;
SELECT DBMS_METADATA.GET_DDL('INDEX','IDX_ORDERS_CUST','SHOP') FROM dual;

-- 查看某会话正在执行的 SQL 全文
SELECT sql_fulltext FROM v$sql WHERE sql_id = 'abc123';

-- 查阻塞链
SELECT * FROM dba_waiters;

-- 查对象依赖
SELECT * FROM dba_dependencies WHERE referenced_name = 'ORDERS';

-- 查表的所有约束与状态
SELECT constraint_name, constraint_type, status, validated, deferrable
FROM user_constraints WHERE table_name = 'ORDERS';

-- 查外键引用（删表前必查）
SELECT * FROM dba_constraints
WHERE constraint_type = 'R' AND r_constraint_name IN
  (SELECT constraint_name FROM dba_constraints WHERE table_name = 'ORDERS');
```

---

## 附录 B 高频面试题

**基础**

1. Oracle 的体系结构由哪几部分组成？实例与数据库的区别？
   > 实例 = SGA + 后台进程（内存结构）；数据库 = 数据文件 + 控制文件 + redo 日志（物理文件）。两者分离，一个数据库可被多个实例（RAC）打开。

2. SGA 有哪些主要组件？
   > Database Buffer Cache（数据块缓存）、Shared Pool（库缓存 + 字典缓存）、Redo Log Buffer、Large Pool、Java Pool、Streams Pool、Fixed SGA。

3. 五种强制后台进程？
   > `SMON`（实例恢复、清理临时段）、`PMON`（进程监控、清理失败会话）、`DBWn`（写脏块）、`LGWR`（写 redo）、`CKPT`（检查点、更新控制文件）。

4. Oracle 逻辑结构从大到小？
   > 数据库 → 表空间 → 段 → 区 → 块（Block，最小 I/O 单位，默认 8K）。

5. `CHAR` vs `VARCHAR2` vs `NVARCHAR2`？
   > `CHAR` 定长补空格；`VARCHAR2` 变长（推荐，Oracle 特有，最大 4000 字节，扩展模式 32767）；`NVARCHAR2` 存 Unicode 字符集。

6. `NUMBER`、`BINARY_FLOAT`、`BINARY_DOUBLE` 区别？
   > `NUMBER` 精确十进制（金融必用）；`BINARY_FLOAT/DOUBLE` 二进制浮点，快但精度误差。

7. `DATE` vs `TIMESTAMP`？
   > `DATE` 精度到秒；`TIMESTAMP` 到纳秒并带时区选项（`WITH TIME ZONE`）。

8. `ROWNUM` 和 `ROW_NUMBER()` 的区别？
   > `ROWNUM` 在**取行时**赋值，`WHERE ROWNUM <= 10` 可用而 `WHERE ROWNUM > 10` 永远空；`ROW_NUMBER()` 是分析函数，在**排序后**编号，需子查询过滤。

**进阶**

9. 表空间、段、区、块的关系？
   > 块（最小 I/O 单位，8K）→ 区（一批连续块，分配单位）→ 段（一个对象占的所有区，如一张表/一个索引）→ 表空间（多个段的逻辑容器）。

10. 高水位线（HWM）是什么？`DELETE` 全表后为什么查询还慢？
    > HWM 是段曾经用到的最高位置；`DELETE` 不降低 HWM，全表扫描仍扫到 HWM，且段空间不释放。用 `SHRINK SPACE` 或 `MOVE` 降低。

11. ASSM 和 MSSM 的区别？
    > ASSM 用位图管理段内空闲块，自动化；MSSM 用 `PCTFREE/PCTUSED` 手工调，容易产生碎片。现代表空间默认 ASSM。

12. 索引的 B*Tree 结构？为什么 Oracle 索引回表比 InnoDB 便宜？
    > 叶子节点存"键值 + ROWID"，一次 I/O 直接定位到行所在块；InnoDB 二级索引叶子存主键，回表还要再走一次聚簇索引。

13. 什么情况下索引会失效？
    > 列上函数/运算、隐式类型转换、前导模糊 `LIKE '%x'`、联合索引不满足最左前缀、统计信息过期、`NOT IN`/`!=`、字符集不一致、`IS NULL`（视分布）。

14. 位图索引适用什么场景？为什么 OLTP 不适合？
    > 适用低基数、只读/批量、数据仓库；位图锁粒度大（一次锁大范围），DML 并发差。

15. 本地索引 vs 全局索引？
    > 本地索引分区与表分区一一对应，分区维护不失效，推荐；全局索引一个整体，`DROP PARTITION` 会失效，需 `UPDATE GLOBAL INDEXES` 或重建。

16. 物化视图的刷新方式？
    > `ON COMMIT`（基表提交即刷、实时但慢）、`ON DEMAND`（手动/定时、常用）；方式分 `COMPLETE`（全量）、`FAST`（增量，需物化视图日志）、`FORCE`（优先 FAST）。查询重写可让报表透明加速。

17. Oracle 的锁机制与 MySQL 最大区别？
    > Oracle 普通 SELECT 不加锁（一致性读靠 undo），行锁加在行上、无间隙锁；MySQL InnoDB 有 next-key lock/间隙锁，且 DML 锁加在索引项上。

18. 死锁如何排查和避免？
    > 抓 `ORA-00060` 的 trace、看 `v$lock`/`dba_waiters`；避免：固定访问顺序、短事务、走索引更新、批量分批提交、`SKIP LOCKED`。

19. 触发器里为什么不能查被修改的表？怎么解决？
    > 变体表错误 `ORA-04091`：行级触发器执行时表处于"正在变化"状态，数据不一致。解决：复合触发器（`COMPOUND TRIGGER`）收集行后语句级处理，或用 `PRAGMA AUTONOMOUS_TRANSACTION`（慎）。

20. 存储过程与函数的区别？
    > 函数必须 `RETURN` 一个值、可在 SQL 中调用（需 `DETERMINISTIC`）、不宜做 DML 副作用；过程无返回值、可 `OUT` 参数、可管理事务。

21. 包（Package）的好处？
    > 一次编译所有对象、支持重载、会话级全局变量、包状态与依赖管理、可按包授权。

22. `EXPLAIN PLAN` 与 `DISPLAY_CURSOR` 的区别？
    > `EXPLAIN PLAN` 不执行 SQL，仅让优化器估算计划（可能与实际不同）；`DISPLAY_CURSOR` 取已执行 SQL 的真实计划与运行时统计（`ALLSTATS LAST` 有实际行数，最有用）。

23. 为什么 `E-Rows` 和 `A-Rows` 差异大？怎么处理？
    > 统计信息不准、直方图缺失、多列相关性（`extended statistics`）、绑定变量窥探。处理：重新收集统计、建列组/表达式统计、`DBMS_STATS` 或 SQL Plan Baseline 固化计划。

24. `db file sequential read` 和 `db file scattered read` 的区别？
    > sequential = 单块读（通常走索引）；scattered = 多块读（全表扫描/索引全扫）。

25. `log file sync` 高说明什么？怎么优化？
    > 提交等待 LGWR 写盘。优化：批量提交、减少 commit 次数、redo 放到 SSD、调大 redo 日志组、`COMMIT WRITE IMMEDIATE NOWAIT`（有风险）。

26. `ORA-01555 snapshot too old` 的成因与解决？
    > undo 被覆盖，查询需要的一致性读版本不存在。原因：查询太慢、undo 太小、`undo_retention` 太短、批量 DML 与长查询并发。解决：加 undo 表空间、调 `undo_retention`、减少查询时间、把长查询放到只读备库。

**运维**

27. `SHUTDOWN IMMEDIATE` vs `ABORT` vs `TRANSACTIONAL`？
    > `IMMEDIATE` 断开连接、回滚未提交事务、检查点、正常关闭（最常用）；`ABORT` 立即中止、下次启动需实例恢复（最危险）；`TRANSACTIONAL` 等事务结束、拒绝新连接。

28. 归档模式的作用？怎么开启？
    > 支持联机备份与完全恢复（含 PITR）、Data Guard、闪回数据库。步骤：`SHUTDOWN IMMEDIATE → STARTUP MOUNT → ALTER DATABASE ARCHIVELOG → ALTER DATABASE OPEN`。

29. RMAN 的全备、增量、归档日志备份区别？
    > 全备（level 0）备份所有使用过的块；增量（level 1）只备份上次之后变化的块；归档日志备份保证能恢复到任意时刻。生产：level 0 每周 + level 1 每日 + 归档每 15 分钟。

30. 时间点恢复（PITR）的步骤？
    > `STARTUP MOUNT` → `RUN { SET UNTIL TIME ...; RESTORE DATABASE; RECOVER DATABASE; }` → `ALTER DATABASE OPEN RESETLOGS` → 立即做全备。

31. 怎么只恢复一张表？
    > 数据泵导入、`RECOVER TABLE`（12c+）、`TSPITR`（表空间时间点恢复）、闪回表、从备库抽取。

32. 表空间满了怎么办？
    > 加数据文件、开 `AUTOEXTEND`、`MOVE` 大表到其他表空间、清理历史数据/`TRUNCATE`、加分区并 `DROP PARTITION`。

33. 归档满了（ORA-00257）怎么处理？
    > 查 `v$recovery_file_dest`；删旧归档（RMAN `DELETE ARCHIVELOG`）、调大 `db_recovery_file_dest_size`、把归档写到独立磁盘；释放后 `ARCHIVE LOG CURRENT`。

34. 密码过期/账号被锁怎么处理？
    > `ALTER USER ... ACCOUNT UNLOCK`、`ALTER USER ... IDENTIFIED BY ...`；根因是 profile 的 `PASSWORD_LIFE_TIME` / `FAILED_LOGIN_ATTEMPTS`。

35. 如何定位一条慢 SQL？
    > `v$sqlstats` 按 elapsed/execution 排序 → 拿 `sql_id` → `DBMS_XPLAN.DISPLAY_CURSOR(ALLSTATS LAST)` 看计划与实际行数 → 查统计信息/索引/隐式转换 → 改写或加索引 → AWR 对比前后。

36. AWR、ASH、ADDM 的区别？
    > AWR 周期性快照（小时级，存 8 天）；ASH 每秒采样活跃会话（秒级，定位瞬时卡顿）；ADDM 基于 AWR 自动诊断给建议。

37. 许可证选项（Partitioning/Diagnostics Pack）要注意什么？
    > 用了分区表必须买 Partitioning；用 AWR/ASH/SQL Monitor/STA 必须买 Diagnostics/Tuning Pack；`DBA_FEATURE_USAGE_STATISTICS` 可查实际使用。

38. RAC 和 Data Guard 分别解决什么问题？
    > RAC 解决实例/节点故障（本地高可用，共享存储）；Data Guard 解决存储/机房级容灾（异地备库）。生产常组合使用。

39. 数据库升级后性能变差，先查什么？
    > 字典统计信息是否重新收集、业务统计信息是否过期、`COMPATIBLE` 与优化器参数、失效对象重新编译、SQL Plan Baseline 与 Top SQL 计划对比。

40. 生产变更前必须做什么？
    > 备份（或记录 SCN + 归档完整）、影响评估（锁/空间/计划）、测试环境验证、准备回滚方案、低峰窗口、变更后验证与记录。

---

## 附录 C 练习与资源

### C.1 分阶段练习

**阶段 1：基础（2 周）**

1. 建库与连接：建一个 schema，建 3 张有外键关系的表，插入数据。
2. 约束练习：主键/唯一/检查/外键/`NOT NULL`、`ENABLE NOVALIDATE`、延迟约束各写一遍。
3. 查询练习：`ROWNUM` 分页、`FETCH FIRST`、`CONNECT BY` 层次查询、`ROLLUP` 报表、`PIVOT`。
4. 函数练习：`NVL`/`DECODE`/`CASE`、`TO_CHAR`/`TO_DATE`、`LISTAGG`、`LAG/LEAD`。

**阶段 2：进阶（3 周）**

5. 索引实验：造 100 万行数据，对比有/无索引的 `EXPLAIN PLAN` 与耗时；验证"列上函数导致索引失效"。
6. 锁实验：开两个会话，模拟行锁等待、`NOWAIT`、`SKIP LOCKED`、死锁（`ORA-00060`）。
7. 物化视图：建带日志的 MV，`REFRESH FAST ON COMMIT`，对比查询性能。
8. 分区实验：建范围分区 + 间隔分区，做 `DROP PARTITION` / `EXCHANGE PARTITION`，观察执行计划的 `Pstart/Pstop`。
9. PL/SQL：写一个包，含过程/函数/游标/异常处理，配 `DBMS_SCHEDULER` 作业。

**阶段 3：运维（3 周）**

10. 备份恢复：开归档 → RMAN 全备 + 增量 → 模拟删除数据文件 → 恢复。
11. PITR 实验：删除一张表的数据 → 时间点恢复到删除前。
12. 性能诊断：用 `v$sqlstats` 找慢 SQL，用 AWR 报告分析，用 `DBMS_XPLAN` 看计划并优化。
13. 故障演练：表空间满、归档满、会话阻塞各模拟一次并按流程处理。
14. 监控脚本：用 `sqlplus` + shell 写一个每日巡检脚本，输出表空间/归档/备份/无效对象。

### C.2 学习资源

**官方文档**

- Oracle Database 19c Documentation：<https://docs.oracle.com/en/database/oracle/oracle-database/19/>
- Oracle Database Concepts（必读，理解架构）
- Oracle Database SQL Language Reference
- Oracle Database Administrator's Guide
- Oracle Database Backup and Recovery User's Guide
- Oracle Database Performance Tuning Guide

**认证路线**

- OCA 19c（SQL 基础 + 管理基础）
- OCP 19c（高级管理、备份恢复、多租户）
- OCM（大师级，实践考试）

**工具**

- **SQL Developer / SQLcl**：官方免费客户端（SQLcl 是命令行版）
- **Toad for Oracle**：商业，功能强
- **DBeaver**：免费，通用
- **OEM / Cloud Control**：官方监控
- 开源监控：Prometheus + `oracledb_exporter`、Zabbix

**社区与博客**

- Oracle 官方博客：<https://blogs.oracle.com/database/>
- Ask TOM：<https://asktom.oracle.com/>（官方答疑，最有价值）
- MOS（My Oracle Support）：报 SR、查 Bug、下载补丁（需账号）
- 中文社区：ITPub、CSDN、博客园（注意筛选过时内容）

### C.3 学习建议

1. **先建立"实例/数据库/表空间/段/块"的结构心智模型**，后面所有内容（备份、性能、故障）都会挂上去。
2. **一定要开一个自己的实验库**（Docker 或 VM 装 19c XE），动手做备份恢复与故障演练——这是 Oracle 与 MySQL 差距最大的地方。
3. **理解 Oracle 的"贵"与"重"**：贵在选项（分区、压缩、加密、ADG、RAC），重在参数与运维复杂度；所以学习重点是**概念准确 + 运维熟练**。
4. **对比学习**：与 MySQL 对照（索引结构、锁、事务、复制），差异点最容易记牢，也最容易在面试中出彩。
5. **看执行计划要养成习惯**：任何一条"觉得慢"的 SQL，第一件事是 `DISPLAY_CURSOR(ALLSTATS LAST)`。
6. **备份恢复必须亲手做**：没有恢复过的备份不算备份。

---

**文档版本**：基于 Oracle Database 19c（LTS），涉及 11g / 12c / 21c / 23ai 差异处已标注。

**免责声明**：生产环境执行任何 DDL/参数变更前，请在测试环境验证并准备回滚方案；涉及许可的选项（Partitioning、Advanced Compression、Tuning Pack 等）请核对授权。



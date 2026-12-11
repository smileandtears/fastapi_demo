# MySQL 学习指南：从基础到进阶与运维

> **版本基准**：MySQL 8.0（LTS），文中的 5.7 差异会单独标注。
> **定位**：一份可以通读、也可以当手册查的笔记。基础篇打地基，进阶篇讲原理，运维篇讲怎么在生产上把它养活。
> **约定**：`sql` 代码块可直接在 `mysql` 客户端执行；`bash` 代码块为 Shell 命令。

---

## 目录

**第一部分 基础**
1. [学习路线与环境准备](#1-学习路线与环境准备)
2. [MySQL 架构总览](#2-mysql-架构总览)
3. [数据类型与选型](#3-数据类型与选型)
4. [DDL 与约束](#4-ddl-与约束)
5. [DML：增删改](#5-dml增删改)
6. [查询（DQL）](#6-查询dql)
7. [内置函数](#7-内置函数)
8. [事务](#8-事务)

**第二部分 进阶**
9. [存储引擎](#9-存储引擎)
10. [索引](#10-索引)
11. [视图](#11-视图)
12. [锁](#12-锁)
13. [触发器](#13-触发器)
14. [存储过程、自定义函数与事件](#14-存储过程自定义函数与事件)
15. [分区表](#15-分区表)
16. [复制与高可用](#16-复制与高可用)
17. [分库分表与架构演进](#17-分库分表与架构演进)

**第三部分 运维**
18. [安装与核心参数配置](#18-安装与核心参数配置)
19. [用户、权限与安全](#19-用户权限与安全)
20. [日志体系](#20-日志体系)
21. [备份与恢复](#21-备份与恢复)
22. [监控与日常巡检](#22-监控与日常巡检)
23. [性能诊断与优化](#23-性能诊断与优化)
24. [常见故障处理](#24-常见故障处理)
25. [容量规划与变更管理](#25-容量规划与变更管理)

**附录**
- [A. 常用命令速查](#附录-a常用命令速查)
- [B. 高频面试题](#附录-b高频面试题)
- [C. 练习与资源](#附录-c练习与资源)

---

# 第一部分 基础

## 1. 学习路线与环境准备

### 1.1 版本怎么选

| 版本 | 状态 | 建议 |
|---|---|---|
| 5.7 | 2023-10 已 EOL | 只维护存量系统，新项目不要用 |
| 8.0 | 主流 LTS（8.0.3x+） | **首选**，生态、工具、文档最全 |
| 8.4 LTS | 新一代 LTS | 新项目可评估，注意部分参数/插件有变化 |

选择 8.0 的理由：窗口函数、CTE、降序索引、函数索引、隐藏索引、原子 DDL、克隆插件、JSON 增强、`utf8mb4_0900_ai_ci`。

### 1.2 快速起一个实验环境

```bash
docker run -d --name mysql8 \
  -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD='Root@123456' \
  -e TZ=Asia/Shanghai \
  -v mysql8-data:/var/lib/mysql \
  mysql:8.0 \
  --character-set-server=utf8mb4 \
  --collation-server=utf8mb4_0900_ai_ci
```

```bash
# 进入容器并连接
docker exec -it mysql8 mysql -uroot -p'Root@123456'

# 或者从宿主机连接
mysql -h127.0.0.1 -P3306 -uroot -p
```

Linux 上二进制安装的核心步骤（了解即可，生产多用包管理或云托管）：

```bash
groupadd mysql && useradd -r -g mysql -s /bin/false mysql
tar -xvf mysql-8.0.xx-linux-glibc2.17-x86_64.tar.xz -C /usr/local/
ln -s /usr/local/mysql-8.0.xx-linux-glibc2.17-x86_64 /usr/local/mysql
/usr/local/mysql/bin/mysqld --initialize --user=mysql --datadir=/data/mysql
/usr/local/mysql/bin/mysqld_safe --defaults-file=/etc/my.cnf &
```

> 初始化时 `--initialize` 会在 error log 里生成一个临时 root 密码，`--initialize-insecure` 则生成空密码（仅限本地实验）。

### 1.3 学习路线

| 阶段 | 内容 | 达标标准 |
|---|---|---|
| 入门（1 周） | 数据类型、DDL、DML、单表查询 | 能独立建库建表并写出增删改查 |
| 进阶（2 周） | 多表连接、子查询、函数、事务 | 能写复杂报表 SQL，理解 ACID |
| 原理（3 周） | 存储引擎、索引、锁、MVCC、执行计划 | 看到慢 SQL 能用 EXPLAIN 定位 |
| 运维（持续） | 备份恢复、复制、监控、故障处理 | 能独立完成一次备份恢复演练 |

### 1.4 练习库

```sql
-- 8.0 自带的示例库 sakila（需要单独下载导入）
-- 也可以用下面这个最小业务库贯穿全文
CREATE DATABASE IF NOT EXISTS shop
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE shop;

CREATE TABLE customer (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(50)  NOT NULL,
  phone       CHAR(11)     NOT NULL,
  city        VARCHAR(30)  DEFAULT '北京',
  balance     DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_phone (phone)
) ENGINE=InnoDB;

CREATE TABLE product (
  id       BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  title    VARCHAR(100) NOT NULL,
  price    DECIMAL(10,2) NOT NULL,
  stock    INT NOT NULL DEFAULT 0,
  category VARCHAR(30) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE orders (
  id          BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  customer_id BIGINT UNSIGNED NOT NULL,
  amount      DECIMAL(12,2) NOT NULL,
  status      TINYINT NOT NULL DEFAULT 0 COMMENT '0待支付 1已支付 2已取消',
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_customer (customer_id),
  KEY idx_created (created_at)
) ENGINE=InnoDB;
```

---

## 2. MySQL 架构总览

### 2.1 分层结构

```
┌─────────────────────────────────────────────┐
│ 连接层：连接池 / 认证 / 线程管理 / SSL        │
├─────────────────────────────────────────────┤
│ 服务层：SQL 接口 → 解析器 → 优化器 → 执行器   │
│         （8.0 已移除查询缓存）                │
├─────────────────────────────────────────────┤
│ 引擎层：插件式存储引擎（InnoDB/MyISAM/...）   │
├─────────────────────────────────────────────┤
│ 存储层：redolog / undolog / binlog / 表空间   │
└─────────────────────────────────────────────┘
```

- **连接层**：每个客户端连接对应一个线程（线程池/`thread_cache_size` 复用）。认证基于 `user@host` + 密码插件。
- **服务层**：解析器做词法语法分析，优化器基于**代价模型**选索引与连接顺序，执行器按执行计划调用引擎接口。
- **引擎层**：`SHOW ENGINES` 可见，5.5 之后 InnoDB 是默认引擎。
- **存储层**：所有持久化文件。

### 2.2 一条 SELECT 的完整流程

```sql
SELECT * FROM orders WHERE customer_id = 100 AND status = 1;
```

1. **连接器**：TCP 握手 → 认证 → 读取权限（此后权限变更对已建立连接不生效，除非重连）。
2. **解析器**：`SELECT` 是关键字、表名合法、字段存在 → 生成语法树。
3. **优化器**：决定用 `idx_customer` 还是全表、是否索引下推、连接顺序。
4. **执行器**：先查权限，再逐行调用引擎接口 `index_lookup` / `read_row`。
5. **引擎**：先查 Buffer Pool，命中直接返回；未命中从磁盘读页（16KB）放入 Buffer Pool。

### 2.3 一条 UPDATE 的完整流程

```sql
UPDATE customer SET balance = balance - 100 WHERE id = 1;
```

1. 定位行（走索引，加行锁 X 锁）。
2. 写 **undo log**（记录旧值，用于回滚和 MVCC）。
3. 在 Buffer Pool 中修改数据页，同时写 **redo log** 到 Log Buffer。
4. 事务提交时按 **两阶段提交**：redo 写盘标记 prepare → 写 **binlog** → redo 标记 commit。
5. 数据页是**脏页**，由后台 page cleaner 异步刷盘（`innodb_flush_log_at_trx_commit` 只保证 redo，不保证数据页）。

### 2.4 关键内存结构

| 结构 | 作用 | 相关参数 |
|---|---|---|
| Buffer Pool | 缓存数据页与索引页，最核心 | `innodb_buffer_pool_size` |
| Log Buffer | 缓存 redo log | `innodb_log_buffer_size` |
| Change Buffer | 缓存二级索引的写操作，减少随机读 | `innodb_change_buffering` |
| Adaptive Hash Index | 为热点页自动建哈希索引 | `innodb_adaptive_hash_index` |
| 临时表内存 | 排序、临时结果 | `tmp_table_size`、`max_heap_table_size` |
| 连接缓冲区 | 每连接私有 | `sort_buffer_size`、`join_buffer_size` |

---

## 3. 数据类型与选型

### 3.1 数值类型

| 类型 | 字节 | 范围（有符号） | 场景 |
|---|---|---|---|
| TINYINT | 1 | -128 ~ 127 | 状态位、布尔 |
| SMALLINT | 2 | -32768 ~ 32767 | 小计数 |
| MEDIUMINT | 3 | -8388608 ~ 8388607 | 较少用 |
| INT | 4 | -21 亿 ~ 21 亿 | 常规 ID、计数 |
| BIGINT | 8 | 极大 | 雪花 ID、金额（分） |
| DECIMAL(M,D) | 变长 | 精确 | **金额必用** |
| FLOAT/DOUBLE | 4/8 | 近似 | 科学计算，禁止存金额 |

```sql
-- 金额统一用 DECIMAL，或用 BIGINT 存"分"
price DECIMAL(10,2)      -- 最大 99,999,999.99
amount BIGINT            -- 单位为分
```

> **坑 1**：`INT(11)` 里的 11 是**显示宽度**，与取值范围无关，8.0.17 起已废弃。
> **坑 2**：`FLOAT` 累加会出现 `0.30000000000000004`，金额场景绝不能用。
> **坑 3**：`UNSIGNED` 与非 UNSIGNED 比较/相减可能溢出报错（8.0 严格模式）。

### 3.2 字符串类型

| 类型 | 特点 | 场景 |
|---|---|---|
| CHAR(N) | 定长，不足补空格，最多 255 字符 | 手机号、身份证、MD5 |
| VARCHAR(N) | 变长，1~2 字节长度前缀 | 绝大多数文本 |
| TEXT | 不开行内存储，最多 64KB | 长文本、富文本 |
| BLOB | 二进制 | 图片（不推荐入库） |
| ENUM | 枚举，内部存整数 | 固定少量取值 |
| SET | 位图集合 | 多选标签 |

```sql
name    VARCHAR(50)  NOT NULL
phone   CHAR(11)     NOT NULL      -- 定长，省 1 字节长度前缀
content TEXT
```

> **坑**：`VARCHAR(255)` 在 `utf8mb4` 下最多占 1020 字节，索引前缀长度限制 3072 字节（InnoDB DYNAMIC）。
> **坑**：`utf8` 是 `utf8mb3` 的别名，最多 3 字节，**存不了 emoji**，新库一律 `utf8mb4`。

### 3.3 时间类型

| 类型 | 字节 | 范围 | 时区 | 场景 |
|---|---|---|---|---|
| DATE | 3 | 1000-01-01 ~ 9999-12-31 | 无 | 生日、日期 |
| TIME | 3 | -838:59:59 ~ 838:59:59 | 无 | 时长 |
| DATETIME | 5~8 | 1000 ~ 9999 | 无 | **业务时间首选** |
| TIMESTAMP | 4 | 1970-01-01 ~ **2038-01-19** | 有，存 UTC | 创建/更新时间 |
| YEAR | 1 | 1901 ~ 2155 | 无 | 年份 |

```sql
created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
```

> **坑**：`TIMESTAMP` 有 2038 年问题，且会随 `time_zone` 转换；跨时区业务建议统一存 UTC 的 `DATETIME`，由应用层转换。
> **坑**：`DATETIME` 5.6 起支持小数秒 `DATETIME(3)`，精度越高占用越大。

### 3.4 其他类型

- **JSON**（5.7+）：存储校验 + `->` / `->>` 提取，适合稀疏、易变的扩展字段；不适合频繁作为查询条件。
- **空间类型**：`GEOMETRY`、`POINT`，配合 `ST_*` 函数与 `SPATIAL` 索引，做 LBS。
- **位类型**：`BIT(1)`，等价于布尔，但很多驱动映射麻烦，建议用 `TINYINT(1)`。

### 3.5 选型原则

1. **够用就好**：能 `TINYINT` 不用 `INT`，能 `INT` 不用 `BIGINT`（索引更小、缓存更多）。
2. **精确优先**：金额 `DECIMAL`，ID 用整型而非字符串。
3. **避免 NULL 泛滥**：`NOT NULL DEFAULT` 更利于索引与统计，`NULL` 参与运算结果仍是 `NULL`。
4. **字符集统一**：库、表、连接、客户端全部 `utf8mb4`，避免隐式转换导致索引失效。
5. **单行不要太大**：行溢出会走额外页，宽表拆冷热字段。

---

## 4. DDL 与约束

### 4.1 库操作

```sql
CREATE DATABASE shop DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
SHOW DATABASES;
USE shop;
ALTER DATABASE shop CHARACTER SET utf8mb4;
DROP DATABASE IF EXISTS shop;
```

### 4.2 表操作

```sql
CREATE TABLE t_user (
  id         BIGINT UNSIGNED AUTO_INCREMENT COMMENT '主键',
  name       VARCHAR(50) NOT NULL COMMENT '姓名',
  email      VARCHAR(100) DEFAULT NULL,
  age        TINYINT UNSIGNED DEFAULT 0,
  status     TINYINT NOT NULL DEFAULT 1 COMMENT '1正常 0禁用',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_email (email),
  KEY idx_name_age (name, age)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='用户表';
```

常见变更：

```sql
ALTER TABLE t_user ADD COLUMN city VARCHAR(30) NOT NULL DEFAULT '' AFTER age;
ALTER TABLE t_user MODIFY COLUMN name VARCHAR(64) NOT NULL;
ALTER TABLE t_user CHANGE COLUMN city city_name VARCHAR(30) NOT NULL DEFAULT '';
ALTER TABLE t_user ADD INDEX idx_city (city_name);
ALTER TABLE t_user DROP INDEX idx_city;
ALTER TABLE t_user RENAME TO t_user_v2;
TRUNCATE TABLE t_user;      -- 清空并重置自增，不可回滚
DROP TABLE IF EXISTS t_user;
```

> `TRUNCATE` 是 DDL（隐式提交、不可回滚、重置自增、不写行级 binlog），`DELETE FROM t` 是 DML（可回滚、逐行、可带 WHERE）。

### 4.3 六大约束

| 约束 | 关键字 | 作用 | 说明 |
|---|---|---|---|
| 主键 | `PRIMARY KEY` | 唯一 + 非空，每表一个 | InnoDB 用它组织聚簇索引 |
| 唯一 | `UNIQUE` | 值唯一，允许多个 NULL | 可多列组合 |
| 非空 | `NOT NULL` | 禁止 NULL | 尽量都加 |
| 默认值 | `DEFAULT` | 缺省值 | 8.0 起 `DEFAULT (表达式)` 支持函数 |
| 检查 | `CHECK` | 值域校验 | **8.0.16 起真正生效**，5.7 只解析不执行 |
| 外键 | `FOREIGN KEY` | 引用完整性 | 互联网场景常由应用保证，少用 |

```sql
CREATE TABLE account (
  id      BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  type    TINYINT NOT NULL,
  amount  DECIMAL(12,2) NOT NULL,
  CONSTRAINT ck_amount CHECK (amount >= 0),
  CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES t_user(id)
    ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB;
```

外键动作：`CASCADE`（级联）、`SET NULL`（置空，列须可空）、`RESTRICT` / `NO ACTION`（拒绝）、`SET DEFAULT`（InnoDB 不支持）。

> **外键的代价**：每次写入都要检查父表（加共享锁），高并发下容易锁冲突；分库分表后无法使用。所以互联网公司通常在应用层做校验，DDL 里不加外键。

### 4.4 自增与在线 DDL

```sql
SHOW VARIABLES LIKE 'innodb_autoinc_lock_mode';  -- 8.0 默认 2（交叉模式，并发最好）
```

- 自增**不保证连续**：回滚、批量插入预分配、`INSERT ... ON DUPLICATE KEY UPDATE` 都会造成空洞。
- 自增值持久化在 8.0 的 redo log 中，重启不会回退（5.7 会）。

在线 DDL（8.0）：

```sql
ALTER TABLE orders ADD COLUMN remark VARCHAR(200) DEFAULT NULL,
  ALGORITHM=INPLACE, LOCK=NONE;
```

| 操作 | 是否 INPLACE | 是否允许并发 DML |
|---|---|---|
| 加/删二级索引 | 是 | 是 |
| 加列（8.0.12+ INSTANT） | 是 | 是 |
| 改列类型（部分） | 是 | 视情况 |
| 修改主键 / 换引擎 | 否（COPY） | 否 |
| 加全文索引 | 是（重建） | 否 |

> 大表加索引在 5.7 会锁表较久，8.0 虽支持 Online，但 `ALGORITHM=INPLACE` 仍需扫描全表。千万级大表建议用 `pt-online-schema-change` 或 `gh-ost`。

---

## 5. DML：增删改

### 5.1 INSERT

```sql
INSERT INTO product (title, price, stock, category)
VALUES ('机械键盘', 399.00, 100, '数码');

-- 批量插入：一条 SQL 多行，性能远高于多条单行
INSERT INTO product (title, price, stock, category) VALUES
  ('鼠标', 99.00, 200, '数码'),
  ('显示器', 1299.00, 50, '数码'),
  ('水杯', 29.90, 500, '家居');

-- 冲突时更新（依赖唯一索引）
INSERT INTO product (id, title, price, stock, category)
VALUES (1, '机械键盘', 359.00, 80, '数码')
ON DUPLICATE KEY UPDATE price = VALUES(price), stock = VALUES(stock);

-- 冲突时忽略
INSERT IGNORE INTO product (title, price, stock, category)
VALUES ('机械键盘', 399.00, 100, '数码');

-- 查询结果插入
INSERT INTO product_backup SELECT * FROM product WHERE category = '数码';
```

> 8.0.20 起 `VALUES()` 函数被标记弃用，推荐用别名写法：
> ```sql
> INSERT INTO product (id, title, price) VALUES (1,'键盘',359)
> AS new ON DUPLICATE KEY UPDATE price = new.price;
> ```

### 5.2 UPDATE

```sql
UPDATE product SET stock = stock - 1 WHERE id = 1;

-- 多表更新
UPDATE orders o
JOIN customer c ON o.customer_id = c.id
SET o.status = 2
WHERE c.city = '北京' AND o.status = 0;

-- 安全更新：生产上务必带 WHERE 且先 SELECT 验证
SET SQL_SAFE_UPDATES = 1;   -- 禁止无 WHERE 的 UPDATE/DELETE
```

### 5.3 DELETE

```sql
DELETE FROM orders WHERE id = 100;

-- 删除重复数据只保留最小 id
DELETE o1 FROM orders o1
JOIN orders o2
  ON o1.customer_id = o2.customer_id AND o1.id > o2.id;

-- 大批量删除分批做，避免大事务与锁表
DELETE FROM log WHERE created_at < '2024-01-01' LIMIT 1000;
```

> **物理删除 vs 逻辑删除**：核心业务建议 `is_deleted` 逻辑删除，配合视图/查询条件过滤；日志类表用分区 + `DROP PARTITION` 快速清理。

### 5.4 REPLACE

```sql
REPLACE INTO product (id, title, price, stock, category)
VALUES (1, '机械键盘', 399.00, 100, '数码');
```

`REPLACE` = 先删除冲突行再插入，**会丢失未指定的列并触发 DELETE 触发器**，慎用。推荐 `ON DUPLICATE KEY UPDATE`。

---

## 6. 查询（DQL）

### 6.1 SELECT 逻辑执行顺序

```
FROM/JOIN → ON → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY → LIMIT
```

理解顺序能解释很多现象：`WHERE` 里不能用 `SELECT` 的别名（`ORDER BY` 可以）、`HAVING` 才能过滤聚合结果。

### 6.2 单表查询

```sql
SELECT id, title, price, price * 0.8 AS discount_price
FROM product
WHERE category = '数码' AND price BETWEEN 100 AND 2000
  AND title LIKE '机%'
ORDER BY price DESC, id ASC
LIMIT 10 OFFSET 20;       -- 等价 LIMIT 20, 10
```

`LIKE` 通配符：`%` 任意多字符，`_` 单字符；**前导 `%` 会导致索引失效**。

### 6.3 聚合与分组

```sql
SELECT category,
       COUNT(*)              AS cnt,
       SUM(stock)            AS total_stock,
       AVG(price)            AS avg_price,
       MAX(price)            AS max_price
FROM product
GROUP BY category
HAVING cnt >= 2
ORDER BY total_stock DESC;

-- GROUP_CONCAT 把组内值拼成字符串
SELECT customer_id, GROUP_CONCAT(id ORDER BY id DESC SEPARATOR ',') AS order_ids
FROM orders GROUP BY customer_id;

-- WITH ROLLUP 生成小计/总计行
SELECT category, COUNT(*) FROM product GROUP BY category WITH ROLLUP;
```

> `COUNT(*)` 与 `COUNT(1)` 在 InnoDB 中性能一致（都会选最小的二级索引扫描）；`COUNT(col)` 会跳过 `NULL`。

### 6.4 多表连接

```sql
-- 内连接：只保留双方匹配的行
SELECT o.id, c.name, o.amount
FROM orders o
JOIN customer c ON o.customer_id = c.id;

-- 左连接：左表全保留，右表无匹配为 NULL
SELECT c.id, c.name, COUNT(o.id) AS order_cnt
FROM customer c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name;

-- 自连接：查同一城市且余额更高的用户
SELECT a.name, b.name
FROM customer a
JOIN customer b ON a.city = b.city AND a.balance < b.balance;

-- 全外连接（MySQL 不直接支持，用 UNION 模拟）
SELECT ... FROM a LEFT JOIN b ON ...
UNION
SELECT ... FROM a RIGHT JOIN b ON ...;
```

**驱动表选择**：小表驱动大表，被驱动表的连接列必须有索引。

### 6.5 子查询

```sql
-- 标量子查询
SELECT title, price,
       (SELECT AVG(price) FROM product) AS avg_all
FROM product;

-- 列子查询 IN / NOT IN
SELECT * FROM customer
WHERE id IN (SELECT customer_id FROM orders WHERE amount > 1000);

-- EXISTS：相关子查询，通常比 IN 更适合大表
SELECT * FROM customer c
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);

-- 派生表（FROM 子查询）
SELECT t.category, t.cnt
FROM (SELECT category, COUNT(*) cnt FROM product GROUP BY category) t
WHERE t.cnt > 1;
```

> `NOT IN` 遇到子查询结果含 `NULL` 会整体返回空集，**优先改写为 `NOT EXISTS` 或 `LEFT JOIN ... IS NULL`**。

### 6.6 集合运算

```sql
SELECT id FROM orders WHERE status = 1
UNION            -- 去重
SELECT id FROM orders WHERE amount > 500;

SELECT id FROM orders WHERE status = 1
UNION ALL        -- 不去重，性能更好
SELECT id FROM orders WHERE amount > 500;
```

### 6.7 窗口函数（8.0+）

```sql
-- 每个品类价格排名
SELECT title, category, price,
       ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC) AS rn,
       RANK()       OVER (PARTITION BY category ORDER BY price DESC) AS rk,
       DENSE_RANK() OVER (PARTITION BY category ORDER BY price DESC) AS drk
FROM product;

-- 每个用户最近一单
SELECT * FROM (
  SELECT o.*,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at DESC) AS rn
  FROM orders o
) t WHERE rn = 1;

-- 环比：与上一行比较
SELECT id, amount,
       LAG(amount) OVER (ORDER BY id) AS prev_amount,
       amount - LAG(amount) OVER (ORDER BY id) AS diff
FROM orders;

-- 累计求和、移动平均
SELECT id, amount,
       SUM(amount) OVER (ORDER BY id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
       AVG(amount) OVER (ORDER BY id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)          AS ma3
FROM orders;
```

常用函数：`ROW_NUMBER`/`RANK`/`DENSE_RANK`、`LAG`/`LEAD`、`FIRST_VALUE`/`LAST_VALUE`、`NTILE`，以及 `SUM/AVG/COUNT/MAX/MIN ... OVER(...)`。

### 6.8 CTE（8.0+）

```sql
-- 普通 CTE：让复杂 SQL 可读
WITH paid AS (
  SELECT customer_id, SUM(amount) AS total
  FROM orders WHERE status = 1 GROUP BY customer_id
)
SELECT c.name, p.total
FROM customer c JOIN paid p ON p.customer_id = c.id
WHERE p.total > 1000;

-- 递归 CTE：组织树 / 生成序列
WITH RECURSIVE org AS (
  SELECT id, name, parent_id, 1 AS lvl FROM dept WHERE parent_id IS NULL
  UNION ALL
  SELECT d.id, d.name, d.parent_id, o.lvl + 1
  FROM dept d JOIN org o ON d.parent_id = o.id
)
SELECT * FROM org ORDER BY lvl, id;
```

`cte_max_recursion_depth` 默认 1000，防止死循环。

### 6.9 常见业务查询模式

```sql
-- 1) TopN：分组取前 N（窗口函数最清晰）
SELECT * FROM (
  SELECT p.*, ROW_NUMBER() OVER (PARTITION BY category ORDER BY price DESC) rn
  FROM product p
) t WHERE rn <= 3;

-- 2) 行转列
SELECT customer_id,
       SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS unpaid,
       SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS paid,
       SUM(CASE WHEN status = 2 THEN 1 ELSE 0 END) AS canceled
FROM orders GROUP BY customer_id;

-- 3) 深分页优化：延迟关联
SELECT o.* FROM orders o
JOIN (SELECT id FROM orders ORDER BY id LIMIT 1000000, 20) t ON o.id = t.id;

-- 4) 游标分页（推荐，避免 OFFSET 越翻越慢）
SELECT * FROM orders WHERE id > 1000000 ORDER BY id LIMIT 20;

-- 5) 统计连续登录天数（间隙与岛屿）
SELECT user_id, MIN(dt) AS start_day, MAX(dt) AS end_day, COUNT(*) AS days
FROM (
  SELECT user_id, dt,
         DATE_SUB(dt, INTERVAL ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY dt) DAY) AS grp
  FROM login_log
) t GROUP BY user_id, grp;
```

---

## 7. 内置函数

### 7.1 字符串

```sql
SELECT CONCAT('a','b','c');                    -- abc
SELECT CONCAT_WS('-', '2024', '01', '01');     -- 2024-01-01，自动忽略 NULL
SELECT LENGTH('张三');                          -- 6（字节）
SELECT CHAR_LENGTH('张三');                     -- 2（字符）
SELECT SUBSTRING('abcdef', 2, 3);              -- bcd
SELECT SUBSTRING_INDEX('a.b.c', '.', 2);       -- a.b
SELECT LEFT('abcdef',3), RIGHT('abcdef',3);    -- abc / def
SELECT REPLACE('a-b-c', '-', '_');             -- a_b_c
SELECT LOCATE('cd', 'abcdef');                 -- 3
SELECT UPPER('ab'), LOWER('AB');               -- AB / ab
SELECT TRIM('  x  '), LTRIM('  x'), RTRIM('x  ');
SELECT LPAD('7', 3, '0');                      -- 007
SELECT REVERSE('abc');                         -- cba
SELECT REPEAT('ab', 3);                        -- ababab
SELECT FIELD('b','a','b','c');                 -- 2
```

### 7.2 数值

```sql
SELECT ROUND(3.14159, 2);      -- 3.14（四舍五入）
SELECT TRUNCATE(3.14159, 2);   -- 3.14（截断）
SELECT CEIL(3.1), FLOOR(3.9);  -- 4 / 3
SELECT ABS(-5), MOD(10, 3);    -- 5 / 1
SELECT POW(2, 10), SQRT(16);   -- 1024 / 4
SELECT RAND();                 -- [0,1) 随机数
```

### 7.3 日期时间

```sql
SELECT NOW(), CURDATE(), CURTIME();                 -- 2024-05-01 10:00:00 / 2024-05-01 / 10:00:00
SELECT UNIX_TIMESTAMP(), FROM_UNIXTIME(1714500000);
SELECT DATE_FORMAT(NOW(), '%Y-%m-%d %H:%i:%s');
SELECT STR_TO_DATE('2024-05-01', '%Y-%m-%d');
SELECT DATE_ADD(NOW(), INTERVAL 1 DAY);
SELECT DATE_SUB(NOW(), INTERVAL 7 DAY);
SELECT DATEDIFF('2024-05-10', '2024-05-01');        -- 9
SELECT TIMESTAMPDIFF(HOUR, '2024-05-01 00:00:00', '2024-05-01 10:30:00');  -- 10
SELECT YEAR(NOW()), MONTH(NOW()), DAY(NOW()), DAYOFWEEK(NOW());
SELECT LAST_DAY(NOW());                             -- 当月最后一天
SELECT WEEK(NOW()), QUARTER(NOW());
```

> 时间函数放在 **WHERE 的列上**会导致索引失效：
> ```sql
> -- ❌ 走不了 idx_created
> WHERE DATE(created_at) = '2024-05-01'
> -- ✅ 范围查询
> WHERE created_at >= '2024-05-01' AND created_at < '2024-05-02'
> ```

### 7.4 流程控制

```sql
SELECT IF(1 > 0, 'yes', 'no');
SELECT IFNULL(NULL, 'default');       -- default
SELECT NULLIF(1, 1);                  -- NULL
SELECT COALESCE(NULL, NULL, 'x');     -- x
SELECT CASE
         WHEN price > 1000 THEN '高'
         WHEN price > 100  THEN '中'
         ELSE '低'
       END AS level
FROM product;
```

### 7.5 聚合与窗口

```sql
COUNT(*), COUNT(col), SUM(), AVG(), MAX(), MIN()
GROUP_CONCAT(expr ORDER BY ... SEPARATOR ',')
JSON_ARRAYAGG(), JSON_OBJECTAGG()          -- 8.0
STDDEV(), VARIANCE()
```

### 7.6 JSON（8.0）

```sql
SELECT '{"a":1,"b":{"c":2}}' -> '$.b.c';       -- 2（JSON 类型）
SELECT '{"a":1,"b":{"c":2}}' ->> '$.b.c';      -- 2（文本）

SELECT JSON_EXTRACT(profile, '$.city') FROM t_user;
SELECT JSON_UNQUOTE(JSON_EXTRACT(profile, '$.city')) FROM t_user;
SELECT JSON_SET('{"a":1}', '$.b', 2);
SELECT JSON_INSERT('{"a":1}', '$.a', 2);        -- 已存在不覆盖
SELECT JSON_REPLACE('{"a":1}', '$.a', 2);       -- 不存在不插入
SELECT JSON_REMOVE('{"a":1,"b":2}', '$.a');
SELECT JSON_CONTAINS('[1,2,3]', '2');
SELECT JSON_LENGTH('[1,2,3]');                  -- 3
SELECT JSON_VALID('{"a":1}');                   -- 1

-- 多值索引（8.0.17+），可对 JSON 数组建索引
ALTER TABLE t_user ADD INDEX idx_tag ((CAST(profile->'$.tags' AS UNSIGNED ARRAY)));
```

### 7.7 类型转换与加密

```sql
SELECT CAST('123' AS UNSIGNED);
SELECT CONVERT('123', SIGNED);
SELECT MD5('abc'), SHA2('abc', 256);
SELECT UUID(), UUID_SHORT();
-- 密码不要用 MD5 裸存，用 bcrypt/argon2 在应用层算，或用 SHA2 + 盐
```

---

## 8. 事务

### 8.1 ACID

| 特性 | 含义 | InnoDB 靠什么实现 |
|---|---|---|
| 原子性 Atomicity | 要么全做要么全不做 | undo log |
| 一致性 Consistency | 约束与业务规则不被破坏 | 由 A + I + D 共同保证 |
| 隔离性 Isolation | 并发事务互不干扰 | 锁 + MVCC |
| 持久性 Durability | 提交后不丢失 | redo log + 刷盘 |

### 8.2 并发问题

| 问题 | 描述 | 例子 |
|---|---|---|
| 脏读 | 读到未提交的数据 | A 改余额未提交，B 读到新值 |
| 不可重复读 | 同一事务内两次读结果不同 | B 两次读余额，A 中间提交了修改 |
| 幻读 | 同一事务内两次范围查询行数不同 | B 查 `age>20` 有 3 行，A 插入一行后再查变 4 行 |
| 丢失更新 | 两个事务同时改，后者覆盖前者 | 库存 100，两人各扣 1，最后变 99 |

### 8.3 隔离级别

| 级别 | 脏读 | 不可重复读 | 幻读 | 说明 |
|---|---|---|---|---|
| READ UNCOMMITTED | ✅ 会 | ✅ 会 | ✅ 会 | 几乎不用 |
| READ COMMITTED | ❌ | ✅ 会 | ✅ 会 | 每次快照读生成新 ReadView |
| **REPEATABLE READ** | ❌ | ❌ | ❌（快照读）| **默认**，首次快照读生成 ReadView |
| SERIALIZABLE | ❌ | ❌ | ❌ | 读也加锁，并发极差 |

```sql
SELECT @@transaction_isolation;                    -- 8.0 变量名（5.7 为 tx_isolation）
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
SET GLOBAL  TRANSACTION ISOLATION LEVEL REPEATABLE READ;
```

> MySQL 的 RR 通过 **next-key lock** 在"当前读"下也解决了幻读，这是它与标准 RR 的差异，也是很多面试题的考点。

### 8.4 显式事务

```sql
START TRANSACTION;     -- 或 BEGIN
UPDATE customer SET balance = balance - 100 WHERE id = 1;
UPDATE customer SET balance = balance + 100 WHERE id = 2;
COMMIT;

-- 回滚
START TRANSACTION;
DELETE FROM orders WHERE id = 1;
ROLLBACK;

-- 保存点
START TRANSACTION;
INSERT INTO orders (customer_id, amount) VALUES (1, 100);
SAVEPOINT sp1;
INSERT INTO orders (customer_id, amount) VALUES (2, 200);
ROLLBACK TO sp1;       -- 只回滚 sp1 之后的
COMMIT;                -- 第一条仍在
```

### 8.5 隐式提交

以下语句会**自动提交当前事务**：`DDL`（CREATE/ALTER/DROP/TRUNCATE）、`LOCK TABLES`、`SET autocommit=1`、`GRANT`、`START TRANSACTION` 前未提交等。

```sql
SET autocommit = 0;    -- 关闭自动提交，记得手动 COMMIT
```

### 8.6 MVCC 原理

InnoDB 每行有隐藏列：

- `DB_TRX_ID`（6 字节）：最后修改该行的事务 ID
- `DB_ROLL_PTR`（7 字节）：指向 undo log 中的旧版本
- `DB_ROW_ID`（6 字节）：无主键时生成

**版本链**：每次修改都把旧值写入 undo log，`roll_ptr` 串成链。**ReadView** 包含：

- `m_ids`：活跃事务 ID 列表
- `min_trx_id`：最小活跃事务 ID
- `max_trx_id`：下一个待分配事务 ID
- `creator_trx_id`：当前事务 ID

可见性判断：`trx_id < min_trx_id` 可见；`trx_id >= max_trx_id` 不可见；在 `m_ids` 中不可见；否则可见。不可见就沿 `roll_ptr` 找上一个版本。

- **RC**：每次快照读都新建 ReadView → 能读到别人已提交的新数据。
- **RR**：只在第一次快照读时建 ReadView，后续复用 → 可重复读。

**快照读 vs 当前读**：

```sql
-- 快照读（普通 SELECT，走 MVCC，不加锁）
SELECT * FROM orders WHERE id = 1;

-- 当前读（读最新已提交版本，加锁）
SELECT * FROM orders WHERE id = 1 FOR UPDATE;        -- 排他锁
SELECT * FROM orders WHERE id = 1 FOR SHARE;         -- 共享锁（5.7 写作 LOCK IN SHARE MODE）
UPDATE orders SET status = 1 WHERE id = 1;           -- 也是当前读
```

### 8.7 两阶段提交与 binlog 一致性

```
redo log prepare  →  写 binlog  →  redo log commit
```

- 若在 prepare 后崩溃、binlog 未写：恢复时回滚该事务。
- 若 binlog 已写、commit 前崩溃：恢复时提交该事务（binlog 完整，从库能同步）。

这保证了**主库数据与 binlog 一致**，是主从一致的基础。相关参数：

```sql
innodb_flush_log_at_trx_commit = 1   -- 每次提交刷 redo，最安全
sync_binlog = 1                      -- 每次提交刷 binlog，最安全
-- 双 1 配置是金融级要求；牺牲性能换安全
```

### 8.8 分布式事务

- **XA**：MySQL 支持 `XA START/END/PREPARE/COMMIT`，两阶段提交，性能差、协调者单点。
- **TCC / Saga / 本地消息表 / 最大努力通知**：互联网主流，最终一致。
- **Seata AT**：基于 undo 表的自动补偿。

### 8.9 事务最佳实践

1. **事务要短**：不要在里面做 RPC、发消息、等用户输入。
2. **按固定顺序访问资源**：减少死锁。
3. **控制锁范围**：`UPDATE ... WHERE id = ?` 走主键，避免全表扫描锁全部行。
4. **避免大事务**：大批量操作拆批（每批 500~1000 行），否则 undo 膨胀、主从延迟、锁等待。
5. **热点行更新**：用 `UPDATE ... SET stock = stock - 1 WHERE id = ? AND stock >= 1` 靠行锁保证，而不是先查后改。
6. **注意隔离级别**：RC 下 binlog 必须为 ROW 格式。

---

# 第二部分 进阶

## 9. 存储引擎

### 9.1 查看引擎

```sql
SHOW ENGINES;
SHOW TABLE STATUS LIKE 'orders'\G      -- 看某表用的引擎
SHOW VARIABLES LIKE 'default_storage_engine';
CREATE TABLE t (id INT) ENGINE=MyISAM;
ALTER TABLE t ENGINE=InnoDB;           -- 换引擎（COPY，锁表）
```

### 9.2 InnoDB（默认，必选）

**核心特性**：事务、行级锁、MVCC、外键、崩溃恢复、聚簇索引、Buffer Pool。

**磁盘结构**：

| 文件 | 说明 |
|---|---|
| `ibdata1` | 系统表空间（回滚段、change buffer、系统表） |
| `*.ibd` | 独立表空间，一表一文件（`innodb_file_per_table=1`） |
| `ib_logfile*` / `#innodb_redo` | redo log（8.0.30+ 为 `#innodb_redo` 目录） |
| `undo_001`、`undo_002` | undo 表空间 |
| `mysql.ibd` | 数据字典（8.0 起，不再有 `.frm`） |

**逻辑结构**：表空间 → 段（segment）→ 区（extent，1MB=64 页）→ 页（page，16KB）→ 行。

**关键机制**：

1. **Buffer Pool**：读写都先过内存，`innodb_buffer_pool_size` 建议物理内存的 50%~70%。
2. **Doublewrite Buffer**：脏页先写双写区再写数据文件，防止页断裂（partial page write）。
3. **Change Buffer**：二级索引的写缓存，减少随机 IO；唯一索引不适用。
4. **Adaptive Hash Index**：热点页自动建哈希，加速等值查询。
5. **redo log**：循环写，`innodb_log_file_size`（8.0.30+ 用 `innodb_redo_log_capacity`），保证持久性。
6. **undo log**：保证原子性与 MVCC，purge 线程异步清理。
7. **后台线程**：master thread、IO thread、purge thread、page cleaner thread。

```sql
-- 查看 InnoDB 运行状态（含死锁、锁等待、事务）
SHOW ENGINE INNODB STATUS\G
```

### 9.3 MyISAM

- 表级锁、不支持事务、不支持外键、崩溃后可能表损坏（需 `myisamchk` 修复）。
- 索引与数据分离：`.MYD`（数据）、`.MYI`（索引）、`.frm`（表结构，8.0 已移除）。
- 优点：全表扫描/`COUNT(*)` 略快（有行数缓存），压缩表（`myisampack`）只读场景省空间。
- **新项目不要用**，唯一残留场景是只读历史归档。

### 9.4 其他引擎

| 引擎 | 特性 | 场景 |
|---|---|---|
| MEMORY | 内存表，哈希索引，重启丢数据 | 临时中间结果 |
| ARCHIVE | 高压缩、只支持 INSERT/SELECT | 日志归档 |
| CSV | 数据存 CSV 文本 | 数据交换 |
| BLACKHOLE | 只写不存，复制中继 | 复制过滤、审计 |
| FEDERATED | 访问远端表 | 跨实例查询（少用） |
| NDB | 集群、内存、高可用 | 电信级（社区少用） |

### 9.5 引擎对比

| 维度 | InnoDB | MyISAM | MEMORY |
|---|---|---|---|
| 事务 | ✅ | ❌ | ❌ |
| 锁粒度 | 行锁 | 表锁 | 表锁 |
| 外键 | ✅ | ❌ | ❌ |
| MVCC | ✅ | ❌ | ❌ |
| 崩溃恢复 | ✅ | ❌ | ❌ |
| 全文索引 | ✅（5.6+） | ✅ | ❌ |
| 空间索引 | ✅ | ✅ | ❌ |
| 聚簇索引 | ✅ | ❌ | ❌ |
| 适用 | 绝大多数业务 | 只读归档 | 临时表 |

---

## 10. 索引

### 10.1 为什么是 B+Tree

- **B+Tree**：非叶子只存键，一个 16KB 页能放上千个键，树高通常 3~4 层，3 次 IO 命中千万级数据；叶子节点用双向链表相连，天然支持范围查询与排序。
- **哈希索引**：等值 O(1)，不支持范围与排序；InnoDB 的自适应哈希是自动的，不能手动建。
- **对比**：B 树每个节点都存数据，同样页能放的键少，树更高。

### 10.2 聚簇索引与二级索引

```sql
CREATE TABLE t (
  id   INT PRIMARY KEY,
  name VARCHAR(20),
  age  INT,
  KEY idx_name (name)
);
```

- **聚簇索引（主键索引）**：叶子节点直接存整行数据。所以"主键即数据"，按主键查询最快。
- **二级索引（辅助索引）**：叶子节点存 `索引列 + 主键值`。查非索引列需要**回表**（再走一次聚簇索引）。
- **没有主键时**：选第一个非空唯一索引；都没有则用隐藏的 `DB_ROW_ID`（6 字节），此时无法控制聚簇顺序。

> 因此**主键要短、要递增**：短主键让所有二级索引更小；递增主键让插入顺序写、避免页分裂。

### 10.3 覆盖索引

```sql
-- 需要回表
SELECT id, name, age FROM t WHERE name = 'tom';

-- 覆盖索引：所需列都在索引里，Extra 显示 Using index
SELECT id, name FROM t WHERE name = 'tom';
```

把 `idx_name` 改成 `(name, age)` 后，`SELECT name, age` 也能覆盖。

### 10.4 索引类型

```sql
-- 主键
PRIMARY KEY (id)

-- 唯一索引
UNIQUE KEY uk_phone (phone)

-- 普通索引
KEY idx_city (city)

-- 联合索引（注意列顺序）
KEY idx_city_age (city, age)

-- 前缀索引（长字符串省空间）
KEY idx_title (title(20))

-- 全文索引（中文需 ngram 解析器）
FULLTEXT KEY ft_content (content) WITH PARSER ngram

-- 空间索引（列必须 NOT NULL，且是 GEOMETRY 类型）
SPATIAL KEY sp_loc (loc)

-- 函数索引（8.0.13+）
KEY idx_lower_name ((LOWER(name)))

-- 降序索引（8.0 真正生效）
KEY idx_price_desc (price DESC)

-- 不可见索引（8.0，用于安全删除前的灰度）
ALTER TABLE t ALTER INDEX idx_city INVISIBLE;
ALTER TABLE t ALTER INDEX idx_city VISIBLE;
```

### 10.5 最左前缀原则

联合索引 `(a, b, c)` 相当于建立了 `(a)`、`(a,b)`、`(a,b,c)` 三个索引：

```sql
WHERE a = 1                      -- ✅ 用 a
WHERE a = 1 AND b = 2            -- ✅ 用 a,b
WHERE a = 1 AND b = 2 AND c = 3  -- ✅ 全用
WHERE b = 2                      -- ❌ 用不上（除非索引跳跃扫描）
WHERE a = 1 AND c = 3            -- ⚠️ 只用 a，c 走索引下推过滤
WHERE a > 1 AND b = 2            -- ⚠️ 范围后的列不能用于精确定位
```

> 8.0 引入 **Skip Scan（索引跳跃扫描）**，在 a 的基数很低时，`WHERE b = 2` 也可能用上 `(a,b)` 索引。

### 10.6 索引下推（ICP）

```sql
-- 联合索引 (name, age)，SQL：
SELECT * FROM t WHERE name LIKE '张%' AND age = 20;
```

5.6 之前：先用 `name` 前缀匹配回表，再在 Server 层过滤 `age`。
开启 ICP（`optimizer_switch='index_condition_pushdown=on'`，默认开）后：**在索引上先过滤 `age`**，减少回表次数，`Extra` 显示 `Using index condition`。

### 10.7 索引失效场景

```sql
-- 1) 列上用了函数或运算
WHERE YEAR(created_at) = 2024        -- ❌
WHERE DATE_ADD(created_at, INTERVAL 1 DAY) = '2024-01-02'  -- ❌
WHERE created_at >= '2024-01-01' AND created_at < '2025-01-01'  -- ✅

-- 2) 隐式类型转换
WHERE phone = 13800138000            -- ❌ phone 是 varchar，转成数字比较
WHERE phone = '13800138000'          -- ✅

-- 3) 前导模糊
WHERE name LIKE '%张'                -- ❌
WHERE name LIKE '张%'                -- ✅

-- 4) OR 连接的一方无索引
WHERE city = '北京' OR age = 20      -- ❌（若 age 无索引，整体全表）

-- 5) 不等于与 NOT IN（可能全表）
WHERE status != 1                    -- ⚠️ 看区分度

-- 6) 联合索引不满足最左前缀
WHERE b = 2                          -- ❌（索引 (a,b)）

-- 7) 字符集/排序规则不一致（join 时）
-- 8) 使用了 SELECT * 导致无法覆盖（不是失效，是回表多）
-- 9) 优化器估算全表更快（小表、区分度低）
-- 10) 对 NULL 判断有时可用、有时不可用，取决于统计信息
```

### 10.8 索引设计原则

1. **区分度高的列优先**：`SELECT COUNT(DISTINCT col)/COUNT(*)` 越接近 1 越好；性别这类低区分度列不要单独建索引。
2. **联合索引代替多个单列索引**，列顺序"等值在前、范围在后、排序再后"。
3. **尽量覆盖**：把常用查询的 SELECT 列加入联合索引。
4. **控制数量**：单表索引一般不超过 5~6 个，每个索引都增加写放大与磁盘占用。
5. **前缀索引**：长字符串用 `col(20)`，先验证区分度。
6. **主键用自增 BIGINT**，避免 UUID 乱序插入。
7. **定期清理无用索引**：`sys.schema_unused_indexes`。

### 10.9 EXPLAIN 详解

```sql
EXPLAIN SELECT * FROM orders WHERE customer_id = 1 ORDER BY created_at DESC;
EXPLAIN FORMAT=JSON SELECT ...;          -- 更详细的代价
EXPLAIN ANALYZE SELECT ...;              -- 8.0.18+，真实执行并给出耗时
```

| 列 | 含义 | 关注点 |
|---|---|---|
| `id` | 查询序号 | 越大越先执行，相同则从上到下 |
| `select_type` | 查询类型 | SIMPLE / PRIMARY / SUBQUERY / DERIVED / UNION |
| `table` | 表名 | `<derived2>` 表示派生表 |
| `partitions` | 命中分区 | 分区裁剪是否生效 |
| `type` | 访问类型 | **最重要**，见下 |
| `possible_keys` | 可能用的索引 | 为空说明没索引可用 |
| `key` | 实际用的索引 | 为 NULL 说明全表扫描 |
| `key_len` | 索引使用长度 | 判断联合索引用了几列 |
| `ref` | 与索引比较的列 | const / 列名 |
| `rows` | 预估扫描行数 | 越小越好 |
| `filtered` | 过滤后剩余百分比 | 配合 rows 估算 |
| `Extra` | 额外信息 | Using index / filesort / temporary |

**type 从好到坏**：

```
system > const > eq_ref > ref > fulltext > ref_or_null
> index_merge > unique_subquery > index_subquery
> range > index > ALL
```

- `const`：主键/唯一索引等值，最多一行。
- `eq_ref`：join 时被驱动表用主键/唯一索引。
- `ref`：普通索引等值。
- `range`：索引范围扫描。
- `index`：全索引扫描（比 ALL 好一点，因为索引小）。
- `ALL`：全表扫描，**必须优化**。

**Extra 常见值**：

| 值 | 含义 | 好坏 |
|---|---|---|
| `Using index` | 覆盖索引，不回表 | ✅ 好 |
| `Using index condition` | 索引下推 | ✅ 好 |
| `Using where` | Server 层过滤 | 中性 |
| `Using temporary` | 用了临时表（GROUP BY/UNION/DISTINCT） | ⚠️ 优化 |
| `Using filesort` | 额外排序，未用索引顺序 | ⚠️ 优化 |
| `Using join buffer` | join 无索引，用了连接缓冲 | ❌ 差 |
| `Using MRR` | 多范围读 | ✅ 好 |
| `Impossible WHERE` | 条件恒假 | 中性 |

### 10.10 优化器与统计信息

```sql
ANALYZE TABLE orders;                          -- 更新统计信息
SHOW INDEX FROM orders;                        -- 看 Cardinality
SELECT * FROM mysql.innodb_index_stats WHERE table_name = 'orders';

SET optimizer_trace = 'enabled=on';
SELECT ...;                                     -- 执行目标 SQL
SELECT * FROM information_schema.OPTIMIZER_TRACE\G
SET optimizer_trace = 'enabled=off';

-- 优化器提示（比索引提示更细）
SELECT /*+ INDEX(orders idx_customer) */ * FROM orders WHERE customer_id = 1;
SELECT /*+ NO_INDEX(orders idx_customer) */ * FROM orders WHERE customer_id = 1;
SELECT /*+ JOIN_ORDER(c, o) */ ...;
```

> 统计信息不准（大表频繁增删）会导致选错索引。8.0 支持 `innodb_stats_persistent` 持久化统计与直方图 `ANALYZE TABLE ... UPDATE HISTOGRAM ON col`。

---

## 11. 视图

### 11.1 创建与使用

```sql
CREATE VIEW v_order_detail AS
SELECT o.id, o.amount, o.status, o.created_at,
       c.name AS customer_name, c.city
FROM orders o
JOIN customer c ON c.id = o.customer_id;

SELECT * FROM v_order_detail WHERE city = '北京';

CREATE OR REPLACE VIEW v_paid AS
SELECT * FROM orders WHERE status = 1;

DROP VIEW IF EXISTS v_paid;
SHOW CREATE VIEW v_order_detail\G
```

### 11.2 算法：MERGE vs TEMPTABLE

```sql
CREATE ALGORITHM=MERGE VIEW v1 AS SELECT ...;      -- 把视图定义合并进外层 SQL（可下推谓词，性能好）
CREATE ALGORITHM=TEMPTABLE VIEW v2 AS SELECT ...;  -- 先物化成临时表再查（含聚合/去重时自动用）
CREATE ALGORITHM=UNDEFINED VIEW v3 AS SELECT ...;  -- 让优化器决定（默认）
```

> 视图**不存储数据**，每次查询都展开定义。复杂嵌套视图 + TEMPTABLE 是性能杀手。

### 11.3 可更新视图

满足以下条件才能 `INSERT/UPDATE/DELETE`：

- 一对一映射单表（无 `DISTINCT`、`GROUP BY`、`HAVING`、`UNION`、聚合、子查询在 SELECT 列中）。
- 包含基表所有 `NOT NULL` 且无默认值的列。

```sql
UPDATE v_order_detail SET amount = 100 WHERE id = 1;   -- 多表 join 视图通常不可更新
```

### 11.4 WITH CHECK OPTION

```sql
CREATE VIEW v_paid AS
SELECT * FROM orders WHERE status = 1
WITH CHECK OPTION;      -- 通过视图插入 status=0 会报错
```

- `CASCADED`（默认）：检查所有底层视图条件。
- `LOCAL`：只检查当前视图条件。

### 11.5 视图的定位与坑

**适合**：简化复杂查询、列级权限控制、兼容旧表结构（表拆分后建视图保持接口不变）、屏蔽底层分表。

**坑**：

- 无法建索引，性能取决于底层表。
- 嵌套过深导致优化器无法下推条件。
- 视图定义变更需 `ALTER VIEW`，权限需单独授予。
- 生产上排查慢 SQL 时，视图会把执行计划"藏起来"。

**物化视图**：MySQL 无原生支持，常用方案：
1. 汇总表 + 定时事件刷新（见第 14 章）。
2. 汇总表 + 触发器增量维护。
3. 应用层缓存（Redis）。

---

## 12. 锁

### 12.1 锁的分类

```
按粒度：全局锁 → 表级锁（表锁、MDL、意向锁、AUTO-INC 锁）→ 行级锁
按模式：共享锁 S / 排他锁 X
按思想：悲观锁 / 乐观锁
```

### 12.2 全局锁

```sql
FLUSH TABLES WITH READ LOCK;   -- FTWRL，全库只读
UNLOCK TABLES;
```

用途：全库逻辑备份。**代价**：阻塞所有写，业务停摆。替代方案：`mysqldump --single-transaction`（RR 下一致性快照，不锁表）。

### 12.3 表级锁

```sql
LOCK TABLES orders READ;        -- 共享表锁
LOCK TABLES orders WRITE;       -- 排他表锁
UNLOCK TABLES;
```

**MDL（元数据锁）**：访问表时自动加，无需显式。DML 加 MDL 读锁，DDL 加 MDL 写锁；读写不互斥，读写与写互斥。典型事故：一个长事务持有 MDL 读锁，后续 DDL 排队，把后面的所有查询全堵死。

```sql
SHOW PROCESSLIST;                       -- 看到 Waiting for table metadata lock
SELECT * FROM performance_schema.metadata_locks;
```

**意向锁**：表级，`IS`/`IX`，表示"表中有行要被加锁"，用于快速判断表锁能否加。由 InnoDB 自动加。

**AUTO-INC 锁**：自增列分配用，`innodb_autoinc_lock_mode`：

| 模式 | 含义 | 一致性 |
|---|---|---|
| 0 | 传统，语句级表锁 | 自增连续 |
| 1 | 连续（默认旧版） | 批量插入连续 |
| 2 | 交叉（8.0 默认） | 并发最好，自增可能不连续，需 ROW binlog |

### 12.4 行级锁（InnoDB）

| 锁 | 作用范围 | 触发 |
|---|---|---|
| 记录锁 Record Lock | 单条索引记录 | 唯一索引等值命中 |
| 间隙锁 Gap Lock | 索引记录之间的间隙 | RR 下防止插入 |
| 临键锁 Next-Key Lock | 记录 + 前面的间隙 | RR 下范围查询默认 |
| 插入意向锁 Insert Intention | 插入位置的间隙 | INSERT 时，与 Gap Lock 冲突 |
| 谓词锁 Predicate Lock | 空间索引/全文索引 | 特殊场景 |

> **行锁加在索引上**，不是加在行上。如果 WHERE 条件没有索引，InnoDB 会扫描全表并锁住所有扫描到的记录（实际退化为表锁效果）。

### 12.5 加锁规则（RR 隔离级别）

以 `CREATE TABLE t (id INT PRIMARY KEY, c INT, KEY idx_c (c))` 为例，数据 `(5,5),(10,10),(15,15),(20,20),(25,25)`：

1. **唯一索引等值命中** → 记录锁，只锁这一行。
   `WHERE id = 10 FOR UPDATE` → 锁 id=10。
2. **唯一索引等值未命中** → 间隙锁。
   `WHERE id = 12 FOR UPDATE` → 锁 (10,15) 间隙。
3. **非唯一索引等值** → next-key lock + 间隙锁（因为可能有多行）。
   `WHERE c = 10 FOR UPDATE` → 锁 (5,10] 和 (10,15)。
4. **范围查询** → next-key lock，扫描到哪锁到哪。
   `WHERE id >= 10 AND id < 15 FOR UPDATE` → 锁 (5,10]、(10,15)。
5. **无索引** → 全表扫描，所有记录加 next-key lock，等效锁表。

```sql
-- 查看当前锁与等待
SELECT * FROM performance_schema.data_locks;
SELECT * FROM performance_schema.data_lock_waits;
SELECT * FROM sys.innodb_lock_waits\G
```

### 12.6 死锁

**成因**：两个事务各自持有对方需要的锁，循环等待。

```sql
-- 事务 A
START TRANSACTION;
UPDATE t SET c = 1 WHERE id = 1;   -- 持有 1
UPDATE t SET c = 1 WHERE id = 2;   -- 等 2

-- 事务 B
START TRANSACTION;
UPDATE t SET c = 2 WHERE id = 2;   -- 持有 2
UPDATE t SET c = 2 WHERE id = 1;   -- 等 1 → 死锁
```

InnoDB 默认开启 `innodb_deadlock_detect`，发现死锁立即回滚代价小的事务并报 `ERROR 1213 (40001): Deadlock found when trying to get lock`。

```sql
SHOW ENGINE INNODB STATUS\G          -- 查 LATEST DETECTED DEADLOCK 段
SET GLOBAL innodb_print_all_deadlocks = ON;   -- 全部死锁写入 error log
```

**避免死锁**：

1. 按**固定顺序**访问多行/多表。
2. 事务尽量短小。
3. 更新走主键或唯一索引，避免范围锁。
4. 大批量更新拆批，批间释放锁。
5. 降级到 RC 可以减少间隙锁（但业务语义要确认）。
6. 高并发下 `innodb_deadlock_detect=ON` 有 CPU 开销，可考虑关掉依赖超时，但一般不建议。

等待超时：`innodb_lock_wait_timeout` 默认 50 秒。

### 12.7 乐观锁与悲观锁

```sql
-- 悲观锁：先锁再改
START TRANSACTION;
SELECT stock FROM product WHERE id = 1 FOR UPDATE;
UPDATE product SET stock = stock - 1 WHERE id = 1;
COMMIT;

-- 乐观锁：版本号或 CAS
UPDATE product SET stock = stock - 1, version = version + 1
WHERE id = 1 AND stock >= 1 AND version = 10;   -- 影响行数 0 表示冲突，重试

-- 无版本号的 CAS 也常用（库存够就扣）
UPDATE product SET stock = stock - 1 WHERE id = 1 AND stock >= 1;
```

> 高并发扣库存优先用 `UPDATE ... WHERE stock >= 1`（单语句原子），比 `SELECT ... FOR UPDATE` 再计算吞吐更高。

**分布式锁**：多实例场景下数据库行锁不够用，常用 Redis `SET NX EX`、ZooKeeper、或数据库唯一键兜底。

---

## 13. 触发器

### 13.1 语法

```sql
DELIMITER $$

CREATE TRIGGER trg_orders_after_insert
AFTER INSERT ON orders
FOR EACH ROW
BEGIN
  UPDATE customer
  SET balance = balance - NEW.amount
  WHERE id = NEW.customer_id;
END$$

CREATE TRIGGER trg_orders_before_update
BEFORE UPDATE ON orders
FOR EACH ROW
BEGIN
  IF NEW.status = 1 AND OLD.status = 0 THEN
    INSERT INTO order_log (order_id, action, created_at)
    VALUES (NEW.id, 'PAID', NOW());
  END IF;
END$$

DELIMITER ;
```

### 13.2 六种触发器

| 时机 | 事件 | NEW | OLD |
|---|---|---|---|
| BEFORE | INSERT | 可改 | 无 |
| AFTER | INSERT | 只读 | 无 |
| BEFORE | UPDATE | 可改 | 只读 |
| AFTER | UPDATE | 只读 | 只读 |
| BEFORE | DELETE | 无 | 只读 |
| AFTER | DELETE | 无 | 只读 |

一个表每种组合只能有一个触发器。

```sql
SHOW TRIGGERS;
SHOW CREATE TRIGGER trg_orders_after_insert\G
DROP TRIGGER IF EXISTS trg_orders_after_insert;
```

### 13.3 限制

- 不能在触发器里对**同一张表**做增删改（防递归），但可以对其他表操作。
- 不能用事务控制语句（`COMMIT`/`ROLLBACK`）。
- 不支持 `CALL` 返回结果集给客户端。
- 触发器中的错误会回滚整个语句/事务。
- 对 `ROW` binlog 友好；`STATEMENT` 格式下非确定性逻辑会导致主从不一致。
- 触发器**不感知** `SQL_MODE` 之外的应用逻辑，难调试、难发现。

### 13.4 使用建议

**适合**：审计日志、维护冗余统计字段（小流量）、强制数据校验。

**反模式**：

- 用触发器做核心业务逻辑（隐式调用、难追踪、性能不可控）。
- 触发器里再写其他表并级联触发，形成长链。
- 大批量导入时触发器逐行执行，性能骤降。

> 现代实践：业务逻辑放应用层或存储过程，触发器只做**被动审计**。

---

## 14. 存储过程、自定义函数与事件

### 14.1 存储过程

```sql
DELIMITER $$

CREATE PROCEDURE sp_transfer(
  IN  p_from BIGINT,
  IN  p_to   BIGINT,
  IN  p_amount DECIMAL(12,2),
  OUT p_result VARCHAR(50)
)
BEGIN
  DECLARE v_balance DECIMAL(12,2);
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET p_result = 'FAILED';
  END;

  START TRANSACTION;
  SELECT balance INTO v_balance FROM customer WHERE id = p_from FOR UPDATE;
  IF v_balance < p_amount THEN
    SET p_result = 'INSUFFICIENT';
    ROLLBACK;
  ELSE
    UPDATE customer SET balance = balance - p_amount WHERE id = p_from;
    UPDATE customer SET balance = balance + p_amount WHERE id = p_to;
    COMMIT;
    SET p_result = 'OK';
  END IF;
END$$

DELIMITER ;

CALL sp_transfer(1, 2, 100.00, @r);
SELECT @r;
```

参数模式：`IN`（默认，传入）、`OUT`（传出）、`INOUT`（双向）。

```sql
SHOW PROCEDURE STATUS WHERE Db = 'shop';
SHOW CREATE PROCEDURE sp_transfer\G
DROP PROCEDURE IF EXISTS sp_transfer;
```

### 14.2 游标与循环

```sql
DELIMITER $$
CREATE PROCEDURE sp_batch_update()
BEGIN
  DECLARE done INT DEFAULT 0;
  DECLARE v_id BIGINT;
  DECLARE cur CURSOR FOR SELECT id FROM orders WHERE status = 0;
  DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;

  OPEN cur;
  read_loop: LOOP
    FETCH cur INTO v_id;
    IF done THEN LEAVE read_loop; END IF;
    UPDATE orders SET status = 2 WHERE id = v_id;
  END LOOP;
  CLOSE cur;
END$$
DELIMITER ;
```

### 14.3 自定义函数（UDF）

```sql
DELIMITER $$
CREATE FUNCTION fn_level(p DECIMAL(10,2))
RETURNS VARCHAR(10)
DETERMINISTIC
BEGIN
  RETURN CASE WHEN p > 1000 THEN '高' WHEN p > 100 THEN '中' ELSE '低' END;
END$$
DELIMITER ;

SELECT title, fn_level(price) FROM product;
```

> 自定义函数在 `WHERE` 中会导致索引失效，且 `DETERMINISTIC`/`READS SQL DATA` 声明影响 binlog 安全性。能用内置函数就别写 UDF。

### 14.4 事件调度器

```sql
SHOW VARIABLES LIKE 'event_scheduler';       -- 需为 ON
SET GLOBAL event_scheduler = ON;

CREATE EVENT IF NOT EXISTS ev_clean_log
ON SCHEDULE EVERY 1 DAY
STARTS '2024-05-01 03:00:00'
DO
  DELETE FROM order_log WHERE created_at < DATE_SUB(NOW(), INTERVAL 30 DAY);

-- 一次性事件
CREATE EVENT ev_once
ON SCHEDULE AT '2024-12-31 23:59:59'
DO INSERT INTO t VALUES (1);

SHOW EVENTS;
ALTER EVENT ev_clean_log DISABLE;
DROP EVENT ev_clean_log;
```

> 事件适合做轻量定时任务（清理、汇总），但**强依赖数据库存活**，生产更推荐调度平台（XXL-JOB、Airflow）+ 应用执行，或云上事件触发器。

### 14.5 存储过程 vs 应用层

| 维度 | 存储过程 | 应用层 |
|---|---|---|
| 网络开销 | 低（一次调用） | 多次往返 |
| 可维护性 | 差（无版本管理、难测试） | 好 |
| 移植性 | 差（绑定 MySQL 方言） | 好 |
| 权限 | 可精细到过程 | 表级 |
| 调试 | 困难 | 方便 |
| 适用 | 批量数据处理、强事务内部逻辑 | 绝大多数业务 |

---

## 15. 分区表

### 15.1 分区类型

```sql
-- RANGE：按时间范围，最常用
CREATE TABLE log_range (
  id BIGINT NOT NULL AUTO_INCREMENT,
  created_at DATETIME NOT NULL,
  msg VARCHAR(200),
  PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (YEAR(created_at)) (
  PARTITION p2023 VALUES LESS THAN (2024),
  PARTITION p2024 VALUES LESS THAN (2025),
  PARTITION pmax  VALUES LESS THAN MAXVALUE
);

-- LIST：按枚举值
CREATE TABLE t_list (
  id INT NOT NULL,
  region INT NOT NULL,
  PRIMARY KEY (id, region)
) PARTITION BY LIST (region) (
  PARTITION p_north VALUES IN (1,2,3),
  PARTITION p_south VALUES IN (4,5,6)
);

-- HASH：均匀散列
CREATE TABLE t_hash (
  id BIGINT NOT NULL,
  PRIMARY KEY (id)
) PARTITION BY HASH (id) PARTITIONS 4;

-- KEY：用 MySQL 内部哈希函数，支持字符串列
CREATE TABLE t_key (
  id BIGINT NOT NULL,
  uuid CHAR(36) NOT NULL,
  PRIMARY KEY (id, uuid)
) PARTITION BY KEY (uuid) PARTITIONS 8;

-- 子分区（RANGE + HASH）
CREATE TABLE t_sub (
  id BIGINT NOT NULL,
  created_at DATE NOT NULL,
  PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (YEAR(created_at))
  SUBPARTITION BY HASH (id) SUBPARTITIONS 2 (
    PARTITION p2024 VALUES LESS THAN (2025),
    PARTITION p2025 VALUES LESS THAN (2026)
  );
```

### 15.2 分区管理

```sql
SHOW CREATE TABLE log_range\G
SELECT * FROM information_schema.PARTITIONS WHERE TABLE_NAME = 'log_range';

-- 新增分区（RANGE 只能在末尾加，除非 REORGANIZE）
ALTER TABLE log_range ADD PARTITION (PARTITION p2025 VALUES LESS THAN (2026));

-- 拆分 MAXVALUE 分区
ALTER TABLE log_range REORGANIZE PARTITION pmax INTO (
  PARTITION p2025 VALUES LESS THAN (2026),
  PARTITION pmax  VALUES LESS THAN MAXVALUE
);

-- 删除整个分区（比 DELETE 快几个数量级）
ALTER TABLE log_range DROP PARTITION p2023;

-- 清空分区
ALTER TABLE log_range TRUNCATE PARTITION p2023;
```

### 15.3 限制与注意

- **分区列必须包含在所有唯一索引/主键中**（否则无法保证全局唯一）。
- InnoDB 分区表**不支持外键**。
- 分区表所有分区必须用同一引擎。
- 分区裁剪（partition pruning）要求 WHERE 条件能对上分区表达式：分区键为 `RANGE(YEAR(created_at))` 时，`WHERE created_at >= ... AND created_at < ...` 与 `WHERE YEAR(created_at) = 2024` 都能裁剪；若分区键是直接列 `RANGE(created_at)`，则 `WHERE YEAR(created_at) = 2024` 无法裁剪，应改写为范围条件。
- 单表分区数建议不超过 1000，过多导致元数据与打开文件开销。
- 分区不等于分库分表：**仍在单实例**，解决的是单表过大与快速清理，不解决并发与容量上限。

**适用场景**：日志/流水按时间归档、历史数据快速清理、冷热分离。

---

## 16. 复制与高可用

### 16.1 binlog

三种格式：

| 格式 | 内容 | 优点 | 缺点 |
|---|---|---|---|
| STATEMENT | SQL 原文 | 日志小 | 非确定性函数（`NOW()`、`UUID()`）导致不一致 |
| ROW | 行变更前后镜像 | 最安全，一致性强 | 日志大，批量更新膨胀 |
| MIXED | 自动切换 | 兼顾 | 仍有边界问题 |

```sql
SHOW VARIABLES LIKE 'binlog_format';        -- 生产建议 ROW
SHOW VARIABLES LIKE 'log_bin';
SHOW BINARY LOGS;
SHOW MASTER STATUS;                          -- 8.0.22+ 也可 SHOW BINARY LOG STATUS
SHOW BINLOG EVENTS IN 'binlog.000001' FROM 4 LIMIT 10;
```

关键参数：

```ini
log_bin = /var/lib/mysql/binlog
binlog_format = ROW
binlog_row_image = FULL          # MINIMAL 省空间但影响恢复
sync_binlog = 1                  # 每次提交刷盘
binlog_expire_logs_seconds = 604800   # 7 天（8.0.11+，替代 expire_logs_days）
max_binlog_size = 1G
gtid_mode = ON
enforce_gtid_consistency = ON
```

### 16.2 主从复制原理

```
主库：客户端提交 → binlog → dump 线程发送
从库：IO 线程接收 → 写 relay log → SQL 线程重放 → 数据一致
```

1. 从库 `CHANGE REPLICATION SOURCE TO` 指定主库与起点。
2. 从库 IO 线程连主库，主库 dump 线程推送 binlog。
3. 从库写 relay log，SQL（applier）线程并行重放。

```sql
-- 主库：创建复制账号
CREATE USER 'repl'@'%' IDENTIFIED WITH mysql_native_password BY 'Repl@123';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';

-- 从库：配置并启动
CHANGE REPLICATION SOURCE TO
  SOURCE_HOST='192.168.1.10',
  SOURCE_PORT=3306,
  SOURCE_USER='repl',
  SOURCE_PASSWORD='Repl@123',
  SOURCE_AUTO_POSITION=1;          -- 使用 GTID

START REPLICA;
SHOW REPLICA STATUS\G              -- 5.7 为 SHOW SLAVE STATUS
```

关注字段：`Replica_IO_Running`、`Replica_SQL_Running` 都为 `Yes`；`Seconds_Behind_Source`（延迟）；`Last_Error`；`Retrieved_Gtid_Set` / `Executed_Gtid_Set`。

### 16.3 GTID

`GTID = source_uuid:transaction_id`，全局唯一，主从切换后无需计算 binlog 位点。

```sql
SHOW VARIABLES LIKE 'gtid_mode';
SELECT @@gtid_executed;
```

优点：故障切换简单、自动跳过已执行事务、便于多源复制。限制：不支持 `CREATE TABLE ... SELECT`（部分版本）、临时表受限。

### 16.4 半同步与并行复制

```sql
-- 半同步：至少一个从库确认收到 binlog 才返回提交成功
INSTALL PLUGIN rpl_semi_sync_source SONAME 'semisync_source.so';
SET GLOBAL rpl_semi_sync_source_enabled = ON;
SET GLOBAL rpl_semi_sync_source_timeout = 1000;   -- 超时降级为异步
```

8.0.26 之前插件名为 `rpl_semi_sync_master` / `rpl_semi_sync_slave`（参数 `rpl_semi_sync_master_enabled`），8.0.26 起统一改称 `source` / `replica`。MGR（组复制）自 5.7.17 起内置，无需额外插件。

**并行复制**（从库多线程重放）：

```sql
-- 基于组提交（LOGICAL_CLOCK）
SET GLOBAL replica_parallel_type = 'LOGICAL_CLOCK';
SET GLOBAL replica_parallel_workers = 8;
-- 8.0.27+ 默认 WRITESET，基于事务写集合，冲突检测更细
SET GLOBAL binlog_transaction_dependency_tracking = 'WRITESET';
```

### 16.5 主从延迟

**原因**：从库单线程重放（旧版）、大事务、无主键表（ROW 格式下全表扫描）、从库配置差、并行度不足、长查询阻塞。

**排查**：

```sql
SHOW REPLICA STATUS\G       -- Seconds_Behind_Source
SHOW PROCESSLIST;           -- 看 SQL 线程在跑什么
```

**缓解**：开并行复制、大事务拆小、从库加索引/升配、读写分离时对延迟敏感读走主库、用 `WAIT FOR EXECUTED GTID SET` 做强一致读。

### 16.6 高可用方案

| 方案 | 说明 | 适用 |
|---|---|---|
| MHA | 主库故障自动切换，依赖 VIP | 传统自建 |
| Orchestrator | 拓扑管理 + 自动故障转移 | 自建中大型 |
| MGR（组复制） | 基于 Paxos 的多主/单主集群，强一致 | 8.0 推荐 |
| InnoDB Cluster | MGR + MySQL Shell + Router | 官方一体化 |
| 云 RDS 高可用版 | 厂商托管主备 | 省心 |
| ProxySQL / MaxScale | 读写分离 + 故障感知 | 中间层 |

```sql
-- InnoDB Cluster 常用命令（mysqlsh）
-- dba.checkInstanceConfiguration()
-- dba.createCluster('prod')
-- cluster.addInstance('user@host2:3306')
-- cluster.status()
```

---

## 17. 分库分表与架构演进

### 17.1 什么时候需要分

经验值（不是硬指标）：

- 单表行数超过 **2000 万**（InnoDB 三级 B+Tree 仍可，但 DDL/备份/查询变慢）。
- 单库磁盘超过 **1~2 TB**，备份恢复窗口不可接受。
- 写入 QPS 超过单机上限（数千到数万，取决于硬件）。
- 连接数、CPU 成为瓶颈。

**先优化再拆分**：加索引 → 读写分离 → 归档冷数据 → 分区表 → 缓存 → 最后才是分库分表。

### 17.2 拆分方式

- **垂直分库**：按业务拆（用户库、订单库、商品库）。
- **垂直分表**：宽表拆冷热字段（主表 + 扩展表）。
- **水平分表**：同一张表按行拆到多个表（`orders_0` ~ `orders_63`）。
- **水平分库**：再按库拆，解决单机容量。

### 17.3 分片键选择

原则：**高基数、分布均匀、大多数查询都带它**。

| 场景 | 分片键 |
|---|---|
| 订单 | `user_id`（保证用户维度查询单库）或 `order_id` |
| 日志 | `created_at`（按时间分，便于归档） |
| 社交 | `user_id` |

**副作用**：跨分片查询（无分片键）、跨分片 join、跨分片分页、分布式事务、全局唯一 ID。

### 17.4 全局唯一 ID

| 方案 | 说明 |
|---|---|
| 雪花算法 Snowflake | 时间 + 机器 + 序列，趋势递增，需处理时钟回拨 |
| 号段模式 | DB 批量取号段缓存本地，如 Leaf、TinyID |
| Redis INCR | 简单，但依赖 Redis 可用性 |
| UUID | 无序，导致页分裂，不推荐做主键 |
| 数据库自增 + 步长 | `auto_increment_increment` 多实例错开 |

### 17.5 中间件

| 中间件 | 类型 | 特点 |
|---|---|---|
| ShardingSphere-JDBC | 客户端 | 轻量、无代理、Java 生态 |
| ShardingSphere-Proxy | 代理 | 跨语言、运维集中 |
| MyCat | 代理 | 老牌，社区活跃度下降 |
| Vitess | 代理 | YouTube 出品，云原生 |
| TiDB / OceanBase | 原生分布式 | 兼容 MySQL 协议，无需改应用 |

### 17.6 跨分片问题的处理

- **跨库 join**：冗余字段（把用户名冗余到订单表）、广播表（字典表每库一份）、应用层二次查询。
- **跨库分页**：各分片取 `offset+limit` 再归并，深分页代价高，改用游标。
- **分布式事务**：尽量让同一业务落在同一分片（用 `user_id` 保证）；否则用 TCC/消息最终一致。
- **扩容**：一致性哈希 / 双倍扩容（`n → 2n`，迁移一半数据）/ 逻辑分片映射表。

---

# 第三部分 运维

## 18. 安装与核心参数配置

### 18.1 配置文件位置与优先级

```
/etc/my.cnf → /etc/mysql/my.cnf → /usr/local/mysql/etc/my.cnf → ~/.my.cnf
```

后加载的覆盖先加载的；命令行 `--参数=值` 优先级最高。`mysqld --verbose --help | grep -A1 'Default options'` 可查看加载顺序。

### 18.2 生产模板（8.0，8C16G 起步）

```ini
[mysqld]
# ---------- 基础 ----------
user                    = mysql
basedir                 = /usr/local/mysql
datadir                 = /data/mysql
port                    = 3306
socket                  = /tmp/mysql.sock
server_id               = 101
pid_file                = /data/mysql/mysql.pid
log_error               = /data/mysql/error.log
skip_name_resolve       = ON

# ---------- 字符集 ----------
character_set_server    = utf8mb4
collation_server        = utf8mb4_0900_ai_ci

# ---------- 连接 ----------
max_connections         = 1000
max_connect_errors      = 100000
thread_cache_size       = 64
wait_timeout            = 600
interactive_timeout     = 600

# ---------- InnoDB ----------
innodb_buffer_pool_size = 10G
innodb_buffer_pool_instances = 4
innodb_log_buffer_size  = 64M
innodb_redo_log_capacity = 2G          # 8.0.30+；老版本用 innodb_log_file_size * innodb_log_files_in_group
innodb_flush_log_at_trx_commit = 1
innodb_flush_method     = O_DIRECT
innodb_file_per_table   = ON
innodb_io_capacity      = 2000
innodb_io_capacity_max  = 4000
innodb_lock_wait_timeout = 10
innodb_print_all_deadlocks = ON
innodb_autoinc_lock_mode = 2

# ---------- 表与临时 ----------
table_open_cache        = 4000
tmp_table_size          = 64M
max_heap_table_size     = 64M
sort_buffer_size        = 4M
join_buffer_size        = 4M
read_buffer_size        = 2M

# ---------- binlog 与复制 ----------
log_bin                 = /data/mysql/binlog
binlog_format           = ROW
binlog_row_image        = FULL
sync_binlog             = 1
max_binlog_size         = 1G
binlog_expire_logs_seconds = 604800
gtid_mode               = ON
enforce_gtid_consistency = ON
log_replica_updates     = ON

# ---------- 慢日志 ----------
slow_query_log          = ON
slow_query_log_file     = /data/mysql/slow.log
long_query_time         = 1
log_queries_not_using_indexes = OFF
min_examined_row_limit  = 100

# ---------- SQL 模式 ----------
sql_mode = ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION

# ---------- 安全 ----------
local_infile            = OFF
default_authentication_plugin = caching_sha2_password
```

### 18.3 核心参数解读

| 参数 | 建议 | 说明 |
|---|---|---|
| `innodb_buffer_pool_size` | 物理内存 50%~70% | 命中率应 > 99%，最影响性能 |
| `innodb_flush_log_at_trx_commit` | 1 | 1=每次提交刷 redo（最安全）；2=每秒刷，宕机丢 1 秒 |
| `sync_binlog` | 1 | 1=每次提交刷 binlog；0=交给 OS |
| `innodb_io_capacity` | SSD 2000+，HDD 200 | 控制刷脏与合并的速度 |
| `max_connections` | 按需，1000 左右 | 过高导致内存与上下文切换 |
| `tmp_table_size` | 32~64M | 超限落磁盘临时表 |
| `sort_buffer_size` | 2~4M | **每连接**，过大会 OOM |
| `binlog_expire_logs_seconds` | 604800 | binlog 保留 7 天，影响误删恢复窗口 |
| `long_query_time` | 1 | 慢查询阈值（秒） |
| `lower_case_table_names` | 0（Linux 默认） | **只能在初始化时设定**，后期改会损坏数据 |
| `sql_mode` | 严格模式 | 拒绝隐式截断，提前暴露问题 |

> 参数不是越调越快：`sort_buffer_size`、`join_buffer_size`、`read_buffer_size` 都是**每连接**分配，1000 连接 × 4M 就是 4G。

### 18.4 动态调整

```sql
-- 会话级
SET SESSION sort_buffer_size = 8388608;
-- 全局级（新连接生效）
SET GLOBAL max_connections = 2000;
-- 持久化（8.0）
SET PERSIST max_connections = 2000;
SET PERSIST_ONLY innodb_buffer_pool_size = 12884901888;   -- 只写文件，重启生效
```

> 并非所有参数都可动态修改：`innodb_buffer_pool_size` 8.0 支持在线扩（chunk 方式），`lower_case_table_names`、`innodb_page_size` 必须初始化时定。

---

## 19. 用户、权限与安全

### 19.1 账号管理

```sql
CREATE USER 'app'@'192.168.1.%' IDENTIFIED BY 'App@123456';
CREATE USER 'readonly'@'%' IDENTIFIED WITH caching_sha2_password BY 'Ro@123456';
ALTER USER 'app'@'192.168.1.%' IDENTIFIED BY 'NewPwd@1';
RENAME USER 'app'@'192.168.1.%' TO 'app'@'10.0.0.%';
DROP USER 'app'@'192.168.1.%';

SELECT user, host, plugin, account_locked FROM mysql.user;
```

`user@host` 是一个整体：`localhost`（socket）、`127.0.0.1`（TCP）、`%`（任意）是不同账号，且按**最具体匹配**优先。

### 19.2 授权

```sql
-- 只读
GRANT SELECT ON shop.* TO 'readonly'@'%';

-- 应用账号：只给 DML，不给 DDL
GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'app'@'192.168.1.%';

-- 开发账号
GRANT ALL PRIVILEGES ON shop.* TO 'dev'@'%';

FLUSH PRIVILEGES;   -- 直接改 mysql 系统表后才需要
SHOW GRANTS FOR 'app'@'192.168.1.%';
REVOKE DELETE ON shop.* FROM 'app'@'192.168.1.%';
```

常用权限：`SELECT/INSERT/UPDATE/DELETE`、`CREATE/DROP/ALTER/INDEX`、`CREATE VIEW/SHOW VIEW`、`EXECUTE`、`TRIGGER`、`PROCESS`（看全部线程）、`REPLICATION SLAVE/CLIENT`、`SUPER`（8.0 拆成多个动态权限）。

### 19.3 角色（8.0）

```sql
CREATE ROLE 'role_read', 'role_write';
GRANT SELECT ON shop.* TO 'role_read';
GRANT INSERT, UPDATE, DELETE ON shop.* TO 'role_write';
GRANT 'role_read', 'role_write' TO 'app'@'192.168.1.%';
SET DEFAULT ROLE ALL TO 'app'@'192.168.1.%';
```

### 19.4 安全加固清单

1. **禁用 root 远程登录**，`root` 只允许 `localhost`。
2. **最小权限**：应用账号只给业务库的 DML，不给 `DROP`/`GRANT`。
3. **强密码 + 定期轮换**，启用 `validate_password` 组件。
4. **限制来源 IP**，`bind-address` 只监听内网。
5. **开启 SSL/TLS**（`REQUIRE SSL`），禁止明文跨公网。
6. **关闭 `local_infile`**，防客户端文件读取。
7. **审计日志**：安装 `audit_log` 插件或用云审计。
8. **防 SQL 注入**：应用层参数化查询（PreparedStatement）、ORM 白名单、禁止拼接字符串、`sql_mode` 严格。
9. **备份加密**，备份文件权限 600。
10. **及时打补丁**，关注 Oracle CPU 公告。

```sql
INSTALL COMPONENT 'file://component_validate_password';
SHOW VARIABLES LIKE 'validate_password%';
ALTER USER 'app'@'%' REQUIRE SSL;

INSTALL PLUGIN audit_log SONAME 'audit_log.so';
SET GLOBAL audit_log_policy = 'ALL';
```

---

## 20. 日志体系

### 20.1 六类日志

| 日志 | 作用 | 默认 |
|---|---|---|
| error log | 启动/停止/错误 | 开 |
| general log | 所有 SQL（调试用） | 关 |
| slow query log | 慢 SQL | 关（建议开） |
| binlog | 逻辑变更，复制与恢复 | 8.0 默认开 |
| relay log | 从库中继日志 | 从库开 |
| redo / undo | 崩溃恢复 / 回滚与 MVCC | 内嵌，无需配置 |

```sql
SHOW VARIABLES LIKE 'log_error';
SHOW VARIABLES LIKE 'general_log%';
SHOW VARIABLES LIKE 'slow_query_log%';

SET GLOBAL general_log = ON;      -- 临时开启，生产慎用（量极大）
SET GLOBAL slow_query_log = ON;
SET GLOBAL long_query_time = 0.5;
```

### 20.2 slow log 分析

```bash
# 自带的粗粒度统计
mysqldumpslow -s t -t 10 /data/mysql/slow.log

# 生产首选：pt-query-digest（Percona Toolkit）
pt-query-digest /data/mysql/slow.log > report.txt
pt-query-digest --since '2024-05-01' --until '2024-05-02' slow.log
```

报告重点看：总耗时占比（Response time）、执行次数（Calls）、平均耗时、扫描行数（Rows examine）、返回行数（Rows sent）、是否全表扫描、`EXPLAIN` 摘要。

### 20.3 binlog 管理与查看

```sql
SHOW BINARY LOGS;
PURGE BINARY LOGS BEFORE '2024-05-01 00:00:00';
PURGE BINARY LOGS TO 'binlog.000123';
FLUSH BINARY LOGS;                         -- 切新文件
RESET MASTER;                              -- 清空全部 binlog（危险）
```

```bash
# 解析 binlog
mysqlbinlog --base64-output=DECODE-ROWS -v binlog.000123 > b.sql
mysqlbinlog --start-datetime='2024-05-01 10:00:00' \
            --stop-datetime='2024-05-01 11:00:00' \
            binlog.000123 | mysql -uroot -p

# 只看某个表
mysqlbinlog -v --base64-output=DECODE-ROWS binlog.000123 | grep -A5 'UPDATE `shop`.`orders`'
```

> binlog 是**误删恢复的最后一道防线**，保留时长 = 可恢复窗口。生产建议至少 7 天，重要系统 15~30 天。

### 20.4 redo 与 undo

- **redo log**：物理日志，记录"某页某偏移改成了什么"，循环写，保证崩溃恢复（前滚）。
- **undo log**：逻辑日志，记录旧值，保证回滚（后滚）与 MVCC 快照。
- undo 膨胀会导致表空间暴涨，长事务是元凶。

```sql
SHOW ENGINE INNODB STATUS\G         -- 看 LOG 段：LSN、checkpoint、pending writes
SELECT * FROM information_schema.INNODB_TRX;      -- 长事务
SELECT * FROM information_schema.INNODB_TRX ORDER BY trx_started LIMIT 5;
```

---

## 21. 备份与恢复

### 21.1 备份分类

| 维度 | 类型 | 说明 |
|---|---|---|
| 形式 | 逻辑备份 | 导出 SQL（mysqldump、mydumper） |
| | 物理备份 | 拷贝数据文件（XtraBackup、clone） |
| 范围 | 全量 / 增量 / 差异 | 增量依赖 binlog 或 LSN |
| 时机 | 冷备 / 温备 / 热备 | 热备需引擎支持（InnoDB） |

### 21.2 逻辑备份：mysqldump

```bash
# 单库，一致性快照，不锁表
mysqldump -uroot -p --single-transaction --master-data=2 \
  --set-gtid-purged=OFF --routines --triggers --events \
  --default-character-set=utf8mb4 shop > shop_$(date +%F).sql

# 全库
mysqldump -uroot -p --all-databases --single-transaction \
  --master-data=2 --set-gtid-purged=OFF > all.sql

# 只导结构 / 只导数据
mysqldump -uroot -p --no-data shop > schema.sql
mysqldump -uroot -p --no-create-info shop orders > orders_data.sql

# 压缩 + 并行（mydumper 更快）
mydumper -u root -p xxx -B shop -o /backup/shop -t 8 -c
```

> `--single-transaction` 只在 InnoDB 下有效（RR 一致性快照）。MyISAM 表仍需 `--lock-tables`。`--master-data=2` 把 binlog 位点以注释写入，便于配合 binlog 做时间点恢复。8.0.26+ 用 `--source-data=2`。

**恢复**：

```bash
mysql -uroot -p shop < shop_2024-05-01.sql
# 或登录后
SOURCE /backup/shop_2024-05-01.sql;
```

### 21.3 物理备份：XtraBackup

```bash
# 全量备份
xtrabackup --backup --user=root --password=xxx \
  --target-dir=/backup/full/2024-05-01

# 准备（应用 redo，使数据一致）
xtrabackup --prepare --target-dir=/backup/full/2024-05-01

# 增量备份（基于上一次）
xtrabackup --backup --user=root --password=xxx \
  --target-dir=/backup/inc/2024-05-02 \
  --incremental-basedir=/backup/full/2024-05-01

# 恢复：先 prepare 全量（--apply-log-only），再合并增量
xtrabackup --prepare --apply-log-only --target-dir=/backup/full/2024-05-01
xtrabackup --prepare --apply-log-only --target-dir=/backup/full/2024-05-01 \
  --incremental-dir=/backup/inc/2024-05-02
xtrabackup --prepare --target-dir=/backup/full/2024-05-01

# 拷贝回数据目录（需先停库）
systemctl stop mysqld
xtrabackup --copy-back --target-dir=/backup/full/2024-05-01
chown -R mysql:mysql /data/mysql
systemctl start mysqld
```

**克隆插件**（8.0.17+，官方物理备份利器）：

```sql
INSTALL PLUGIN clone SONAME 'mysql_clone.so';
-- 在目标实例执行
CLONE INSTANCE FROM 'donor_user'@'donor_host':3306
  IDENTIFIED BY 'password';
```

### 21.4 时间点恢复（PITR）

```bash
# 1) 恢复最近一次全量
mysql -uroot -p < full_2024-05-01.sql

# 2) 用 binlog 重放全量之后的变更，到误操作前一刻
mysqlbinlog --start-datetime='2024-05-01 02:00:00' \
            --stop-datetime='2024-05-02 10:29:59' \
            /data/mysql/binlog.000123 /data/mysql/binlog.000124 | mysql -uroot -p
```

### 21.5 误删数据恢复

| 场景 | 方案 |
|---|---|
| 有备份 + binlog | 全量恢复 + binlog 重放到误删前 |
| 只有 binlog | `binlog2sql` 解析出反向 SQL（需 ROW 格式 + `binlog_row_image=FULL`） |
| 无 binlog | 只能从备份恢复，接受数据丢失 |
| 单表误删 | 从全量备份恢复到临时实例，导出该表再导回 |

```bash
# binlog2sql 生成回滚 SQL
python binlog2sql.py -h127.0.0.1 -uroot -p'xxx' -d shop -t orders \
  --start-file='binlog.000123' --start-datetime='2024-05-02 10:00:00' -B > rollback.sql
```

### 21.6 备份策略

1. **3-2-1 原则**：3 份副本、2 种介质、1 份异地。
2. **全量 + 增量 + binlog** 组合：每周全量，每天增量，binlog 持续归档。
3. **定期恢复演练**：不演练的备份等于没有备份，每季度至少一次。
4. **校验**：备份后 `--prepare` 或导入临时实例校验行数。
5. **加密与权限**：备份文件 600，敏感数据加密存储。
6. **监控**：备份任务失败告警、备份文件大小异常告警。

---

## 22. 监控与日常巡检

### 22.1 核心指标

| 类别 | 指标 | 健康值 |
|---|---|---|
| 可用性 | 实例存活、主从状态 | 均为 Yes |
| 连接 | `Threads_connected`、`Threads_running` | running < CPU 核数 × 2 |
| QPS/TPS | `Questions`、`Com_commit`+`Com_rollback` | 按容量基线 |
| 缓存 | Buffer Pool 命中率 | > 99% |
| 锁 | `Innodb_row_lock_waits`、死锁数 | 接近 0 |
| 慢查询 | `Slow_queries` | 趋势平稳 |
| 复制 | `Seconds_Behind_Source` | < 1s（或业务可接受） |
| 磁盘 | 数据目录使用率、binlog 增长 | < 80% |
| 临时表 | `Created_tmp_disk_tables` 占比 | < 25% |
| 排序 | `Sort_merge_passes` | 增长缓慢 |

```sql
SHOW GLOBAL STATUS LIKE 'Threads_%';
SHOW GLOBAL STATUS LIKE 'Questions';
SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool_read%';
SHOW GLOBAL STATUS LIKE 'Innodb_row_lock%';
SHOW GLOBAL STATUS LIKE 'Created_tmp%';
SHOW GLOBAL STATUS LIKE 'Slow_queries';
SHOW GLOBAL STATUS LIKE 'Aborted_%';

-- Buffer Pool 命中率
SELECT
  ROUND(100 - (
    (SELECT VARIABLE_VALUE FROM performance_schema.global_status
      WHERE VARIABLE_NAME='Innodb_buffer_pool_reads') * 100.0 /
    (SELECT VARIABLE_VALUE FROM performance_schema.global_status
      WHERE VARIABLE_NAME='Innodb_buffer_pool_read_requests')
  ), 2) AS hit_rate;
```

### 22.2 sys schema 常用视图

```sql
SELECT * FROM sys.session;                     -- 当前会话（含 SQL、状态、耗时）
SELECT * FROM sys.innodb_lock_waits\G          -- 锁等待（含阻塞者 SQL）
SELECT * FROM sys.schema_unused_indexes;       -- 从未被使用的索引
SELECT * FROM sys.schema_redundant_indexes;    -- 冗余索引
SELECT * FROM sys.statements_with_full_table_scans LIMIT 10;
SELECT * FROM sys.statements_with_temp_tables LIMIT 10;
SELECT * FROM sys.schema_table_statistics_with_buffer
  ORDER BY rows_examined DESC LIMIT 10;
SELECT * FROM sys.io_global_by_file_by_bytes ORDER BY total DESC LIMIT 10;
```

### 22.3 监控体系

```
mysqld_exporter → Prometheus → Grafana（面板 + 告警）
                    ↓
              Alertmanager → 钉钉/企微/PagerDuty
```

必配告警项：

- 实例不可用 / 主从断开
- 复制延迟 > 阈值
- 连接数 > 80%
- 磁盘使用率 > 80%
- 慢查询突增
- 死锁次数突增
- QPS 骤降（可能被打挂或连接池耗尽）

### 22.4 日常巡检清单

**每日**：

- [ ] 实例存活、主从状态、延迟
- [ ] 慢查询 Top10 是否新增
- [ ] 错误日志有无 ERROR / Warning
- [ ] 磁盘使用率与 binlog 增长
- [ ] 备份任务是否成功
- [ ] 连接数、QPS 曲线是否异常

**每周**：

- [ ] 无用/冗余索引清理
- [ ] 大表增长趋势
- [ ] 统计信息更新（`ANALYZE TABLE`）
- [ ] 参数与配置变更审计

**每月/季度**：

- [ ] 恢复演练
- [ ] 容量评估与扩容计划
- [ ] 慢 SQL 治理复盘
- [ ] 版本补丁评估

### 22.5 巡检脚本片段

```bash
#!/bin/bash
# 简易巡检：连接、复制、磁盘
mysql -uroot -p"$PWD_MYSQL" -e "
SELECT 'connections' AS item, VARIABLE_VALUE AS val FROM performance_schema.global_status WHERE VARIABLE_NAME='Threads_connected'
UNION ALL SELECT 'running', VARIABLE_VALUE FROM performance_schema.global_status WHERE VARIABLE_NAME='Threads_running'
UNION ALL SELECT 'slow_queries', VARIABLE_VALUE FROM performance_schema.global_status WHERE VARIABLE_NAME='Slow_queries';
SHOW REPLICA STATUS\G" 2>/dev/null

df -h /data | tail -1
```

---

## 23. 性能诊断与优化

### 23.1 方法论

```
1. 现象：慢？卡？连接满？CPU 高？
2. 定位：OS 层（top/iostat/vmstat）→ DB 层（processlist/慢日志/performance_schema）→ SQL 层（EXPLAIN）
3. 归因：索引缺失 / 全表扫描 / 大事务 / 锁等待 / 参数不当 / 架构问题
4. 优化：SQL 改写 → 索引 → 参数 → 架构（缓存/读写分离/分片）
5. 验证：优化后再对比 rows_examined、耗时、QPS
```

**USE 方法**（Utilization / Saturation / Errors）与 **RED 方法**（Rate / Errors / Duration）适合快速扫指标。

### 23.2 定位手段

```sql
-- 当前在跑什么
SHOW FULL PROCESSLIST;
SELECT id, user, host, db, command, time, state, LEFT(info, 100) AS sql
FROM information_schema.PROCESSLIST
WHERE command != 'Sleep' ORDER BY time DESC LIMIT 10;

-- 谁在等锁
SELECT * FROM sys.innodb_lock_waits\G

-- 长事务
SELECT trx_id, trx_state, trx_started,
       TIMESTAMPDIFF(SECOND, trx_started, NOW()) AS secs,
       trx_rows_locked, trx_query
FROM information_schema.INNODB_TRX
ORDER BY secs DESC;

-- 语句级性能（performance_schema）
SELECT DIGEST_TEXT, COUNT_STAR, ROUND(SUM_TIMER_WAIT/1e12,2) AS total_s,
       ROUND(AVG_TIMER_WAIT/1e9,2) AS avg_ms, SUM_ROWS_EXAMINED, SUM_ROWS_SENT
FROM performance_schema.events_statements_summary_by_digest
ORDER BY SUM_TIMER_WAIT DESC LIMIT 10;
```

```bash
# OS 层
top -H -p $(pgrep mysqld)      # 看线程 CPU
iostat -x 1                    # 磁盘 await / util
vmstat 1                       # 上下文切换 / swap
pidstat -d -p $(pgrep mysqld)  # 进程 IO
```

### 23.3 典型 SQL 优化案例

**案例 1：深分页**

```sql
-- ❌ 扫描 100 万行后丢弃
SELECT * FROM orders ORDER BY id LIMIT 1000000, 20;

-- ✅ 延迟关联：先在覆盖索引上分页，再回表
SELECT o.* FROM orders o
JOIN (SELECT id FROM orders ORDER BY id LIMIT 1000000, 20) t ON o.id = t.id;

-- ✅ 更好：游标分页（业务上翻页）
SELECT * FROM orders WHERE id > 1000000 ORDER BY id LIMIT 20;
```

**案例 2：`COUNT(*)` 慢**

```sql
-- 大表精确计数很慢，业务上是否真的需要精确值？
-- 方案：缓存（Redis）、近似值（SHOW TABLE STATUS 的 Rows）、汇总表
SELECT COUNT(*) FROM orders WHERE status = 1;   -- 加 (status) 索引走覆盖
```

**案例 3：`ORDER BY` 产生 filesort**

```sql
-- ❌ 索引 (customer_id)，按 created_at 排序需额外排序
SELECT * FROM orders WHERE customer_id = 1 ORDER BY created_at DESC;

-- ✅ 建联合索引 (customer_id, created_at)，排序也走索引
ALTER TABLE orders ADD INDEX idx_cust_created (customer_id, created_at);
```

**案例 4：隐式转换导致索引失效**

```sql
-- phone 是 VARCHAR，传入数字 → 全表扫描
SELECT * FROM customer WHERE phone = 13800138000;
-- ✅
SELECT * FROM customer WHERE phone = '13800138000';
```

**案例 5：大事务**

```sql
-- ❌ 一次删 100 万行：undo 暴涨、主从延迟、锁等待
DELETE FROM log WHERE created_at < '2023-01-01';

-- ✅ 分批
DELETE FROM log WHERE created_at < '2023-01-01' LIMIT 1000;
-- 循环执行直到影响行数为 0；或用分区表 DROP PARTITION
```

**案例 6：批量插入**

```sql
-- ❌ 逐条
INSERT INTO t VALUES (1); INSERT INTO t VALUES (2); ...
-- ✅ 批量 + 事务包裹，每批 500~1000 行
INSERT INTO t VALUES (1),(2),(3)...,(1000);
-- ✅ 导入大文件时
SET unique_checks = 0; SET foreign_key_checks = 0;
LOAD DATA LOCAL INFILE '/tmp/data.csv' INTO TABLE t
  FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n';
```

**案例 7：子查询改 join**

```sql
-- ❌ 相关子查询，每行执行一次
SELECT * FROM orders o
WHERE (SELECT COUNT(*) FROM order_item i WHERE i.order_id = o.id) > 0;

-- ✅ 半连接
SELECT o.* FROM orders o
WHERE EXISTS (SELECT 1 FROM order_item i WHERE i.order_id = o.id);
-- 或
SELECT DISTINCT o.* FROM orders o JOIN order_item i ON i.order_id = o.id;
```

**案例 8：JOIN 驱动表**

小表驱动大表，被驱动表连接列必须有索引；`STRAIGHT_JOIN` 可强制顺序（谨慎）。

### 23.4 大表 DDL

```sql
-- 8.0 在线加列（INSTANT，秒级）
ALTER TABLE orders ADD COLUMN remark VARCHAR(200) DEFAULT NULL, ALGORITHM=INSTANT;

-- 加索引（INPLACE，允许 DML，但仍需扫描）
ALTER TABLE orders ADD INDEX idx_status (status), ALGORITHM=INPLACE, LOCK=NONE;
```

千万级以上、需要重建表的变更：

```bash
# pt-online-schema-change（Percona）
pt-online-schema-change --alter "ADD COLUMN remark VARCHAR(200)" \
  D=shop,t=orders --user=root --password=xxx --execute

# gh-ost（GitHub）
gh-ost --host=127.0.0.1 --user=root --password=xxx \
  --database=shop --table=orders \
  --alter="ADD COLUMN remark VARCHAR(200)" --execute
```

> 原则：低峰执行、先在小表演练、准备好回滚方案、监控主从延迟（`--max-lag-millis`）、避免与备份窗口冲突。

### 23.5 参数优化注意

- 优先调 `innodb_buffer_pool_size`，它是收益最大的参数。
- 不要盲目调大 `sort_buffer_size`/`join_buffer_size`，按连接分配。
- `innodb_io_capacity` 要匹配磁盘 IOPS（SSD 可 2000+，NVMe 更高）。
- 调参前先量化瓶颈：CPU？IO？锁？网络？盲目调参可能掩盖真正问题。

---

## 24. 常见故障处理

### 24.1 无法启动

```bash
tail -200 /data/mysql/error.log
```

| 报错关键字 | 原因 | 处理 |
|---|---|---|
| `Can't connect to local MySQL server through socket` | 服务未起 / socket 路径不对 | `systemctl status mysqld` |
| `Address already in use` | 端口被占用 | `ss -lntp \| grep 3306` |
| `InnoDB: Cannot allocate memory` | 内存不足 | 调小 buffer pool / 加内存 |
| `Disk full` | 磁盘满 | 清 binlog/日志 |
| `Tablespace is missing` | 表空间文件丢失 | 从备份恢复 |
| `redo log 损坏` | 断电/磁盘故障 | `innodb_force_recovery=1~6` 导出数据后重建 |

```sql
-- 紧急恢复模式（只读导出数据用，逐级尝试）
-- my.cnf 中加 innodb_force_recovery = 1..6，成功启动后立刻 mysqldump
```

### 24.2 连接数打满

```sql
SHOW GLOBAL STATUS LIKE 'Threads_connected';
SHOW GLOBAL STATUS LIKE 'Max_used_connections';
SHOW VARIABLES LIKE 'max_connections';
SHOW FULL PROCESSLIST;                         -- 看谁在占
SELECT host, COUNT(*) FROM information_schema.PROCESSLIST GROUP BY host;
```

处理：临时调大 `max_connections`、清理空闲连接（`wait_timeout`）、排查连接池泄漏（应用未 close）、加连接池上限与超时。

### 24.3 CPU 飙高

1. `top -H` 找高 CPU 线程，转成 16 进制后在 `performance_schema.threads` 里定位 SQL。
2. 常见原因：全表扫描、缺索引、`ORDER BY` 排序、大量并发小查询、死锁检测、备份任务。
3. 应急：`KILL` 掉问题连接（先 `SHOW PROCESSLIST` 确认），限流，加索引。

```sql
KILL 12345;          -- 杀连接
KILL QUERY 12345;    -- 只杀当前语句
```

### 24.4 磁盘满

常见元凶：binlog 未清理、慢日志暴涨、`ibdata1` 膨胀（undo 未 purge）、临时文件、大表。

```sql
PURGE BINARY LOGS BEFORE NOW() - INTERVAL 3 DAY;
-- 检查大文件
```

```bash
du -sh /data/mysql/* | sort -h | tail -10
lsof +L1 | grep deleted     # 已删除但仍被占用的文件
```

### 24.5 主从延迟/中断

```sql
SHOW REPLICA STATUS\G
```

| 现象 | 原因 | 处理 |
|---|---|---|
| `Last_IO_Error` 连接失败 | 网络/账号/防火墙 | 检查网络与复制账号 |
| `Last_SQL_Error` 1062 主键冲突 | 从库被写入 / 主从不一致 | 跳过该事务或重建从库 |
| `Seconds_Behind_Source` 持续增大 | 大事务/无主键表/并行度低 | 拆大事务、加主键、开并行复制 |
| relay log 损坏 | 磁盘故障 | `RESET REPLICA` + 重新同步 |

```sql
-- 跳过单个错误（谨慎，确认无数据影响；仅非 GTID 模式）
SET GLOBAL sql_slave_skip_counter = 1;
-- GTID 模式：注入空事务把该 GTID 标记为已执行
SET GTID_NEXT='uuid:1'; BEGIN; COMMIT; SET GTID_NEXT='AUTOMATIC';
```

> 根治方案：用备份/克隆重建从库，或用 `pt-table-sync` 修复数据不一致。

### 24.6 死锁频发

```sql
SHOW ENGINE INNODB STATUS\G     -- LATEST DETECTED DEADLOCK
```

看 `TRANSACTION` 段的 SQL、持有锁、等待锁，找出加锁顺序相反的两条业务 SQL，统一顺序或缩小事务。

### 24.7 OOM / 被系统杀掉

```bash
dmesg -T | grep -i 'killed process'
```

原因：buffer pool 过大 + 连接缓冲叠加、系统内存不足、swap 干扰。处理：降低 `innodb_buffer_pool_size`、限制连接数、关闭 swap 或调 `vm.swappiness`。

### 24.8 表损坏

```sql
CHECK TABLE orders;
REPAIR TABLE orders;            -- 仅 MyISAM 有效
```

InnoDB 一般靠 redo 自动恢复，若报 `Database page corruption`，从备份恢复或用 `innodb_force_recovery` 导出。

---

## 25. 容量规划与变更管理

### 25.1 容量估算

```
磁盘 = 数据量 × (1 + 索引膨胀 30%~50%) × (1 + undo/binlog 余量 30%) × 副本数
连接内存 ≈ max_connections × (sort_buffer + join_buffer + read_buffer + 线程栈 ~1M)
QPS 上限 ≈ CPU 核数 × 1000 / 单查询平均耗时(ms)     -- 粗估
```

实践：按当前数据量增长曲线预留 **12 个月**空间，磁盘使用率告警线 80%。

### 25.2 扩容路径

```
单机 → 主从读写分离 → 加缓存 → 垂直拆分 → 水平分表 → 分库 → 分布式数据库
```

每一步都要评估：改造成本、一致性影响、运维复杂度。

### 25.3 5.7 升级到 8.0 的坑

1. **默认排序规则**：`utf8mb4_general_ci` → `utf8mb4_0900_ai_ci`，字符串比较/排序结果可能变化。
2. **`GROUP BY` 不再隐式排序**，依赖隐式排序的 SQL 结果顺序会变。
3. **保留字新增**：`RANK`、`GROUPS`、`LATERAL`、`CUME_DIST` 等，作为列名需反引号。
4. **`caching_sha2_password` 成为默认认证插件**，老客户端需升级或改回 `mysql_native_password`。
5. **移除的功能**：查询缓存（`query_cache_size`）、`innodb_file_format`、`mysql_upgrade` 命令。
6. **`utf8` 仍是 `utf8mb3`**，建议全面转 `utf8mb4`。
7. **JSON 默认排序**、`NO_ZERO_DATE` 默认开启。

**升级步骤**：备份 → 测试环境演练 → 用 `mysqlsh -- util checkForServerUpgrade` 检查兼容性 → 从库先升 → 主从切换 → 主库升 → 观察一周。

### 25.4 变更管理

- 所有 DDL/DML 变更走工单与审核（SQL 评审）。
- 变更窗口：低峰期，避开备份与批量任务。
- 变更前：备份、影响评估、回滚方案。
- 变更后：监控 QPS/延迟/错误率 30 分钟，确认无异常再关闭工单。
- 使用 Flyway / Liquibase 管理 schema 版本，禁止手工改生产库。

---

# 附录

## 附录 A：常用命令速查

### A.1 连接与信息

```bash
mysql -h127.0.0.1 -P3306 -uroot -p -D shop --default-character-set=utf8mb4
mysql -uroot -p -e "SHOW DATABASES"
```

```sql
SELECT VERSION();
SELECT USER(), CURRENT_USER();
SHOW STATUS;                       -- 全部状态
SHOW VARIABLES LIKE '%buffer%';
SHOW ENGINE INNODB STATUS\G
SHOW PROCESSLIST;
SHOW FULL PROCESSLIST;
```

### A.2 库表

```sql
SHOW DATABASES;
SHOW TABLES;
SHOW TABLE STATUS LIKE 'orders'\G
SHOW CREATE TABLE orders\G
SHOW INDEX FROM orders;
SHOW CREATE DATABASE shop;
SELECT TABLE_NAME, TABLE_ROWS, DATA_LENGTH, INDEX_LENGTH
FROM information_schema.TABLES
WHERE TABLE_SCHEMA='shop' ORDER BY DATA_LENGTH DESC;
```

### A.3 性能与诊断

```sql
EXPLAIN SELECT ...;
EXPLAIN ANALYZE SELECT ...;
SHOW PROFILE;                       -- 8.0 已废弃，改用 performance_schema
SHOW GLOBAL STATUS LIKE 'Innodb_%';
SHOW GLOBAL VARIABLES LIKE 'slow%';
SELECT * FROM sys.session;
SELECT * FROM sys.innodb_lock_waits\G
ANALYZE TABLE orders;
OPTIMIZE TABLE orders;              -- 会重建表，慎用
```

### A.4 复制

```sql
SHOW MASTER STATUS;
SHOW REPLICA STATUS\G
START REPLICA; STOP REPLICA;
RESET REPLICA ALL;
CHANGE REPLICATION SOURCE TO ...;
SHOW BINARY LOGS;
```

### A.5 备份

```bash
mysqldump --single-transaction --master-data=2 -uroot -p shop > shop.sql
mysql -uroot -p shop < shop.sql
xtrabackup --backup --target-dir=/backup/full
```

### A.6 权限

```sql
CREATE USER 'u'@'%' IDENTIFIED BY 'p';
GRANT SELECT ON db.* TO 'u'@'%';
REVOKE SELECT ON db.* FROM 'u'@'%';
SHOW GRANTS FOR 'u'@'%';
DROP USER 'u'@'%';
```

---

## 附录 B：高频面试题

**基础**

1. `CHAR` 与 `VARCHAR` 的区别？各自适用场景？
2. `DATETIME` 与 `TIMESTAMP` 的区别？2038 问题是什么？
3. `utf8` 和 `utf8mb4` 的区别？为什么一定要用 `utf8mb4`？
4. `DELETE`、`TRUNCATE`、`DROP` 的区别？
5. `WHERE` 和 `HAVING` 的区别？SQL 的逻辑执行顺序？
6. `UNION` 和 `UNION ALL` 的区别？
7. `COUNT(*)`、`COUNT(1)`、`COUNT(col)` 的区别与性能？
8. `NULL` 参与运算和比较会发生什么？`NULL = NULL` 是什么？

**进阶原理**

9. InnoDB 和 MyISAM 的区别？为什么默认是 InnoDB？
10. 为什么用 B+Tree 而不是 B 树/哈希/红黑树？
11. 聚簇索引和非聚簇索引的区别？什么是回表？
12. 什么是覆盖索引？如何判断用上了覆盖索引？
13. 最左前缀原则是什么？联合索引 `(a,b,c)` 在哪些查询下能用？
14. 索引下推（ICP）是什么？解决了什么问题？
15. 哪些情况会导致索引失效？
16. `EXPLAIN` 的 `type` 有哪些？`Using filesort` 和 `Using temporary` 怎么优化？
17. MVCC 的实现原理？ReadView 里有什么？
18. RC 和 RR 的区别？RR 如何解决幻读？
19. 什么是临键锁、间隙锁、记录锁？分别何时加？
20. 死锁是怎么产生的？如何排查和避免？
21. redo log 和 undo log 的区别？两阶段提交为什么需要？
22. binlog 的三种格式？为什么生产推荐 ROW？
23. 主从复制的原理？主从延迟怎么排查和解决？
24. 什么是 GTID？比传统位点复制好在哪里？
25. 大事务有什么危害？如何处理百万级数据的删除？
26. 分库分表后，跨库分页、跨库 join、分布式事务怎么解决？
27. 为什么建议用自增主键而不是 UUID？
28. 深分页 `LIMIT 1000000, 20` 为什么慢？怎么优化？

**运维场景**

29. 线上 CPU 100% 怎么排查？
30. 连接数打满怎么处理？
31. 主从延迟 10 分钟，业务读从库报错，怎么应急？
32. 误删了一张表，怎么恢复？
33. 一张 5000 万行的表要加字段，怎么做？
34. 如何做一次可靠的备份？备份策略怎么设计？
35. MySQL 8.0 相比 5.7 有哪些重要变化？

---

## 附录 C：练习与资源

### C.1 练习建议

1. 用第 1 章的 `shop` 库造 100 万行数据（`INSERT ... SELECT` 自乘或写脚本），练习索引优化与 `EXPLAIN`。
2. 开两个会话手动制造死锁，观察 `SHOW ENGINE INNODB STATUS` 输出。
3. 用 Docker 起主从，配置 GTID + 半同步，手动 `KILL` 主库观察切换。
4. 用 `mysqldump` + binlog 完整演练一次 PITR（含误删恢复）。
5. 用 `sysbench` 做 OLTP 压测，观察 QPS 与 Buffer Pool 命中率变化。

```bash
# sysbench 快速压测
sysbench oltp_read_write --mysql-host=127.0.0.1 --mysql-user=root \
  --mysql-password=xxx --mysql-db=shop --tables=10 --table-size=100000 \
  --threads=16 --time=60 prepare
sysbench oltp_read_write ... --threads=16 --time=60 run
```

### C.2 参考资料

- 官方文档：<https://dev.mysql.com/doc/>
- 《高性能 MySQL》（第 4 版，8.0 适用）
- 《MySQL 技术内幕：InnoDB 存储引擎》
- 《MySQL 实战 45 讲》（极客时间）
- Percona Blog：<https://www.percona.com/blog/>
- MySQL 8.0 Release Notes（升级前必读）

---

> **结语**：MySQL 的学习曲线是"会用 → 会调 → 会养"。前两部分让你写出正确的 SQL，第三部分让你在凌晨三点被告警叫醒时知道先看哪里。把每一章的例子在本地跑一遍，比读十遍更有效。



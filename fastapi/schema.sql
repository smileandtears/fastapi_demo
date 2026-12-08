-- 用户表建表 SQL
-- 适用于 PostgreSQL（目标库：192.168.239.128:5432，库名 postgres）

CREATE TABLE IF NOT EXISTS users (
    id         SERIAL PRIMARY KEY,                          -- 自增主键
    username   VARCHAR(50)  UNIQUE NOT NULL,                -- 用户名，唯一
    password   VARCHAR(64)  NOT NULL,                       -- SHA-256 哈希后的密码
    created_at TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP -- 创建时间
);

-- 如需给用户名查询加索引（可选）
CREATE INDEX IF NOT EXISTS idx_users_username ON users (username);

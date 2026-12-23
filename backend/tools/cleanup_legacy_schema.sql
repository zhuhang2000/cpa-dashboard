-- 一次性数据库结构清理脚本（兼容原 V16 正式库与 V17 开发库，兼容 SQLite 3.22+）
--
-- 执行前请务必：
--   1. 停止 api-portal 后端服务
--   2. 备份数据库：cp /path/to/portal.sqlite /path/to/portal.sqlite.bak
--   3. 执行清理：sqlite3 -bail /path/to/portal.sqlite < backend/tools/cleanup_legacy_schema.sql
--   4. 确认 PRAGMA foreign_key_check 无输出后再启动新版服务
--
-- 变更内容：
--   - 创建 user_tags 表并迁入普通用户的旧 users.tag
--   - 清空原 manager 与 admin 的标签，并将原 manager 账号改为普通用户（role = 'user'）
--   - 删除废弃表 orders（含 idx_orders_user）及索引 idx_users_tag
--   - 重建 users 表，移除 last_login_at、last_login_ip、tag 列
--   - 重建 model_prices 表，移除 input_price、output_price、cache_read_price、cache_write_price 列
--   - 将 PRAGMA user_version 重置为 1

PRAGMA foreign_keys = OFF;

BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS user_tags (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tag TEXT NOT NULL COLLATE NOCASE,
    PRIMARY KEY (user_id, tag)
);
CREATE INDEX IF NOT EXISTS idx_user_tags_tag ON user_tags(tag);

-- 仅保留普通用户（role = 'user'）的原标签
INSERT OR IGNORE INTO user_tags (user_id, tag)
SELECT id, TRIM(tag)
FROM users
WHERE role = 'user' AND tag IS NOT NULL AND TRIM(tag) != '';

-- 清空非普通用户（旧 manager 与 admin）的标签，并将旧 manager 转为普通用户
DELETE FROM user_tags
WHERE user_id IN (SELECT id FROM users WHERE role != 'user');

UPDATE users SET role = 'user' WHERE role = 'manager';

-- 删除废弃表与索引
DROP TABLE IF EXISTS orders;
DROP INDEX IF EXISTS idx_orders_user;
DROP INDEX IF EXISTS idx_users_tag;

-- 重建 users 表（移除 last_login_at、last_login_ip、tag）
CREATE TABLE users_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
    email TEXT COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    status TEXT NOT NULL DEFAULT 'active',
    alias TEXT,
    balance_micro INTEGER NOT NULL DEFAULT 0,
    total_recharge_micro INTEGER NOT NULL DEFAULT 0,
    total_spent_micro INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL,
    last_active_at INTEGER,
    archived_at INTEGER,
    equipped_badge TEXT,
    equipped_title TEXT,
    invite_code TEXT COLLATE NOCASE,
    invited_by INTEGER REFERENCES users(id)
);

INSERT INTO users_new (
    id, username, email, password_hash, role, status, alias,
    balance_micro, total_recharge_micro, total_spent_micro,
    created_at, last_active_at, archived_at,
    equipped_badge, equipped_title, invite_code, invited_by
)
SELECT
    id, username, email, password_hash, role, status, alias,
    balance_micro, total_recharge_micro, total_spent_micro,
    created_at, last_active_at, archived_at,
    equipped_badge, equipped_title, invite_code, invited_by
FROM users;

DROP TABLE users;
ALTER TABLE users_new RENAME TO users;

CREATE UNIQUE INDEX idx_users_invite_code ON users(invite_code) WHERE invite_code IS NOT NULL;
CREATE INDEX idx_users_invited_by ON users(invited_by) WHERE invited_by IS NOT NULL;

-- 重建 model_prices 表（移除旧固定价格列）
CREATE TABLE model_prices_new (
    model TEXT PRIMARY KEY,
    discount REAL,
    note TEXT,
    updated_at INTEGER NOT NULL
);

INSERT INTO model_prices_new (model, discount, note, updated_at)
SELECT model, discount, note, updated_at
FROM model_prices;

DROP TABLE model_prices;
ALTER TABLE model_prices_new RENAME TO model_prices;

PRAGMA user_version = 1;

COMMIT;

PRAGMA foreign_keys = ON;
PRAGMA foreign_key_check;

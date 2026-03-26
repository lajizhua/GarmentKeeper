-- GarmentKeeper 数据库初始化脚本
-- 此脚本会在MySQL容器首次启动时自动执行

-- 设置字符集
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- 确保数据库存在
CREATE DATABASE IF NOT EXISTS garment_keeper
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE garment_keeper;

-- 用户表（如果不存在）
CREATE TABLE IF NOT EXISTS user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(50),
    is_admin BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 服饰表（如果不存在）
CREATE TABLE IF NOT EXISTS garment (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100),
    brand VARCHAR(100),
    size VARCHAR(20),
    season VARCHAR(20),
    category VARCHAR(50),
    purchase_date DATE,
    notes TEXT,
    image_path VARCHAR(255),
    image_filename VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_garment_user_id ON garment(user_id);
CREATE INDEX IF NOT EXISTS idx_garment_category ON garment(category);
CREATE INDEX IF NOT EXISTS idx_garment_season ON garment(season);

-- MySQL 8.x demo database for the Text2SQL prototype.
-- It creates a small e-commerce analytics schema that matches config/schema.json.

CREATE DATABASE IF NOT EXISTS sales_dw
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE sales_dw;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE users (
  user_id BIGINT NOT NULL,
  city VARCHAR(64) NOT NULL COMMENT '用户城市',
  channel VARCHAR(64) NOT NULL COMMENT '注册渠道',
  created_at DATETIME NOT NULL COMMENT '注册时间',
  PRIMARY KEY (user_id),
  KEY idx_users_city (city),
  KEY idx_users_channel (channel),
  KEY idx_users_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='用户维度表';

CREATE TABLE products (
  product_id BIGINT NOT NULL,
  product_name VARCHAR(128) NOT NULL COMMENT '商品名称',
  category_name VARCHAR(64) NOT NULL COMMENT '品类名称',
  PRIMARY KEY (product_id),
  KEY idx_products_category_name (category_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='商品维度表';

CREATE TABLE orders (
  order_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  pay_amount DECIMAL(12, 2) NOT NULL DEFAULT 0.00 COMMENT '支付金额',
  order_status VARCHAR(32) NOT NULL COMMENT '订单状态',
  pay_time DATETIME NOT NULL COMMENT '支付时间',
  PRIMARY KEY (order_id),
  KEY idx_orders_user_id (user_id),
  KEY idx_orders_status_time (order_status, pay_time),
  KEY idx_orders_pay_time (pay_time),
  CONSTRAINT fk_orders_users
    FOREIGN KEY (user_id) REFERENCES users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='订单事实表';

CREATE TABLE order_items (
  item_id BIGINT NOT NULL,
  order_id BIGINT NOT NULL,
  product_id BIGINT NOT NULL,
  quantity INT NOT NULL DEFAULT 1 COMMENT '购买件数',
  PRIMARY KEY (item_id),
  KEY idx_order_items_order_id (order_id),
  KEY idx_order_items_product_id (product_id),
  CONSTRAINT fk_order_items_orders
    FOREIGN KEY (order_id) REFERENCES orders (order_id),
  CONSTRAINT fk_order_items_products
    FOREIGN KEY (product_id) REFERENCES products (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='订单明细表';

INSERT INTO users (user_id, city, channel, created_at) VALUES
  (1, '北京', '自然流量', '2023-11-08 10:20:00'),
  (2, '上海', '抖音', '2023-12-18 14:12:00'),
  (3, '广州', '小红书', '2024-01-06 09:30:00'),
  (4, '深圳', '搜索广告', '2024-01-22 18:42:00'),
  (5, '北京', '抖音', '2024-02-14 11:25:00'),
  (6, '上海', '自然流量', '2024-03-03 08:17:00'),
  (7, '广州', '搜索广告', '2024-04-19 16:10:00'),
  (8, '深圳', '小红书', '2024-05-11 20:55:00');

INSERT INTO products (product_id, product_name, category_name) VALUES
  (101, '旗舰手机 A1', '手机'),
  (102, '无线耳机 B2', '手机'),
  (201, '空气炸锅 C3', '家电'),
  (202, '扫地机器人 D4', '家电'),
  (301, '精华液 E5', '美妆'),
  (302, '防晒霜 F6', '美妆'),
  (401, '休闲卫衣 G7', '服饰'),
  (402, '运动鞋 H8', '服饰');

INSERT INTO orders (order_id, user_id, pay_amount, order_status, pay_time) VALUES
  (10001, 1, 5299.00, 'PAID', '2024-01-08 10:05:00'),
  (10002, 2, 899.00, 'PAID', '2024-01-20 12:16:00'),
  (10003, 3, 268.00, 'PAID', '2024-02-04 19:22:00'),
  (10004, 4, 3299.00, 'PAID', '2024-02-18 15:40:00'),
  (10005, 5, 429.00, 'UNPAID', '2024-03-02 09:13:00'),
  (10006, 6, 699.00, 'PAID', '2024-03-14 21:08:00'),
  (10007, 7, 1599.00, 'PAID', '2024-04-03 11:31:00'),
  (10008, 8, 259.00, 'PAID', '2024-04-23 17:27:00'),
  (10009, 1, 389.00, 'REFUNDED', '2024-05-06 13:44:00'),
  (10010, 2, 4699.00, 'PAID', '2024-05-19 20:02:00'),
  (10011, 3, 799.00, 'PAID', '2024-06-01 10:50:00'),
  (10012, 4, 1288.00, 'PAID', '2024-06-16 16:35:00'),
  (10013, 5, 329.00, 'PAID', '2024-07-09 08:45:00'),
  (10014, 6, 2299.00, 'PAID', '2024-08-22 18:18:00'),
  (10015, 7, 599.00, 'CANCELLED', '2024-09-12 12:00:00'),
  (10016, 8, 1099.00, 'PAID', '2024-10-05 09:21:00'),
  (10017, 1, 188.00, 'PAID', '2024-11-18 22:10:00'),
  (10018, 2, 3599.00, 'PAID', '2024-12-24 14:09:00');

INSERT INTO order_items (item_id, order_id, product_id, quantity) VALUES
  (1, 10001, 101, 1),
  (2, 10002, 102, 1),
  (3, 10003, 302, 2),
  (4, 10004, 202, 1),
  (5, 10005, 401, 1),
  (6, 10006, 301, 1),
  (7, 10007, 201, 1),
  (8, 10008, 302, 1),
  (9, 10009, 401, 1),
  (10, 10010, 101, 1),
  (11, 10011, 102, 1),
  (12, 10012, 402, 2),
  (13, 10013, 301, 1),
  (14, 10014, 202, 1),
  (15, 10015, 401, 1),
  (16, 10016, 201, 1),
  (17, 10017, 302, 1),
  (18, 10018, 101, 1);

-- Quick smoke checks:
-- SELECT COUNT(*) AS users_count FROM users;
-- SELECT SUM(pay_amount) AS gmv_2024 FROM orders WHERE pay_time >= '2024-01-01' AND pay_time < '2025-01-01' AND order_status = 'PAID';
-- SELECT DATE_FORMAT(pay_time, '%Y-%m-01') AS month, SUM(pay_amount) AS gmv FROM orders WHERE order_status = 'PAID' GROUP BY DATE_FORMAT(pay_time, '%Y-%m-01') ORDER BY month;

PRAGMA foreign_keys = ON;

-- Drop existing tables if they exist
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS suppliers;

-- Create suppliers table
CREATE TABLE suppliers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    contact TEXT,
    price_multiplier REAL NOT NULL DEFAULT 1.0
);

-- Create products table
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    sku TEXT UNIQUE NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    unit_cost REAL NOT NULL,
    lead_time_days INTEGER NOT NULL DEFAULT 7,
    reorder_point INTEGER NOT NULL DEFAULT 10,
    preferred_supplier_id INTEGER,
    FOREIGN KEY(preferred_supplier_id) REFERENCES suppliers(id)
);

-- Create sales table
CREATE TABLE sales (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    qty INTEGER NOT NULL,
    sold_at TEXT NOT NULL,
    FOREIGN KEY(product_id) REFERENCES products(id)
);

-- Insert sample suppliers
INSERT INTO suppliers (id, name, contact, price_multiplier) VALUES
(1, 'TechSupply Co', 'contact@techsupply.com', 1.0),
(2, 'Global Parts Ltd', 'orders@globalparts.com', 1.1),
(3, 'Premium Components', 'sales@premiumcomp.com', 1.2),
(4, 'Budget Suppliers Inc', 'info@budgetsuppliers.com', 0.9),
(5, 'FastTrack Supply', 'orders@fasttrack.com', 1.05);

-- Insert sample products
INSERT INTO products (id, name, sku, stock, unit_cost, lead_time_days, reorder_point, preferred_supplier_id) VALUES
(1, 'Wireless Mouse', 'WM-001', 15, 25.50, 5, 20, 1),
(2, 'Mechanical Keyboard', 'KB-002', 8, 89.99, 7, 15, 2),
(3, 'USB-C Cable', 'CBL-003', 45, 12.00, 3, 30, 4),
(4, 'Monitor Stand', 'MS-004', 3, 45.00, 10, 8, 3),
(5, 'Laptop Charger', 'LC-005', 12, 35.00, 7, 15, 1),
(6, 'Bluetooth Speaker', 'BS-006', 22, 75.00, 5, 25, 2),
(7, 'Gaming Headset', 'GH-007', 6, 120.00, 14, 10, 3),
(8, 'Webcam HD', 'WC-008', 18, 65.00, 7, 20, 1),
(9, 'Desk Lamp LED', 'DL-009', 35, 28.00, 5, 40, 4),
(10, 'External Hard Drive', 'EHD-010', 9, 95.00, 10, 12, 2);

-- Insert sample sales data (last 30 days)
INSERT INTO sales (id, product_id, qty, sold_at) VALUES
(1, 1, 2, '2024-12-01'),
(2, 2, 1, '2024-12-01'),
(3, 3, 5, '2024-12-02'),
(4, 4, 1, '2024-12-02'),
(5, 5, 2, '2024-12-03'),
(6, 6, 1, '2024-12-03'),
(7, 7, 1, '2024-12-04'),
(8, 8, 3, '2024-12-04'),
(9, 9, 4, '2024-12-05'),
(10, 10, 1, '2024-12-05'),
(11, 1, 3, '2024-12-06'),
(12, 2, 2, '2024-12-06'),
(13, 3, 3, '2024-12-07'),
(14, 4, 1, '2024-12-07'),
(15, 5, 1, '2024-12-08'),
(16, 6, 2, '2024-12-08'),
(17, 7, 1, '2024-12-09'),
(18, 8, 2, '2024-12-09'),
(19, 9, 3, '2024-12-10'),
(20, 10, 1, '2024-12-10'),
(21, 1, 1, '2024-12-11'),
(22, 2, 1, '2024-12-11'),
(23, 3, 4, '2024-12-12'),
(24, 4, 2, '2024-12-12'),
(25, 5, 3, '2024-12-13'),
(26, 6, 1, '2024-12-13'),
(27, 7, 2, '2024-12-14'),
(28, 8, 1, '2024-12-14'),
(29, 9, 2, '2024-12-15'),
(30, 10, 1, '2024-12-15'),
(31, 1, 2, '2024-12-16'),
(32, 2, 1, '2024-12-16'),
(33, 3, 2, '2024-12-17'),
(34, 4, 1, '2024-12-17'),
(35, 5, 1, '2024-12-18'),
(36, 6, 3, '2024-12-18'),
(37, 7, 1, '2024-12-19'),
(38, 8, 2, '2024-12-19'),
(39, 9, 4, '2024-12-20'),
(40, 10, 2, '2024-12-20'),
(41, 1, 1, '2024-12-21'),
(42, 2, 1, '2024-12-21'),
(43, 3, 3, '2024-12-22'),
(44, 4, 2, '2024-12-22'),
(45, 5, 2, '2024-12-23'),
(46, 6, 1, '2024-12-23'),
(47, 7, 1, '2024-12-24'),
(48, 8, 1, '2024-12-24'),
(49, 9, 2, '2024-12-25'),
(50, 10, 1, '2024-12-25'),
(51, 1, 3, '2024-12-26'),
(52, 2, 1, '2024-12-26'),
(53, 3, 4, '2024-12-27'),
(54, 4, 2, '2024-12-27'),
(55, 5, 1, '2024-12-28'),
(56, 6, 2, '2024-12-28'),
(57, 7, 1, '2024-12-29'),
(58, 8, 3, '2024-12-29'),
(59, 9, 3, '2024-12-30'),
(60, 10, 1, '2024-12-30');

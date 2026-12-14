-- Sample data for Online Bakery Management System
-- Run AFTER schema.sql:  mysql -u root -p bakery_db < sample_data.sql
-- NOTE: Admin/customer accounts are created by init_db.py (it hashes passwords).

USE bakery_db;

INSERT INTO categories (name, description) VALUES
 ('Cakes',    'Birthday, wedding and celebration cakes'),
 ('Breads',   'Freshly baked loaves and buns'),
 ('Pastries', 'Croissants, danishes and puffs'),
 ('Cookies',  'Crunchy and chewy cookies'),
 ('Cupcakes', 'Single-serve frosted cupcakes');

INSERT INTO products (category_id, name, description, price, stock_qty, image_url) VALUES
 (1, 'Chocolate Truffle Cake', 'Rich dark chocolate sponge layered with ganache (1 kg).', 650.00, 12, 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=600'),
 (1, 'Black Forest Cake',      'Classic cherry and cream cake (1 kg).',                   550.00, 10, 'https://images.unsplash.com/photo-1606890737304-57a1ca8a5b62?w=600'),
 (1, 'Red Velvet Cake',        'Velvety cocoa sponge with cream cheese frosting (1 kg).', 700.00,  8, 'https://images.unsplash.com/photo-1586788680434-30d324b2d46f?w=600'),
 (2, 'Whole Wheat Bread',      'Soft, high-fibre sandwich loaf (400 g).',                  60.00, 40, 'https://images.unsplash.com/photo-1509440159596-0249088772ff?w=600'),
 (2, 'Garlic Bread',           'Buttery garlic and herb baguette.',                        90.00, 25, 'https://images.unsplash.com/photo-1573140401552-3fab0b24306f?w=600'),
 (3, 'Butter Croissant',       'Flaky, golden, all-butter croissant.',                     70.00, 30, 'https://images.unsplash.com/photo-1555507036-ab1f4038808a?w=600'),
 (3, 'Chocolate Danish',       'Puff pastry filled with chocolate cream.',                 85.00, 20, 'https://images.unsplash.com/photo-1509365465985-25d11c17e812?w=600'),
 (4, 'Choco Chip Cookies',     'Pack of 6 chewy chocolate chip cookies.',                 120.00, 35, 'https://images.unsplash.com/photo-1499636136210-6f4ee915583e?w=600'),
 (4, 'Oatmeal Raisin Cookies', 'Pack of 6 wholesome oatmeal cookies.',                    110.00, 28, 'https://images.unsplash.com/photo-1558961363-fa8fdf82db35?w=600'),
 (5, 'Vanilla Cupcake',        'Light vanilla cupcake with buttercream swirl.',            55.00, 50, 'https://images.unsplash.com/photo-1587668178277-295251f900ce?w=600'),
 (5, 'Chocolate Cupcake',      'Moist chocolate cupcake with fudge frosting.',             60.00, 45, 'https://images.unsplash.com/photo-1599785209707-a456fc1337bb?w=600');

INSERT INTO ingredients (name, unit, stock_qty, reorder_level) VALUES
 ('Wheat Flour',   'kg',    50, 10),
 ('Sugar',         'kg',    30, 8),
 ('Butter',        'kg',    20, 5),
 ('Eggs',          'pcs',  200, 50),
 ('Cocoa Powder',  'kg',     8, 3),
 ('Milk',          'litre', 25, 8),
 ('Yeast',         'kg',     2, 1),
 ('Chocolate Chips','kg',   6, 2);

INSERT INTO product_ingredients (product_id, ingredient_id, qty_required) VALUES
 (1, 1, 0.300), (1, 2, 0.250), (1, 3, 0.200), (1, 4, 4), (1, 5, 0.100),
 (4, 1, 0.350), (4, 7, 0.010), (4, 6, 0.100),
 (6, 1, 0.080), (6, 3, 0.060), (6, 7, 0.002),
 (8, 1, 0.200), (8, 3, 0.100), (8, 8, 0.120);

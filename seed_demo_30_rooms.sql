-- Tạo 30 phòng demo riêng, có thể chạy lại an toàn.
-- Prefix D30 giúp lọc/xóa bộ demo. Không thay đổi phòng khác.
INSERT IGNORE INTO rooms
  (id,area,floor,size,rent,status,note,electric_rate,water_rate,internet_fee,service_fee,parking_fee,building)
WITH RECURSIVE seq AS (
  SELECT 1 AS n
  UNION ALL SELECT n + 1 FROM seq WHERE n < 30
)
SELECT CONCAT('D30-',LPAD(n,2,'0')),
       'Demo',
       CAST(FLOOR((n - 1) / 10) + 1 AS CHAR),
       CASE MOD(n,3) WHEN 0 THEN 28 WHEN 1 THEN 22 ELSE 25 END,
       CASE MOD(n,4) WHEN 0 THEN 4000000 WHEN 1 THEN 2800000 WHEN 2 THEN 3200000 ELSE 3500000 END,
       'Trống',
       CONCAT('Phòng demo ',LPAD(n,2,'0'),' — dữ liệu thử nghiệm quy trình'),
       3500,20000,100000,0,0,
       'Dãy demo D30'
FROM seq;

SELECT COUNT(*) AS so_phong_demo FROM rooms WHERE id LIKE 'D30-%';

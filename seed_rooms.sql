-- Dữ liệu phòng ban đầu cho MySQL; chọn database `tronha` trước khi chạy.
-- Chạy bằng: mysql -u tronha_app -p tronha < seed_rooms.sql
INSERT IGNORE INTO rooms
  (id,building,floor,size,rent,status,note,electric_rate,water_rate,internet_fee,service_fee,parking_fee)
VALUES
  ('TD-A01','Thảo Điền','1',35,5200000,'Trống','Một góc bình yên giữa Thảo Điền. Không gian thoáng, thuận tiện sinh hoạt.',3500,20000,100000,0,0),
  ('BT-A02','Bình Thạnh','2',28,4500000,'Trống','Studio ngập nắng, ban công xanh. Phòng sáng và có ban công.',3500,20000,100000,0,0),
  ('Q3-A03','Quận 3','1',25,3800000,'Trống','Phòng xinh, đầy đủ tiện nghi cơ bản.',3500,20000,100000,0,0),
  ('BT-A04','Bình Thạnh','3',30,2800000,'Trống','Căn gác nhỏ dành cho hai người.',3500,20000,100000,0,0);

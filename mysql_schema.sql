-- Trọ Nhà application schema for MySQL 8.0+
-- Run while connected as tronha_app with tronha selected.

USE tronha;

CREATE TABLE IF NOT EXISTS rooms(id VARCHAR(255) PRIMARY KEY,area VARCHAR(255),floor VARCHAR(100),size DOUBLE,rent DOUBLE,status VARCHAR(100),note TEXT,photo_path VARCHAR(1000) NOT NULL DEFAULT '',electric_rate DOUBLE NOT NULL DEFAULT 0,water_rate DOUBLE NOT NULL DEFAULT 0,internet_fee DOUBLE NOT NULL DEFAULT 0,service_fee DOUBLE NOT NULL DEFAULT 0,parking_fee DOUBLE NOT NULL DEFAULT 0,photo_data LONGBLOB,photo_mime VARCHAR(100),building VARCHAR(255) NOT NULL DEFAULT 'Dãy 1') ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS leads(id BIGINT AUTO_INCREMENT PRIMARY KEY,name VARCHAR(500),phone VARCHAR(100),email VARCHAR(500),room_id VARCHAR(255),contact_date VARCHAR(50),status VARCHAR(100),source VARCHAR(255),note TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS contracts(id VARCHAR(255) PRIMARY KEY,tenant VARCHAR(500),phone VARCHAR(100),email VARCHAR(500),room_id VARCHAR(255),start_date VARCHAR(20),end_date VARCHAR(20),rent DOUBLE,deposit DOUBLE,due_day INT,status VARCHAR(100),birth_date VARCHAR(20),id_image LONGBLOB,id_image_mime VARCHAR(100),term_months INT NOT NULL DEFAULT 12,cycle_months INT NOT NULL DEFAULT 1,occupants INT NOT NULL DEFAULT 1,rent_basis VARCHAR(100) NOT NULL DEFAULT 'Theo ngày thực tế',INDEX ix_contract_room_status(room_id,status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS charges(contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,electric DOUBLE,electric_rate DOUBLE,water DOUBLE,water_rate DOUBLE,internet DOUBLE,service DOUBLE,parking DOUBLE,other_name VARCHAR(255),other DOUBLE,PRIMARY KEY(contract_id,month)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS invoices(id VARCHAR(255) PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,due VARCHAR(20),status VARCHAR(100),email_sent VARCHAR(20) NOT NULL DEFAULT '',email_error TEXT NOT NULL,invoice_type VARCHAR(50) NOT NULL DEFAULT 'Định kỳ',period_start VARCHAR(20),period_end VARCHAR(20),occupied_days INT,snapshot_total DOUBLE,UNIQUE KEY uq_invoices_contract_month_type(contract_id,month,invoice_type),INDEX ix_invoices_contract_month(contract_id,month)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `lines`(id BIGINT AUTO_INCREMENT PRIMARY KEY,invoice_id VARCHAR(255),name VARCHAR(500),qty DOUBLE,unit VARCHAR(100),rate DOUBLE,amount DOUBLE,INDEX ix_lines_invoice(invoice_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS payments(id BIGINT AUTO_INCREMENT PRIMARY KEY,date VARCHAR(50),tenant VARCHAR(500),room VARCHAR(255),description VARCHAR(1000),amount DOUBLE,note VARCHAR(1000),INDEX ix_payments_note(note(191))) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS settings(`key` VARCHAR(255) PRIMARY KEY,value TEXT) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS users(id BIGINT AUTO_INCREMENT PRIMARY KEY,username VARCHAR(255) NOT NULL UNIQUE,display_name VARCHAR(500) NOT NULL,password_hash VARCHAR(500) NOT NULL,role VARCHAR(50) NOT NULL,contract_id VARCHAR(255) UNIQUE,active TINYINT NOT NULL DEFAULT 1,created_at VARCHAR(50) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sessions(token_hash VARCHAR(255) PRIMARY KEY,user_id BIGINT NOT NULL,expires BIGINT NOT NULL,INDEX ix_sessions_expiry(expires)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS meter_readings(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,utility VARCHAR(50) NOT NULL,reading DOUBLE NOT NULL,previous_reading DOUBLE,`usage` DOUBLE,ocr_reading DOUBLE,image_path VARCHAR(1000) NOT NULL DEFAULT '',image_data LONGBLOB,image_mime VARCHAR(100),status VARCHAR(100) NOT NULL DEFAULT 'Chờ duyệt',created_at VARCHAR(50) NOT NULL,reviewed_at VARCHAR(50),UNIQUE KEY uq_meter_reading(contract_id,month,utility)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS notifications(id BIGINT AUTO_INCREMENT PRIMARY KEY,user_id BIGINT NOT NULL,title VARCHAR(500) NOT NULL,body TEXT NOT NULL,created_at VARCHAR(50) NOT NULL,read_at VARCHAR(50),INDEX ix_notifications_user(user_id,id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS legacy_imports(source_name VARCHAR(255) PRIMARY KEY,imported_at VARCHAR(50) NOT NULL,rows_imported BIGINT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_deposits(id BIGINT AUTO_INCREMENT PRIMARY KEY,room_id VARCHAR(255) NOT NULL,contract_id VARCHAR(255),tenant_name VARCHAR(500) NOT NULL,phone VARCHAR(100) NOT NULL,expected_move_in VARCHAR(20) NOT NULL,amount DOUBLE NOT NULL,received_at VARCHAR(50) NOT NULL,status VARCHAR(50) NOT NULL DEFAULT 'Đang giữ',UNIQUE KEY uq_workflow_deposit_contract(contract_id),INDEX ix_workflow_deposit_room_status(room_id,status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_services(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,service_name VARCHAR(255) NOT NULL,unit VARCHAR(100) NOT NULL DEFAULT '',calculation VARCHAR(100) NOT NULL DEFAULT 'Cố định theo tháng',unit_rate DOUBLE NOT NULL DEFAULT 0,UNIQUE KEY uq_workflow_service(contract_id,service_name)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_assets(id BIGINT AUTO_INCREMENT PRIMARY KEY,room_id VARCHAR(255) NOT NULL,name VARCHAR(255) NOT NULL,quantity INT NOT NULL DEFAULT 1,value DOUBLE NOT NULL DEFAULT 0,UNIQUE KEY uq_workflow_asset(room_id,name)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_handover(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,type VARCHAR(30) NOT NULL,created_at VARCHAR(50) NOT NULL,note TEXT NOT NULL,signed TINYINT NOT NULL DEFAULT 0,UNIQUE KEY uq_workflow_handover(contract_id,type)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_handover_items(id BIGINT AUTO_INCREMENT PRIMARY KEY,record_id BIGINT NOT NULL,asset_id BIGINT,name VARCHAR(255) NOT NULL,`condition` TEXT NOT NULL,classification VARCHAR(100) NOT NULL,expense DOUBLE NOT NULL DEFAULT 0,photo_data LONGBLOB,photo_mime VARCHAR(100),UNIQUE KEY uq_workflow_handover_item(record_id,name)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_meter_baselines(contract_id VARCHAR(255) NOT NULL,utility VARCHAR(50) NOT NULL,reading DOUBLE NOT NULL,recorded_at VARCHAR(50) NOT NULL,PRIMARY KEY(contract_id,utility)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_close_readings(contract_id VARCHAR(255) NOT NULL,month CHAR(7) NOT NULL,utility VARCHAR(50) NOT NULL,reading DOUBLE NOT NULL,previous_reading DOUBLE NOT NULL,usage DOUBLE NOT NULL,PRIMARY KEY(contract_id,month,utility)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_moveouts(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL,reported_at VARCHAR(20) NOT NULL,planned_date VARCHAR(20) NOT NULL,status VARCHAR(50) NOT NULL DEFAULT 'Chờ đến ngày',note TEXT NOT NULL,pending_contract_id VARCHAR(255) GENERATED ALWAYS AS (CASE WHEN status='Chờ đến ngày' THEN contract_id ELSE NULL END) STORED,UNIQUE KEY uq_workflow_moveout_pending(pending_contract_id),INDEX ix_workflow_moveout(contract_id,status)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_liquidations(id BIGINT AUTO_INCREMENT PRIMARY KEY,contract_id VARCHAR(255) NOT NULL UNIQUE,invoice_id VARCHAR(255) NOT NULL UNIQUE,closed_at VARCHAR(50) NOT NULL,occupied_days INT NOT NULL,deposit DOUBLE NOT NULL,debt DOUBLE NOT NULL,deposit_applied DOUBLE NOT NULL,refund DOUBLE NOT NULL,amount_due DOUBLE NOT NULL,keys_returned TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

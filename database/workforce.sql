CREATE TABLE IF NOT EXISTS hr_imports (
 version VARCHAR(50) PRIMARY KEY
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_employees (
 id INT PRIMARY KEY AUTO_INCREMENT, full_name VARCHAR(120) NOT NULL, phone VARCHAR(32) NOT NULL,
 position ENUM('barista','waiter','cashier') NOT NULL, employed BOOLEAN NOT NULL,
 started_on DATE NOT NULL, ended_on DATE NULL, identity_no VARCHAR(32), address VARCHAR(255),
 bank VARCHAR(120), bank_account VARCHAR(64)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_rates (
 employee_id INT NOT NULL, effective_on DATE NOT NULL, hourly_rate INT UNSIGNED NOT NULL,
 PRIMARY KEY(employee_id,effective_on), FOREIGN KEY(employee_id) REFERENCES hr_employees(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_templates (
 id INT PRIMARY KEY AUTO_INCREMENT, name VARCHAR(100) NOT NULL, starts TIME NOT NULL, ends TIME NOT NULL,
 barista INT UNSIGNED NOT NULL, waiter INT UNSIGNED NOT NULL, cashier INT UNSIGNED NOT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_assignments (
 id INT PRIMARY KEY AUTO_INCREMENT, work_date DATE NOT NULL, template_id INT NOT NULL, employee_id INT NOT NULL,
 UNIQUE(work_date,template_id,employee_id), FOREIGN KEY(template_id) REFERENCES hr_templates(id),
 FOREIGN KEY(employee_id) REFERENCES hr_employees(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_leave_days (
 employee_id INT NOT NULL, work_date DATE NOT NULL, PRIMARY KEY(employee_id,work_date),
 FOREIGN KEY(employee_id) REFERENCES hr_employees(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_attendance (
 id INT PRIMARY KEY, employee_id INT NOT NULL, clock_in DATETIME NOT NULL, clock_out DATETIME NULL,
 confirmed BOOLEAN NOT NULL, INDEX(clock_in), FOREIGN KEY(employee_id) REFERENCES hr_employees(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_limits (
 setting_name VARCHAR(32) PRIMARY KEY, amount INT UNSIGNED NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS hr_notification_settings (
 id TINYINT PRIMARY KEY, email VARCHAR(254) NOT NULL DEFAULT ''
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS hr_counter_devices (
 id INT PRIMARY KEY, device_name VARCHAR(255) NOT NULL, activated_at VARCHAR(40) NOT NULL, last_used_at VARCHAR(40) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS hr_counter_state (
 id TINYINT PRIMARY KEY, failed_attempts INT UNSIGNED NOT NULL DEFAULT 0,
 locked_until BIGINT UNSIGNED NOT NULL DEFAULT 0
) ENGINE=InnoDB;
INSERT IGNORE INTO hr_counter_state(id) VALUES(1);
CREATE TABLE IF NOT EXISTS hr_counter_pins (
 employee_id INT PRIMARY KEY, pin_hash VARCHAR(255) NOT NULL,
 FOREIGN KEY(employee_id) REFERENCES hr_employees(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS moki_messages (
 id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT, manager_id INT NOT NULL,
 role ENUM('user','assistant') NOT NULL, content TEXT NOT NULL, workspace LONGTEXT,
 followup BOOLEAN NOT NULL DEFAULT 0, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 INDEX(manager_id,id)
) ENGINE=InnoDB;

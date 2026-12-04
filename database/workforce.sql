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

# -------------------------------------------------------------
# Amazon RDS PostgreSQL Database (Source System Simulation)
# -------------------------------------------------------------

resource "aws_db_subnet_group" "rcm_db_subnet" {
  name       = "${var.project_name}-db-subnet-${var.environment}"
  # Needs an array of subnet IDs - placeholders for now
  subnet_ids = ["subnet-0123456789abcdef0", "subnet-0123456789abcdef1"]
}

resource "aws_db_instance" "rcm_postgres" {
  identifier           = "${var.project_name}-db-${var.environment}"
  engine               = "postgres"
  engine_version       = "15.4"
  instance_class       = "db.t3.micro"
  allocated_storage    = 20
  storage_type         = "gp3"
  
  db_name              = "rcm_db"
  username             = "rcm_admin"
  password             = random_password.db_password.result

  # Security & Encryption
  storage_encrypted    = true
  kms_key_id           = aws_kms_key.rcm_key.arn
  db_subnet_group_name = aws_db_subnet_group.rcm_db_subnet.name
  
  skip_final_snapshot  = true # For dev/testing
  publicly_accessible  = false
}

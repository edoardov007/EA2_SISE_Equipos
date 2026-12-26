variable "aws_region" {
  type    = string
  default = "us-east-1"
}
variable "floci_endpoint" {
  type    = string
  default = "http://localhost:14566"
}
variable "table_name" {
  type    = string
  default = "ea2-prestamos"
}
variable "lambda_name" {
  type    = string
  default = "ea2-sise-prestamos"
}

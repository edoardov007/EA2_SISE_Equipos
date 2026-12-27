data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/../lambda/app.py"
  output_path = "${path.module}/../dist/function.zip"
}

resource "aws_dynamodb_table" "prestamos" {
  name         = var.table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "id"
  attribute {
    name = "id"
    type = "S"
  }
}

resource "aws_iam_role" "lambda_exec" {
  name = "ea2-sise-lambda-role"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17",
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy" "lambda_data_access" {
  name = "ea2-prestamos-read-write"
  role = aws_iam_role.lambda_exec.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect   = "Allow",
      Action   = ["dynamodb:GetItem", "dynamodb:PutItem"],
      Resource = aws_dynamodb_table.prestamos.arn
    }]
  })
}

resource "aws_iam_role_policy" "lambda_logs" {
  name = "ea2-lambda-logs"
  role = aws_iam_role.lambda_exec.id
  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [{
      Effect   = "Allow",
      Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      Resource = "arn:aws:logs:*:*:log-group:/aws/lambda/${var.lambda_name}:*"
    }]
  })
}

resource "aws_lambda_function" "prestamos" {
  function_name    = var.lambda_name
  role             = aws_iam_role.lambda_exec.arn
  handler          = "app.handler"
  runtime          = "python3.12"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  timeout          = 15
  environment {
    variables = {
      TABLE_NAME   = aws_dynamodb_table.prestamos.name
      DDB_ENDPOINT = "http://floci:4566"
      AWS_REGION   = var.aws_region
    }
  }
  depends_on = [aws_iam_role_policy.lambda_data_access, aws_iam_role_policy.lambda_logs]
}

resource "aws_api_gateway_rest_api" "prestamos" {
  name = "ea2-sise-prestamos-api"
}

resource "aws_api_gateway_resource" "health" {
  rest_api_id = aws_api_gateway_rest_api.prestamos.id
  parent_id   = aws_api_gateway_rest_api.prestamos.root_resource_id
  path_part   = "health"
}
resource "aws_api_gateway_resource" "prestamos" {
  rest_api_id = aws_api_gateway_rest_api.prestamos.id
  parent_id   = aws_api_gateway_rest_api.prestamos.root_resource_id
  path_part   = "prestamos"
}
resource "aws_api_gateway_resource" "prestamo_id" {
  rest_api_id = aws_api_gateway_rest_api.prestamos.id
  parent_id   = aws_api_gateway_resource.prestamos.id
  path_part   = "{id}"
}

locals {
  routes = {
    health_get     = { resource_id = aws_api_gateway_resource.health.id, method = "GET" }
    prestamos_post = { resource_id = aws_api_gateway_resource.prestamos.id, method = "POST" }
    prestamo_get   = { resource_id = aws_api_gateway_resource.prestamo_id.id, method = "GET" }
  }
}
resource "aws_api_gateway_method" "routes" {
  for_each      = local.routes
  rest_api_id   = aws_api_gateway_rest_api.prestamos.id
  resource_id   = each.value.resource_id
  http_method   = each.value.method
  authorization = "NONE"
}
resource "aws_api_gateway_integration" "routes" {
  for_each                = local.routes
  rest_api_id             = aws_api_gateway_rest_api.prestamos.id
  resource_id             = each.value.resource_id
  http_method             = aws_api_gateway_method.routes[each.key].http_method
  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = "arn:aws:apigateway:${var.aws_region}:lambda:path/2015-03-31/functions/${aws_lambda_function.prestamos.arn}/invocations"
}
resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowApiGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.prestamos.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.prestamos.execution_arn}/*/*/*"
}
resource "aws_api_gateway_deployment" "prestamos" {
  rest_api_id = aws_api_gateway_rest_api.prestamos.id
  triggers = {
    redeployment = sha1(jsonencode([
      aws_api_gateway_resource.health.id,
      aws_api_gateway_resource.prestamos.id,
      aws_api_gateway_resource.prestamo_id.id,
      aws_api_gateway_method.routes,
      aws_api_gateway_integration.routes
    ]))
  }
  depends_on = [aws_api_gateway_integration.routes, aws_lambda_permission.api_gateway]
  lifecycle { create_before_destroy = true }
}
resource "aws_api_gateway_stage" "dev" {
  stage_name    = "dev"
  rest_api_id   = aws_api_gateway_rest_api.prestamos.id
  deployment_id = aws_api_gateway_deployment.prestamos.id
}

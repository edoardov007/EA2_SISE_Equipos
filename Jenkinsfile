pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds() }
  environment {
    AWS_ACCESS_KEY_ID = 'test'
    AWS_SECRET_ACCESS_KEY = 'test'
    AWS_DEFAULT_REGION = 'us-east-1'
    TF_VAR_floci_endpoint = 'http://floci:4566'
  }
  stages {
    stage('Checkout') { steps { checkout scm; sh 'git rev-parse HEAD' } }
    stage('Test') { steps { sh 'python3 -m unittest discover -s tests -v' } }
    stage('Package') { steps { sh 'python3 scripts/pack.py && python3 scripts/check_zip.py' } }
    stage('Terraform Init Validate Plan') {
      steps {
        sh 'terraform -chdir=infra init -input=false'
        sh 'terraform -chdir=infra fmt -check -recursive'
        sh 'terraform -chdir=infra validate'
        sh 'terraform -chdir=infra plan -input=false -out=ea2.tfplan'
      }
    }
    stage('Apply') { steps { sh 'terraform -chdir=infra apply -input=false -auto-approve ea2.tfplan' } }
    stage('Configure and Build Frontend') {
      steps {
        sh '''
          terraform -chdir=infra output -json > terraform-output.json
          python3 - <<'PY'
import json
x=json.load(open('terraform-output.json'))
open('.env','w').write('API_BASE_URL='+x['api_url_container']['value']+'\\n')
open('local-output.json','w').write(json.dumps({k:v['value'] for k,v in x.items()},indent=2))
PY
          docker compose up -d --build frontend
        '''
      }
    }
    stage('Smoke') {
      steps {
        sh '''
          API_URL=$(python3 -c "import json;print(json.load(open('local-output.json'))['api_url_host'])")
          python3 scripts/smoke.py "$API_URL"
        '''
      }
    }
  }
  post {
    success { archiveArtifacts artifacts: 'dist/function.zip,local-output.json', fingerprint: true }
    always { sh 'docker compose logs --no-color > compose.log || true'; archiveArtifacts artifacts: 'compose.log', allowEmptyArchive: true }
  }
}

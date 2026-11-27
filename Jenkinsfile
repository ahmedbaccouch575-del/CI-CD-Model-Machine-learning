pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    // Vérifie le dépôt Git toutes les minutes
    triggers { pollSCM('* * * * *') }

    environment {
        // ====== A ADAPTER ======
        DOCKERHUB_USER = 'ahmed0020'
        APP_HOST       = '16.170.232.50'
        // =======================
        PATH           = "C:\\Users\\ahmed\\AppData\\Local\\Programs\\Python\\Python312;C:\\Users\\ahmed\\AppData\\Local\\Programs\\Python\\Python312\\Scripts;C:\\Program Files\\Docker\\Docker\\resources\\bin;${env.PATH}"
        IMAGE_NAME     = "${DOCKERHUB_USER}/iris-api"
        APP_SERVER     = "ubuntu@${APP_HOST}"
        CONTAINER_NAME = 'iris-api'
        MIN_ACCURACY   = '0.90'
    }

    stages {

        // ---------- 1. Récupération du code ----------
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.IMAGE_TAG = env.GIT_COMMIT.take(7)
                }
                echo "Image : ${IMAGE_NAME}:${IMAGE_TAG}"
            }
        }

        // ---------- 2. Environnement Python ----------
        stage('Setup Python') {
            steps {
                bat '''
                    python -m venv .venv
                    .venv\\Scripts\\python -m pip install --upgrade pip
                    .venv\\Scripts\\python -m pip install -r requirements-dev.txt
                '''
            }
        }

        // ---------- 3. Lint ----------
        stage('Lint') {
            steps {
                bat '.venv\\Scripts\\python -m ruff check src tests'
            }
        }

        // ---------- 4. Tests unitaires + API ----------
        stage('Tests') {
            steps {
                bat '.venv\\Scripts\\python -m pytest -v'
            }
        }

        // ---------- 5. Entraînement du modèle ----------
        stage('Train') {
            steps {
                bat '.venv\\Scripts\\python src\\train.py'
            }
        }

        // ---------- 6. Quality gate (échoue si accuracy < seuil) ----------
        stage('Quality gate') {
            steps {
                bat '.venv\\Scripts\\python src\\evaluate.py'
            }
            post {
                success {
                    archiveArtifacts artifacts: 'model/**', fingerprint: true
                }
            }
        }

        // ---------- 7. Build de l'image Docker ----------
        stage('Build image') {
            steps {
                bat 'docker build -t %IMAGE_NAME%:%IMAGE_TAG% -t %IMAGE_NAME%:latest .'
            }
        }

        // ---------- 8. Smoke test du conteneur ----------
        stage('Smoke test') {
            steps {
                bat '''
                    docker rm -f smoke-test || exit /b 0
                '''
                bat 'docker run -d --name smoke-test -p 8001:8000 %IMAGE_NAME%:%IMAGE_TAG%'
                powershell '''
                    $ErrorActionPreference = 'Stop'
                    $ok = $false
                    for ($i = 0; $i -lt 15 -and -not $ok; $i++) {
                        try {
                            Invoke-RestMethod -Uri http://localhost:8001/health -TimeoutSec 5 | Out-Null
                            $ok = $true
                        } catch {
                            Start-Sleep -Seconds 2
                        }
                    }
                    if (-not $ok) {
                        docker logs smoke-test
                        exit 1
                    }
                    Invoke-RestMethod -Uri http://localhost:8001/health
                    $body = '{"features":[5.1,3.5,1.4,0.2]}'
                    Invoke-RestMethod -Uri http://localhost:8001/predict -Method Post -ContentType 'application/json' -Body $body
                    exit 0
                '''
            }
            post {
                always {
                    bat 'docker rm -f smoke-test || exit /b 0'
                }
            }
        }

        // ---------- 9. Push vers Docker Hub (main uniquement) ----------
        stage('Push Docker Hub') {
            when { expression { env.GIT_BRANCH == 'origin/main' || env.GIT_BRANCH == 'main' } }
            steps {
                withCredentials([usernamePassword(
                        credentialsId: 'ahmed0020',
                        usernameVariable: 'DH_USER',
                        passwordVariable: 'DH_TOKEN')]) {
                    powershell '''
                        $env:DH_TOKEN | docker login -u $env:DH_USER --password-stdin
                        if ($LASTEXITCODE -ne 0) { exit 1 }
                        docker push "$($env:IMAGE_NAME):$($env:IMAGE_TAG)"
                        if ($LASTEXITCODE -ne 0) { exit 1 }
                        docker push "$($env:IMAGE_NAME):latest"
                        if ($LASTEXITCODE -ne 0) { exit 1 }
                        exit 0
                    '''
                }
            }
            post {
                always {
                    bat 'docker logout || exit /b 0'
                }
            }
        }

        // ---------- 10. Déploiement sur AWS EC2 (main uniquement) ----------
        // NB : 'aws-creds' doit être un credential de type
        //      "SSH Username with private key" (sshagent ne marche pas sur Windows)
        stage('Deploy AWS EC2') {
            when { expression { env.GIT_BRANCH == 'origin/main' || env.GIT_BRANCH == 'main' } }
            steps {
                withCredentials([sshUserPrivateKey(
                        credentialsId: 'aws-creds',
                        keyFileVariable: 'SSH_KEY')]) {
                    bat '''
                        for /f "delims=" %%i in ('whoami') do icacls "%SSH_KEY%" /inheritance:r /grant:r "%%i:R"
                        ssh -i "%SSH_KEY%" -o StrictHostKeyChecking=no %APP_SERVER% "set -e; docker pull %IMAGE_NAME%:%IMAGE_TAG%; docker rm -f %CONTAINER_NAME% || true; docker run -d --name %CONTAINER_NAME% --restart unless-stopped -p 80:8000 %IMAGE_NAME%:%IMAGE_TAG%; docker image prune -f"
                    '''
                }
            }
        }

        // ---------- 11. Vérification après déploiement ----------
        stage('Verify deployment') {
            when { expression { env.GIT_BRANCH == 'origin/main' || env.GIT_BRANCH == 'main' } }
            steps {
                powershell '''
                    $ErrorActionPreference = 'Stop'
                    $ok = $false
                    for ($i = 0; $i -lt 15 -and -not $ok; $i++) {
                        try {
                            Invoke-RestMethod -Uri "http://$($env:APP_HOST)/health" -TimeoutSec 5 | Out-Null
                            $ok = $true
                        } catch {
                            Start-Sleep -Seconds 3
                        }
                    }
                    if (-not $ok) { exit 1 }
                    Invoke-RestMethod -Uri "http://$($env:APP_HOST)/health"
                    $body = '{"features":[5.1,3.5,1.4,0.2]}'
                    Invoke-RestMethod -Uri "http://$($env:APP_HOST)/predict" -Method Post -ContentType 'application/json' -Body $body
                    exit 0
                '''
            }
        }
    }

    post {
        success { echo 'Pipeline completed successfully' }
        failure { echo 'Pipeline failed' }
        always  { cleanWs() }
    }
}

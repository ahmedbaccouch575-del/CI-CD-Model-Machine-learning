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
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --upgrade pip
                    pip install -r requirements-dev.txt
                '''
            }
        }

        // ---------- 3. Lint ----------
        stage('Lint') {
            steps {
                sh '. .venv/bin/activate && ruff check src tests'
            }
        }

        // ---------- 4. Tests unitaires + API ----------
        stage('Tests') {
            steps {
                sh '. .venv/bin/activate && pytest -v'
            }
        }

        // ---------- 5. Entraînement du modèle ----------
        stage('Train') {
            steps {
                sh '. .venv/bin/activate && python src/train.py'
            }
        }

        // ---------- 6. Quality gate (échoue si accuracy < seuil) ----------
        stage('Quality gate') {
            steps {
                sh '. .venv/bin/activate && python src/evaluate.py'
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
                sh '''
                    docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest .
                '''
            }
        }

        // ---------- 8. Smoke test du conteneur ----------
        stage('Smoke test') {
            steps {
                sh '''
                    docker rm -f smoke-test || true
                    docker run -d --name smoke-test -p 8001:8000 ${IMAGE_NAME}:${IMAGE_TAG}

                    for i in $(seq 1 15); do
                        curl -sf http://localhost:8001/health && break
                        sleep 2
                    done

                    curl -sf http://localhost:8001/health
                    curl -sf -X POST http://localhost:8001/predict \
                        -H "Content-Type: application/json" \
                        -d '{"features":[5.1,3.5,1.4,0.2]}'
                '''
            }
            post {
                always {
                    sh 'docker rm -f smoke-test || true'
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
                    sh '''
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push ${IMAGE_NAME}:${IMAGE_TAG}
                        docker push ${IMAGE_NAME}:latest
                    '''
                }
            }
            post {
                always {
                    sh 'docker logout || true'
                }
            }
        }

        // ---------- 10. Déploiement sur AWS EC2 (main uniquement) ----------
        stage('Deploy AWS EC2') {
            when { expression { env.GIT_BRANCH == 'origin/main' || env.GIT_BRANCH == 'main' } }
            steps {
                sshagent(credentials: ['aws-creds']) {
                    sh '''
                        ssh -o StrictHostKeyChecking=no ${APP_SERVER} "set -e
                        docker pull ${IMAGE_NAME}:${IMAGE_TAG}
                        docker rm -f ${CONTAINER_NAME} || true
                        docker run -d --name ${CONTAINER_NAME} --restart unless-stopped -p 80:8000 ${IMAGE_NAME}:${IMAGE_TAG}
                        docker image prune -f"
                    '''
                }
            }
        }

        // ---------- 11. Vérification après déploiement ----------
        stage('Verify deployment') {
            when { expression { env.GIT_BRANCH == 'origin/main' || env.GIT_BRANCH == 'main' } }
            steps {
                sh '''
                    for i in $(seq 1 15); do
                        curl -sf http://${APP_HOST}/health && break
                        sleep 3
                    done
                    curl -sf http://${APP_HOST}/health
                    curl -sf -X POST http://${APP_HOST}/predict \
                        -H "Content-Type: application/json" \
                        -d '{"features":[5.1,3.5,1.4,0.2]}'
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

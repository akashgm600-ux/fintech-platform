
pipeline {

    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        timeout(time: 60, unit: 'MINUTES')
        buildDiscarder(logRotator(
            numToKeepStr: '20',
            artifactNumToKeepStr: '10'
        ))
    }

    environment {
        APP_NAME = 'fintech-platform'

        POSTGRES_PASSWORD = credentials('postgres-ci-password')

        COMPOSE_PROJECT_NAME = "fintech-ci-${BUILD_NUMBER}"

        FRONTEND_PORT = '18081'

        TRIVY_IMAGE = 'aquasec/trivy:0.76.2'

        ECR_REGISTRY = 'public.ecr.aws'

        ECR_REPOSITORY = 'public.ecr.aws/e1f6u2p1/fintech-platform-api'
    }

    stages {

        // 1. CHECKOUT

        stage('Checkout') {
            steps {
                echo 'Checking out source code...'

                deleteDir()
                script {
                    def scmVars = checkout scm
                    env.GIT_BRANCH = scmVars?.GIT_BRANCH ?: ''
                }
            }
        }

        // 2. SOURCE IDENTIFICATION

        stage('Identify Source Version') {
            steps {

                echo 'starting identifying...'
                
                script {
                    env.GIT_COMMIT_SHA = sh(
                        script: 'git rev-parse HEAD',
                        returnStdout: true
                    ).trim()

                    env.IMAGE_TAG = env.GIT_COMMIT_SHA.take(12)

                    env.BACKEND_IMAGE = "${env.APP_NAME}-backend:${env.IMAGE_TAG}"

                    env.FRONTEND_IMAGE = "${env.APP_NAME}-frontend:${env.IMAGE_TAG}"
                }

                echo "Application: ${env.APP_NAME}"
                echo "Commit: ${env.GIT_COMMIT_SHA}"
                echo "Image tag: ${env.IMAGE_TAG}"
            }
        }

        // 3. PREFLIGHT VALIDATION

        stage('Preflight Validation') {
            steps {
                echo 'Validating CI environment...'

                sh '''
                    set -eu

                    echo "Checking operating system..."
                    uname -a

                    echo "Checking Git..."
                    git --version

                    echo "Checking Docker..."
                    docker --version

                    echo "Checking Docker Compose..."
                    docker compose version

                    echo "Checking Docker daemon..."
                    docker info > /dev/null

                    echo "Checking Trivy..."
                    docker run --rm "$TRIVY_IMAGE" --version

                    echo "Preflight validation successful."
                '''
            }
        }

        // 4. BACKEND UNIT TESTS

        stage('Backend Unit Tests') {
            steps {
                echo 'Running backend unit tests...'

               
                sh '''
                    set -eu

                    mkdir -p backend/test-results

                    JENKINS_UID=$(id -u)
                    JENKINS_GID=$(id -g)

                    docker run --rm \
                        --user "${JENKINS_UID}:${JENKINS_GID}" \
                        -e HOME=/tmp \
                        -e PYTHONPATH=/app \
                        -e DATABASE_URL="postgresql+psycopg://test:test@localhost:5432/test_db" \
                        -v "$WORKSPACE/backend:/app" \
                        -w /app \
                        python:3.12-slim \
                    sh -c '
                        set -eu

                        python -m pip install \
                            --user \
                            --no-cache-dir \
                            -r requirements.txt \
                            -r requirements-dev.txt

                        python -m pytest -v \
                            --junitxml=test-results/pytest-results.xml
                    '
                '''
            }

            post {
                always {
                    junit(
                        testResults: 'backend/test-results/pytest-results.xml',
                        allowEmptyResults: true
                    )
                }
            }
        }

        // 5. SONARQUBE ANALYSIS

        stage('SonarQube Code Analysis') {
            when {
                expression { false }
            }
            steps {
                echo 'Running SonarQube analysis...'

                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('SonarQube-Server') {
                        sh """
                            "${scannerHome}/bin/sonar-scanner" \
                                -Dsonar.projectKey=fintech-platform \
                                -Dsonar.projectName="FinTech Platform" \
                                -Dsonar.sources=backend/app,frontend/src \
                                -Dsonar.tests=backend/tests \
                                -Dsonar.test.inclusions=backend/tests/**/*.py \
                                -Dsonar.sourceEncoding=UTF-8 \
                                -Dsonar.python.version=3.12
                        """
                    }
                }
            }
        }

        // 6. SONARQUBE QUALITY GATE

        stage('SonarQube Quality Gate') {
            when {
                expression { false }
            }
            steps {
                echo 'Waiting for SonarQube Quality Gate...'

                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }


        // 7. TRIVY FILESYSTEM SCAN

        stage('Trivy Filesystem Security Scan') {
            steps {
                echo 'Scanning source code and dependencies...'

                sh '''
                    set -eu

                    docker run --rm \
                        -v "$WORKSPACE:/workspace" \
                        -v trivy-cache:/root/.cache/ \
                        "$TRIVY_IMAGE" \
                        fs \
                        --scanners vuln,misconfig,secret \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        --format json \
                        --output /workspace/trivy-fs-report.json \
                        /workspace
                '''
            }
        }

        // 8. DOCKER IMAGE BUILD

        stage('Docker Image Build') {
            steps {
                echo 'Building backend and frontend images...'

                sh '''
                    set -eu

                    docker build --pull \
                        -t "$BACKEND_IMAGE" \
                        ./backend

                    docker build --pull \
                        -t "$FRONTEND_IMAGE" \
                        ./frontend

                    echo "Docker images built successfully."

                    docker image inspect "$BACKEND_IMAGE" > /dev/null
                    docker image inspect "$FRONTEND_IMAGE" > /dev/null
                '''
            }
        }

        // 9. TRIVY IMAGE SCAN

        stage('Trivy Container Image Scan') {
            steps {
                echo 'Scanning backend and frontend images...'

                sh '''
                    set -eu

                    echo "Scanning backend image..."

                    docker run --rm \
                        -v /var/run/docker.sock:/var/run/docker.sock \
                        -v "$WORKSPACE:/workspace" \
                        -v trivy-cache:/root/.cache/ \
                        "$TRIVY_IMAGE" \
                        image \
                        --scanners vuln \
                        --severity HIGH,CRITICAL \
                        --format json \
                        --output /workspace/trivy-backend-report.json \
                        "$BACKEND_IMAGE"

                    docker run --rm \
                        -v /var/run/docker.sock:/var/run/docker.sock \
                        -v trivy-cache:/root/.cache/ \
                        "$TRIVY_IMAGE" \
                        image \
                        --scanners vuln \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        "$BACKEND_IMAGE"

                    echo "Scanning frontend image..."

                    docker run --rm \
                        -v /var/run/docker.sock:/var/run/docker.sock \
                        -v "$WORKSPACE:/workspace" \
                        -v trivy-cache:/root/.cache/ \
                        "$TRIVY_IMAGE" \
                        image \
                        --scanners vuln \
                        --severity HIGH,CRITICAL \
                        --format json \
                        --output /workspace/trivy-frontend-report.json \
                        "$FRONTEND_IMAGE"

                    docker run --rm \
                        -v /var/run/docker.sock:/var/run/docker.sock \
                        -v trivy-cache:/root/.cache/ \
                        "$TRIVY_IMAGE" \
                        image \
                        --scanners vuln \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        "$FRONTEND_IMAGE"
                '''
            }
        }

        // 10. INTEGRATION TESTING

        stage('Docker Compose Integration Test') {
            steps {
                echo 'Validating Compose configuration...'

                sh '''
                    set -eu

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        config --quiet

                    echo "Starting application stack..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        up -d --no-build \
                        --wait \
                        --wait-timeout 120

                    echo "Checking service status..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        ps

                    echo "Checking PostgreSQL..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T db \
                        pg_isready \
                        -U "${POSTGRES_USER:-fintech_user}" \
                        -d "${POSTGRES_DB:-fintech_db}"

                    echo "Checking backend health..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T backend \
                        python -c \
                        'import urllib.request; print(urllib.request.urlopen("http://localhost:8000/health").status)'

                    echo "Checking backend readiness..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T backend \
                        python -c \
                        'import urllib.request; print(urllib.request.urlopen("http://localhost:8000/ready").status)'

                    echo "Checking frontend Nginx..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T frontend nginx -t

                    echo "Checking frontend HTTP response..."

                    docker run --rm \
                        --network "${COMPOSE_PROJECT_NAME}_default" \
                        curlimages/curl:8.12.1 \
                        -fsS http://frontend:8080/

                    echo "Checking frontend -> backend proxy..."

                    docker run --rm \
                        --network "${COMPOSE_PROJECT_NAME}_default" \
                        curlimages/curl:8.12.1 \
                        -fsS http://frontend:8080/health

                    echo "Integration tests completed successfully."
                '''
            }
        }

        // 11. PUSH TO AWS ECR

        stage('Push to AWS ECR') {
            when {
                expression {
                    env.BRANCH_NAME == 'main' ||
                    env.GIT_BRANCH == 'main' ||
                    env.GIT_BRANCH == 'origin/main'
                }
            }
            steps {
                echo "Pushing images to ${env.ECR_REPOSITORY}..."

                withCredentials([
                    string(credentialsId: 'aws-access-key-id', variable: 'AWS_ACCESS_KEY_ID'),
                    string(credentialsId: 'aws-secret-access-key', variable: 'AWS_SECRET_ACCESS_KEY')
                ]) {
                    sh '''
                        set -eu

                        DOCKER_CONFIG="$(mktemp -d)"
                        export DOCKER_CONFIG
                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT

                        docker run --rm \
                            -e AWS_ACCESS_KEY_ID \
                            -e AWS_SECRET_ACCESS_KEY \
                            amazon/aws-cli \
                            ecr-public get-login-password --region us-east-1 | \
                            docker login --username AWS --password-stdin "$ECR_REGISTRY"

                        for tag in "backend-${IMAGE_TAG}" "backend-latest"; do
                            docker tag "$BACKEND_IMAGE" "${ECR_REPOSITORY}:${tag}"
                            docker push "${ECR_REPOSITORY}:${tag}"
                        done

                        for tag in "frontend-${IMAGE_TAG}" "frontend-latest"; do
                            docker tag "$FRONTEND_IMAGE" "${ECR_REPOSITORY}:${tag}"
                            docker push "${ECR_REPOSITORY}:${tag}"
                        done
                    '''
                }
            }
        }

        // 12. BUILD SUMMARY

        stage('Build Summary') {
            steps {
                echo 'CI pipeline completed successfully.'

                echo "Application: ${env.APP_NAME}"
                echo "Git commit: ${env.GIT_COMMIT_SHA}"
                echo "Backend image: ${env.BACKEND_IMAGE}"
                echo "Frontend image: ${env.FRONTEND_IMAGE}"

                script {
                    if (env.BRANCH_NAME == 'main' || env.GIT_BRANCH == 'main' || env.GIT_BRANCH == 'origin/main') {
                        echo "ECR backend tags: ${env.ECR_REPOSITORY}:backend-${env.IMAGE_TAG}, ${env.ECR_REPOSITORY}:backend-latest"
                        echo "ECR frontend tags: ${env.ECR_REPOSITORY}:frontend-${env.IMAGE_TAG}, ${env.ECR_REPOSITORY}:frontend-latest"
                    }
                }
            }
        }
    }

    // POST BUILD ACTIONS

    post {

        success {
            echo 'SUCCESS: All CI and security gates passed.'
        }

        failure {
            echo 'FAILURE: CI pipeline failed. Check the failed stage.'
        }

        always {

            echo 'Collecting diagnostic information...'

            script {

                if (fileExists('docker-compose.yml')) {

                    if (currentBuild.currentResult != 'SUCCESS') {

                        sh(
                            script: '''
                                docker compose \
                                    --project-name "$COMPOSE_PROJECT_NAME" \
                                    ps

                                docker compose \
                                    --project-name "$COMPOSE_PROJECT_NAME" \
                                    logs --no-color
                            ''',
                            returnStatus: true
                        )
                    }

                    echo 'Cleaning CI Docker resources...'

                    int cleanupStatus = sh(
                        script: '''
                            docker compose \
                                --project-name "$COMPOSE_PROJECT_NAME" \
                                down -v --remove-orphans
                        ''',
                        returnStatus: true
                    )

                    if (cleanupStatus != 0) {
                        echo 'WARNING: Docker Compose cleanup failed.'
                    }
                }
            }

            archiveArtifacts(
                artifacts: 'trivy-*-report.json',
                allowEmptyArchive: true
            )

            echo 'Post-build actions completed.'
        }
    }
}


pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        timeout(time: 60, unit: 'MINUTES')
        buildDiscarder(
            logRotator(
                numToKeepStr: '20',
                artifactNumToKeepStr: '10'
            )
        )
    }

    environment {
        APP_NAME = 'fintech-platform'

        // Jenkins credentials
        POSTGRES_PASSWORD = credentials('postgres-ci-password')

        // CI configuration
        POSTGRES_USER = 'fintech_user'
        POSTGRES_DB = 'fintech_db'
        FRONTEND_PORT = '18081'

        // Unique Compose project for every Jenkins build
        COMPOSE_PROJECT_NAME = "fintech-ci-${BUILD_NUMBER}"

        // Image names must match docker-compose.yml
        BACKEND_IMAGE = ''
        FRONTEND_IMAGE = ''
        IMAGE_TAG = ''
        GIT_COMMIT_SHA = ''
    }

    stages {

        // --------------------------------------------------
        // 1. CHECKOUT
        // --------------------------------------------------

        stage('Checkout') {
            steps {
                echo 'Checking out source code from GitHub...'

                checkout scm
            }
        }

        // --------------------------------------------------
        // 2. IDENTIFY SOURCE VERSION
        // --------------------------------------------------

        stage('Identify Source Version') {
            steps {
                script {
                    env.GIT_COMMIT_SHA = sh(
                        script: 'git rev-parse HEAD',
                        returnStdout: true
                    ).trim()

                    env.IMAGE_TAG = env.GIT_COMMIT_SHA.take(12)

                    env.BACKEND_IMAGE =
                        "fintech-backend:${env.IMAGE_TAG}"

                    env.FRONTEND_IMAGE =
                        "fintech-frontend:${env.IMAGE_TAG}"
                }

                echo "Application: ${env.APP_NAME}"
                echo "Commit SHA: ${env.GIT_COMMIT_SHA}"
                echo "Image Tag: ${env.IMAGE_TAG}"
                echo "Backend Image: ${env.BACKEND_IMAGE}"
                echo "Frontend Image: ${env.FRONTEND_IMAGE}"
            }
        }

        // --------------------------------------------------
        // 3. PREFLIGHT VALIDATION
        // --------------------------------------------------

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

                    echo "Checking Trivy container..."
                    docker run --rm \
                        aquasec/trivy:0.76.2 \
                        --version

                    echo "Preflight validation successful."
                '''
            }
        }

        // --------------------------------------------------
        // 4. BACKEND UNIT TESTS
        // --------------------------------------------------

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

                            export PYTHONPATH=/app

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

        // --------------------------------------------------
        // 5. SONARQUBE CODE ANALYSIS
        // --------------------------------------------------

        stage('SonarQube Code Analysis') {
            steps {
                echo 'Running SonarQube static code analysis...'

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

        // --------------------------------------------------
        // 6. SONARQUBE QUALITY GATE
        // --------------------------------------------------

        stage('SonarQube Quality Gate') {
            steps {
                echo 'Waiting for SonarQube Quality Gate...'

                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        // --------------------------------------------------
        // 7. TRIVY FILESYSTEM SECURITY SCAN
        // --------------------------------------------------

        stage('Trivy Filesystem Security Scan') {
            steps {
                echo 'Scanning source code for vulnerabilities, secrets and misconfigurations...'

                sh '''
                    set -eu

                    mkdir -p "$WORKSPACE/.trivy-cache"

                    JENKINS_UID=$(id -u)
                    JENKINS_GID=$(id -g)

                    docker run --rm \
                        --user "${JENKINS_UID}:${JENKINS_GID}" \
                        -e HOME=/tmp \
                        -v "$WORKSPACE:/workspace" \
                        -v "$WORKSPACE/.trivy-cache:/tmp/trivy-cache" \
                        -w /workspace \
                        aquasec/trivy:0.76.2 \
                        fs \
                        --cache-dir /tmp/trivy-cache \
                        --scanners vuln,misconfig,secret \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        --format json \
                        --output /workspace/trivy-fs-report.json \
                        --skip-dirs .git \
                        --skip-dirs .venv \
                        --skip-dirs node_modules \
                        /workspace
                '''
            }
        }

        // --------------------------------------------------
        // 8. DOCKER IMAGE BUILD
        // --------------------------------------------------

        stage('Docker Image Build') {
            steps {
                echo 'Building application Docker images...'

                sh '''
                    set -eu

                    echo "Building backend image..."

                    docker build --pull \
                        -t "$BACKEND_IMAGE" \
                        ./backend

                    echo "Building frontend image..."

                    docker build --pull \
                        -t "$FRONTEND_IMAGE" \
                        ./frontend

                    echo "Verifying Docker images..."

                    docker image inspect "$BACKEND_IMAGE" > /dev/null
                    docker image inspect "$FRONTEND_IMAGE" > /dev/null

                    docker images
                '''
            }
        }

        // --------------------------------------------------
        // 9. TRIVY CONTAINER IMAGE SCAN
        // --------------------------------------------------

        stage('Trivy Container Image Scan') {
            steps {
                echo 'Scanning Docker images for vulnerabilities...'

                sh '''
                    set -eu

                    mkdir -p "$WORKSPACE/.trivy-cache"

                    JENKINS_UID=$(id -u)
                    JENKINS_GID=$(id -g)
                    DOCKER_GID=$(stat -c '%g' /var/run/docker.sock)

                    echo "Scanning backend image..."

                    docker run --rm \
                        --user "${JENKINS_UID}:${JENKINS_GID}" \
                        --group-add "$DOCKER_GID" \
                        -e HOME=/tmp \
                        -v /var/run/docker.sock:/var/run/docker.sock \
                        -v "$WORKSPACE:/workspace" \
                        -v "$WORKSPACE/.trivy-cache:/tmp/trivy-cache" \
                        aquasec/trivy:0.76.2 \
                        image \
                        --cache-dir /tmp/trivy-cache \
                        --scanners vuln \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        --format json \
                        --output /workspace/trivy-backend-report.json \
                        "$BACKEND_IMAGE"

                    echo "Scanning frontend image..."

                    docker run --rm \
                        --user "${JENKINS_UID}:${JENKINS_GID}" \
                        --group-add "$DOCKER_GID" \
                        -e HOME=/tmp \
                        -v /var/run/docker.sock:/var/run/docker.sock \
                        -v "$WORKSPACE:/workspace" \
                        -v "$WORKSPACE/.trivy-cache:/tmp/trivy-cache" \
                        aquasec/trivy:0.76.2 \
                        image \
                        --cache-dir /tmp/trivy-cache \
                        --scanners vuln \
                        --severity HIGH,CRITICAL \
                        --exit-code 1 \
                        --format json \
                        --output /workspace/trivy-frontend-report.json \
                        "$FRONTEND_IMAGE"
                '''
            }
        }

        // --------------------------------------------------
        // 10. DOCKER COMPOSE INTEGRATION TEST
        // --------------------------------------------------

        stage('Docker Compose Integration Test') {
            steps {
                echo 'Starting application containers for integration testing...'

                sh '''
                    set -eu

                    echo "Validating Docker Compose configuration..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        config --quiet

                    echo "Starting application..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        up -d \
                        --no-build \
                        --wait \
                        --wait-timeout 120

                    echo "Checking container status..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        ps

                    echo "Checking PostgreSQL..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T db \
                        pg_isready \
                        -U "$POSTGRES_USER" \
                        -d "$POSTGRES_DB"

                    echo "Checking backend health endpoint..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T backend \
                        python -c '
import urllib.request
response = urllib.request.urlopen(
    "http://localhost:8000/health",
    timeout=10
)
print("Backend HTTP status:", response.status)
assert response.status == 200
'

                    echo "Checking frontend Nginx configuration..."

                    docker compose \
                        --project-name "$COMPOSE_PROJECT_NAME" \
                        exec -T frontend \
                        nginx -t

                    echo "Checking frontend HTTP response..."

                    docker run --rm \
                        --network "${COMPOSE_PROJECT_NAME}_default" \
                        curlimages/curl:8.12.1 \
                        -fsS http://frontend/

                    echo "Integration tests completed successfully."
                '''
            }
        }

        // --------------------------------------------------
        // 11. BUILD SUMMARY
        // --------------------------------------------------

        stage('Build Summary') {
            steps {
                echo 'Generating build summary...'

                sh '''
                    echo "===================================="
                    echo "       FINTECH PLATFORM CI"
                    echo "===================================="

                    echo "Application: $APP_NAME"
                    echo "Git Commit: $GIT_COMMIT_SHA"
                    echo "Image Tag: $IMAGE_TAG"

                    echo "Backend Image: $BACKEND_IMAGE"
                    echo "Frontend Image: $FRONTEND_IMAGE"

                    echo "Build Number: $BUILD_NUMBER"

                    echo "===================================="
                    echo "All pipeline stages completed."
                    echo "===================================="
                '''
            }
        }
    }

    // ------------------------------------------------------
    // POST BUILD ACTIONS
    // ------------------------------------------------------

    post {

        success {
            echo '''
            ====================================
            FINTECH PLATFORM CI: SUCCESS
            ====================================
            Unit tests passed.
            SonarQube Quality Gate passed.
            Trivy security scans passed.
            Docker images built.
            Integration tests passed.
            ====================================
            '''
        }

        failure {
            echo '''
            ====================================
            FINTECH PLATFORM CI: FAILED
            ====================================
            Check the failed stage and console logs.
            ====================================
            '''
        }

        always {
            script {

                echo 'Executing pipeline cleanup...'

                if (fileExists('docker-compose.yml')) {

                    if (currentBuild.currentResult != 'SUCCESS') {

                        echo 'Collecting application diagnostics...'

                        sh(
                            script: '''
                                docker compose \
                                    --project-name "$COMPOSE_PROJECT_NAME" \
                                    ps || true

                                docker compose \
                                    --project-name "$COMPOSE_PROJECT_NAME" \
                                    logs --no-color || true
                            ''',
                            returnStatus: true
                        )
                    }

                    echo 'Stopping CI application containers...'

                    sh(
                        script: '''
                            docker compose \
                                --project-name "$COMPOSE_PROJECT_NAME" \
                                down --remove-orphans
                        ''',
                        returnStatus: true
                    )
                }

                echo 'Archiving security scan reports...'

                archiveArtifacts(
                    artifacts: 'trivy-*-report.json',
                    allowEmptyArchive: true
                )

                echo 'Pipeline cleanup completed.'
            }
        }
    }
}

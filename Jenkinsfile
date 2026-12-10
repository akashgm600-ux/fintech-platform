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

        GITOPS_ONLY_COMMIT = 'false'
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
                echo 'Identifying source version...'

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

        // 3. DETECT GITOPS-ONLY COMMITS BEFORE RUNNING CI
        stage('Detect GitOps-only commit') {
            steps {
                script {
                    def previousCommit =
                        env.GIT_PREVIOUS_SUCCESSFUL_COMMIT?.trim()

                    if (previousCommit) {
                        def changedFiles = sh(
                            script: "git diff --name-only ${previousCommit} HEAD",
                            returnStdout: true
                        ).trim()

                        def files = changedFiles
                            ? changedFiles.readLines()
                            : []

                        def gitOpsOnly = !files.isEmpty() &&
                            files.every {
                                it.startsWith('deployment/')
                            }

                        env.GITOPS_ONLY_COMMIT =
                            gitOpsOnly ? 'true' : 'false'
                    } else {
                        env.GITOPS_ONLY_COMMIT = 'false'
                    }

                    echo "GitOps-only commit: ${env.GITOPS_ONLY_COMMIT}"
                }
            }
        }

        // 4. PREFLIGHT VALIDATION
        stage('Preflight Validation') {
            when {
                expression { env.GITOPS_ONLY_COMMIT != 'true' }
            }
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

        // 5. BACKEND UNIT TESTS
        stage('Backend Unit Tests') {
            when {
                expression { env.GITOPS_ONLY_COMMIT != 'true' }
            }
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

        // 6. SONARQUBE CODE ANALYSIS - INTENTIONALLY DISABLED FOR NOW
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

        // 7. SONARQUBE QUALITY GATE - INTENTIONALLY DISABLED FOR NOW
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

        // 8. TRIVY FILESYSTEM SECURITY SCAN
        stage('Trivy Filesystem Security Scan') {
            when {
                expression { env.GITOPS_ONLY_COMMIT != 'true' }
            }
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

        // 9. DOCKER IMAGE BUILD
        stage('Docker Image Build') {
            when {
                expression { env.GITOPS_ONLY_COMMIT != 'true' }
            }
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

        // 10. TRIVY CONTAINER IMAGE SCAN
        stage('Trivy Container Image Scan') {
            when {
                expression { env.GITOPS_ONLY_COMMIT != 'true' }
            }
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

        // 11. DOCKER COMPOSE INTEGRATION TEST
        stage('Docker Compose Integration Test') {
            when {
                expression { env.GITOPS_ONLY_COMMIT != 'true' }
            }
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

        // 12. PUSH VERSIONED IMAGES TO AWS ECR (MAIN BRANCH ONLY)
        stage('Push to AWS ECR') {
            when {
                expression {
                    env.GITOPS_ONLY_COMMIT != 'true' &&
                    (
                        env.BRANCH_NAME == 'main' ||
                        env.GIT_BRANCH == 'main' ||
                        env.GIT_BRANCH == 'origin/main'
                    )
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

        // 13. UPDATE DEV GITOPS MANIFEST AFTER SUCCESSFUL ECR PUSH
        stage('Update GitOps Manifest') {
            when {
                expression {
                    env.GITOPS_ONLY_COMMIT != 'true' &&
                    (
                        env.BRANCH_NAME == 'main' ||
                        env.GIT_BRANCH == 'main' ||
                        env.GIT_BRANCH == 'origin/main'
                    )
                }
            }
            steps {
                echo 'Updating Dev Kustomize image tags...'

                withCredentials([
                    usernamePassword(
                        credentialsId: 'github-write-token',
                        usernameVariable: 'GITHUB_USERNAME',
                        passwordVariable: 'GITHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu

                        MANIFEST="deployment/kubernetes/overlays/dev/kustomization.yaml"

                        test -f "$MANIFEST"

                        sed -i -E \
                            "s|newTag: backend-[^[:space:]]+|newTag: backend-${IMAGE_TAG}|" \
                            "$MANIFEST"

                        sed -i -E \
                            "s|newTag: frontend-[^[:space:]]+|newTag: frontend-${IMAGE_TAG}|" \
                            "$MANIFEST"

                        echo "Updated GitOps manifest:"
                        git diff -- "$MANIFEST"

                        if git diff --quiet -- "$MANIFEST"; then
                            echo "No GitOps manifest changes required."
                            exit 0
                        fi

                        git config user.name "Jenkins CI"
                        git config user.email "jenkins-bot@users.noreply.github.com"

                        git add "$MANIFEST"
                        git commit -m "chore(gitops): update Dev images to ${IMAGE_TAG}"

                        git remote set-url origin \
                            "https://github.com/akashgm600-ux/fintech-platform.git"

                        ASKPASS_SCRIPT="$(mktemp)"
                        trap 'rm -f "$ASKPASS_SCRIPT"' EXIT

                        cat > "$ASKPASS_SCRIPT" <<'ASKPASS'
#!/bin/sh
case "$1" in
    *Username*) printf '%s\n' "$GITHUB_USERNAME" ;;
    *Password*) printf '%s\n' "$GITHUB_TOKEN" ;;
    *) exit 1 ;;
esac
ASKPASS

                        chmod 700 "$ASKPASS_SCRIPT"

                        GIT_ASKPASS="$ASKPASS_SCRIPT" \
                        GIT_TERMINAL_PROMPT=0 \
                        git push origin HEAD:refs/heads/main

                        echo "GitOps manifest pushed to GitHub successfully."
                    '''
                }
            }
        }

        // 14. BUILD SUMMARY
        stage('Build Summary') {
            steps {
                script {
                    if (env.GITOPS_ONLY_COMMIT == 'true') {
                        echo 'GitOps-only commit detected. CI stages skipped.'
                    } else {
                        echo 'CI pipeline completed successfully.'
                    }

                    echo "Application: ${env.APP_NAME}"
                    echo "Git commit: ${env.GIT_COMMIT_SHA}"

                    if (env.GITOPS_ONLY_COMMIT != 'true' &&
                        (env.BRANCH_NAME == 'main' ||
                        env.GIT_BRANCH == 'main' ||
                        env.GIT_BRANCH == 'origin/main')) {

                        echo "Backend ECR: ${env.ECR_REPOSITORY}:backend-${env.IMAGE_TAG}"
                        echo "Frontend ECR: ${env.ECR_REPOSITORY}:frontend-${env.IMAGE_TAG}"
                        echo 'Dev GitOps manifest updated.'
                    }
                }
            }
        }
    }

    // POST BUILD ACTIONS
    post {
        success {
            echo 'SUCCESS: Pipeline completed successfully.'
        }

        failure {
            echo 'FAILURE: Pipeline failed. Check the failed stage.'
        }

        always {
            echo 'Collecting diagnostic information...'

            script {
                if (env.GITOPS_ONLY_COMMIT != 'true' && fileExists('docker-compose.yml')) {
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

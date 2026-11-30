
pipeline {
    agent any

    options {
        timestamps()
    }

    environment {
        APP_NAME = 'fintech-platform'
    }

    stages {

        stage('Checkout') {
            steps {
                echo 'Checking out source code...'
                checkout scm
            }
        }

        stage('Validate Docker Compose') {
            steps {
                echo 'Validating Docker Compose configuration...'
                bat 'docker compose config --quiet'
            }
        }

        stage('Build Backend Image') {
            steps {
                echo 'Building backend Docker image...'
                bat 'docker compose build backend'
            }
        }

        stage('Build Frontend Image') {
            steps {
                echo 'Building frontend Docker image...'
                bat 'docker compose build frontend'
            }
        }

        stage('CI Completed') {
            steps {
                echo 'FinTech CI pipeline completed successfully!'
            }
        }
    }

    post {
        success {
            echo 'SUCCESS: Application images built successfully.'
        }

        failure {
            echo 'FAILURE: Check the Jenkins console output.'
        }

        always {
            echo 'CI pipeline execution finished.'
        }
    }
}

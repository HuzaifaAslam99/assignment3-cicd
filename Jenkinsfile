pipeline {
    agent any

    environment {
        APP_IMAGE       = "assignment3-web:${env.BUILD_NUMBER}"
        TEST_IMAGE      = "assignment3-selenium:${env.BUILD_NUMBER}"
        DOCKER_NETWORK  = "app_net"
        DB_CONTAINER    = "assignment3-db"
        APP_CONTAINER   = "assignment3-app"
        APP_PORT        = "5000"
        REPORT_DIR      = "${WORKSPACE}\\reports"
        REPORT_FILE     = "${WORKSPACE}\\reports\\report.xml"
        NOTIFY_EMAIL    = "your-email@example.com"
    }

    options {
        timestamps()
    }

    stages {
        stage('Code Linting') {
            steps {
                checkout scm
                bat '''
                    if not exist "%REPORT_DIR%" mkdir "%REPORT_DIR%"
                    python -m pip install --quiet flake8
                    flake8 app tests --max-line-length=120 --tee --output-file="%WORKSPACE%\\lint-report.txt"
                '''
            }
            post {
                always {
                    archiveArtifacts artifacts: 'lint-report.txt', allowEmptyArchive: true
                }
            }
        }

        stage('Code Build') {
            steps {
                bat '''
                    python -m py_compile app\\app.py
                    python -m pip install --quiet -r app\\requirements.txt
                '''
            }
        }

        stage('Containerized Deployment') {
            steps {
                bat '''
                    docker network inspect %DOCKER_NETWORK% >nul 2>&1 || docker network create %DOCKER_NETWORK%
                    docker rm -f %APP_CONTAINER% %DB_CONTAINER% >nul 2>&1 || exit /b 0

                    docker run -d ^
                        --name %DB_CONTAINER% ^
                        --network %DOCKER_NETWORK% ^
                        -e MYSQL_ROOT_PASSWORD=rootpass ^
                        -e MYSQL_DATABASE=appdb ^
                        -e MYSQL_USER=appuser ^
                        -e MYSQL_PASSWORD=apppass ^
                        mysql:8.0

                    echo Waiting for MySQL container to accept connections...
                    :wait_db
                    docker exec %DB_CONTAINER% mysqladmin ping -h "localhost" -uroot -prootpass --silent >nul 2>&1
                    if errorlevel 1 (
                        timeout /t 2 /nobreak >nul
                        goto wait_db
                    )

                    docker build -t %APP_IMAGE% .\\app

                    docker run -d ^
                        --name %APP_CONTAINER% ^
                        --network %DOCKER_NETWORK% ^
                        -p %APP_PORT%:5000 ^
                        -e DB_HOST=%DB_CONTAINER% ^
                        -e DB_NAME=appdb ^
                        -e DB_USER=appuser ^
                        -e DB_PASSWORD=apppass ^
                        %APP_IMAGE%

                    timeout /t 3 /nobreak >nul
                    curl -sf http://localhost:%APP_PORT%/health
                '''
            }
        }

        stage('Containerized Selenium Testing') {
            steps {
                bat '''
                    docker build -t %TEST_IMAGE% .\\tests

                    docker run --rm ^
                        --network %DOCKER_NETWORK% ^
                        -e APP_URL="http://%APP_CONTAINER%:5000" ^
                        -v "%REPORT_DIR%:/reports" ^
                        %TEST_IMAGE%
                '''
            }
        }
    }

    post {
        always {
            bat '''
                if not exist "%REPORT_FILE%" (
                    (
                      echo ^<?xml version="1.0" encoding="utf-8"?^>
                      echo ^<testsuite name="selenium" tests="1" failures="0" errors="1" time="0"^>
                      echo   ^<testcase classname="pipeline" name="selenium_execution"^>
                      echo     ^<error message="Selenium report was not generated prior to failure"/^>
                      echo   ^</testcase^>
                      echo ^</testsuite^>
                    ) > "%REPORT_FILE%"
                )
            '''
            archiveArtifacts artifacts: 'reports/report.xml', fingerprint: true

            emailext(
                to: "${NOTIFY_EMAIL}",
                subject: "Jenkins Build #${env.BUILD_NUMBER} - ${currentBuild.currentResult}: ${env.JOB_NAME}",
                body: """
                    <p><b>Pipeline Execution Summary</b></p>
                    <ul>
                      <li><b>Build Number:</b> #${env.BUILD_NUMBER}</li>
                      <li><b>Status:</b> ${currentBuild.currentResult}</li>
                      <li><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></li>
                    </ul>
                    <p>The JUnit XML test report (<code>report.xml</code>) is attached.</p>
                """,
                mimeType: 'text/html',
                attachmentsPattern: 'reports/report.xml'
            )
        }
        cleanup {
            bat 'docker rm -f %APP_CONTAINER% %DB_CONTAINER% >nul 2>&1 || exit /b 0'
        }
    }
}
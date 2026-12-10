pipeline {
    agent any

    environment {
        WORKSPACE_DIR = "${env.WORKSPACE}"
        REPORTS_DIR   = "${env.WORKSPACE}\\reports"
        DB_CONTAINER  = "assignment3-db"
        APP_CONTAINER = "assignment3-app"
        DOCKER_NET    = "app_net"
        MYSQL_ROOT_PW = "rootpass"
        MYSQL_DB      = "appdb"
        MYSQL_USER    = "appuser"
        MYSQL_PW      = "apppass"
    }

    stages {
        stage('Code Linting') {
            steps {
                bat """
                    if not exist "%REPORTS_DIR%" mkdir "%REPORTS_DIR%"
                    python -m pip install --quiet flake8
                    flake8 app tests --max-line-length=120 --tee --output-file="%WORKSPACE_DIR%\\lint-report.txt"
                """
            }
            post {
                always {
                    archiveArtifacts artifacts: 'lint-report.txt,reports/**', allowEmptyArchive: true
                }
            }
        }

        stage('Code Build') {
            steps {
                bat """
                    python -m py_compile app\\app.py
                    python -m pip install --quiet -r app\\requirements.txt
                """
            }
        }

        stage('Containerized Deployment') {
            steps {
                bat """
                    docker network inspect %DOCKER_NET% 1>nul 2>&1 || docker network create %DOCKER_NET%
                    docker rm -f %APP_CONTAINER% %DB_CONTAINER% 1>nul 2>&1 || exit /b 0

                    docker run -d ^
                      --name %DB_CONTAINER% ^
                      --network %DOCKER_NET% ^
                      -e MYSQL_ROOT_PASSWORD=%MYSQL_ROOT_PW% ^
                      -e MYSQL_DATABASE=%MYSQL_DB% ^
                      -e MYSQL_USER=%MYSQL_USER% ^
                      -e MYSQL_PASSWORD=%MYSQL_PW% ^
                      mysql:8.0

                    ping -n 16 127.0.0.1 >nul
                """
            }
        }

        stage('Containerized Selenium Testing') {
            steps {
                bat """
                    if exist "app\\Dockerfile" (
                      docker build -t %APP_CONTAINER%:latest -f app\\Dockerfile app
                      docker run -d --name %APP_CONTAINER% --network %DOCKER_NET% -p 5000:5000 ^
                        -e DB_HOST=%DB_CONTAINER% ^
                        -e DB_NAME=%MYSQL_DB% ^
                        -e DB_USER=%MYSQL_USER% ^
                        -e DB_PASSWORD=%MYSQL_PW% ^
                        %APP_CONTAINER%:latest
                      ping -n 6 127.0.0.1 >nul
                      docker ps -a
                      docker logs %APP_CONTAINER%
                    )
                    set "APP_URL=http://127.0.0.1:5000"
                    pytest --junitxml="%REPORTS_DIR%\\report.xml"
                """
            }
        }
    }

    post {
        always {
            bat """
                if not exist "%REPORTS_DIR%\\report.xml" (
                  (
                    echo ^<?xml version="1.0" encoding="utf-8"?^>
                    echo ^<testsuite name="selenium" tests="1" failures="0" errors="1" time="0"^>
                    echo   ^<testcase classname="pipeline" name="selenium_execution"^>
                    echo     ^<error message="Selenium report was not generated prior to failure"/^>
                    echo   ^</testcase^>
                    echo ^</testsuite^>
                  ) 1>"%REPORTS_DIR%\\report.xml"
                )
            """
            archiveArtifacts artifacts: 'lint-report.txt,reports/**', allowEmptyArchive: true
            junit testResults: 'reports\\report.xml', allowEmptyResults: true
            bat """
                docker rm -f %APP_CONTAINER% %DB_CONTAINER% 1>nul 2>&1 || exit /b 0
            """
        }
    }
}
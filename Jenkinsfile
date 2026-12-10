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
                      --health-cmd="mysqladmin ping -h localhost -uroot -p%MYSQL_ROOT_PW% --silent" ^
                      --health-interval=3s ^
                      --health-timeout=5s ^
                      --health-retries=20 ^
                      mysql:8.0

                    echo Waiting for MySQL container to become healthy...
                    set /a retries=0
                    :wait_db
                    for /f "delims=" %%H in ('docker inspect --format="{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}" %DB_CONTAINER% 2^>nul') do set "DB_STATUS=%%H"
                    if /I "%DB_STATUS%"=="healthy" goto db_ready
                    if /I "%DB_STATUS%"=="running" (
                      set /a retries+=1
                      if %retries% GEQ 45 (
                        echo ERROR: MySQL container did not become healthy in time.
                        docker logs %DB_CONTAINER%
                        exit /b 1
                      )
                      timeout /t 2 /nobreak 1>nul
                      goto wait_db
                    )
                    echo ERROR: MySQL container is not running (status: %DB_STATUS%).
                    docker logs %DB_CONTAINER%
                    exit /b 1

                    :db_ready
                    echo MySQL is ready.
                """
            }
        }

        stage('Containerized Selenium Testing') {
            steps {
                bat """
                    if exist "Dockerfile" (
                      docker build -t %APP_CONTAINER%:latest .
                      docker run -d --name %APP_CONTAINER% --network %DOCKER_NET% -p 5000:5000 %APP_CONTAINER%:latest
                    )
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
# ДЗ 5


## Как запустить

1.  **Сгенерировать сертификат:**
    ```bash
    openssl req -x509 -newkey rsa:2048 -nodes -keyout server.key -out server.crt -days 365
    ```
    (При запросе `Common Name` ввести `localhost`).

2.  **Запустить сервер (в одном терминале):**
    ```bash
    python3 app_tls.py server --cert server.crt --key server.key
    ```

3.  **Запустить клиент (в другом терминале):**
    ```bash
    export SSLKEYLOGFILE=./sslkeys.log
    python3 app_tls.py client --ca-cert server.crt
    ```

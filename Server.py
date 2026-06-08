import socket
import logging
import base64  # Tambahkan ini untuk membaca password terenkripsi dari browser

# 1. Setup Logging agar mencatat aktivitas ke file dan terminal
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("server_activity.log"),
        logging.StreamHandler()
    ]
)

# --- TAMBAHKAN DATA LOGIN DI SINI ---
VALID_USER = "admin"
VALID_PASSWORD = "password123"

# Fungsi untuk memeriksa apakah client mengirimkan username & password yang benar
def check_authentication(request_headers):
    for line in request_headers:
        if line.startswith("Authorization: Basic "):
            encoded_credentials = line.split("Basic ")[1].strip()
            decoded_bytes = base64.b64decode(encoded_credentials)
            decoded_str = decoded_bytes.decode('utf-8')  # formatnya "username:password"
            
            if ":" in decoded_str:
                username, password = decoded_str.split(":", 1)
                if username == VALID_USER and password == VALID_PASSWORD:
                    return True
    return False


# 2. Setup Socket Dasar
HOST = '127.0.0.1'
PORT = 8080

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind((HOST, PORT))
server_socket.listen(5)

logging.info(f"Server berhasil diinisialisasi di http://{HOST}:{PORT}")

# --- TAMBAHKAN LOOP UTAMA DI BAWAH INI ---
# Loop ini menjaga agar server terus berjalan menerima koneksi
while True:
    client_socket, client_address = server_socket.accept()
    logging.info(f"Koneksi baru diterima dari {client_address}")
    
    try:
        # Terima data kiriman dari browser/client
        request_data = client_socket.recv(1024).decode('utf-8')
        if not request_data:
            continue
        
        # Pecah request per baris
        lines = request_data.split("\r\n")
        request_line = lines[0]
        logging.info(f"Request Line: {request_line}")
        
        # Ambil metode (GET/POST) dan path dari baris pertama request
        parts = request_line.split(" ")
        if len(parts) < 2:
            continue
        method, path = parts[0], parts[1]
        
        # 3. Validasi Autentikasi
        if not check_authentication(lines):
            logging.warning(f"Akses ditolak untuk {client_address} (Unauthorized)")
            # Kirim response 401 agar browser memunculkan pop-up login
            response = (
                "HTTP/1.1 401 Unauthorized\r\n"
                "WWW-Authenticate: Basic realm='Secure Area'\r\n"
                "Content-Type: text/html\r\n\r\n"
                "<h1>401 Unauthorized</h1><p>Butuh akses masuk. Gunakan admin & password123</p>"
            )
            client_socket.sendall(response.encode('utf-8'))
            continue

        # --- JIKA AUTENTIKASI SUKSES ---
        
        # Handling Metode GET
        if method == "GET":
            logging.info(f"Memproses GET untuk path: {path}")
            body = (
                "<h1>Login Sukses!</h1>"
                "<p>Webiste login username dan password.</p>"
                "<hr>"
                "<h3>Coba Metode POST di bawah ini:</h3>"
                "<form method='POST' action='/submit'>"
                "  <input type='text' name='input_kamu' placeholder='Ketik sesuatu...'> "
                "  <button type='submit'>Kirim POST</button>"
                "</form>"
            )
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {len(body)}\r\n\r\n{body}"
            
        # Handling Metode POST
        elif method == "POST":
            # Data POST biasanya ada di baris paling akhir setelah baris kosong
            post_body = lines[-1]
            logging.info(f"Memproses POST. Data yang masuk: {post_body}")
            
            body = f"<h1>POST Berhasil!</h1><p>Data yang kamu kirim ke server: <b>{post_body}</b></p><a href='/'>Kembali</a>"
            response = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {len(body)}\r\n\r\n{body}"
            
        else:
            body = "<h1>405 Method Not Allowed</h1>"
            response = f"HTTP/1.1 405 Method Not Allowed\r\nContent-Type: text/html\r\nContent-Length: {len(body)}\r\n\r\n{body}"
            
        # Kirim balik response ke browser
        client_socket.sendall(response.encode('utf-8'))
        
    except Exception as e:
        logging.error(f"Terjadi masalah saat memproses request: {e}")
    finally:
        client_socket.close()
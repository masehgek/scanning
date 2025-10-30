import socket
import threading
import ipaddress
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import sys

# --- Kode Warna ANSI ---
MERAH = '\033[91m' # Merah Terang (untuk pesan akhir/error)
HIJAU = '\033[92m' # Hijau Terang (untuk hasil sukses)
RESET = '\033[0m'  # Reset Warna

def send_request(proxy, port, target_url, payload):
    # Payload disiapkan agar [host] diganti dengan target_url
    formatted_payload = payload.replace("[host]", target_url)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect((proxy, port))
            s.sendall(formatted_payload.encode()) 
            response = s.recv(4096).decode()
            
            # Ekstraksi kode HTTP (misalnya, 200 dari 'HTTP/1.1 200 OK')
            http_code = response.split()[1] if len(response.split()) > 1 else '---'
            
            # Pesan sukses (dengan HIJAU)
            success_message = f"{HIJAU}\r{proxy+':'+str(port):<25} {http_code:<10}  \n{response[:100]}...{RESET}"
            return True, success_message
            
    except Exception:
        return False, None

def loading_animation(running, total, processed):
    while running[0]:
        percent = min(100, (processed[0]/total)*100) if total > 0 else 0
        # Menggunakan '\r' untuk kembali ke awal baris dan flush=True untuk update instan
        print(f"\r[Loading: {percent:6.2f}% [{processed[0]:<5}/{total}]", end="", flush=True) 
        time.sleep(0.1)

def main():
    print("╔══════════════════════════════╗")
    print("║    PROXY CHECKER TOOL        ║")
    print("╚══════════════════════════════╝\n")
    
    cidr_input = input("IP CIDR range: ")
    target_url = input("Target URL (e.g., speed.cloudflare.com): ") or "speed.cloudflare.com"
    payload = input("Payload (GET / HTTP/1.1\\r\\nHost: [host]...): ") or "GET / HTTP/1.1\r\nHost: [host]\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n"
    
    while True:
        try:
            port = int(input("Port (443): ") or "443")
            if 1 <= port <= 65535:
                break
            print("Port must be 1-65535")
        except ValueError:
            print("Invalid port number")

    proxies = []
    while True:
        try:
            network = ipaddress.ip_network(cidr_input, strict=False)
            proxies = [str(ip) for ip in network.hosts()]
            
            if not proxies:
                if network.num_addresses == 1:
                    proxies.append(str(network.network_address))
                else:
                    print(f"{MERAH}No scanable IPs in range. Check CIDR input.{RESET}")
                    cidr_input = input("IP CIDR range: ")
                    continue
            break
        except ValueError as e:
            print(f"{MERAH}Invalid CIDR: {e}{RESET}")
            cidr_input = input("IP CIDR range: ")

    # CATATAN: Blok kode yang mengosongkan HASIL.txt telah DIHAPUS.
    # File HASIL.txt akan dibuat jika belum ada, atau ditambahkan (append) jika sudah ada.

    print(f"\n{HIJAU}NOTE: Results will be appended to HASIL.txt (old data will be kept).{RESET}")
    print("\nProxy:Port                      Code\n")
    print("-------------------------     --------\n")

    running = [True]
    processed = [0]
    total = len(proxies)

    loading_thread = threading.Thread(target=loading_animation, args=(running, total, processed))
    loading_thread.daemon = True
    loading_thread.start()

    successful = 0
    
    try:
        with ThreadPoolExecutor(max_workers=100) as executor:
            futures = {executor.submit(send_request, proxy, port, target_url, payload): proxy for proxy in proxies}
            
            for future in as_completed(futures):
                result = future.result()
                processed[0] += 1
                
                if result and result[0]:
                    success_message_with_ansi = result[1]
                    
                    # 1. Bersihkan baris loading
                    print('\r' + ' ' * 50, end='', flush=True) 
                    
                    # 2. Tampilkan hasil ke terminal (HIJAU)
                    print(success_message_with_ansi, end='', flush=True)
                    
                    # 3. Hapus kode ANSI untuk penyimpanan file
                    clean_message = success_message_with_ansi.replace(HIJAU, '').replace(RESET, '').replace('\r', '').lstrip() + '\n'

                    # 4. SIMPAN HASIL REAL-TIME MENGGUNAKAN MODE 'a' (APPEND)
                    try:
                        with open("HASIL.txt", "a") as f:
                            f.write(clean_message)
                    except Exception as e:
                        print(f"\n{MERAH}Error writing to file: {e}{RESET}") 
                        
                    successful += 1
                
        # Matikan animasi loading
        running[0] = False
        loading_thread.join(timeout=0.2)
        print('\r' + ' ' * 50, end='', flush=True) 

        # --- Pesan Akhir (Warna Merah) ---
        print(f"{MERAH}\nScan completed - Successful: {successful}/{len(proxies)} ({((successful/len(proxies))*100 if len(proxies) > 0 else 0):.2f}%){RESET}")
        
    except KeyboardInterrupt:
        # Matikan animasi loading
        running[0] = False
        loading_thread.join(timeout=0.2)
        print('\r' + ' ' * 50, end='', flush=True)
        # --- Pesan Interupsi (Warna Merah) ---
        print(f"{MERAH}\nScan interrupted by user. Results saved in HASIL.txt. Exiting...{RESET}")
        sys.exit(0)

if __name__ == "__main__":
    main()
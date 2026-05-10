import requests
import json
import time
import random
from concurrent.futures import ThreadPoolExecutor
from colorama import init, Fore, Style
from datetime import datetime, timedelta
import re
import os
from dotenv import load_dotenv
from web3 import Web3

init(autoreset=True)

class DACBot:
    """
    DAC Inception Bot class for handling wallet authentication and interactions.
    Supports CSRF token, session ID, multi-wallet, and various API calls.
    """

    def __init__(self, wallet_address):
        self.wallet_address = wallet_address
        self.session = requests.Session()
        self.csrftoken = None
        self.sessionid = None
        self.user_agent = self.random_user_agent()
        self.max_retries = 3
        self.retry_delay = (1, 5)  # min, max delay in seconds
        load_dotenv()
        self.private_key = os.getenv('PRIVATE_KEY')
        self.rpc_url = os.getenv('RPC_URL', 'https://mainnet.infura.io/v3/YOUR_PROJECT_ID')  # Ganti dengan project ID Infura atau RPC URL yang sesuai

    def random_user_agent(self):
        """
        Returns a random user agent string for requests.
        """
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.101 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15"
        ]
        return random.choice(user_agents)

    def get_csrf(self):
        """
        Fetches CSRF token from the endpoint and stores it in the session.
        """
        for attempt in range(self.max_retries):
            try:
                response = self.session.get("https://inception.dachain.io/csrf/", headers={"User-Agent": self.user_agent})
                if response.status_code == 200:
                    self.csrftoken = response.cookies.get('csrftoken')
                    print(f"{Fore.GREEN}[SUCCESS] CSRF Token obtained for {self.wallet_address}")
                    return True
                else:
                    print(f"{Fore.RED}[ERROR] Failed to get CSRF: {response.status_code} (attempt {attempt+1})")
            except Exception as e:
                print(f"{Fore.RED}[ERROR] Exception in get_csrf: {e} (attempt {attempt+1})")
            time.sleep(random.uniform(*self.retry_delay))
        return False

    def login_wallet(self):
        """
        Logs in with the wallet address using CSRF token.
        """
        if not self.csrftoken and not self.get_csrf():
            return False

        headers = {
            "Origin": "https://inception.dachain.io",
            "Referer": "https://inception.dachain.io/",
            "Content-Type": "application/json",
            "X-CSRFToken": self.csrftoken,
            "User-Agent": self.user_agent
        }
        payload = {"wallet_address": self.wallet_address}

        for attempt in range(self.max_retries):
            try:
                response = self.session.post("https://inception.dachain.io/api/auth/wallet/", headers=headers, json=payload)
                if response.status_code == 200:
                    data = response.json()
                    self.sessionid = self.session.cookies.get('sessionid')
                    print(f"{Fore.GREEN}[SUCCESS] Login: {self.wallet_address}")
                    return True
                else:
                    print(f"{Fore.RED}[ERROR] Login failed: {response.status_code} - {response.text} (attempt {attempt+1})")
            except Exception as e:
                print(f"{Fore.RED}[ERROR] Exception in login_wallet: {e} (attempt {attempt+1})")
            time.sleep(random.uniform(*self.retry_delay))
        return False

    def save_faucet_history(self, status, amount=0, remaining=0, message=""):
        """
        Save faucet claim history to JSON file.
        """
        history_file = f"faucet_history_{self.wallet_address}.json"
        history_data = []
        
        try:
            with open(history_file, "r") as f:
                history_data = json.load(f)
        except FileNotFoundError:
            pass
        
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "wallet": self.wallet_address,
            "status": status,
            "amount_claimed": amount,
            "remaining": remaining,
            "message": message
        }
        history_data.append(record)
        
        with open(history_file, "w") as f:
            json.dump(history_data, f, indent=4)

    def claim_faucet(self):
        """
        Attempts to claim faucet and handles cooldown. Saves history and displays detailed response.
        """
        if not self.sessionid:
            print(f"{Fore.RED}[ERROR] Not logged in for {self.wallet_address}")
            return False

        headers = {
            "X-CSRFToken": self.csrftoken,
            "Referer": "https://inception.dachain.io/",
            "Content-Type": "application/json",
            "User-Agent": self.user_agent
        }

        for attempt in range(self.max_retries):
            try:
                response = self.session.post("https://inception.dachain.io/api/inception/faucet/", headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    success = data.get('success', False)
                    awarded = data.get('awarded', True)
                    amount = data.get('amount', 0)
                    remaining = data.get('remaining', 0)
                    message = data.get('message', 'Claimed successfully')
                    
                    # Handle case: {"success": true, "awarded": false} - already claimed today
                    if success and not awarded:
                        cooldown_msg = data.get('cooldown', 'Already claimed today. Next claim tomorrow.')
                        self.save_faucet_history("COOLDOWN", 0, remaining, cooldown_msg)
                        print(f"{Fore.YELLOW}[WARNING] Faucet for {self.wallet_address}: Already claimed today")
                        print(f"  Message: {cooldown_msg}")
                        print(f"  Remaining: {remaining}")
                        return False
                    elif success and awarded:
                        self.save_faucet_history("SUCCESS", amount, remaining, message)
                        print(f"{Fore.GREEN}[SUCCESS] Faucet claimed for {self.wallet_address}")
                        print(f"  Amount: {amount}")
                        print(f"  Remaining: {remaining}")
                        print(f"  Message: {message}")
                        return True
                    else:
                        self.save_faucet_history("ERROR", 0, remaining, message)
                        print(f"{Fore.YELLOW}[WARNING] Faucet for {self.wallet_address}: {message} (attempt {attempt+1})")
                else:
                    data = response.json() if response.content else {}
                    message = data.get('message', '')
                    remaining = data.get('remaining', 0)
                    
                    # Print full response for debugging jika tidak ada message
                    if not message:
                        message = json.dumps(data) if data else f"HTTP {response.status_code} - Empty response"
                    
                    if 'cooldown' in message.lower():
                        # Parse cooldown, e.g., "Cooldown 22h"
                        match = re.search(r'(\d+)([hm])', message.lower())
                        if match:
                            amount = int(match.group(1))
                            unit = match.group(2)
                            if unit == 'h':
                                delta = timedelta(hours=amount)
                            elif unit == 'm':
                                delta = timedelta(minutes=amount)
                            next_claim = datetime.now() + delta
                            self.save_faucet_history("COOLDOWN", 0, remaining, message)
                            print(f"{Fore.YELLOW}[WARNING] Faucet for {self.wallet_address}: {message}")
                            print(f"  Next claim at: {next_claim.strftime('%Y-%m-%d %H:%M:%S')}")
                            print(f"  Remaining: {remaining}")
                        else:
                            self.save_faucet_history("COOLDOWN", 0, remaining, message)
                            print(f"{Fore.YELLOW}[WARNING] Faucet for {self.wallet_address}: {message}")
                        return False  # No retry for cooldown
                    else:
                        self.save_faucet_history("ERROR", 0, remaining, message)
                        print(f"{Fore.YELLOW}[WARNING] Faucet for {self.wallet_address}: {message} (attempt {attempt+1})")
            except Exception as e:
                self.save_faucet_history("ERROR", 0, 0, str(e))
                print(f"{Fore.RED}[ERROR] Exception in claim_faucet: {e} (attempt {attempt+1})")
            time.sleep(random.uniform(*self.retry_delay))
        return False

    def send_transaction(self, amount_input):
        """
        Sends tokens to addresses listed in target.txt using private key from .env.
        Assumes sending native token (e.g., TDAC) on Dachain. Adjust for specific token/contract if needed.
        Amount sent: amount_input TDAC per target (user input).
        Includes input for number of sends, displays balance after each send, retries up to 3x if insufficient balance.
        If balance insufficient after 3 retries, stops and returns to menu.
        """
        if not self.private_key:
            print(f"{Fore.RED}[ERROR] Private key not found in .env for {self.wallet_address}")
            return False

        try:
            with open("target.txt", "r") as f:
                targets = [line.strip() for line in f.readlines() if line.strip()]
        except FileNotFoundError:
            print(f"{Fore.RED}[ERROR] target.txt not found. Please create it with recipient addresses.")
            return False

        if not targets:
            print(f"{Fore.YELLOW}[WARNING] No targets found in target.txt for {self.wallet_address}")
            return False

        try:
            num_sends = int(input(f"Masukkan jumlah pengiriman untuk {self.wallet_address}: ").strip())
            if num_sends <= 0:
                print(f"{Fore.RED}[ERROR] Jumlah pengiriman harus positif.")
                return False
        except ValueError:
            print(f"{Fore.RED}[ERROR] Input tidak valid. Masukkan angka.")
            return False

        w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        if not w3.is_connected():
            print(f"{Fore.RED}[ERROR] Cannot connect to blockchain RPC for {self.wallet_address}")
            return False

        account = w3.eth.account.from_key(self.private_key)
        amount_to_send = w3.to_wei(amount_input, 'ether')  # Jumlah token yang dikirim (amount_input TDAC)

        for i in range(num_sends):
            for target in targets:
                success = False
                for attempt in range(3):  # Coba sampai 3x jika saldo tidak cukup
                    try:
                        balance = w3.eth.get_balance(account.address)
                        balance_tdac = w3.from_wei(balance, 'ether')
                        print(f"{Fore.CYAN}[INFO] Balance sebelum kirim: {balance_tdac} TDAC | Target: {target} | Pengiriman {i+1}/{num_sends}")

                        if balance < amount_to_send + w3.eth.gas_price * 21000:  # Estimasi gas
                            print(f"{Fore.YELLOW}[WARNING] Saldo tidak cukup (attempt {attempt+1}/3). Balance: {balance_tdac} TDAC")
                            if attempt < 2:
                                time.sleep(5)  # Tunggu sebelum coba lagi
                                continue
                            else:
                                print(f"{Fore.RED}[ERROR] Saldo tidak cukup setelah 3 percobaan. Kembali ke menu utama.")
                                return False  # Kembali ke menu utama

                        nonce = w3.eth.get_transaction_count(account.address)
                        tx = {
                            'to': Web3.to_checksum_address(target),
                            'value': amount_to_send,
                            'gas': 21000,
                            'gasPrice': w3.eth.gas_price,
                            'nonce': nonce,
                            'chainId': 21894  # Mainnet; ubah jika chain lain (e.g., 137 untuk Polygon)
                        }
                        signed_tx = w3.eth.account.sign_transaction(tx, self.private_key)
                        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
                        print(f"{Fore.GREEN}[SUCCESS] Sent {w3.from_wei(amount_to_send, 'ether')} TDAC to {target} | TX Hash: {tx_hash.hex()} | Pengiriman {i+1}/{num_sends}")

                        # Tampilkan sisa balance setelah kirim
                        new_balance = w3.eth.get_balance(account.address)
                        new_balance_tdac = w3.from_wei(new_balance, 'ether')
                        print(f"{Fore.CYAN}[INFO] Sisa balance: {new_balance_tdac} TDAC")
                        success = True
                        break
                    except Exception as e:
                        print(f"{Fore.RED}[ERROR] Failed to send to {target} (attempt {attempt+1}/3): {e}")
                        if attempt < 2:
                            time.sleep(5)
                        else:
                            print(f"{Fore.RED}[ERROR] Gagal setelah 3 percobaan untuk {target}. Lanjut ke target berikutnya.")
                if not success:
                    continue  # Lanjut ke target berikutnya jika gagal
                time.sleep(random.uniform(1, 3))  # Delay antar pengiriman
        return True

    def swap_transaction(self):
        """
        Placeholder for swap transaction. Endpoint not specified, implement if available.
        """
        print(f"{Fore.YELLOW}[INFO] Swap transaction for {self.wallet_address}: Not implemented yet. Add endpoint if available.")

def process_wallet(wallet_session_tuple, action, amount_input=None):
    """
    Processes a single wallet based on selected action using existing session with CSRF token.
    wallet_session_tuple: (wallet_address, bot_instance, csrftoken)
    """
    wallet, bot, csrftoken = wallet_session_tuple
    bot.csrftoken = csrftoken
    time.sleep(random.uniform(1, 5))
    
    if action == 'faucet':
        bot.claim_faucet()
    elif action == 'send':
        bot.send_transaction(amount_input)
    elif action == 'swap':
        bot.swap_transaction()
    time.sleep(random.uniform(1, 3))

def main():
    """
    Main function with interactive menu. Login all wallets once, then reuse session with CSRF cookie for all operations.
    """
    try:
        with open("wallets.txt", "r") as f:
            wallets = [w.strip() for w in f.readlines() if w.strip()]
        if not wallets:
            print(f"{Fore.RED}[ERROR] No wallets found in wallets.txt")
            return
    except FileNotFoundError:
        print(f"{Fore.RED}[ERROR] wallets.txt not found. Please create it with wallet addresses in the root directory.")
        return

    # Login all wallets once at startup
    print(f"{Fore.CYAN}[INFO] Logging in {len(wallets)} wallets...")
    wallet_sessions = {}  # Store (bot_instance, csrftoken) for each wallet
    
    for wallet in wallets:
        bot = DACBot(wallet)
        if bot.login_wallet():
            wallet_sessions[wallet] = (bot, bot.csrftoken)
            time.sleep(random.uniform(1, 3))
        else:
            print(f"{Fore.RED}[ERROR] Failed to login {wallet}")
    
    if not wallet_sessions:
        print(f"{Fore.RED}[ERROR] Failed to login any wallet. Exiting.")
        return
    
    print(f"{Fore.GREEN}[SUCCESS] {len(wallet_sessions)} wallets logged in. Ready for operations.")

    # Menu loop - reuse existing session and CSRF cookies
    while True:
        print(f"{Fore.CYAN}\n=== DAC Inception Bot Menu ===")
        print("1. Faucet")
        print("2. Send")
        print("3. Swap")
        print("4. Exit")
        choice = input("Pilih opsi (1-4): ").strip()

        if choice == '1':
            action = 'faucet'
        elif choice == '2':
            try:
                amount_input = float(input("Masukkan jumlah TDAC per pengiriman: ").strip())
                if amount_input <= 0:
                    print(f"{Fore.RED}[ERROR] Jumlah TDAC harus positif.")
                    continue
            except ValueError:
                print(f"{Fore.RED}[ERROR] Input tidak valid. Masukkan angka.")
                continue
            action = 'send'
        elif choice == '3':
            action = 'swap'
        elif choice == '4':
            print(f"{Fore.CYAN}[INFO] Exiting bot.")
            break
        else:
            print(f"{Fore.RED}[ERROR] Invalid choice. Please select 1-5.")
            continue

        print(f"{Fore.CYAN}[INFO] Starting {action} for {len(wallet_sessions)} wallets")
        with ThreadPoolExecutor(max_workers=5) as executor:
            wallet_tuples = [(wallet, bot, csrftoken) for wallet, (bot, csrftoken) in wallet_sessions.items()]
            if action == 'send':
                executor.map(lambda t: process_wallet(t, action, amount_input), wallet_tuples)
            else:
                executor.map(lambda t: process_wallet(t, action), wallet_tuples)
        print(f"{Fore.CYAN}[INFO] {action.capitalize()} completed for all wallets")

if __name__ == "__main__":
    main()
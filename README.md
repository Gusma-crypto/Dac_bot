# DAC Inception Bot

Bot Python otomatis untuk interaksi dengan platform DAC Inception (dachain.io). Bot ini menggunakan autentikasi berbasis session dengan `csrftoken` dan `sessionid`, mendukung multi-wallet, dan dilengkapi dengan threading untuk efisiensi.

## Fitur Utama

- **Autentikasi Otomatis**: Mengambil CSRF token dan login dengan wallet address.
- **Multi-Wallet Support**: Proses beberapa wallet secara paralel dari file `wallets.txt`.
- **Profile Fetching**: Ambil dan simpan data profil pengguna (QE balance, DACC balance, dll.).
- **Faucet Claiming**: Cek dan klaim faucet dengan handling cooldown dan tracking history.
  - Menampilkan jumlah token yang diklaim
  - Menampilkan sisa/remaining token faucet
  - Tracking waktu next claim jika cooldown
  - History disimpan ke `faucet_history_{wallet}.json`
- **Error Handling & Retry**: Sistem retry otomatis dengan delay acak.
- **Logging Berwarna**: Output terminal dengan warna untuk status SUCCESS, ERROR, WARNING, INFO.
- **Threading**: Menggunakan `ThreadPoolExecutor` untuk pemrosesan concurrent.

## Struktur File

```
dac_bot/
├── bot.py          # Kode utama bot
├── requirements.txt # Dependencies Python
└── README.md       # Dokumentasi ini
```

## Persyaratan Sistem

- Python 3.7+
- Internet connection untuk akses API Dachain

## Instalasi

1. **Clone atau salin folder `dac_bot/`** ke workspace Anda.
2. **Install dependencies**:
   ```
   pip install -r dac_bot/requirements.txt
   ```
3. **Siapkan file wallet**:
   - Buat file `wallets.txt` di root workspace (atau salin ke `dac_bot/`).
   - Format: Satu wallet address per baris, contoh:
     ```
     0x1234567890abcdef...
     0xabcdef1234567890...
     ```

## Cara Menjalankan

1. Pastikan `wallets.txt` tersedia dengan daftar wallet.
2. Jalankan bot:
   ```
   python dac_bot/bot.py
   ```
3. Bot akan memproses setiap wallet secara paralel, menampilkan log di terminal.

## Contoh Output

```
[INFO] Starting faucet for 2 wallets
[SUCCESS] Login: 0x123... | Username: user1
[SUCCESS] Faucet claimed for 0x123...
  Amount: 10
  Remaining: 990
  Message: Claimed successfully
[SUCCESS] Login: 0x456... | Username: user2
[WARNING] Faucet for 0x456...: Cooldown 22h
  Next claim at: 2026-05-11 10:00:00
  Remaining: 500
[INFO] Faucet completed for all wallets
```

## File Output

- **Profile JSON**: Setiap wallet akan menyimpan data profil ke `profile_{wallet_address}.json` (contoh: `profile_0x123.json`).
- **Faucet History**: Setiap klaim faucet dicatat ke `faucet_history_{wallet_address}.json` dengan timestamp, status, amount, dan remaining token.

Contoh `faucet_history_0x123.json`:
```json
[
  {
    "timestamp": "2026-05-10 15:30:45",
    "wallet": "0x123...",
    "status": "SUCCESS",
    "amount_claimed": 10,
    "remaining": 990,
    "message": "Claimed successfully"
  },
  {
    "timestamp": "2026-05-10 16:45:20",
    "wallet": "0x123...",
    "status": "COOLDOWN",
    "amount_claimed": 0,
    "remaining": 990,
    "message": "Cooldown 22h"
  }
]
```

## Konfigurasi

- **Max Workers**: Default 5 thread paralel. Ubah di `main()` jika perlu.
- **Retry**: Max 3 kali per operasi dengan delay acak 1-5 detik.
- **User-Agent**: Diacak otomatis untuk menghindari deteksi.

## Error Handling

Bot menangani:
- Invalid CSRF atau session expired
- Timeout atau rate limit
- JSON decode error
- Wallet invalid
- Cooldown faucet (tidak retry)

Jika error berulang, periksa koneksi internet atau status API Dachain.

## Pengembangan

Bot modular dan mudah dikembangkan untuk endpoint lain DAC Inception. Tambahkan method baru di class `DACBot` jika diperlukan.

## Disclaimer

Bot ini untuk tujuan edukasi dan otomasi pribadi. Pastikan penggunaan sesuai dengan ketentuan platform Dachain. Pengguna bertanggung jawab atas risiko penggunaan.

## Lisensi

MIT License - Gunakan bebas, tapi tanpa jaminan.
# Panduan setup (Bahasa Indonesia)

Panduan ini untuk membuat knowledge base sebuah bisnis yang dokumennya ada di Google Drive, lalu memakainya dari **Claude Code** dan **Codex**. Contohnya memakai bisnis bernama **Elevance**.

Dokumen asli **tetap di Google Drive**. Pustaka hanya menyimpan ringkasan dan link ke dokumen aslinya, dalam folder biasa yang bisa di-push ke GitHub.

## Ada dua cara

| | **Kelola sendiri** | **Pustaka Cloud** (beta) |
| --- | --- | --- |
| Cocok untuk | yang punya komputer atau VM dan ingin kontrol penuh | yang ingin langsung pakai tanpa install apa pun |
| Dipakai dari | Claude Code, Codex | Claude, ChatGPT dan aplikasi web lain, lewat connector MCP |

**Pustaka Cloud:** di Claude buka **Settings → Connectors → Add custom connector**, masukkan `https://pustaka.panduhartanto.com/mcp`, lalu login dengan GitHub. Aktifkan juga connector Google Drive. Setelah itu cukup minta: *"Buat knowledge base Pustaka bernama elevance-kb dari folder Drive ini …"*. Detailnya ada di [cloud.md](cloud.md).

Sisa panduan ini membahas cara pertama.

---

## Cara tercepat: minta agent yang setup

Buka Claude Code atau Codex, lalu kirim:

> Install Pustaka dan buat knowledge base untuk Elevance dari folder Google Drive ini: https://drive.google.com/drive/folders/… Ikuti https://github.com/mpwh/pustaka/blob/main/INSTALL.md

Agent akan meng-install Pustaka, membuat folder `~/elevance-kb`, membaca dokumen di Drive, menulis ringkasannya, lalu commit. Sebelum langkah penting, misalnya membuat repo GitHub, agent akan bertanya dulu.

**Satu syarat:** agent harus bisa membuka Google Drive.
- **Claude Code:** buka claude.ai → **Settings → Connectors**, aktifkan **Google Drive**, lalu login ke Claude Code dengan akun claude.ai yang sama.
- **Codex:** ketik `/mcp` untuk mengecek apakah Google Drive tersedia. Kalau tidak ada, jalankan ingest dari Claude Code. Codex tetap bisa membaca knowledge base-nya.

## Kalau mau setup sendiri

Butuh Python 3.10+ dan Git.

```sh
uv tool install pustaka
pustaka new ~/elevance-kb --name "Elevance" --drive "https://drive.google.com/drive/folders/…"
cd ~/elevance-kb
claude          # atau: codex
```

Kalau belum punya `uv`, pakai `pipx install pustaka`.

Lalu minta:

> Ingest dokumen di folder Google Drive Elevance ke knowledge base ini, per batch 10 dokumen. Tulis ringkasan dalam Bahasa Indonesia.

## Pemakaian sehari-hari

Buka `claude` atau `codex` di folder `~/elevance-kb`, lalu tanya:

> Apa target bisnis Elevance tahun ini? Sebutkan sumbernya.

Kalau ada dokumen yang berubah atau baru ditambahkan di Drive:

> Dokumen "Rencana Q1" di Drive sudah diperbarui. Update knowledge base dan tunjukkan apa yang berubah.

## Mengelola sumber

Lama-lama dokumennya makin banyak. Ada yang berubah, ada yang dihapus, ada yang sudah tidak relevan. Lo yang memutuskan, agent yang mengerjakan:

> Cek sumber elevance-kb dengan folder Drive: apa yang baru, berubah, atau hilang?

Agent melaporkan tiga daftar, lalu menunggu keputusan lo.

> Arsipkan "Pricing 2025", sudah diganti yang 2026.

Sumber itu pindah ke `wiki/archive/` beserta tanggal dan alasannya. Halaman yang hanya bergantung padanya ikut diarsipkan. Halaman yang punya sumber lain ditandai `stale` lalu ditulis ulang. **Tidak ada yang dihapus.** Kalau suatu saat lo tanya *"dulu harga kita berapa?"*, agent masih bisa mencarinya di arsip.

- Daftar semua sumber ada di `wiki/sources/index.md`. Tabel ini dibuat otomatis dan bisa dibuka di GitHub.
- Aturan tetap, misalnya *"hanya folder Finance"* atau *"abaikan file DRAFT"*, ditulis di bagian **Scope** di `AGENTS.md`.

## Berbagi dengan tim

Push folder `~/elevance-kb` ke repo GitHub **private**. Anggota tim cukup:

```sh
uv tool install pustaka
git clone <repo elevance-kb>
cd elevance-kb && claude
```

Skill dan instruksinya sudah ada di dalam repo. Ringkasan bisa memuat informasi sensitif sama seperti dokumen aslinya, jadi hanya undang orang yang memang boleh membaca dokumen Elevance.

## Tanya soal Elevance dari project lain (opsional)

```sh
claude mcp add --scope user elevance-kb -- pustaka serve -C ~/elevance-kb
```

Setelah ini, di project mana pun, misalnya saat mengerjakan website, Claude Code bisa membaca knowledge base Elevance. Aksesnya hanya baca.

## Kalau ada masalah

| Gejala | Solusi |
| --- | --- |
| `pustaka: command not found` | Tambahkan `~/.local/bin` ke `PATH`, lalu buka terminal baru |
| `File exists` saat `pustaka new` | Folder itu sudah ada. Pakai nama lain |
| `not a Google Drive folder` | Pakai link folder (`…/drive/folders/…`), bukan link dokumen |
| Agent tidak mengenali `/pustaka` | Pastikan sesi dibuka di dalam folder knowledge base, lalu mulai sesi baru |
| `revision conflict` | Ada agent lain yang mengubah halaman yang sama. Minta agent membaca ulang lalu menggabungkan perubahannya |
| Setelah upgrade Pustaka | Jalankan `pustaka update-skill` di folder knowledge base |

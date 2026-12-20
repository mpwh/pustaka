# Panduan setup dari nol (Bahasa Indonesia)

Panduan ini untuk orang yang **belum pernah memakai Pustaka** dan ingin membuat knowledge base sebuah bisnis yang dokumennya ada di Google Drive, lalu memakainya dari **Claude Code** dan **Codex**.

Contoh di sini memakai bisnis bernama **Elevance**. Ganti dengan nama bisnis kamu.

**Hasil akhirnya:**

```text
~/tools/pustaka/      ← tool Pustaka (cukup sekali per komputer)
~/elevance-kb/        ← knowledge base Elevance (repo Git sendiri, bisa dibagi ke tim)
├── wiki.yaml         ← nama + lokasi folder Google Drive
├── AGENTS.md         ← instruksi untuk Codex
├── CLAUDE.md         ← instruksi untuk Claude Code
├── .agents/skills/pustaka/   ← skill untuk Codex
├── .claude/skills/pustaka/   ← skill untuk Claude Code
└── wiki/             ← ringkasan yang ditulis agent (index, sumber, topik, keputusan)
```

Dokumen asli **tetap di Google Drive**. Folder `wiki/` hanya menyimpan ringkasan dan link ke dokumen aslinya.

---

## Yang perlu disiapkan

| Kebutuhan | Cek dengan |
| --- | --- |
| Python 3.10 atau lebih baru | `python3 --version` |
| Git | `git --version` |
| Claude Code dan/atau Codex | `claude --version` / `codex --version` |
| Akses ke repo `mpwh/pustaka` (masih private, minta diundang) | buka https://github.com/mpwh/pustaka |
| Akses ke folder Google Drive Elevance | buka foldernya di browser |

---

## Langkah 1: Pasang Pustaka (sekali per komputer)

```sh
mkdir -p ~/tools
git clone https://github.com/mpwh/pustaka.git ~/tools/pustaka
cd ~/tools/pustaka
python3 -m venv .venv
.venv/bin/pip install -r server/requirements.txt
```

Cek apakah instalasinya berhasil:

```sh
~/tools/pustaka/.venv/bin/python ~/tools/pustaka/skills/pustaka/scripts/wiki.py --help
```

## Langkah 2: Buat knowledge base Elevance

```sh
cd ~
~/tools/pustaka/.venv/bin/python ~/tools/pustaka/skills/pustaka/scripts/wiki.py init elevance-kb --name "Elevance"
cd ~/elevance-kb
git init
```

Folder `elevance-kb` belum boleh ada sebelum perintah `init`. Kalau sudah ada, `init` akan menolak supaya tidak menimpa isinya.

## Langkah 3: Hubungkan ke folder Google Drive

Buka folder Elevance di Google Drive. Salin **ID folder**, yaitu bagian terakhir dari URL:

```text
https://drive.google.com/drive/folders/1AbCdEfGhIjK...   ← ini ID-nya
```

Buka `~/elevance-kb/wiki.yaml`, hapus tanda `#` di bagian `drive`, lalu isi ID-nya:

```yaml
providers:
  local:
    kind: filesystem
    root: ./raw
  drive:
    kind: google-drive
    root: "1AbCdEfGhIjK..."
```

File ini **bukan** password atau akses. Isinya cuma alamat folder. Aksesnya tetap lewat connector Google Drive di Claude atau Codex (langkah 5).

## Langkah 4: Pasang skill di knowledge base

Skill dipasang di dalam folder knowledge base. Dengan begitu, siapa pun yang membuka folder ini otomatis mendapat skill-nya.

```sh
cd ~/elevance-kb
mkdir -p .claude/skills .agents/skills
cp -R ~/tools/pustaka/skills/pustaka .claude/skills/   # untuk Claude Code
cp -R ~/tools/pustaka/skills/pustaka .agents/skills/   # untuk Codex
```

Lalu buat file instruksi untuk agent:

```sh
cat > AGENTS.md <<'EOF'
# Elevance knowledge base

Ini knowledge base Pustaka untuk Elevance. Gunakan skill `pustaka`.

- Jalankan wiki.py dengan: ~/tools/pustaka/.venv/bin/python
- Dokumen asli ada di Google Drive (provider `drive` di wiki.yaml). Jangan pernah mengubah dokumen asli.
- Untuk menjawab pertanyaan: baca wiki/index.md dulu. Buka dokumen di Drive hanya kalau perlu kata-kata persisnya atau info terbaru.
- Tulis ringkasan dalam Bahasa Indonesia.
EOF
echo '@AGENTS.md' > CLAUDE.md
```

`CLAUDE.md` cukup berisi satu baris yang mengimpor `AGENTS.md`, jadi Claude Code dan Codex membaca instruksi yang sama.

## Langkah 5: Hubungkan Google Drive ke agent

Agent butuh akses ke Drive **hanya saat ingest atau update**. Untuk bertanya sehari-hari, wiki saja sudah cukup.

**Claude Code**
1. Di https://claude.ai buka **Settings → Connectors**, lalu aktifkan **Google Drive** dan login dengan akun Google yang punya akses ke folder Elevance.
2. Login ke Claude Code dengan akun claude.ai yang sama. Jalankan `claude` di `~/elevance-kb`, lalu ketik `/mcp`. Google Drive harus muncul di daftar.

**Codex**
- Jalankan `codex` di `~/elevance-kb`, lalu ketik `/mcp` untuk melihat apakah Google Drive tersedia.
- Kalau tidak ada, lakukan ingest dari Claude Code saja. Codex tetap bisa **membaca dan memakai** knowledge base tanpa Drive.

## Langkah 6: Ingest pertama

Buka Claude Code di folder knowledge base:

```sh
cd ~/elevance-kb
claude
```

Kirim prompt ini (ganti link-nya):

> /pustaka Ingest dokumen di folder Google Drive ini ke knowledge base: https://drive.google.com/drive/folders/1AbC... Pakai provider `drive`. Buat satu source card per dokumen, lalu buat halaman topik dan keputusan yang relevan. Kerjakan per batch 10 dokumen. Di akhir, laporkan apa yang dibuat dan dokumen yang dilewati.

Kalau dokumennya banyak, ulangi dengan prompt "lanjutkan batch berikutnya" sampai selesai.

Setelah itu periksa hasilnya:

```sh
~/tools/pustaka/.venv/bin/python .claude/skills/pustaka/scripts/wiki.py check .
```

Buka `wiki/index.md`. Setiap baris harus menjelaskan isi halamannya. Kalau ada ringkasan yang salah, minta agent memperbaikinya atau edit sendiri file Markdown-nya.

## Langkah 7: Simpan dan bagikan ke tim

```sh
cd ~/elevance-kb
git add -A
git commit -m "Knowledge base Elevance: ingest pertama"
gh repo create elevance-kb --private --source . --push
```

Ringkasan bisa memuat informasi sensitif sama seperti dokumen aslinya. Jadi **hanya undang orang yang memang boleh melihat dokumen Elevance**.

Anggota tim yang mau ikut memakai cukup menjalankan langkah 1, `git clone` repo `elevance-kb`, lalu langkah 5. Skill dan instruksinya sudah ikut di repo.

## Langkah 8: Pemakaian sehari-hari

Buka `claude` atau `codex` di `~/elevance-kb`, lalu tanya:

> Apa target bisnis Elevance tahun ini? Sebutkan sumbernya.

> Kenapa kita memutuskan memakai vendor X? Ada alternatif lain yang dipertimbangkan?

Kalau ada dokumen yang berubah atau ditambahkan di Drive:

> Dokumen "Rencana Q1" di Drive sudah diperbarui. Update knowledge base dan tunjukkan apa yang berubah.

Halaman yang terdampak otomatis ditandai `stale` sampai agent menulis ulang isinya. Setelah selesai, jalankan `git commit` dan `git push`.

## Langkah 9 (opsional): Tanya soal Elevance dari project lain

Supaya bisa bertanya soal Elevance dari folder mana pun, misalnya saat mengerjakan kode website, daftarkan knowledge base ini sebagai MCP server **read-only**. Tanpa `--editor`, agent hanya bisa membaca.

```sh
# Claude Code (berlaku di semua project milik kamu)
claude mcp add --scope user elevance-kb -- ~/tools/pustaka/.venv/bin/python ~/tools/pustaka/server/mcp_server.py ~/elevance-kb

# Codex
codex mcp add elevance-kb -- ~/tools/pustaka/.venv/bin/python ~/tools/pustaka/server/mcp_server.py ~/elevance-kb
```

Kalau path `~` tidak dikenali, ganti dengan path lengkap, misalnya `/home/nama/tools/...`.

## Bagaimana dengan claude.ai (web) dan ChatGPT?

Saat ini belum bisa dipakai langsung. Claude web dan ChatGPT butuh MCP server yang bisa diakses dari internet (HTTPS) dan memakai login OAuth. Server-nya sudah ada di Pustaka, tapi hosting dan login-nya belum disiapkan. Untuk sekarang pakai Claude Code dan Codex dulu. Detailnya ada di [mcp-server.md](mcp-server.md).

## Kalau ada masalah

| Gejala | Solusi |
| --- | --- |
| `ModuleNotFoundError: yaml` | Jalankan dengan `~/tools/pustaka/.venv/bin/python`, bukan `python3` biasa |
| `init` gagal dengan "File exists" | Folder tujuan sudah ada. Pakai nama lain atau hapus dulu foldernya |
| Agent tidak mengenali `/pustaka` | Pastikan folder `.claude/skills/pustaka` atau `.agents/skills/pustaka` ada, lalu buka sesi baru |
| `revision conflict` | Ada agent lain yang mengubah halaman yang sama. Minta agent membaca ulang lalu menggabungkan perubahannya |
| `check` gagal | Baca pesan error-nya (biasanya link rusak atau id ganda), lalu minta agent memperbaikinya |

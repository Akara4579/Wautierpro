
import os
import re
import time as pytime
import requests
from datetime import datetime, date, timedelta, timezone
from typing import Optional
from github import Github, GithubException

# ==================================================
# KONFIGURASI
# ==================================================

GITHUB_TOKEN = os.getenv("GITHUB_PAT")

# DUA SOURCE PLAYLIST
SOURCE_URLS = [
    "https://raw.githubusercontent.com/Xaffin/-/refs/heads/main/%E0%B8%A3%E0%B9%88%E0%B8%B3%E0%B8%A3%E0%B8%A7%E0%B8%A2",
    "https://raw.githubusercontent.com/Xaffin/-/refs/heads/main/%E0%B9%80%E0%B8%AB%E0%B8%95%E0%B8%B8%E0%B8%81%E0%B8%B2%E0%B8%A3%E0%B8%93%E0%B9%8C",
]

TARGET_REPO = "Akara4579/Wautierpro"
GIT_BRANCH = "main"

COMMIT_MSG = "Auto update: Sync multiple playlists + footer update"

SLEEP_BETWEEN_COMMITS_SEC = 0.7

# MASA BERLAKU WIB
EXPIRE_HOUR_LOCAL = 13
EXPIRE_MINUTE_LOCAL = 0

SYNC_DISABLED_MARKER = ".SYNC_DISABLED"

SKIP_FILES = {
    "update_github_file.py",
    SYNC_DISABLED_MARKER,
}

FORCE_OVERWRITE_NON_PLAYLIST = True

# ==================================================
# TIMEZONE
# ==================================================

JAKARTA_TZ = timezone(timedelta(hours=7))


def now_jakarta():
    return datetime.now(tz=JAKARTA_TZ)


def expiry_cutoff(dt: date):
    return datetime(
        dt.year,
        dt.month,
        dt.day,
        EXPIRE_HOUR_LOCAL,
        EXPIRE_MINUTE_LOCAL,
        tzinfo=JAKARTA_TZ,
    )


# ==================================================
# PARSER TANGGAL
# ==================================================

ID_MONTHS = {
    "JAN": 1,
    "JANUARI": 1,
    "FEB": 2,
    "FEBRUARI": 2,
    "MAR": 3,
    "MARET": 3,
    "APR": 4,
    "APRIL": 4,
    "MEI": 5,
    "JUN": 6,
    "JUNI": 6,
    "JUL": 7,
    "JULI": 7,
    "AGU": 8,
    "AGUSTUS": 8,
    "SEP": 9,
    "SEPTEMBER": 9,
    "OKT": 10,
    "OKTOBER": 10,
    "NOV": 11,
    "NOVEMBER": 11,
    "DES": 12,
    "DESEMBER": 12,
}


def parse_date_from_name(name: str) -> Optional[date]:

    upper = name.upper()

    m = re.search(r"(\d{1,2})([A-Z]+)(\d{4})", upper)

    if not m:
        print(f"⚠️ Tidak bisa parsing tanggal: {name}")
        return None

    day = int(m.group(1))
    month_str = m.group(2)
    year = int(m.group(3))

    for k, v in ID_MONTHS.items():

        if month_str.startswith(k):

            try:
                return date(year, v, day)

            except ValueError:
                print(f"⚠️ Tanggal tidak valid: {name}")
                return None

    print(f"⚠️ Bulan tidak dikenali: {name}")
    return None


def is_expired_by_name(name: str) -> bool:

    dt = parse_date_from_name(name)

    if not dt:
        return False

    cutoff = expiry_cutoff(dt)
    now_ = now_jakarta()

    print(f"ℹ️ {name} | Expire: {cutoff} | Sekarang: {now_}")

    return now_ >= cutoff


# ==================================================
# FOOTER
# ==================================================

FOOTER_REGEX = r'(?mi)^\s*#EXTM3U\s+billed-msg="[^"]+"\s*$'


def strip_footer(text: str) -> str:

    return re.sub(FOOTER_REGEX, "", text).strip()


def add_footer(text: str, filename: str, expired: bool) -> str:

    if expired:
        billed = "MASA BERLAKU HABIS| lynk.id/magelife😎"

    else:
        billed = f"😎{filename}| lynk.id/magelife😎"

    # Pastikan tidak ada header #EXTM3U di bagian atas.
    cleaned = clean_source(text)

    return (
        f"{cleaned}\n\n"
        f'#EXTM3U billed-msg="{billed}"\n'
    )


# ==================================================
# BLOK EXPIRED
# ==================================================

def expired_block():

    return (
        '#EXTINF:-1 group-logo="https://i.imgur.com/aVBedkE.jpeg",🔰 MAGELIFE OFFICIAL\n\n'

        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/CctbVah.jpeg" group-title="🔰 MAGELIFE OFFICIAL", MASA BERLAKU HABIS\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/XXQ2pQ3.jpeg", ❌ MASA BERLAKU HABIS\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/XXQ2pQ3.jpeg" group-title="❌ MASA BERLAKU HABIS", MASA BERLAKU HABIS\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/XXQ2pQ3.jpeg", ❌ MASA BERLAKU HABIS OM\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/XXQ2pQ3.jpeg" group-title="❌ MASA BERLAKU HABIS OM", MASA BERLAKU HABIS\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/XXQ2pQ3.jpeg", ❌ MASA BERLAKU HABIS TANTE\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/XXQ2pQ3.jpeg" group-title="❌ MASA BERLAKU HABIS TANTE", MASA BERLAKU HABIS\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/bjfYe6g.jpeg", ✅ SILAHKAN RE ORDER\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/bjfYe6g.jpeg" group-title="✅ SILAHKAN RE ORDER", SILAHKAN RE ORDER\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/bjfYe6g.jpeg", ✅SILAHKAN RE ORDER OM\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/bjfYe6g.jpeg" group-title="✅ SILAHKAN RE ORDER OM", SILAHKAN RE ORDER\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/bjfYe6g.jpeg", ✅SILAHKAN RE ORDER TANTE\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/bjfYe6g.jpeg" group-title="✅ SILAHKAN RE ORDER TANTE", SILAHKAN RE ORDER\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/bjfYe6g.jpeg", 📲 Wa 082219213334\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/bjfYe6g.jpeg" group-title="📲 Wa 082219213334", SILAHKAN RE ORDER\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/bjfYe6g.jpeg", 📲 Wa 082219213334 order\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/bjfYe6g.jpeg" group-title="📲 Wa 082219213334 order", SILAHKAN RE ORDER\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/PJ9tRpK.jpeg",✅ ORDER LYNK\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/PJ9tRpK.jpeg" group-title="✅ ORDER LYNK", ORDER LYNK\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/PJ9tRpK.jpeg",✅ https://lynk.id/magelife\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/PJ9tRpK.jpeg" group-title="✅ https://lynk.id/magelife", ORDER SHOPEE\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/PJ9tRpK.jpeg", ✅ORDER SHOPEE\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/EWttwBZ.jpeg" group-title="✅ ORDER SHOPEE", ORDER LYNK\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n\n'

        '#EXTINF:-1 group-logo="https://i.imgur.com/PJ9tRpK.jpeg", ✅ https://shorturl.at/1r9BB\n\n'
        '#EXTINF:-1 tvg-id="Iheart80s" tvg-name="Iheart80s" tvg-logo="https://i.imgur.com/EWttwBZ.jpeg" group-title="✅ https://shorturl.at/1r9BB", ORDER LYNK\n'
        'https://iheart-iheart80s-1-us.roku.wurl.tv/playlist.m3u8\n'
    )


# ==================================================
# DOWNLOAD MULTIPLE SOURCES
# ==================================================

def get_source_content(url: str) -> Optional[str]:

    try:

        print(f"\n📡 Mengambil source:\n{url}")

        response = requests.get(
            url,
            timeout=45,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        response.raise_for_status()

        content = response.text.strip()

        if not content or "#EXTINF" not in content.upper():
            print("❌ Source kosong atau bukan playlist")
            return None

        print(f"✅ Source berhasil diambil ({len(content)} karakter)")

        return content

    except Exception as e:

        print(f"❌ Gagal mengambil source: {e}")
        return None


def clean_source(text: str) -> str:

    # Hapus footer lama
    text = strip_footer(text)

    # Hapus SEMUA baris header #EXTM3U
    # Termasuk header biasa maupun header dengan atribut.
    text = re.sub(
        r"(?im)^\s*#EXTM3U(?:\s+.*)?\s*$",
        "",
        text
    )

    return text.strip()


def get_combined_sources() -> Optional[str]:

    combined = []

    print("\n===================================")
    print("   MULAI DOWNLOAD SEMUA SOURCE")
    print("===================================")

    for index, url in enumerate(SOURCE_URLS, 1):

        print(f"\nSOURCE {index}/{len(SOURCE_URLS)}")

        content = get_source_content(url)

        # Jika salah satu source gagal,
        # jangan mengubah repository.
        if content is None:

            print("❌ Sinkronisasi dibatalkan karena source gagal.")
            return None

        cleaned = clean_source(content)

        if not cleaned or "#EXTINF" not in cleaned.upper():

            print(f"❌ Source {index} tidak memiliki konten playlist valid.")
            return None

        combined.append(cleaned)

    # GABUNGKAN TANPA HEADER #EXTM3U
    final_content = "\n\n".join(
        part for part in combined if part
    )

    # Validasi hasil akhir
    if not final_content or "#EXTINF" not in final_content.upper():

        print("❌ Hasil penggabungan tidak valid.")
        return None

    # Pastikan tidak ada header tersisa di awal
    final_content = clean_source(final_content)

    print("\n===================================")
    print("✅ SEMUA SOURCE BERHASIL DIGABUNG")
    print("✅ TANPA HEADER #EXTM3U DI AWAL")
    print(f"Total source: {len(combined)}")
    print(f"Total karakter: {len(final_content)}")
    print("===================================")

    return final_content


# ==================================================
# UTILITAS GITHUB
# ==================================================

def repo_has_marker(repo):

    try:

        repo.get_contents(
            SYNC_DISABLED_MARKER,
            ref=GIT_BRANCH
        )

        return True

    except GithubException as e:

        if e.status == 404:
            return False

        raise


def looks_like_playlist(text: str) -> bool:

    t = text.upper()

    return "#EXTM3U" in t or "#EXTINF" in t


# ==================================================
# UPDATE FILE
# ==================================================

def update_file(repo, name: str, base_text: str):

    if name in SKIP_FILES:

        print(f"⏭️ {name} dilewati (protected file)")
        return

    expired = is_expired_by_name(name)

    if expired:

        content_body = expired_block()

    else:

        content_body = base_text

    # Bersihkan header sebelum menambahkan footer
    content_body = clean_source(content_body)

    new_content = add_footer(
        content_body,
        name,
        expired
    )

    try:

        contents = repo.get_contents(
            name,
            ref=GIT_BRANCH
        )

        old_text = contents.decoded_content.decode("utf-8")

        if (
            not looks_like_playlist(old_text)
            and not FORCE_OVERWRITE_NON_PLAYLIST
        ):

            print(f"⏭️ {name} dilewati karena bukan playlist")
            return

        if old_text.strip() == new_content.strip():

            print(f"➡️ {name} tidak ada perubahan")
            return

        repo.update_file(
            name,
            COMMIT_MSG,
            new_content,
            contents.sha,
            branch=GIT_BRANCH
        )

        print(f"✅ {name} berhasil diupdate")

    except GithubException as e:

        if e.status == 404:

            repo.create_file(
                name,
                COMMIT_MSG,
                new_content,
                branch=GIT_BRANCH
            )

            print(f"🆕 {name} berhasil dibuat")

        else:

            print(f"❌ {name} gagal update: {e}")
            raise


# ==================================================
# MAIN
# ==================================================

def main():

    if not GITHUB_TOKEN:

        print("❌ GITHUB_PAT belum diatur")
        return

    g = None

    try:

        print("\n🚀 MEMULAI AUTO SYNC PLAYLIST")

        g = Github(GITHUB_TOKEN)

        repo = g.get_repo(TARGET_REPO)

        print(f"📂 Repository: {TARGET_REPO}")
        print(f"🌿 Branch: {GIT_BRANCH}")

        if repo_has_marker(repo):

            print("⚠️ SYNC_DISABLED ditemukan.")
            print("Sinkronisasi dibatalkan.")
            return

        # DOWNLOAD DAN GABUNGKAN SEMUA SOURCE
        base_src = get_combined_sources()

        if not base_src:

            print("❌ Tidak ada data source. Tidak ada file yang diubah.")
            return

        # Validasi: tidak boleh ada #EXTM3U di bagian atas
        base_src = clean_source(base_src)

        print("\n📂 Membaca file repository...")

        files = repo.get_contents(
            "",
            ref=GIT_BRANCH
        )

        total = len(files)

        print(f"📊 Total item di root repository: {total}")

        success = 0

        for idx, f in enumerate(files, 1):

            if f.type != "file":
                continue

            print("\n-----------------------------------")
            print(f"({idx}/{total}) Memproses: {f.name}")
            print("-----------------------------------")

            try:

                update_file(
                    repo,
                    f.name,
                    base_src
                )

                success += 1

            except Exception as e:

                print(f"❌ Error pada {f.name}: {e}")

            pytime.sleep(SLEEP_BETWEEN_COMMITS_SEC)

        print("\n===================================")
        print("🎯 SEMUA PROSES SELESAI")
        print(f"Repository : {TARGET_REPO}")
        print(f"Source     : {len(SOURCE_URLS)}")
        print(f"File       : {success}")
        print("===================================")

    except Exception as e:

        print(f"\n❌ ERROR UTAMA: {e}")

    finally:

        if g is not None:
            g.close()


# ==================================================
# RUN
# ==================================================

if __name__ == "__main__":
    main()

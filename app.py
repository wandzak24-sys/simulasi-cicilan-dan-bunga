"""
Simulasi Cicilan Kredit - Tanpa Bunga & Bunga Flat (versi Streamlit)

Jalankan lokal : streamlit run app.py
"""

import pandas as pd
import streamlit as st


# ----------------------------------------------------------------------------
# LOGIKA PERHITUNGAN
# ----------------------------------------------------------------------------
def rupiah(angka):
    return "Rp " + f"{int(round(angka)):,}".replace(",", ".")


def hitung_jadwal(pokok, tenor, bunga_flat_tahunan):
    """Bunga flat: total bunga = pokok x bunga/tahun x tenor/12, dibagi rata per bulan."""
    total_bunga = round(pokok * (bunga_flat_tahunan / 100) * tenor / 12)
    pokok_dasar, sisa_p = divmod(pokok, tenor)
    bunga_dasar, sisa_b = divmod(total_bunga, tenor)

    jadwal, sisa = [], pokok
    for i in range(1, tenor + 1):
        ang_pokok = pokok_dasar + (sisa_p if i == tenor else 0)
        ang_bunga = bunga_dasar + (sisa_b if i == tenor else 0)
        sisa -= ang_pokok
        jadwal.append((i, ang_pokok, ang_bunga, ang_pokok + ang_bunga, sisa))
    return jadwal


def bunga_efektif_tahunan(dana_diterima, jadwal):
    """Estimasi bunga efektif per tahun (IRR, metode bisection)."""
    cicilan = [b[3] for b in jadwal]
    if dana_diterima <= 0 or sum(cicilan) <= dana_diterima:
        return 0.0

    def nilai_sekarang(r):
        return sum(c / (1 + r) ** t for t, c in enumerate(cicilan, start=1))

    rendah, tinggi = 0.0, 1.0
    for _ in range(200):
        tengah = (rendah + tinggi) / 2
        if nilai_sekarang(tengah) > dana_diterima:
            rendah = tengah
        else:
            tinggi = tengah
    r_bulanan = (rendah + tinggi) / 2
    return ((1 + r_bulanan) ** 12 - 1) * 100


def simulasi(harga, dp, tenor, bunga, admin):
    pokok = harga - dp
    jadwal = hitung_jadwal(pokok, tenor, bunga)
    total_cicilan = sum(b[3] for b in jadwal)
    total_bayar = dp + admin + total_cicilan
    return {
        "pokok": pokok,
        "jadwal": jadwal,
        "cicilan": jadwal[0][3],
        "cicilan_terakhir": jadwal[-1][3],
        "total_bunga": sum(b[2] for b in jadwal),
        "total_bayar": total_bayar,
        "selisih": total_bayar - harga,
        "eir": bunga_efektif_tahunan(pokok - admin, jadwal),
    }


def tabel_jadwal(jadwal, format_rupiah=True):
    df = pd.DataFrame(jadwal, columns=["Bulan", "Angsuran Pokok", "Angsuran Bunga",
                                       "Total Cicilan", "Sisa Pokok"])
    if format_rupiah:
        for kolom in df.columns[1:]:
            df[kolom] = df[kolom].map(rupiah)
    return df


# ----------------------------------------------------------------------------
# TAMPILAN
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Simulasi Cicilan Kredit", page_icon="💳", layout="wide")
st.title("💳 Simulasi Cicilan Kredit")
st.caption("Bandingkan cicilan tanpa bunga dan bunga flat, lengkap dengan estimasi bunga efektif.")

with st.sidebar:
    st.header("Data Kredit")
    mode = st.radio("Jenis cicilan", ["Tanpa Bunga (0%)", "Bunga Flat"], index=1)
    harga = st.number_input("Harga barang (Rp)", min_value=0, value=15_000_000, step=100_000)

    dp_jenis = st.radio("DP dalam", ["Rupiah", "Persen"], horizontal=True)
    if dp_jenis == "Persen":
        dp_persen = st.number_input("DP (%)", min_value=0.0, max_value=99.0, value=20.0, step=1.0)
        dp = round(harga * dp_persen / 100)
        st.caption(f"DP = {rupiah(dp)}")
    else:
        dp = st.number_input("Uang muka / DP (Rp)", min_value=0, value=3_000_000, step=100_000)

    tenor = st.selectbox("Tenor (bulan)", [3, 6, 9, 12, 18, 24, 36, 48, 60], index=3)
    bunga_input = st.number_input("Bunga flat (% per tahun)", min_value=0.0, value=10.0,
                                  step=0.5, disabled=(mode == "Tanpa Bunga (0%)"))
    admin = st.number_input("Biaya admin / provisi (Rp)", min_value=0, value=0, step=50_000)

bunga = 0.0 if mode == "Tanpa Bunga (0%)" else bunga_input

if harga <= 0:
    st.warning("Masukkan harga barang terlebih dahulu.")
    st.stop()
if dp >= harga:
    st.error("DP harus lebih kecil dari harga barang.")
    st.stop()

hasil = simulasi(harga, dp, tenor, bunga, admin)

tab_hasil, tab_banding = st.tabs(["Hasil Simulasi", "Bandingkan 0% vs Flat"])

with tab_hasil:
    c1, c2, c3 = st.columns(3)
    c1.metric("Cicilan per bulan", rupiah(hasil["cicilan"]))
    c2.metric("Pokok pinjaman", rupiah(hasil["pokok"]))
    c3.metric("Total bunga", rupiah(hasil["total_bunga"]))

    c4, c5, c6 = st.columns(3)
    c4.metric("Total pembayaran", rupiah(hasil["total_bayar"]),
              help="DP + biaya admin + seluruh cicilan")
    c5.metric("Lebih mahal dari tunai", rupiah(hasil["selisih"]))
    c6.metric("Bunga efektif / tahun", f"{hasil['eir']:.2f}%",
              help="Estimasi bunga sebenarnya (IRR). Biasanya jauh lebih tinggi dari bunga flat.")

    if hasil["cicilan_terakhir"] != hasil["cicilan"]:
        st.caption(f"Cicilan bulan terakhir {rupiah(hasil['cicilan_terakhir'])} "
                   "(penyesuaian pembulatan).")

    st.subheader("Jadwal angsuran")
    st.dataframe(tabel_jadwal(hasil["jadwal"]), hide_index=True, use_container_width=True)

    csv = tabel_jadwal(hasil["jadwal"], format_rupiah=False).to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇️ Unduh jadwal (CSV)", csv, "jadwal_cicilan.csv", "text/csv")

with tab_banding:
    nol = simulasi(harga, dp, tenor, 0.0, admin)
    flat = simulasi(harga, dp, tenor, bunga_input, admin)

    perbandingan = pd.DataFrame({
        "": ["Cicilan per bulan", "Total bunga", "Total pembayaran",
             "Lebih mahal dari tunai", "Bunga efektif / tahun"],
        "Tanpa Bunga": [rupiah(nol["cicilan"]), rupiah(nol["total_bunga"]),
                        rupiah(nol["total_bayar"]), rupiah(nol["selisih"]),
                        f"{nol['eir']:.2f}%"],
        f"Flat {bunga_input:g}% / tahun": [rupiah(flat["cicilan"]), rupiah(flat["total_bunga"]),
                                           rupiah(flat["total_bayar"]), rupiah(flat["selisih"]),
                                           f"{flat['eir']:.2f}%"],
    })
    st.dataframe(perbandingan, hide_index=True, use_container_width=True)
    st.info(f"Selisih total pembayaran: **{rupiah(flat['total_bayar'] - nol['total_bayar'])}**")

st.divider()
st.caption("Simulasi ini hanya perkiraan. Angka resmi mengikuti perjanjian dengan penyedia kredit.")

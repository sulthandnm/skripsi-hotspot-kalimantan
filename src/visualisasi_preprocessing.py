"""Visualisasi deskriptif berkas hasil prapemrosesan, tanpa mengubah sumber.

Jalankan dari terminal VS Code: python visualisasi_preprocessing.py
Pengaturan relatif terhadap lokasi config, bukan working directory terminal.
Semua grafik menggunakan periode train; tidak membentuk target akhir ConvLSTM.
"""
from __future__ import annotations

import argparse
import html
import hashlib
import json
import platform
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Tetap dapat dijalankan tanpa jendela interaktif.
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import netCDF4
from netCDF4 import Dataset, num2date
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def nc_months(ds):
    t = ds.variables["time"]
    dates = num2date(t[:], t.units, calendar=getattr(t, "calendar", "standard"))
    return pd.PeriodIndex([f"{d.year:04}-{d.month:02}" for d in dates], freq="M")


def clean_array(v):
    a = np.ma.asarray(v, dtype=float).filled(np.nan)
    a[a == -9999] = np.nan
    return a


def read_grid(path, variable, period, bbox):
    with Dataset(path) as ds:
        time = nc_months(ds)
        if time.has_duplicates:
            raise ValueError(f"Bulan duplikat: {path}")
        wanted = pd.period_range(*period, freq="M")
        if not wanted.isin(time).all():
            raise ValueError(f"Bulan hilang pada {path}")
        lat, lon = np.asarray(ds["lat"][:]), np.asarray(ds["lon"][:])
        if not ((np.diff(lat) > 0).all() or (np.diff(lat) < 0).all()):
            raise ValueError("Lintang harus monoton")
        if not (np.diff(lon) > 0).all():
            raise ValueError("Bujur harus meningkat")
        x0, x1, y0, y1 = bbox
        if x0 < lon.min() - .025 or x1 > lon.max() + .025 or y0 < lat.min() - .025 or y1 > lat.max() + .025:
            raise ValueError("Bbox harus berada di dalam cakupan grid sumber")
        iy = np.flatnonzero((lat >= y0) & (lat < y1))
        ix = np.flatnonzero((lon >= x0) & (lon < x1))
        if not len(iy) or not len(ix):
            raise ValueError("Jendela tidak beririsan dengan data")
        ti = time.get_indexer(wanted)
        cube = np.stack([clean_array(ds[variable][int(t), iy[0]:iy[-1]+1, ix[0]:ix[-1]+1]) for t in ti])
        v = ds[variable]
        info = {"variable": variable, "shape_source": list(v.shape), "dtype": str(v.dtype),
                "attributes": {k: str(v.getncattr(k)) for k in v.ncattrs()},
                "source_period": [str(time.min()), str(time.max())],
                "lat_step": float(np.median(np.abs(np.diff(lat)))),
                "lon_step": float(np.median(np.diff(lon))),
                "coordinate_duplicates": int(len(lat)-len(np.unique(lat))+len(lon)-len(np.unique(lon))),
                "subset_shape": list(cube.shape), "missing_subset_values": int(np.isnan(cube).sum()),
                "subset_min": float(np.nanmin(cube)), "subset_max": float(np.nanmax(cube)),
                "finite_cells_each_month_min": int(np.isfinite(cube).sum((1,2)).min()),
                "finite_cells_each_month_max": int(np.isfinite(cube).sum((1,2)).max())}
        return wanted, lat[iy], lon[ix], cube, info


def read_index(path, col, wanted):
    df = pd.read_csv(path)
    dates = pd.to_datetime(df["date"], errors="raise").dt.to_period("M")
    if dates.duplicated().any():
        raise ValueError(f"Bulan duplikat pada {path}")
    value = pd.to_numeric(df[col], errors="coerce")
    value = value.mask(value <= -90)  # Kode sentinel indeks iklim, bukan nol.
    series = pd.Series(value.to_numpy(), index=dates).reindex(wanted)
    if series.isna().any():
        raise ValueError(f"Indeks hilang pada periode train: {path}")
    return series.to_numpy(), {"column": col, "source_rows": len(df), "selected_months": len(series),
                              "missing_selected": int(series.isna().sum()), "min": float(series.min()), "max": float(series.max())}


def read_hotspots(path, wanted, bbox, step):
    cols = ["latitude", "longitude", "acq_date", "acq_time", "satellite", "confidence", "type", "datetime_local"]
    df = pd.read_csv(path, usecols=cols, dtype={"acq_time": str})
    key = ["latitude", "longitude", "acq_date", "acq_time", "satellite"]
    duplicate = int(df.duplicated(key).sum())
    invalid = df[key + ["confidence", "type"]].isna().any(axis=1) | ~df.latitude.between(-90,90) | ~df.longitude.between(-180,180)
    wrong_rule = (df["type"] != 0) | (df.confidence < 30)
    if duplicate or invalid.any() or wrong_rule.any():
        raise ValueError("Data titik tidak memenuhi aturan bersih; periksa duplikat, koordinat, type, confidence")
    utc_month = pd.to_datetime(df.acq_date, errors="raise").dt.to_period("M")
    local_month = pd.to_datetime(df.datetime_local, errors="raise").dt.to_period("M")
    x0, x1, y0, y1 = bbox
    inside = (df.longitude >= x0) & (df.longitude < x1) & (df.latitude >= y0) & (df.latitude < y1)
    selected = df.loc[inside & utc_month.isin(wanted)].copy()
    selected["month"] = utc_month.loc[selected.index]
    if not selected.satellite.isin(["Terra", "Aqua"]).all():
        raise ValueError("Nama satelit belum dikenali")
    counts = selected.groupby(["month", "satellite"]).size().unstack(fill_value=0).reindex(index=wanted, columns=["Terra", "Aqua"], fill_value=0)
    # Nol berarti tidak ada rekaman pada berkas, bukan bukti tidak terjadi kebakaran.
    xe = np.arange(x0, x1 + step/2, step)
    ye = np.arange(y0, y1 + step/2, step)
    if not np.isclose(xe[-1], x1) or not np.isclose(ye[-1], y1):
        raise ValueError("Lebar bbox harus kelipatan resolusi histogram")
    hist, _, _ = np.histogram2d(selected.latitude, selected.longitude, bins=[ye, xe])
    assert int(hist.sum()) == len(selected) == int(counts.to_numpy().sum())
    info = {"source_rows": len(df), "duplicates": duplicate, "invalid_rows": int(invalid.sum()),
            "filter_violations": int(wrong_rule.sum()), "utc_local_month_differences_source": int((utc_month != local_month).sum()),
            "selected_rows": len(selected), "selected_months_with_records": int((counts.sum(axis=1)>0).sum()),
            "satellite_counts_selected": {str(k): int(v) for k,v in selected.satellite.value_counts().items()},
            "coordinate_range_selected": {"latitude": [float(selected.latitude.min()), float(selected.latitude.max())],
                                          "longitude": [float(selected.longitude.min()), float(selected.longitude.max())]},
            "aqua_first_date_source": str(df.loc[df.satellite.eq("Aqua"), "acq_date"].min())}
    return counts, hist, xe, ye, info


def save(fig, stem, out, dpi):
    # Colorbar Matplotlib dapat dirasterkan otomatis; pertahankan objek vektor.
    for ax in fig.axes:
        for collection in ax.collections:
            collection.set_rasterized(False)
    for ext in ("png", "svg", "pdf"):
        fig.savefig(out / f"{stem}.{ext}", dpi=dpi, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def title(fig, heading, subtitle):
    # Posisi otomatis memberi ruang khusus judul pada constrained_layout.
    fig.suptitle(heading + "\n" + subtitle, fontsize=12)


def run(config_path):
    config_path = Path(config_path).resolve()
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    pcpath = (config_path.parent / cfg["project_config"]).resolve()
    project = json.loads(pcpath.read_text(encoding="utf-8"))
    root = (pcpath.parent / project["data_root"]).resolve()
    out = (config_path.parent / cfg["output_dir"]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    period = project["splits"]["train"]
    if project["calendar"] != "UTC":
        raise ValueError("Skrip menggunakan bulan UTC; periksa konfigurasi proyek")
    paths = {k: root / project["files"][k] for k in ("precipitation", "hotspot_points", "dmi", "nino34")}
    paths["dry_proxy"] = root / cfg["dry_file"]
    for p in paths.values():
        if not p.is_file():
            raise FileNotFoundError(p)
    bbox = cfg["bbox"]
    print("Membaca CHIRPS dan proksi kering ...", flush=True)
    dates, lat, lon, rain, rinfo = read_grid(paths["precipitation"], "precip", period, bbox)
    dd, dy, dx, dry, dinfo = read_grid(paths["dry_proxy"], "bk_berjalan", period, bbox)
    if not (dates.equals(dd) and np.array_equal(lat,dy) and np.array_equal(lon,dx)):
        raise ValueError("Grid/waktu proksi kering berbeda")
    if "mm/month" != rinfo["attributes"].get("units") or np.nanmin(rain) < 0:
        raise ValueError("Satuan/rentang curah hujan tidak sesuai")
    if "<= 100" not in dinfo["attributes"].get("long_name", ""):
        raise ValueError("Definisi proksi kering perlu diperiksa")
    valid = np.isfinite(rain)
    if not np.array_equal(np.isfinite(dry), valid):
        raise ValueError("Mask proksi kering berbeda dengan hujan")
    if not np.array_equal(valid, np.broadcast_to(valid[0],valid.shape)):
        raise ValueError("Mask berubah terhadap waktu; rata-rata perlu rancangan ulang")
    running = np.zeros(rain.shape[1:], dtype=int)
    for i in range(len(dates)):
        running = np.where(valid[i], np.where(rain[i] <= 100, running+1, 0), running)
        if not np.array_equal(running[valid[i]], dry[i][valid[i]]):
            raise ValueError("Proksi kering tidak cocok dengan perhitungan ulang <=100 mm")
    weights = np.broadcast_to(np.cos(np.deg2rad(lat))[:,None], rain.shape[1:])
    pmean = np.array([np.average(a[m], weights=weights[m]) for a,m in zip(rain, valid)])
    dryfrac = ((rain <= 100) & valid).sum((1,2)) / valid.sum((1,2)) * 100
    bkmean = np.array([a[m].mean() for a,m in zip(dry,valid)])
    print("Membaca titik hotspot dan indeks iklim ...", flush=True)
    counts, hist, xe, ye, hinfo = read_hotspots(paths["hotspot_points"], dates, bbox, cfg["hotspot_bin_degrees"])
    dmi, iinfo = read_index(paths["dmi"], "dmi", dates)
    nino, ninfo = read_index(paths["nino34"], "nino34_c", dates)
    monthly = pd.DataFrame({"year_month": dates.astype(str), "year": dates.year, "month": dates.month,
                            "precip_mean_mm_month": pmean, "hotspot_records": counts.sum(axis=1).to_numpy(),
                            "terra_records": counts.Terra.to_numpy(), "aqua_records": counts.Aqua.to_numpy(),
                            "dmi_file_value": dmi, "nino34_c": nino, "dry_cells_le100_percent": dryfrac,
                            "dry_run_mean_months": bkmean, "valid_rain_cells": valid.sum((1,2))})
    monthly.to_csv(out/"ringkasan_bulanan_train.csv", index=False)
    # Rata-rata temporal dengan mask tetap, tidak mengganti sel kosong menjadi nol.
    meanmap = np.full(rain.shape[1:], np.nan)
    meanmap[valid[0]] = rain[:,valid[0]].mean(axis=0)
    np.savez_compressed(out/"data_peta_train.npz", lat=lat, lon=lon, rain_mean=meanmap,
                        hotspot_counts=hist.astype(int), longitude_edges=xe, latitude_edges=ye)
    spatial = pd.DataFrame({"lat_center": np.repeat((ye[:-1]+ye[1:])/2,len(xe)-1),
                            "lon_center": np.tile((xe[:-1]+xe[1:])/2,len(ye)-1), "hotspot_records": hist.astype(int).ravel()})
    spatial.to_csv(out/"histogram_spasial_hotspot_train.csv",index=False)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.alpha": .2,
                         "svg.fonttype": "none", "pdf.fonttype": 42, "axes.titleweight": "bold"})
    subtitle = f"Data latih {period[0]}–{period[1]} | jendela koordinat, bukan batas administrasi"
    blue, orange, green = "#0072B2", "#D55E00", "#009E73"
    t = dates.to_timestamp()
    print("Membuat lima grafik ...", flush=True)
    fig, axes = plt.subplots(4,1, figsize=(11,10), sharex=True, layout="constrained")
    axes[0].plot(t,pmean,color=blue,lw=1.5)
    axes[0].set_ylabel("Curah hujan\n(mm/bulan)")
    axes[0].set_title("Rata-rata spasial berbobot cos(lintang)", fontsize=10,loc="left")
    axes[1].plot(t,monthly.hotspot_records,color="#333333",lw=1.4,label="Total")
    axes[1].plot(t,monthly.terra_records,color=blue,lw=.9,label="Terra")
    axes[1].plot(t,monthly.aqua_records,color=orange,lw=.9,label="Aqua")
    axes[1].axvline(pd.Timestamp("2002-07-01"),color="#777777",ls="--",lw=1)
    axes[1].set_ylabel("Rekaman hotspot\nper bulan (UTC)")
    axes[1].legend(ncol=3,frameon=False,loc="upper left")
    axes[2].plot(t,dmi,color=green,lw=1.3)
    axes[2].axhline(0,color="#555555",lw=.7)
    axes[2].set_ylabel("DMI\n(nilai berkas)")
    axes[3].plot(t,nino,color=orange,lw=1.3)
    axes[3].axhline(0,color="#555555",lw=.7)
    axes[3].set_ylabel("Niño3.4\n(°C)")
    axes[3].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[3].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[3].set_xlabel("Tahun")
    title(fig,"Deret waktu curah hujan, hotspot, dan indeks iklim",subtitle)
    save(fig,"01_deret_waktu",out,cfg["dpi"])

    fig, axes = plt.subplots(2,1,figsize=(10,7),sharex=True,layout="constrained")
    for ax,col,label,color in zip(axes,["precip_mean_mm_month","hotspot_records"],
                                ["Curah hujan (mm/bulan)","Rekaman hotspot per bulan"],[blue,orange]):
        groups = [monthly.loc[monthly.month.eq(m),col].to_numpy() for m in range(1,13)]
        bp = ax.boxplot(groups,tick_labels=MONTHS,patch_artist=True,widths=.6,
                        medianprops={"color":"black","linewidth":1.5},flierprops={"marker":"o","markersize":3})
        for patch in bp["boxes"]:
            patch.set_facecolor(color); patch.set_alpha(.55)
        ax.set_ylabel(label)
    axes[1].set_yscale("symlog",linthresh=100)
    axes[1].set_title("Sumbu y symlog: linear hingga 100, logaritmik di atas 100",fontsize=10,loc="left")
    axes[1].set_xlabel("Bulan kalender (17 pengamatan per bulan)")
    title(fig,"Distribusi musiman curah hujan dan rekaman hotspot",subtitle)
    save(fig,"02_distribusi_musiman",out,cfg["dpi"])

    fig, axes = plt.subplots(1,2,figsize=(11,6),layout="constrained")
    cmap = plt.get_cmap("viridis").copy(); cmap.set_bad("#e5e5e5")
    im=axes[0].pcolormesh(lon,lat,meanmap,shading="nearest",cmap=cmap)
    fig.colorbar(im,ax=axes[0],shrink=.76,label="Curah hujan rata-rata (mm/bulan)")
    axes[0].set_title("CHIRPS 0,05° × 0,05°")
    hm=axes[1].pcolormesh(xe,ye,np.ma.masked_equal(hist,0),cmap="magma",norm=LogNorm(vmin=1,vmax=max(2,hist.max())))
    fig.colorbar(hm,ax=axes[1],shrink=.76,label="Total rekaman per bin (skala log)")
    axes[1].set_title("Histogram hotspot 0,25° × 0,25°")
    for ax in axes:
        ax.set(xlim=bbox[:2],ylim=bbox[2:],xlabel="Bujur (°BT)",ylabel="Lintang (°; negatif = LS)")
        ax.set_aspect(1/np.cos(np.deg2rad(np.mean(bbox[2:])))); ax.grid(alpha=.15)
    title(fig,"Pola spasial pada jendela eksplorasi sekitar Kalimantan",subtitle)
    save(fig,"03_pola_spasial",out,cfg["dpi"])

    fig, axes = plt.subplots(1,2,figsize=(11,7),layout="constrained")
    for ax,col,heading,cm,unit,limit in zip(axes,["dry_cells_le100_percent","dry_run_mean_months"],
             ["Persentase sel dengan hujan ≤100 mm","Rata-rata lama bulan kering berjalan"],
             ["cividis","YlOrBr"],["Sel valid (%)","Bulan"],[100,None]):
        pivot=monthly.pivot(index="year",columns="month",values=col)
        im=ax.pcolormesh(np.arange(13)-.5,np.arange(len(pivot)+1)-.5,pivot.to_numpy(),
                         shading="flat",cmap=cm,vmin=0,vmax=limit)
        ax.invert_yaxis()
        ax.set_xticks(range(12),MONTHS,rotation=45,ha="right")
        ax.set_yticks(range(len(pivot)),pivot.index)
        ax.set(xlabel="Bulan",ylabel="Tahun",title=heading); ax.grid(False)
        fig.colorbar(im,ax=ax,shrink=.8,label=unit)
    title(fig,"Proksi bulan kering pada berkas hasil prapemrosesan",subtitle)
    save(fig,"04_proksi_bulan_kering",out,cfg["dpi"])

    x, y = pmean[:-1], monthly.hotspot_records.to_numpy()[1:]
    rho = float(pd.Series(x).rank().corr(pd.Series(y).rank()))
    pairs=pd.DataFrame({"input_month":dates[:-1].astype(str),"target_month":dates[1:].astype(str),
                       "precip_mean_mm_month_t":x,"hotspot_records_t_plus_1":y,"input_calendar_month":dates[:-1].month})
    pairs.to_csv(out/"pasangan_hujan_hotspot_lag1_train.csv",index=False)
    fig,ax=plt.subplots(figsize=(9,6),layout="constrained")
    cm=plt.get_cmap("twilight_shifted",12)
    sc=ax.scatter(x,y,c=dates[:-1].month,cmap=cm,vmin=.5,vmax=12.5,s=35,alpha=.8,edgecolors="white",linewidths=.4)
    cb=fig.colorbar(sc,ax=ax,ticks=range(1,13),label="Bulan curah hujan (t)"); cb.ax.set_yticklabels(MONTHS)
    ax.set(xlabel="Rata-rata curah hujan bulan t (mm/bulan)",ylabel="Rekaman hotspot bulan t+1")
    ax.set_yscale("symlog",linthresh=100)
    ax.text(.98,.98,f"n = {len(x)} pasangan bulan\nSpearman ρ = {rho:.3f}\nSumbu y symlog",ha="right",va="top",transform=ax.transAxes,
            bbox={"facecolor":"white","edgecolor":"none","alpha":.9})
    title(fig,"Hubungan deskriptif hujan dan hotspot satu bulan berikutnya",subtitle)
    save(fig,"05_hujan_hotspot_lag1",out,cfg["dpi"])

    pmin=monthly.loc[monthly.precip_mean_mm_month.idxmin()]
    pmax=monthly.loc[monthly.precip_mean_mm_month.idxmax()]
    hmax=monthly.loc[monthly.hotspot_records.idxmax()]
    dmax=monthly.loc[monthly.dry_cells_le100_percent.idxmax()]
    med=monthly.groupby("month")[["precip_mean_mm_month","hotspot_records"]].median()
    rr,cc=np.unravel_index(np.argmax(hist),hist.shape)
    metrics={"period":period,"bbox":bbox,"n_months":len(dates),"rain_min_month":pmin.year_month,
             "rain_min":float(pmin.precip_mean_mm_month),"rain_max_month":pmax.year_month,"rain_max":float(pmax.precip_mean_mm_month),
             "hotspot_peak_month":hmax.year_month,"hotspot_peak_count":int(hmax.hotspot_records),
             "dry_peak_month":dmax.year_month,"dry_peak_percent":float(dmax.dry_cells_le100_percent),
             "rain_median_lowest_calendar_month":int(med.precip_mean_mm_month.idxmin()),
             "hotspot_median_highest_calendar_month":int(med.hotspot_records.idxmax()),
             "max_bin_count":int(hist.max()),"max_bin_lon":[float(xe[cc]),float(xe[cc+1])],
             "max_bin_lat":[float(ye[rr]),float(ye[rr+1])],"lag1_spearman":rho,"lag1_n":len(x),
             "precip_exactly_100":int((rain==100).sum()),"bk_recomputed_matches":True}
    sources={k:{"path":str(p),"bytes":p.stat().st_size,"sha256":sha256(p)} for k,p in paths.items()}
    producer_paths = [root/"Hotspot/process_firms_monthly.py",
                      root/"CHIRPS (Precipitation Data) Monthly/process_chirps_monthly.py",
                      root/"Monthly Dry Proximity/process_bulan_kering.py"]
    audit={"scope":cfg["bbox_note"],"train_only":True,"metrics":metrics,"source_files":sources,
           "precipitation":rinfo,"dry_proxy":dinfo,"hotspot":hinfo,"dmi":iinfo,"nino34":ninfo,
           "versions":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,
                       "matplotlib":matplotlib.__version__,"netCDF4":netCDF4.__version__},
           "preprocessing_scripts":[{"path":str(p),"sha256":sha256(p)} for p in producer_paths],
           "visualisation_script_sha256":sha256(Path(__file__)),
           "figure_files":[p.name for p in sorted(out.glob("0*.*"))]}
    (out/"audit_visualisasi.json").write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf-8")
    write_notes(out,metrics,hinfo,rinfo,sources,period,med)
    write_gallery(out)
    for stem in ["01_deret_waktu","02_distribusi_musiman","03_pola_spasial","04_proksi_bulan_kering","05_hujan_hotspot_lag1"]:
        for ext in ("png","svg","pdf"):
            assert (out/f"{stem}.{ext}").stat().st_size > 1000
    print(json.dumps(metrics,indent=2,ensure_ascii=False),flush=True)
    print(f"Selesai. Hasil: {out}",flush=True)


def write_notes(out,m,h,r,sources,period,med):
    # Paragraf berikut memakai angka yang dihitung, bukan hasil prediksi model.
    text=f"""# Catatan visualisasi hasil prapemrosesan

## Sumber dan ruang lingkup

Seluruh grafik menggunakan data latih {period[0]} sampai {period[1]} ({m['n_months']} bulan), sesuai config proyek. Data validasi 2018–2021 dan uji 2022–2025 tidak digunakan untuk grafik maupun korelasi. Jendela koordinat adalah {m['bbox'][0]}–{m['bbox'][1]}° BT dan {abs(m['bbox'][2])}° LS–{m['bbox'][3]}° LU. Jendela ini BUKAN poligon Kalimantan Indonesia: bagian Malaysia dan wilayah laut dapat termasuk. Angka berikut tidak boleh disebut statistik lima provinsi Kalimantan.

Berkas kerja dipilih dari Data_CONVLSTM, sesuai config penelitian. Salinan pada audit_data_20261017/extracted tidak dipakai. Data raw dan pembaruan indeks hingga 2026 tidak dicampurkan. Suhu ERA5-Land dan poligon administrasi belum dikonfigurasi; indeks copula dan tensor akhir belum tersedia. Grafik merupakan eksplorasi awal, bukan hasil pelatihan atau evaluasi ConvLSTM.

| Masukan | Keadaan sumber dan penggunaan |
|---|---|
| CHIRPS NetCDF | Dimensi sumber {r['shape_source']}; precip, int16, mm/bulan, resolusi 0,05°. Nilai -9999 dimask; nol mm tetap sah. Dipilih sel pusat di dalam jendela. |
| Hotspot CSV.gz | {h['source_rows']:,} rekaman bersih; {h['selected_rows']:,} dalam jendela dan periode train. Duplikat kunci lokasi–tanggal–waktu–satelit: {h['duplicates']}. type=0 dan confidence≥30 terverifikasi. |
| Proksi kering NetCDF | bk_berjalan, satuan bulan, ambang ≤100 mm. Kesesuaian nilai dengan penghitungan ulang dari CHIRPS diperiksa pada seluruh subset train. |
| DMI dan Niño3.4 CSV | Dipilih melalui bulan; masing-masing 204 nilai tanpa bulan hilang/duplikat pada train. Niño3.4 memakai kolom nino34_c (°C). Unit DMI tidak tertulis dalam CSV, sehingga sumbu diberi label nilai berkas; tidak diasumsikan terstandardisasi. |

Skrip awal CHIRPS memakai mask sel valid sepanjang 2001–2025. Karena itu, meskipun nilai pada grafik dibatasi ke train, pemilihan spasial sumber telah mempertimbangkan keseluruhan periode. Untuk pemodelan akhir, mask perlu dibentuk kembali dari data latih atau batas geografis independen. Sebanyak {r['finite_cells_each_month_min']:,} sel CHIRPS valid tersedia setiap bulan pada jendela ini; sel kosong pada jendela terutama tidak dapat dibedakan dari sel yang telah dikeluarkan oleh mask lama hanya dari file hasil.

Skrip awal hotspot membuat bulan menurut UTC+7. Visualisasi ini menghitung ulang bulan menggunakan acq_date (UTC) agar sesuai config penelitian; {h['utc_local_month_differences_source']:,} rekaman pada seluruh sumber mempunyai bulan lokal berbeda dari UTC. Jumlah rekaman dihitung dari berkas titik, bukan memakai total bulanan nasional. Batas seleksi periode pada berkas titik awal berbasis waktu lokal, sehingga kelengkapan pada ujung periode tetap perlu diaudit terhadap arsip sumber.

Tidak dilakukan normalisasi, standardisasi, imputasi, atau sampling acak. Rata-rata hujan spasial dibobot cos(lintang); persentase sel kering dan rata-rata bk_berjalan dihitung tanpa bobot untuk mengikuti arti ringkasan proksi sumber. Proksi kering lama memakai ≤100 mm, sedangkan config proposal memakai <100 mm: terdapat {m['precip_exactly_100']:,} nilai sel-bulan tepat 100 mm dalam subset. Grafik sengaja mempertahankan definisi sumber. bk_maks_tahunan tidak digunakan karena dapat memuat informasi bulan mendatang.

## 1. Deret waktu curah hujan, hotspot, dan indeks iklim

**Usulan keterangan gambar.** Deret waktu rata-rata curah hujan CHIRPS berbobot cos(lintang), jumlah rekaman hotspot MODIS menurut bulan UTC dan satelit, serta indeks DMI dan Niño3.4 pada jendela eksplorasi 108–119° BT dan 4,5° LS–4,5° LU selama 2001–2017 (204 bulan). Garis putus-putus pada panel hotspot menandai Juli 2002, awal ketersediaan Aqua dalam berkas.

**Interpretasi.** Jumlah rekaman hotspot tertinggi terdapat pada {m['hotspot_peak_month']}, sebanyak {m['hotspot_peak_count']:,} rekaman. Rata-rata hujan berkisar antara {m['rain_min']:.1f} mm/bulan pada {m['rain_min_month']} dan {m['rain_max']:.1f} mm/bulan pada {m['rain_max_month']}. Perubahan antarbulan memberikan alasan untuk mempertahankan urutan waktu dalam masukan model. Perubahan jumlah deteksi juga dapat dipengaruhi ketersediaan satelit dan kondisi pengamatan; grafik ini belum membuktikan pengaruh kausal iklim terhadap kebakaran. DMI dan Niño3.4 merupakan indeks regional, bukan suhu udara lokal.

## 2. Distribusi musiman curah hujan dan rekaman hotspot

**Usulan keterangan gambar.** Distribusi bulanan rata-rata curah hujan dan jumlah rekaman hotspot pada jendela eksplorasi selama 2001–2017, dengan 17 pengamatan untuk setiap bulan kalender. Kotak menunjukkan kuartil pertama sampai ketiga, garis di dalam kotak median, whisker hingga pengamatan terakhir dalam 1,5 rentang antarkuartil, dan titik di luar whisker nilai ekstrem menurut aturan boxplot. Panel hotspot menggunakan skala symlog, linear hingga 100 rekaman dan logaritmik di atasnya.

**Interpretasi.** Median hujan terendah dijumpai pada bulan {MONTHS[m['rain_median_lowest_calendar_month']-1]} ({med.loc[m['rain_median_lowest_calendar_month'],'precip_mean_mm_month']:.1f} mm/bulan), sedangkan median jumlah rekaman hotspot tertinggi pada bulan {MONTHS[m['hotspot_median_highest_calendar_month']-1]} ({med.loc[m['hotspot_median_highest_calendar_month'],'hotspot_records']:.0f} rekaman). Perbedaan antarbulan mendukung penggunaan informasi musim dalam pemodelan. Sebaran antartahun tetap perlu diperhatikan; titik ekstrem pada boxplot tidak otomatis merupakan kesalahan data dan tidak dibuang dalam visualisasi ini.

## 3. Pola spasial pada jendela eksplorasi

**Usulan keterangan gambar.** Rata-rata temporal curah hujan bulanan CHIRPS pada resolusi sumber 0,05° × 0,05° dan akumulasi rekaman hotspot dalam bin 0,25° × 0,25° selama 2001–2017. Sumbu menampilkan koordinat geografis bujur–lintang dalam derajat sesuai sumber, tanpa proyeksi metrik atau garis batas administrasi. Metadata CRS formal tidak tersimpan pada NetCDF yang diperiksa. Abu-abu pada panel hujan menunjukkan sel tanpa nilai; putih pada panel hotspot berarti tidak ada rekaman dalam bin. Warna hotspot menggunakan skala logaritmik.

**Interpretasi.** Rekaman hotspot tidak tersebar merata di dalam jendela. Bin dengan jumlah tertinggi memuat {m['max_bin_count']:,} rekaman pada bujur {m['max_bin_lon'][0]:.2f}–{m['max_bin_lon'][1]:.2f}° BT dan lintang {m['max_bin_lat'][0]:.2f}–{m['max_bin_lat'][1]:.2f}°. Peta ini membantu menunjukkan perlunya representasi spasial. Jumlah tersebut merupakan akumulasi deteksi, bukan jumlah kebakaran yang berbeda, kepadatan per km², atau luas terbakar. Histogram 0,25° hanya dibuat untuk tampilan; belum merupakan label biner grid-bulan atau tensor akhir. Mask administratif diperlukan sebelum statistik ini digunakan sebagai hasil khusus Kalimantan Indonesia.

## 4. Proksi bulan kering

**Usulan keterangan gambar.** Persentase sel CHIRPS valid dengan curah hujan ≤100 mm/bulan dan rata-rata spasial jumlah bulan kering berturut-turut pada jendela eksplorasi selama 2001–2017. Rata-rata dihitung atas seluruh sel valid, termasuk sel dengan bk_berjalan=0. Skala warna persentase tetap 0–100%. Definisi mengikuti berkas prapemrosesan lama.

**Interpretasi.** Persentase sel kering terbesar terdapat pada {m['dry_peak_month']}, yaitu {m['dry_peak_percent']:.1f}%. Indikator persentase menunjukkan luasan relatif sel yang memenuhi ambang, sedangkan bk_berjalan menunjukkan durasi kering yang berakhir pada bulan pengamatan. Keduanya dapat membantu memahami persistensi kondisi iklim. Ukuran ini memiliki satuan bulan, sehingga tidak dapat ditafsirkan sebagai hari tanpa hujan. Hitungan pada awal 2001 dimulai dari nol dan dapat mengabaikan periode kering sebelum awal data; ambang proposal <100 mm perlu diterapkan kembali saat membentuk fitur akhir.

## 5. Hujan dan hotspot satu bulan berikutnya

**Usulan keterangan gambar.** Hubungan rata-rata curah hujan pada bulan t dengan jumlah rekaman hotspot pada bulan t+1 dalam jendela eksplorasi, menggunakan {m['lag1_n']} pasangan bulan dari periode train. Warna menunjukkan bulan kalender pada waktu t. Sumbu hotspot menggunakan symlog dengan batas linear 100 rekaman. Korelasi Spearman dihitung dari seluruh pasangan, tanpa pemilihan sampel.

**Interpretasi.** Korelasi Spearman antara rata-rata hujan pada bulan t dan jumlah rekaman hotspot pada bulan t+1 adalah {m['lag1_spearman']:.3f}. Nilai ini merupakan hubungan deskriptif agregat wilayah. Hubungan tersebut dapat membantu merumuskan dugaan tentang informasi curah hujan sebelumnya, tetapi belum mengukur kemampuan prediksi pada setiap sel. Rata-rata hujan memakai sel CHIRPS valid, sedangkan jumlah hotspot memakai semua rekaman dalam jendela; dukungan spasial keduanya belum diselaraskan dengan mask akhir. Musiman dan autokorelasi belum dikendalikan; tidak dilakukan uji signifikansi atau klaim kausal. Grafik ini juga belum menguji dependensi curah hujan–suhu, manfaat indeks copula, ataupun kinerja ConvLSTM.

## Pemeriksaan yang dijalankan

- Bulan unik dan lengkap pada masukan train; koordinat grid monoton dan sesuai antarberkas.
- Duplikasi titik, nilai kosong kunci, koordinat, type dan confidence diperiksa.
- Jumlah histogram spasial = jumlah rekaman terpilih = jumlah agregat bulanan.
- Mask CHIRPS dan proksi kering cocok, serta bk_berjalan cocok dengan penghitungan ulang.
- Seluruh pasangan lag tetap di dalam train; tidak ada pasangan Desember 2017–Januari 2018.
- Lima gambar diekspor sebagai PNG 300 dpi, SVG dan PDF vektor. Semua nilai turunan disimpan agar dapat diperiksa.

## Lokasi masukan dan jejak sumber

"""
    for k,v in sources.items():
        text += f"- {k}: `{v['path']}`; SHA-256 `{v['sha256']}`.\n"
    (out/"KETERANGAN_DAN_INTERPRETASI.md").write_text(text,encoding="utf-8")


def write_gallery(out):
    stems=["01_deret_waktu","02_distribusi_musiman","03_pola_spasial","04_proksi_bulan_kering","05_hujan_hotspot_lag1"]
    notes=(out/"KETERANGAN_DAN_INTERPRETASI.md").read_text(encoding="utf-8")
    body=[]
    for chunk in notes.split("\n\n"):
        escaped=html.escape(chunk)
        escaped=re.sub(r"\*\*(.+?)\*\*",r"<strong>\1</strong>",escaped)
        escaped=re.sub(r"`(.+?)`",r"<code>\1</code>",escaped)
        if chunk.startswith("## "):
            body.append("<h2>"+escaped[3:]+"</h2>")
            match=re.match(r"## ([1-5])\.",chunk)
            if match:
                stem=stems[int(match.group(1))-1]
                body.append(f'<figure><img src="{stem}.png" alt="{html.escape(chunk[3:])}"><figcaption>'
                            +" · ".join(f'<a href="{stem}.{ext}" download>{ext.upper()}</a>' for ext in ["png","svg","pdf"])+"</figcaption></figure>")
        elif chunk.startswith("# "):
            body.append("<h1>"+escaped[2:]+"</h1>")
        elif chunk.startswith("|"):
            rows=chunk.splitlines()
            cells=lambda row,tag: "<tr>"+"".join(f"<{tag}>{html.escape(c.strip())}</{tag}>" for c in row.strip("|").split("|"))+"</tr>"
            body.append("<table>"+cells(rows[0],"th")+"".join(cells(row,"td") for row in rows[2:])+"</table>")
        elif chunk.startswith("- "):
            body.append("<ul>"+"".join("<li>"+line[2:]+"</li>" for line in escaped.splitlines())+"</ul>")
        else:
            body.append("<p>"+escaped+"</p>")
    page='''<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Visualisasi prapemrosesan skripsi Sulthan</title><style>
body{font:17px/1.65 system-ui,sans-serif;max-width:1050px;margin:40px auto;padding:0 24px;color:#23313c;background:white}
h1,h2{line-height:1.3;color:#12384d}h2{margin-top:48px;border-top:1px solid #ddd;padding-top:24px}
img{width:100%;height:auto}figure{margin:24px 0}figcaption{font-size:15px}a{color:#006a9a}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{border:1px solid #ddd;padding:10px;text-align:left}
code{overflow-wrap:anywhere;font-size:13px} @media print{body{font-size:11pt;margin:0}h2{break-before:page}figure{break-inside:avoid}}
</style><body>'''+"\n".join(body)+"</body></html>"
    (out/"galeri.html").write_text(page,encoding="utf-8")


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config",type=Path,default=HERE/"config_visualisasi.json")
    args=ap.parse_args()
    run(args.config)

# Python generator script placeholder
# -*- coding: utf-8 -*-
import os, csv, json, shutil, subprocess
from datetime import datetime
import statistics as stats

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data", "room_A101_daily.csv")
TPL  = os.path.join(BASE, "template.html")
CSS  = os.path.join(BASE, "style.css")
OUT  = os.path.join(BASE, "out")

# setpoints
TEMP_MIN_SP, TEMP_MAX_SP = 20.0, 22.0
HUM_MIN_SP, HUM_MAX_SP   = 45, 55
DP_MIN_SP                = 15

def read_csv(path):
    X=[]; T=[]; H=[]; DP=[]
    with open(path, "r", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            X.append(row["hour"])
            T.append(float(row["temp"]))
            H.append(float(row["humidity"]))
            DP.append(float(row["pressure"]))
    return X, T, H, DP

def mk_table(X, T, H, DP):
    rows = ['<table><thead><tr><th>Timestamp</th><th>Temperature (°C)</th><th>Humidity (%RH)</th><th>Dif-Pressure (Pa)</th></tr></thead><tbody>']
    for i in range(len(X)):
        rows.append(f"<tr><td>{X[i]}</td><td>{T[i]:.1f}</td><td>{H[i]:.0f}</td><td>{DP[i]:.0f}</td></tr>")
    rows.append("</tbody></table>")
    return "\n".join(rows)

# ---------- Helpers ----------
from datetime import datetime, timedelta
from statistics import median

def _parse_hhmm(s: str) -> datetime:
    # gắn tạm ngày hôm nay để tính hiệu số
    return datetime.combine(datetime.today().date(),
                            datetime.strptime(s, "%H:%M").time())

def _estimate_step_min(ticks: list[str]) -> int:
    """Ước lượng bước lấy mẫu (phút) từ dãy 'HH:MM' (dùng median)."""
    if len(ticks) < 2:
        return 60
    ds = []
    for i in range(1, len(ticks)):
        d = (_parse_hhmm(ticks[i]) - _parse_hhmm(ticks[i-1])).total_seconds() / 60
        if d > 0:
            ds.append(d)
    return int(median(ds)) if ds else 60

def _fmt_duration(mins: int) -> str:
    h, m = divmod(int(round(mins)), 60)
    return f"{h:02d}:{m:02d}"

def _segment_violations(times, vals, lo, hi, sensor_name, unit):
    """
    Gom các đoạn vượt ngưỡng liên tục.
    Trả về list tuple: (start_idx, end_idx_inclusive, typ['LoLimit'|'HiLimit'])
    """
    segs = []
    state = "ok"
    start = None

    def is_low(v):  return lo is not None and v < lo
    def is_high(v): return hi is not None and v > hi

    for i, v in enumerate(vals):
        low, high = is_low(v), is_high(v)
        if state == "ok":
            if low:
                state, start = "low", i
            elif high:
                state, start = "high", i
        elif state == "low":
            if not low:
                segs.append((start, i-1, "LoLimit"))
                state, start = "ok", None
        elif state == "high":
            if not high:
                segs.append((start, i-1, "HiLimit"))
                state, start = "ok", None

    # còn dở dang ở cuối
    if state != "ok" and start is not None:
        segs.append((start, len(vals)-1, "LoLimit" if state=="low" else "HiLimit"))

    return segs

def _peak_desc(vals, a, b, typ, lo, hi, unit):
    """Lấy giá trị 'đỉnh' trong đoạn để mô tả (min cho LoLimit, max cho HiLimit)."""
    seg = vals[a:b+1]
    if typ == "LoLimit":
        pv = min(seg)
        rng = f"{lo:.1f}–{hi:.1f}{unit}" if (lo is not None and hi is not None) else f"{lo:.1f}{unit}"
        return f"{pv:.1f}{unit} out of range [{rng}]"
    else:
        pv = max(seg)
        rng = f"{lo:.1f}–{hi:.1f}{unit}" if (lo is not None and hi is not None) else f"{hi:.1f}{unit}"
        return f"{pv:.1f}{unit} out of range [{rng}]"
# --------------------------------


def mk_alarm_table(X, T, H, DP):
    """
    X: list[str 'HH:MM']
    T, H, DP: list[float]
    Dùng các SP có sẵn trong script: TEMP_MIN_SP, TEMP_MAX_SP, HUM_MIN_SP, HUM_MAX_SP, DP_MIN_SP, DP_MAX_SP (nếu có).
    Kết quả: bảng 5 cột Trigger Time | Duration | Sensor Name | Type | Description
    """
    # Lấy setpoint (có thể thiếu DP_MAX_SP => dùng None)
    loT, hiT = TEMP_MIN_SP, TEMP_MAX_SP
    loH, hiH = HUM_MIN_SP, HUM_MAX_SP
    loP = DP_MIN_SP
    hiP = None
    try:
        hiP = DP_MAX_SP
    except NameError:
        pass  # không có hi-limit cho pressure

    step_min = _estimate_step_min(X)

    def build_events(values, lo, hi, name, unit):
        events = []
        segs = _segment_violations(X, values, lo, hi, name, unit)
        for a, b, typ in segs:
            t0 = _parse_hhmm(X[a])
            # đoạn kết thúc tại điểm b; giả định giá trị kéo dài tới ngay trước mốc tiếp theo
            t1 = _parse_hhmm(X[b]) + timedelta(minutes=step_min)
            dur = _fmt_duration((t1 - t0).total_seconds() / 60)
            desc = _peak_desc(values, a, b, typ, lo, hi, unit)
            events.append((X[a], dur, name, typ, desc))
        return events

    events = []
    events += build_events(T, loT, hiT, "Temperature", "°C")
    events += build_events(H, loH, hiH, "Humidity", "%")
    events += build_events(DP, loP, hiP, "Pressure", " Pa")

    # Sắp xếp theo thời điểm kích hoạt
    events.sort(key=lambda x: _parse_hhmm(x[0]))

    if not events:
        return '<p>No excursions detected.</p>'

    # Render HTML
    rows = ['<table>',
            '<thead><tr>',
            '<th>Trigger Time</th>',
            '<th>Duration</th>',
            '<th>Sensor Name</th>',
            '<th>Type</th>',
            '<th>Description</th>',
            '</tr></thead><tbody>']

    for trig_time, duration, sensor, typ, desc in events:
        css_class = "hilimit" if typ == "HiLimit" else "lolimit"
        rows.append(
            "<tr>"
            f"<td>{trig_time}</td>"
            f"<td>{duration}</td>"
            f"<td>{sensor}</td>"
            f"<td>{typ}</td>"
            f"<td class='{css_class}'>{desc}</td>"
            "</tr>"
        )

    rows.append("</tbody></table>")
    return "\n".join(rows)

def to_pdf(html_path, pdf_path, chrome_path=None, wait_ms=4000):
    candidates = []
    if chrome_path: candidates.append(chrome_path)
    candidates += [
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    ]
    exe = next((p for p in candidates if os.path.exists(p)), None)
    if not exe:
        print("[WARN] Không tìm thấy Edge/Chrome, bỏ qua PDF.")
        return
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    cmd = [
        exe,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--allow-file-access-from-files",   # cho phép load file local
        "--disable-web-security",           # tránh CORS khi đọc file://
        "--run-all-compositor-stages-before-draw",
        "--force-device-scale-factor=1",
        f"--virtual-time-budget={wait_ms}", # ví dụ 12000
        f"--print-to-pdf={pdf_path}",
        html_path
    ]
    subprocess.run(cmd, check=False)

def build():
    X, T, H, DP = read_csv(DATA)
    os.makedirs(OUT, exist_ok=True)

    # shutil.copy(CSS, OUT)
    # if os.path.exists(os.path.join(BASE, "echarts.min.js")):
    #     shutil.copy(os.path.join(BASE, "echarts.min.js"), OUT)

    with open(TPL, "r", encoding="utf-8") as f:
        tpl = f.read()

    html = (tpl
        .replace("[[TITLE]]", "CLEANROOM REPORT")
        .replace("[[REPORT_DATE]]", datetime.now().strftime("%d/%m/%Y"))
        .replace("[[ROOM_NAME]]", "A101")
        .replace("[[ROOM_CLASS]]", "B")
        .replace("[[SHIFT]]", "Sáng")
        .replace("[[CSS_PATH]]", "../style.css")
        .replace("[[X_JSON]]", json.dumps(X, ensure_ascii=False))
        .replace("[[TEMP_JSON]]", json.dumps(T))
        .replace("[[HUM_JSON]]", json.dumps(H))
        .replace("[[DP_JSON]]", json.dumps(DP))
        .replace("[[TEMP_MIN_SP]]", str(TEMP_MIN_SP))
        .replace("[[TEMP_MAX_SP]]", str(TEMP_MAX_SP))
        .replace("[[HUM_MIN_SP]]", str(HUM_MIN_SP))
        .replace("[[HUM_MAX_SP]]", str(HUM_MAX_SP))
        .replace("[[DP_MIN_SP]]", str(DP_MIN_SP))
        .replace("[[TEMP_MIN]]", f"{min(T):.1f}")
        .replace("[[TEMP_AVG]]", f"{stats.mean(T):.1f}")
        .replace("[[TEMP_MAX]]", f"{max(T):.1f}")
        .replace("[[HUM_MIN]]", f"{min(H):.1f}")
        .replace("[[HUM_AVG]]", f"{stats.mean(H):.1f}")
        .replace("[[HUM_MAX]]", f"{max(H):.1f}")
        .replace("[[DP_MIN]]", f"{min(DP):.1f}")
        .replace("[[DP_AVG]]", f"{stats.mean(DP):.1f}")
        .replace("[[DP_MAX]]", f"{max(DP):.1f}")
        .replace("[[DATA_TABLE]]", mk_table(X,T,H,DP))
        .replace("[[ALARM_TABLE]]", mk_alarm_table(X,T,H,DP))
    )

    ts = datetime.now().strftime("%Y%m%d") #_%H%M%S
    out_html = os.path.join(OUT, f"Cleanroom_{ts}.html")
    out_pdf  = os.path.join(OUT, f"Report_{ts}.pdf")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] HTML:", out_html)
    to_pdf(out_html, out_pdf, wait_ms=40000)  # tăng từ 4000 lên 8000ms
    print("[OK] PDF :", out_pdf)


if __name__ == "__main__":
    build()

"""每日空氣品質與一週天氣預報。

資料來源(都不用註冊、不用 API key):
- 一週天氣與目前天氣(含相對濕度):Open-Meteo 天氣預報 API(https://open-meteo.com/)
- 空氣品質:Open-Meteo 空氣品質 API(CAMS 模式推估值,美國 EPA AQI 標準,
  台灣環境部的 AQI 分級跟這套一樣)

如果有設定環境變數 MOENV_API_KEY(環境部環境資料開放平臺的金鑰),空氣品質
改用環境部測站的實測 AQI,比模式推估準。抓不到就自動退回 Open-Meteo。

任何一步失敗都只印出錯誤、回傳空資料,不會讓整個建置失敗。
"""

import json
import os
import re
import time
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; mynews-rss-reader/1.0)"

# (顯示名稱, 緯度, 經度, 環境部代表測站)
CITIES = [
    ("台北", 25.0375, 121.5637, "中山"),
    ("新北", 25.0120, 121.4650, "板橋"),
    ("基隆", 25.1283, 121.7419, "基隆"),
    ("桃園", 24.9937, 121.3010, "桃園"),
    ("新竹", 24.8039, 120.9647, "新竹"),
    ("苗栗", 24.5602, 120.8214, "苗栗"),
    ("台中", 24.1477, 120.6736, "西屯"),
    ("彰化", 24.0809, 120.5384, "彰化"),
    ("南投", 23.9097, 120.6840, "南投"),
    ("雲林", 23.7092, 120.5434, "斗六"),
    ("嘉義", 23.4801, 120.4491, "嘉義"),
    ("台南", 22.9997, 120.2270, "台南"),
    ("高雄", 22.6273, 120.3014, "前金"),
    ("屏東", 22.6727, 120.4880, "屏東"),
    ("宜蘭", 24.7570, 121.7533, "宜蘭"),
    ("花蓮", 23.9872, 121.6016, "花蓮"),
    ("台東", 22.7583, 121.1444, "台東"),
    ("澎湖", 23.5711, 119.5793, "馬公"),
    ("金門", 24.4321, 118.3171, "金門"),
    ("馬祖", 26.1608, 119.9497, "馬祖"),
]
DEFAULT_CITY = "台北"

# 上一版已部署的網站。這次抓不到時,沿用上一版頁面裡還沒過期的資料。
SITE_URL = os.environ.get("MYNEWS_SITE_URL", "https://zysbot.github.io/mynews/")


def _get_json(url, timeout=20, tries=5):
    """api.open-meteo.com 從 GitHub Actions 連線時常 TLS 握手逾時(2026-12-01 實測
    連續三次失敗),所以多試幾次、間隔拉長;還是失敗就由 collect() 沿用上一版資料。"""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def _as_list(data):
    # Open-Meteo 一次查多個地點會回傳陣列,只查一個則是單一物件。
    return data if isinstance(data, list) else [data]


DAILY_VARS = ("weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,"
              "relative_humidity_2m_mean,relative_humidity_2m_max,relative_humidity_2m_min")
CURRENT_VARS = "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code"


def fetch_forecast():
    """回傳 (預報, 目前天氣)。

    預報:{城市: [{date, code, tmax, tmin, rain, rh, rhmax, rhmin}, ...7天]}
    目前天氣:{城市: {temp, feels, rh, code, time}}(建置當下的值,頁面打開時瀏覽器會再抓即時的)
    """
    params = {
        "latitude": ",".join(str(c[1]) for c in CITIES),
        "longitude": ",".join(str(c[2]) for c in CITIES),
        "daily": DAILY_VARS,
        "current": CURRENT_VARS,
        "timezone": "Asia/Taipei",
        "forecast_days": 7,
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    out, now = {}, {}
    for city, loc in zip(CITIES, _as_list(_get_json(url))):
        d = loc.get("daily") or {}
        days = []
        for idx, date in enumerate(d.get("time") or []):
            def val(key):
                arr = d.get(key) or []
                return arr[idx] if idx < len(arr) else None
            days.append({
                "date": date,
                "code": val("weather_code"),
                "tmax": val("temperature_2m_max"),
                "tmin": val("temperature_2m_min"),
                "rain": val("precipitation_probability_max"),
                "rh": _round(val("relative_humidity_2m_mean")),
                "rhmax": _round(val("relative_humidity_2m_max")),
                "rhmin": _round(val("relative_humidity_2m_min")),
            })
        out[city[0]] = days
        cur = loc.get("current") or {}
        if cur.get("temperature_2m") is not None:
            now[city[0]] = {
                "temp": cur.get("temperature_2m"),
                "feels": cur.get("apparent_temperature"),
                "rh": _round(cur.get("relative_humidity_2m")),
                "code": cur.get("weather_code"),
                "time": (cur.get("time") or "").replace("T", " "),
            }
    return out, now


def fetch_air_openmeteo():
    params = {
        "latitude": ",".join(str(c[1]) for c in CITIES),
        "longitude": ",".join(str(c[2]) for c in CITIES),
        "current": "us_aqi,pm2_5,pm10,ozone",
        "timezone": "Asia/Taipei",
    }
    url = "https://air-quality-api.open-meteo.com/v1/air-quality?" + urllib.parse.urlencode(params)
    out = {}
    for city, loc in zip(CITIES, _as_list(_get_json(url))):
        cur = loc.get("current") or {}
        aqi = cur.get("us_aqi")
        if aqi is None:
            continue
        # Open-Meteo 的臭氧單位是 μg/m³,環境部用 ppb;換算 1 ppb ≈ 1.96 μg/m³(25°C)。
        o3 = cur.get("ozone")
        out[city[0]] = {
            "aqi": round(aqi),
            "pm25": _round(cur.get("pm2_5")),
            "pm10": _round(cur.get("pm10")),
            "o3": _round(o3 / 1.96) if o3 is not None else None,
            "time": (cur.get("time") or "").replace("T", " "),
            "site": None,
            "src": "openmeteo",
        }
    return out


def _round(v):
    try:
        return round(float(v))
    except (TypeError, ValueError):
        return None


def _norm(s):
    return (s or "").replace("臺", "台").strip()


def fetch_air_moenv(api_key):
    params = {"api_key": api_key, "format": "json", "limit": 1000}
    url = "https://data.moenv.gov.tw/api/v2/aqx_p_432?" + urllib.parse.urlencode(params)
    data = _get_json(url)
    records = data.get("records") if isinstance(data, dict) else data
    by_site = {_norm(r.get("sitename")): r for r in records or []}
    out = {}
    for name, _lat, _lon, site in CITIES:
        r = by_site.get(_norm(site))
        if not r:
            continue
        aqi = _round(r.get("aqi"))
        if aqi is None:
            continue
        out[name] = {
            "aqi": aqi,
            "pm25": _round(r.get("pm2.5")),
            "pm10": _round(r.get("pm10")),
            "o3": _round(r.get("o3")),
            "time": (r.get("publishtime") or "")[:16].replace("/", "-"),
            "site": _norm(r.get("sitename")),
            "src": "moenv",
        }
    return out


def _today_tpe():
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + 8 * 3600))


def fetch_previous():
    """讀上一版已部署頁面裡嵌的天氣資料(<script id="wx-data">)。"""
    req = urllib.request.Request(SITE_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        page = r.read().decode("utf-8", "replace")
    m = re.search(r'<script type="application/json" id="wx-data">(.*?)</script>', page, re.S)
    if not m:
        return {}
    return json.loads(m.group(1))  # JSON 本身就接受 "<\/" 這種跳脫


def _reuse_forecast(prev):
    """只留下今天(含)以後的天數;一天都不剩就當作沒有。"""
    today = _today_tpe()
    out = {}
    for city, days in (prev.get("forecast") or {}).items():
        days = [d for d in days or [] if (d.get("date") or "") >= today]
        if days:
            out[city] = days
    return out


def collect():
    """回傳要嵌進頁面的資料。

    抓取順序:這次即時抓 → 抓不到的城市沿用上一版網站裡的資料(預報只留今天以後)
    → 頁面上仍缺的城市,由瀏覽器自己向 Open-Meteo 補抓,再不行用瀏覽器記住的上次資料。
    """
    result = {
        "default": DEFAULT_CITY,
        "cities": [c[0] for c in CITIES],
        # 給頁面用:建置時沒抓到的城市,瀏覽器會直接向 Open-Meteo 補抓。
        "coords": {c[0]: [c[1], c[2]] for c in CITIES},
        "forecast": {},
        "now": {},
        "air": {},
    }
    try:
        result["forecast"], result["now"] = fetch_forecast()
        print("天氣預報:%d 個城市(目前天氣 %d 個)" % (len(result["forecast"]), len(result["now"])))
    except Exception as e:  # noqa: BLE001
        print("天氣預報抓取失敗:%s: %s" % (type(e).__name__, e))

    air = {}
    key = os.environ.get("MOENV_API_KEY")
    if key:
        try:
            air = fetch_air_moenv(key)
            print("空氣品質(環境部):%d 個城市" % len(air))
        except Exception as e:  # noqa: BLE001
            print("環境部空氣品質抓取失敗,改用 Open-Meteo:%s: %s" % (type(e).__name__, e))
    if len(air) < len(CITIES):
        try:
            fallback = fetch_air_openmeteo()
            for city, v in fallback.items():
                air.setdefault(city, v)
            print("空氣品質(Open-Meteo 補齊後):%d 個城市" % len(air))
        except Exception as e:  # noqa: BLE001
            print("Open-Meteo 空氣品質抓取失敗:%s: %s" % (type(e).__name__, e))
    result["air"] = air

    # 有任何城市缺資料,就用上一版網站的資料補(空氣品質會照樣標出它的資料時間)。
    forecast = result["forecast"]
    if len(forecast) < len(CITIES) or len(air) < len(CITIES):
        try:
            prev = fetch_previous()
            n_f = n_a = 0
            for city, days in _reuse_forecast(prev).items():
                if not forecast.get(city):
                    forecast[city] = days
                    n_f += 1
            for city, v in (prev.get("air") or {}).items():
                if city not in air and v:
                    air[city] = v
                    n_a += 1
            print("沿用上一版網站的資料:預報 %d 個城市、空氣品質 %d 個城市" % (n_f, n_a))
        except Exception as e:  # noqa: BLE001
            print("上一版網站的資料也讀不到,略過(頁面會在瀏覽器端補抓):%s: %s" % (type(e).__name__, e))
    return result


if __name__ == "__main__":
    print(json.dumps(collect(), ensure_ascii=False, indent=1)[:3000])

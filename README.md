# 今日台灣新聞

每天自動匯整台灣各家媒體的最新新聞連結,依立場分三欄(偏綠、偏藍、中間/公廣/外媒),可用主題篩選。

- 網頁:https://zysbot.github.io/mynews/
- 更新時間:台北時間每天約 06:30、12:00、18:00、22:00(GitHub Actions 排程),也可以到 Actions 頁面按「Run workflow」手動更新。
- 來源與 RSS 網址在 `sources.py`,要新增或移除媒體改這個檔就好。某個來源的 RSS 失效時會自動略過,或改用 Google 新聞的 site: 搜尋備援,頁面底部「各來源抓取狀況」看得到。

頁面最上方有「天氣與空氣」區塊(`weather.py`):目前天氣(氣溫、相對濕度、體感溫度,打開頁面時會再抓一次即時值)、今日空氣品質 AQI 與一週天氣(最高/最低溫、天氣、降雨機率、平均相對濕度),預設台北、預設選今天,可切換 20 個縣市。資料來自 Open-Meteo,不用註冊或金鑰。若在 repo secrets 設定 `MOENV_API_KEY`(環境部環境資料開放平臺金鑰),空氣品質會改用環境部測站實測值。

立場分欄是常見的媒體傾向粗略歸類,只是方便對照,不是評價。

本機試跑:

```
pip install -r requirements.txt
python build.py   # 產生 site/index.html
```

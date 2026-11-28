"""新聞來源設定。

每個來源可以有多個 RSS 網址,依序嘗試;全部失敗時,最後用 Google 新聞的
site: 搜尋當備援(連結會經過 news.google.com 轉址)。

feeds 裡每一項是 (網址, 主題提示)。主題提示為 None 時,改用關鍵字判斷主題。

立場分欄是常見的媒體傾向粗略歸類,只是方便對照不同角度,不代表評價。
"""

STANCES = [
    ("green", "偏綠"),
    ("blue", "偏藍"),
    ("center", "中間/公廣/外媒"),
]

TOPICS = ["政治", "兩岸國際", "社會", "經濟產業", "科技", "文化生活", "其他"]


def gnews(domain):
    return (
        "https://news.google.com/rss/search?q=site:%s+when:1d"
        "&hl=zh-TW&gl=TW&ceid=TW:zh-Hant" % domain
    )


SOURCES = [
    # ---- 偏綠 ----
    {
        "name": "自由時報",
        "stance": "green",
        "feeds": [
            ("https://news.ltn.com.tw/rss/politics.xml", "政治"),
            ("https://news.ltn.com.tw/rss/world.xml", "兩岸國際"),
            ("https://news.ltn.com.tw/rss/society.xml", "社會"),
            ("https://news.ltn.com.tw/rss/business.xml", "經濟產業"),
            ("https://news.ltn.com.tw/rss/life.xml", "文化生活"),
        ],
        "fallback": gnews("ltn.com.tw"),
    },
    {
        "name": "三立新聞",
        "stance": "green",
        "feeds": [
            ("https://www.setn.com/rss.aspx", None),
        ],
        "fallback": gnews("setn.com"),
    },
    {
        "name": "民視新聞",
        "stance": "green",
        "feeds": [
            ("https://www.ftvnews.com.tw/rss/", None),
        ],
        "fallback": gnews("ftvnews.com.tw"),
    },
    # ---- 偏藍 ----
    {
        "name": "聯合報",
        "stance": "blue",
        "feeds": [
            ("https://udn.com/rssfeed/news/2/6638?ch=news", None),
            ("https://udn.com/rssfeed/news/2/6656?ch=news", None),
        ],
        "fallback": gnews("udn.com"),
    },
    {
        "name": "中國時報",
        "stance": "blue",
        "feeds": [
            ("https://www.chinatimes.com/rss/realtimenews.xml", None),
        ],
        "fallback": gnews("chinatimes.com"),
    },
    {
        "name": "中天新聞",
        "stance": "blue",
        "feeds": [],
        "fallback": gnews("ctinews.com"),
    },
    # ---- 中間 / 公廣 / 外媒 ----
    {
        "name": "公視新聞",
        "stance": "center",
        "feeds": [
            ("https://news.pts.org.tw/xml/newsfeed.xml", None),
        ],
        "fallback": gnews("news.pts.org.tw"),
    },
    {
        "name": "中央社",
        "stance": "center",
        "feeds": [
            ("https://feeds.feedburner.com/rsscna/politics", "政治"),
            ("https://feeds.feedburner.com/rsscna/intworld", "兩岸國際"),
            ("https://feeds.feedburner.com/rsscna/mainland", "兩岸國際"),
            ("https://feeds.feedburner.com/rsscna/social", "社會"),
            ("https://feeds.feedburner.com/rsscna/finance", "經濟產業"),
            ("https://feeds.feedburner.com/rsscna/technology", "科技"),
            ("https://feeds.feedburner.com/rsscna/culture", "文化生活"),
        ],
        "fallback": gnews("cna.com.tw"),
    },
    {
        "name": "天下雜誌",
        "stance": "center",
        "feeds": [
            ("https://www.cw.com.tw/RSS/cw_content.xml", None),
        ],
        "fallback": gnews("cw.com.tw"),
    },
    {
        "name": "BBC 中文",
        "stance": "center",
        "feeds": [
            ("https://feeds.bbci.co.uk/zhongwen/trad/rss.xml", None),
        ],
        "fallback": gnews("bbc.com/zhongwen"),
    },
]

# 關鍵字主題判斷:依序比對,先命中先算。
KEYWORDS = [
    ("兩岸國際", ["中國", "中共", "北京", "習近平", "解放軍", "陸委會", "兩岸", "美國", "川普", "拜登",
              "日本", "韓國", "俄羅斯", "烏克蘭", "以色列", "歐盟", "聯合國", "國際", "外交", "香港"]),
    ("政治", ["立法院", "立委", "總統", "賴清德", "行政院", "卓榮泰", "國民黨", "民進黨", "民眾黨", "藍白",
            "選舉", "罷免", "議員", "市長", "縣長", "黨團", "藍委", "綠委", "內閣", "憲法", "政院", "朱立倫",
            "鄭麗文", "黃國昌", "柯文哲", "公投", "國防", "國安"]),
    ("科技", ["AI", "人工智慧", "台積電", "半導體", "晶片", "輝達", "NVIDIA", "蘋果", "iPhone", "科技",
            "資安", "網路", "手機", "電動車", "機器人"]),
    ("經濟產業", ["股市", "台股", "央行", "利率", "經濟", "GDP", "通膨", "關稅", "出口", "匯率", "房價",
              "營收", "產業", "企業", "投資", "財報", "油價", "電價"]),
    ("社會", ["警方", "警察", "檢方", "起訴", "判決", "法院", "車禍", "火災", "死亡", "詐騙", "嫌犯",
            "地檢署", "逮捕", "命案", "颱風", "地震", "氣象", "豪雨"]),
    ("文化生活", ["電影", "音樂", "演唱會", "藝人", "展覽", "文化", "棒球", "運動", "旅遊", "美食",
              "健康", "醫師", "教育", "學校"]),
]

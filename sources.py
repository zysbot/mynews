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

TOPICS = ["政治", "兩岸國際", "社會", "地方", "經濟產業", "科技", "生活健康", "文化娛樂", "運動", "其他"]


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
            ("https://news.ltn.com.tw/rss/local.xml", "地方"),
            ("https://news.ltn.com.tw/rss/business.xml", "經濟產業"),
            ("https://news.ltn.com.tw/rss/life.xml", "生活健康"),
            ("https://news.ltn.com.tw/rss/entertainment.xml", "文化娛樂"),
            ("https://news.ltn.com.tw/rss/sports.xml", "運動"),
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
    {
        "name": "新頭殼",
        "stance": "green",
        "feeds": [
            ("https://newtalk.tw/rss/all/", None),
        ],
        "fallback": gnews("newtalk.tw"),
    },
    {
        "name": "民報",
        "stance": "green",
        "feeds": [],
        "fallback": gnews("peoplenews.tw"),
    },
    # ---- 偏藍 ----
    {
        "name": "聯合報",
        "stance": "blue",
        "feeds": [
            ("https://udn.com/rssfeed/news/2/6638?ch=news", None),
            ("https://udn.com/rssfeed/news/2/6656?ch=news", None),
            ("https://udn.com/rssfeed/news/2/6639?ch=news", None),
            ("https://udn.com/rssfeed/news/2/6649?ch=news", None),
        ],
        "fallback": gnews("udn.com/news"),
    },
    {
        "name": "經濟日報",
        "stance": "blue",
        "feeds": [
            ("https://money.udn.com/rssfeed/news/1001/5591?ch=money", "經濟產業"),
        ],
        "fallback": gnews("money.udn.com"),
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
        "name": "工商時報",
        "stance": "blue",
        "feeds": [],
        "fallback": gnews("ctee.com.tw"),
    },
    {
        "name": "中天新聞",
        "stance": "blue",
        "feeds": [],
        "fallback": gnews("ctinews.com"),
    },
    {
        "name": "TVBS 新聞",
        "stance": "blue",
        "feeds": [],
        "fallback": gnews("news.tvbs.com.tw"),
    },
    {
        "name": "東森新聞",
        "stance": "blue",
        "feeds": [
            ("https://news.ebc.net.tw/rss", None),
        ],
        "fallback": gnews("news.ebc.net.tw"),
    },
    {
        "name": "風傳媒",
        "stance": "blue",
        "feeds": [],
        "fallback": gnews("storm.mg"),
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
        "name": "華視新聞",
        "stance": "center",
        "feeds": [],
        "fallback": gnews("news.cts.com.tw"),
    },
    {
        "name": "中央社",
        "stance": "center",
        "feeds": [
            ("https://feeds.feedburner.com/rsscna/politics", "政治"),
            ("https://feeds.feedburner.com/rsscna/intworld", "兩岸國際"),
            ("https://feeds.feedburner.com/rsscna/mainland", "兩岸國際"),
            ("https://feeds.feedburner.com/rsscna/social", "社會"),
            ("https://feeds.feedburner.com/rsscna/local", "地方"),
            ("https://feeds.feedburner.com/rsscna/finance", "經濟產業"),
            ("https://feeds.feedburner.com/rsscna/technology", "科技"),
            ("https://feeds.feedburner.com/rsscna/lifehealth", "生活健康"),
            ("https://feeds.feedburner.com/rsscna/culture", "文化娛樂"),
            ("https://feeds.feedburner.com/rsscna/sport", "運動"),
        ],
        "fallback": gnews("cna.com.tw"),
    },
    {
        "name": "ETtoday",
        "stance": "center",
        "feeds": [
            ("https://feeds.feedburner.com/ettoday/realtime", None),
        ],
        "fallback": gnews("ettoday.net"),
    },
    {
        "name": "鏡週刊",
        "stance": "center",
        "feeds": [
            ("https://www.mirrormedia.mg/rss/rss.xml", None),
        ],
        "fallback": gnews("mirrormedia.mg"),
    },
    {
        "name": "上報",
        "stance": "center",
        "feeds": [],
        "fallback": gnews("upmedia.mg"),
    },
    {
        "name": "報導者",
        "stance": "center",
        "feeds": [
            ("https://www.twreporter.org/a/rss2.xml", None),
        ],
        "fallback": gnews("twreporter.org"),
    },
    {
        "name": "關鍵評論網",
        "stance": "center",
        "feeds": [
            ("https://feeds.feedburner.com/TheNewsLens", None),
        ],
        "fallback": gnews("thenewslens.com"),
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
        "name": "鉅亨網",
        "stance": "center",
        "feeds": [
            ("https://news.cnyes.com/rss/cat/headline", "經濟產業"),
        ],
        "fallback": gnews("news.cnyes.com"),
    },
    {
        "name": "科技新報",
        "stance": "center",
        "feeds": [
            ("https://technews.tw/feed/", "科技"),
        ],
        "fallback": gnews("technews.tw"),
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

# 國際視角(英文媒體):非英美語文明區的觀點,原文英文,不翻譯。
# stance 是 "intl",不放進三欄立場對照,而是放在頁面下方單獨一區。
INTL_SOURCES = [
    {
        "name": "NHK World",
        "stance": "intl",
        "region": "日本",
        "flag": "🇯🇵",
        "feeds": [("https://www3.nhk.or.jp/nhkworld/en/news/all.xml", None)],
        "fallback": gnews("nhk.or.jp/nhkworld"),
    },
    {
        "name": "Korea JoongAng Daily",
        "stance": "intl",
        "region": "韓國",
        "flag": "🇰🇷",
        "feeds": [("https://koreajoongangdaily.joins.com/rss", None)],
        "fallback": gnews("koreajoongangdaily.joins.com"),
    },
    {
        "name": "South China Morning Post",
        "stance": "intl",
        "region": "香港",
        "flag": "🇭🇰",
        "feeds": [("https://www.scmp.com/rss/91/feed", None)],
        "fallback": gnews("scmp.com"),
    },
    {
        "name": "The Hindu",
        "stance": "intl",
        "region": "印度",
        "flag": "🇮🇳",
        "feeds": [("https://www.thehindu.com/feeder/default.rss", None)],
        "fallback": gnews("thehindu.com"),
    },
    {
        "name": "Al Jazeera English",
        "stance": "intl",
        "region": "中東",
        "flag": "🇶🇦",
        "feeds": [("https://www.aljazeera.com/xml/rss/all.xml", None)],
        "fallback": gnews("aljazeera.com"),
    },
    {
        "name": "The Times of Israel",
        "stance": "intl",
        "region": "以色列",
        "flag": "🇮🇱",
        "feeds": [("https://www.timesofisrael.com/feed/", None)],
        "fallback": gnews("timesofisrael.com"),
    },
    {
        "name": "The Straits Times",
        "stance": "intl",
        "region": "新加坡",
        "flag": "🇸🇬",
        "feeds": [("https://www.straitstimes.com/news/singapore/rss.xml", None)],
        "fallback": gnews("straitstimes.com"),
    },
    {
        "name": "The Jakarta Post",
        "stance": "intl",
        "region": "印尼",
        "flag": "🇮🇩",
        "feeds": [("https://www.thejakartapost.com/rss", None)],
        "fallback": gnews("thejakartapost.com"),
    },
    {
        "name": "AllAfrica",
        "stance": "intl",
        "region": "非洲",
        "flag": "🌍",
        "feeds": [("https://allafrica.com/tools/headlines/rdf/latest/headlines.rdf", None)],
        "fallback": gnews("allafrica.com"),
    },
    {
        "name": "Buenos Aires Times",
        "stance": "intl",
        "region": "阿根廷",
        "flag": "🇦🇷",
        "feeds": [("https://www.batimes.com.ar/feed", None)],
        "fallback": gnews("batimes.com.ar"),
    },
    {
        "name": "The Moscow Times",
        "stance": "intl",
        "region": "俄羅斯",
        "flag": "🇷🇺",
        "feeds": [("https://www.themoscowtimes.com/rss/news", None)],
        "fallback": gnews("themoscowtimes.com"),
    },
]

# 關鍵字主題判斷:算每個主題命中幾個關鍵字,最多的勝出;平手時照下面順序。
# 運動、娛樂放前面,因為這類標題常帶到國名(例如「中華隊擊敗日本」),平手時不該歸到兩岸國際。
KEYWORDS = [
    ("運動", ["棒球", "中職", "MLB", "大谷", "籃球", "NBA", "PLG", "TPBL", "足球", "網球", "羽球", "桌球",
            "奧運", "亞運", "世界盃", "經典賽", "12強", "中華隊", "選手", "球員", "總教練", "馬拉松", "高爾夫",
            "冠軍賽", "季後賽", "全壘打", "奪金", "奪牌"]),
    ("文化娛樂", ["電影", "音樂", "演唱會", "藝人", "歌手", "演員", "金曲", "金馬", "金鐘", "影集", "Netflix",
              "展覽", "文化", "博物館", "書展", "偶像", "綜藝", "戲劇", "首映", "票房", "女星", "男星",
              "主持人", "新歌", "專輯", "八點檔", "網紅"]),
    ("兩岸國際", ["中國", "中共", "北京", "習近平", "解放軍", "陸委會", "兩岸", "美國", "川普", "拜登",
              "日本", "韓國", "俄羅斯", "烏克蘭", "以色列", "歐盟", "聯合國", "國際", "外交", "香港"]),
    ("政治", ["立法院", "立委", "總統", "賴清德", "行政院", "卓榮泰", "國民黨", "民進黨", "民眾黨", "藍白",
            "選舉", "罷免", "議員", "內閣", "憲法", "政院", "朱立倫", "鄭麗文", "黃國昌", "柯文哲",
            "公投", "國防", "國安", "黨團", "藍委", "綠委", "九合一", "當選", "落選", "敗選", "勝選", "謝票",
            "驗票", "開票", "參選", "投票", "得票", "車掃", "黨主席", "政見"]),
    ("科技", ["AI", "人工智慧", "台積電", "半導體", "晶片", "輝達", "NVIDIA", "蘋果", "iPhone", "科技",
            "資安", "網路", "手機", "電動車", "機器人", "Google", "微軟", "OpenAI"]),
    ("經濟產業", ["股市", "台股", "央行", "利率", "經濟", "GDP", "通膨", "關稅", "出口", "匯率", "房價",
              "營收", "產業", "企業", "投資", "財報", "油價", "電價", "ETF", "股價", "外資", "房市"]),
    ("社會", ["警方", "警察", "檢方", "起訴", "判決", "法院", "車禍", "火災", "死亡", "詐騙", "嫌犯",
            "地檢署", "逮捕", "命案", "酒駕", "毒品", "槍擊", "失蹤", "身亡", "性侵", "羈押", "無罪", "判刑",
            "火警", "竄火", "男屍", "女屍", "遭砍", "肇事", "個資外洩", "竊盜", "偷拍"]),
    ("地方", ["市長", "縣長", "市府", "縣府", "市議會", "縣議會", "台北市", "新北", "桃園", "台中", "台南",
            "高雄", "基隆", "新竹", "苗栗", "彰化", "南投", "雲林", "嘉義", "屏東", "宜蘭", "花蓮", "台東",
            "澎湖", "金門", "馬祖"]),
    ("生活健康", ["颱風", "地震", "氣象", "豪雨", "天氣", "寒流", "低溫", "高溫", "下雨", "鋒面", "健康",
              "醫師", "醫院", "疫苗", "流感", "癌", "飲食", "長照", "教育", "學校", "學生", "旅遊",
              "美食", "交通", "高鐵", "台鐵", "捷運", "健保", "疾管署", "衛福部", "消費", "客運", "停駛",
              "航班", "機場", "東北季風", "空污", "長輩", "育兒", "早產", "醫療"]),
]

# 國際視角來源是英文標題,中文關鍵字比對不到,所以另外用一套英文關鍵字簡單判斷主題。
# 一樣是粗略判斷,難免有歸錯,判斷不出來的放「其他」。
EN_KEYWORDS = [
    ("政治", ["election", "president", "parliament", "government", "minister", "senate",
            "congress", "vote", "coup", "political party", "cabinet", "impeach"]),
    ("兩岸國際", ["china", "taiwan", "beijing", "ukraine", "russia", "israel", "gaza", "hamas",
              "palestin", "nato", "united nations", "diplomat", "border", "war", "summit",
              "trump", "biden", "sanction"]),
    ("科技", ["ai ", "artificial intelligence", "chip", "semiconductor", "tech", "startup",
            "cyber", "app", "robot", "software"]),
    ("經濟產業", ["economy", "market", "stock", "inflation", "trade", "tariff", "gdp", "bank",
              "currency", "export", "import", "oil price", "investor", "budget"]),
    ("社會", ["police", "court", "arrest", "killed", "death", "crash", "fire", "earthquake",
            "storm", "flood", "typhoon", "disaster", "crime", "protest"]),
    ("運動", ["sport", "football", "soccer", "olympic", "cricket", "tennis", "baseball",
            "basketball", "world cup", "league", "tournament"]),
    ("文化娛樂", ["film", "movie", "music", "concert", "festival", "art ", "culture"]),
    ("生活健康", ["tourism", "health", "hospital", "school", "university", "weather", "vaccine"]),
]

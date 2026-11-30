"""抓取各家 RSS,產生 site/index.html。

任何一個來源失敗都只記錄、略過,不會讓整個流程失敗。
"""

import calendar
import html
import json
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import feedparser

import weather
from sources import EN_KEYWORDS, INTL_SOURCES, KEYWORDS, SOURCES, STANCES, TOPICS

TPE = timezone(timedelta(hours=8))
MAX_AGE_HOURS = 36
MAX_PER_SOURCE = 60
UA = "Mozilla/5.0 (compatible; mynews-rss-reader/1.0)"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")

# 國際視角(外媒)標題翻譯:每個來源只翻譯最新的這麼多則,控制 API 用量跟時間。
TRANSLATE_PER_SOURCE_LIMIT = 20
TRANSLATE_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def parse_feed(url):
    """回傳 (entries, 錯誤訊息或 None)。"""
    try:
        data = fetch(url)
    except Exception as e:  # noqa: BLE001
        return [], "%s: %s" % (type(e).__name__, e)
    d = feedparser.parse(data)
    if not d.entries:
        return [], "沒有任何項目(可能不是 RSS 或格式錯誤)"
    return d.entries, None


def entry_time(e):
    for key in ("published_parsed", "updated_parsed"):
        t = e.get(key)
        if t:
            return calendar.timegm(t)
    return None


def classify(title, hint):
    if hint:
        return hint
    for topic, words in KEYWORDS:
        for w in words:
            if w in title:
                return topic
    low = title.lower()
    for topic, words in EN_KEYWORDS:
        for w in words:
            if w in low:
                return topic
    return "其他"


def clean_title(title, is_gnews):
    title = html.unescape(re.sub(r"<[^>]+>", "", title or "")).strip()
    if is_gnews:
        title = re.sub(r"\s+-\s+[^-]{1,30}$", "", title)
    return title


def to_items(raw, source, now):
    items, seen = [], set()
    for e, hint, is_gnews in raw:
        link = e.get("link")
        title = clean_title(e.get("title"), is_gnews)
        if not link or not title or title in seen:
            continue
        ts = entry_time(e)
        if ts and now - ts > MAX_AGE_HOURS * 3600:
            continue
        seen.add(title)
        items.append((e, hint, is_gnews, link, title, ts))
    return items


def collect(source):
    now = time.time()
    status = {"name": source["name"], "ok": [], "failed": [], "fallback": False}
    raw = []
    for url, hint in source["feeds"]:
        entries, err = parse_feed(url)
        if err:
            status["failed"].append({"url": url, "error": err})
        else:
            status["ok"].append({"url": url, "count": len(entries)})
            raw.extend((e, hint, False) for e in entries)

    # 來源有回應但篩選完是空的(例如沒有連結、標題重複、全部太舊),一樣算失敗,改用備援。
    filtered = to_items(raw, source, now)
    if not filtered and source.get("fallback"):
        status["fallback"] = True
        entries, err = parse_feed(source["fallback"])
        if err:
            status["failed"].append({"url": source["fallback"], "error": err})
        else:
            status["ok"].append({"url": source["fallback"], "count": len(entries)})
            raw = [(e, None, True) for e in entries]
            filtered = to_items(raw, source, now)

    items = []
    for e, hint, is_gnews, link, title, ts in filtered:
        items.append({
            "title": title,
            "link": link,
            "ts": ts,
            "source": source["name"],
            "stance": source["stance"],
            "topic": classify(title, hint),
            "flag": source.get("flag"),
        })
    items.sort(key=lambda x: x["ts"] or 0, reverse=True)
    items = items[:MAX_PER_SOURCE]
    status["items"] = len(items)
    return items, status


def fmt_time(ts):
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, TPE).strftime("%m/%d %H:%M")


_STOP = set("的了是我你他她我們你們他們這那在和與及或有也就都被將把對於為被說指出表示今天昨天報導新聞")
_EN_STOP = set((
    "the a an of in on at to for and or is are was were with as by from that this "
    "after before over amid its his her their about into out up down says said will "
    "has have had be been not no new more most".split()
))


def shingles(title):
    """粗略判斷兩則標題是不是在講同一件事用的集合。

    中文標題用字元 2-gram(單一中文字沒什麼意義,2-gram 比較能抓到詞);英文標題改用
    單字(去掉虛字),因為英文字母 2-gram 到處都是,幾乎任兩句話都會重疊,拿來比對不準。
    """
    if re.search(r"[A-Za-z]", title) and not re.search(r"[一-鿿]", title):
        words = [w.lower() for w in re.findall(r"[A-Za-z0-9']+", title)]
        words = [w for w in words if w not in _EN_STOP and len(w) > 1]
        return set(words) or {title.lower()}
    s = re.sub(r"[\s\W]+", "", title)
    s = "".join(c for c in s if c not in _STOP)
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


MIN_SHARED_SHINGLES = 3


def similar(a, b):
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter < MIN_SHARED_SHINGLES:
        return 0.0
    return inter / min(len(a), len(b))


CLUSTER_WINDOW_HOURS = 30
CLUSTER_THRESHOLD = 0.32


def cluster_events(items):
    """把不同媒體但看起來在報同一件事的新聞群起來,標上 cluster id 跟報導家數。

    這是粗略的文字相似度比對(字元 2-gram 重疊),不是真的語意理解,抓得到
    標題用詞接近的同一事件,抓不到用詞差很多但其實是同一則的新聞。
    """
    n = len(items)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        x, y = find(x), find(y)
        if x != y:
            parent[max(x, y)] = min(x, y)

    # 不同媒體對同一則新聞分類常常不一致(關鍵字判斷難免有差),所以比對時不限制同主題,
    # 只看標題相似度跟時間接近程度。
    shing = [shingles(i["title"]) for i in items]
    for ia in range(n):
        for ib in range(ia + 1, n):
            if items[ia]["source"] == items[ib]["source"]:
                continue
            ta, tb = items[ia]["ts"], items[ib]["ts"]
            if ta and tb and abs(ta - tb) > CLUSTER_WINDOW_HOURS * 3600:
                continue
            if similar(shing[ia], shing[ib]) >= CLUSTER_THRESHOLD:
                union(ia, ib)

    groups = {}
    for idx in range(n):
        groups.setdefault(find(idx), []).append(idx)

    for members in groups.values():
        sources = sorted({items[i]["source"] for i in members})
        count = len(sources)
        rep = max(members, key=lambda i: items[i]["ts"] or 0)
        for i in members:
            items[i]["cluster_count"] = count
            items[i]["cluster_sources"] = sources
            items[i]["cluster_rep"] = i == rep
            items[i]["cluster_members"] = members
    return items


def hot_badge(e, i):
    if i.get("cluster_count", 1) >= 2:
        return '<span class="hot">🔥 %d家報導</span>' % i["cluster_count"]
    return ""


def translate_titles(titles):
    """把一批標題翻成繁體中文,回傳對應順序的翻譯(翻不出來的是 None)。

    用 Anthropic API,需要環境變數 ANTHROPIC_API_KEY(GitHub repo secret)。
    沒設定 key、或 API 呼叫失敗,就整批回傳 None,不讓整個流程失敗,頁面上
    只是不顯示翻譯而已。
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or not titles:
        return [None] * len(titles)
    numbered = "\n".join("%d. %s" % (idx + 1, t) for idx, t in enumerate(titles))
    prompt = (
        "把下面的新聞標題翻譯成繁體中文,維持原本的編號順序,每行輸出"
        "「編號. 翻譯」,不要加任何其他說明、引號或前言:\n\n" + numbered
    )
    body = json.dumps({
        "model": TRANSLATE_MODEL,
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            resp = json.loads(r.read())
        blocks = resp.get("content") or []
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        if not text:
            raise ValueError("回應裡沒有文字內容:%s" % json.dumps(resp)[:500])
    except urllib.error.HTTPError as e:  # noqa: BLE001
        detail = ""
        try:
            detail = e.read().decode("utf-8", "replace")[:500]
        except Exception:  # noqa: BLE001
            pass
        print("翻譯失敗,略過:HTTP %s %s" % (e.code, detail))
        return [None] * len(titles)
    except Exception as e:  # noqa: BLE001
        print("翻譯失敗,略過:%s: %s" % (type(e).__name__, e))
        return [None] * len(titles)
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)[.\)、]\s*(.+?)\s*$", line)
        if m:
            out[int(m.group(1))] = m.group(2)
    return [out.get(idx + 1) for idx in range(len(titles))]


def li_html(e, i, extra_cls=""):
    return (
        '<li data-topic="%s" data-source="%s" data-ts="%s" data-title="%s" class="%s">'
        '<a href="%s" target="_blank" rel="noopener">%s</a>%s'
        '<div class="meta"><b>%s</b> · %s · <time data-ts="%s">%s</time></div></li>'
        % (
            e(i["topic"]), e(i["source"]), i["ts"] or "", e(i["title"].lower()), extra_cls,
            e(i["link"]), e(i["title"]), hot_badge(e, i),
            e(i["source"]), e(i["topic"]), i["ts"] or "", fmt_time(i["ts"]),
        )
    )


def intl_li_html(e, i):
    """國際視角列表項目:中文翻譯當主標題(較大),原文縮小變灰色輔助;國旗標國家。"""
    zh = i.get("title_zh")
    primary = zh or i["title"]
    orig_html = '<div class="title-orig">%s</div>' % e(i["title"]) if zh else ""
    return (
        '<li data-topic="%s" data-source="%s" data-ts="%s" data-title="%s">'
        '<a href="%s" target="_blank" rel="noopener"><span class="flag">%s</span>%s</a>%s%s'
        '<div class="meta"><b>%s</b> · %s · <time data-ts="%s">%s</time></div></li>'
        % (
            e(i["topic"]), e(i["source"]), i["ts"] or "", e(i["title"].lower()),
            e(i["link"]), i.get("flag") or "", e(primary), hot_badge(e, i), orig_html,
            e(i["source"]), e(i["topic"]), i["ts"] or "", fmt_time(i["ts"]),
        )
    )


def render(items, statuses, built_at, wx=None):
    e = html.escape
    topic_counts = {t: sum(1 for i in items if i["topic"] == t) for t in TOPICS}
    buttons = ['<button class="tab on" data-topic="all">全部 <span>%d</span></button>' % len(items)]
    for t in TOPICS:
        if topic_counts[t]:
            buttons.append('<button class="tab" data-topic="%s">%s <span>%d</span></button>' % (e(t), e(t), topic_counts[t]))

    cols = []
    for key, label in STANCES:
        names = [s["name"] for s in SOURCES if s["stance"] == key]
        col_items = sorted((i for i in items if i["stance"] == key), key=lambda x: x["ts"] or 0, reverse=True)
        lis = [li_html(e, i) for i in col_items]
        cols.append(
            '<section class="col %s"><h2>%s</h2><p class="srcs">%s</p><ul>%s</ul>'
            '<p class="empty" hidden>這個主題目前沒有新聞</p></section>'
            % (key, e(label), e("、".join(names)), "".join(lis) or "<li>目前沒有抓到新聞</li>")
        )

    # 台灣媒體看世界:把台灣各家(不分立場)標成「兩岸國際」的新聞放在一起,用顏色點標出處的立場欄。
    world_items = sorted(
        (i for i in items if i["stance"] != "intl" and i["topic"] == "兩岸國際"),
        key=lambda x: x["ts"] or 0, reverse=True,
    )
    world_lis = []
    for i in world_items:
        world_lis.append(
            '<li data-topic="%s" data-source="%s" data-ts="%s" data-title="%s">'
            '<span class="dot %s"></span>'
            '<a href="%s" target="_blank" rel="noopener">%s</a>%s'
            '<div class="meta"><b>%s</b> · <time data-ts="%s">%s</time></div></li>'
            % (
                e(i["topic"]), e(i["source"]), i["ts"] or "", e(i["title"].lower()),
                i["stance"], e(i["link"]), e(i["title"]), hot_badge(e, i),
                e(i["source"]), i["ts"] or "", fmt_time(i["ts"]),
            )
        )
    world_html = (
        '<section class="col intl-wide"><h2>台灣媒體看世界</h2><ul>%s</ul>'
        '<p class="empty" hidden>目前沒有國際新聞</p></section>'
        % ("".join(world_lis) or "<li>目前沒有抓到國際新聞</li>")
    )

    # 國際視角:按國家/地區分組(同地區若有多家媒體會放在同一區塊),而非逐家媒體列表。
    intl_regions = []
    seen_region = set()
    for s in INTL_SOURCES:
        if s["region"] not in seen_region:
            seen_region.add(s["region"])
            intl_regions.append(s["region"])

    intl_cols = []
    for region in intl_regions:
        region_sources = [s for s in INTL_SOURCES if s["region"] == region]
        flag = region_sources[0].get("flag", "")
        names = [s["name"] for s in region_sources]
        region_items = sorted(
            (i for i in items if i["stance"] == "intl" and i["source"] in names),
            key=lambda x: x["ts"] or 0, reverse=True,
        )
        lis = [intl_li_html(e, i) for i in region_items]
        intl_cols.append(
            '<section class="col intl"><h2>%s %s</h2><p class="srcs">%s</p><ul>%s</ul>'
            '<p class="empty" hidden>這個地區目前沒有新聞(可能原文 RSS 失效)</p></section>'
            % (flag, e(region), e("、".join(names)), "".join(lis) or "<li>目前沒有抓到新聞</li>")
        )

    # 同一事件被多家外媒報導時,比照「熱門議題」做法,另外列出對照卡片。
    intl_seen_cluster = set()
    intl_clusters = []
    for i in items:
        if i["stance"] != "intl":
            continue
        cid = tuple(sorted(i.get("cluster_members", [])))
        if len(cid) < 2 or cid in intl_seen_cluster:
            continue
        members_objs = [items[m] for m in cid]
        if not all(m["stance"] == "intl" for m in members_objs):
            continue
        intl_seen_cluster.add(cid)
        intl_clusters.append(sorted(members_objs, key=lambda x: x["ts"] or 0, reverse=True))
    intl_clusters.sort(key=lambda ms: (len(ms), max(m["ts"] or 0 for m in ms)), reverse=True)

    intl_event_cards = []
    for members in intl_clusters:
        rows_html = []
        for m in members:
            primary = m.get("title_zh") or m["title"]
            rows_html.append(
                '<li data-topic="%s" data-source="%s" data-ts="%s" data-title="%s">'
                '<span class="flag">%s</span>'
                '<a href="%s" target="_blank" rel="noopener">%s</a>'
                '<div class="meta"><b>%s</b> · <time data-ts="%s">%s</time></div></li>'
                % (
                    e(m["topic"]), e(m["source"]), m["ts"] or "", e(m["title"].lower()),
                    m.get("flag") or "", e(m["link"]), e(primary),
                    e(m["source"]), m["ts"] or "", fmt_time(m["ts"]),
                )
            )
        intl_event_cards.append(
            '<section class="event" data-topic="%s">'
            '<h3>🔥 %d 家外媒同步報導</h3><ul>%s</ul></section>'
            % (e(members[0]["topic"]), len(members), "".join(rows_html))
        )
    intl_events_html = (
        '<section class="intl-events"><h2>🔥 多家外媒同步報導</h2>%s</section>' % "".join(intl_event_cards)
        if intl_event_cards else ""
    )

    intl_html = intl_events_html + "".join(intl_cols)

    # 熱門議題(依事件分組):只列有 2 家以上媒體報的事件,各家標題用淡色分隔線排在一起對照。
    seen_cluster = set()
    clusters = []
    for i in items:
        cid = tuple(sorted(i.get("cluster_members", [])))
        if len(cid) < 2 or cid in seen_cluster:
            continue
        seen_cluster.add(cid)
        members = sorted((items[m] for m in cid), key=lambda x: x["ts"] or 0, reverse=True)
        clusters.append(members)
    clusters.sort(key=lambda ms: (len(ms), max(m["ts"] or 0 for m in ms)), reverse=True)

    event_cards = []
    for members in clusters:
        topic_votes = {}
        for m in members:
            topic_votes[m["topic"]] = topic_votes.get(m["topic"], 0) + 1
        main_topic = max(topic_votes, key=topic_votes.get)
        rows_html = []
        for m in members:
            rows_html.append(
                '<li data-topic="%s" data-source="%s" data-ts="%s" data-title="%s">'
                '<span class="dot %s"></span>'
                '<a href="%s" target="_blank" rel="noopener">%s</a>'
                '<div class="meta"><b>%s</b> · <time data-ts="%s">%s</time></div></li>'
                % (
                    e(m["topic"]), e(m["source"]), m["ts"] or "", e(m["title"].lower()),
                    m["stance"], e(m["link"]), e(m["title"]), e(m["source"]), m["ts"] or "", fmt_time(m["ts"]),
                )
            )
        event_cards.append(
            '<section class="event" data-topic="%s">'
            '<h3>🔥 %d 家媒體報導 <span class="et">%s</span></h3><ul>%s</ul></section>'
            % (e(main_topic), len(members), e(main_topic), "".join(rows_html))
        )
    events_html = "".join(event_cards) or '<p class="empty-events">目前沒有被多家媒體同時報導的事件。</p>'

    sources_opts = ['<option value="all">全部媒體</option>']
    for s in SOURCES:
        sources_opts.append('<option value="%s">%s</option>' % (e(s["name"]), e(s["name"])))

    rows = []
    for s in statuses:
        if s["items"] and not s["fallback"]:
            st, cls = "正常", "good"
        elif s["items"]:
            st, cls = "官方 RSS 失效,改用 Google 新聞備援", "warn"
        else:
            st, cls = "失敗,已略過", "bad"
        rows.append('<tr><td>%s</td><td class="%s">%s</td><td>%d</td></tr>' % (e(s["name"]), cls, e(st), s["items"]))

    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html"), encoding="utf-8") as f:
        tpl = f.read()
    return (
        tpl.replace("{{BUILT_AT}}", built_at)
        .replace("{{TABS}}", "".join(buttons))
        .replace("{{COLUMNS}}", "".join(cols))
        .replace("{{WORLD}}", world_html)
        .replace("{{INTL}}", intl_html)
        .replace("{{EVENTS}}", events_html)
        .replace("{{SOURCE_OPTS}}", "".join(sources_opts))
        .replace("{{STATUS_ROWS}}", "".join(rows))
        .replace("{{MAX_AGE}}", str(MAX_AGE_HOURS))
        # 嵌在 <script type="application/json"> 裡,"</" 要跳脫才不會提早結束 script 標籤。
        .replace("{{WX_JSON}}", json.dumps(wx or {}, ensure_ascii=False).replace("</", "<\\/"))
    )


def main():
    all_sources = SOURCES + INTL_SOURCES
    with ThreadPoolExecutor(max_workers=8) as ex:
        wx_future = ex.submit(weather.collect)
        results = list(ex.map(collect, all_sources))
        wx = wx_future.result()
    items = [i for r in results for i in r[0]]
    statuses = [r[1] for r in results]
    items = cluster_events(items)

    # 國際視角(外媒)標題加中文翻譯,只翻每家最新的 N 則,控制用量。
    by_source = {}
    for i in items:
        if i["stance"] == "intl":
            by_source.setdefault(i["source"], []).append(i)
    to_translate = []
    for lst in by_source.values():
        lst.sort(key=lambda x: x["ts"] or 0, reverse=True)
        to_translate.extend(lst[:TRANSLATE_PER_SOURCE_LIMIT])
    if to_translate:
        if os.environ.get("ANTHROPIC_API_KEY"):
            translations = translate_titles([i["title"] for i in to_translate])
            n_ok = 0
            for i, zh in zip(to_translate, translations):
                if zh:
                    i["title_zh"] = zh
                    n_ok += 1
            print("翻譯:%d/%d 則成功" % (n_ok, len(to_translate)))
        else:
            print("翻譯略過:沒有設定 ANTHROPIC_API_KEY")

    built_at = datetime.now(TPE).strftime("%Y-%m-%d %H:%M")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(render(items, statuses, built_at, wx))
    with open(os.path.join(OUT_DIR, "status.json"), "w", encoding="utf-8") as f:
        json.dump({"built_at": built_at, "sources": statuses}, f, ensure_ascii=False, indent=2)

    for s in statuses:
        flag = "OK " if s["items"] else "ERR"
        print("[%s] %s: %d 則%s" % (flag, s["name"], s["items"], "(備援)" if s["fallback"] else ""))
        for fail in s["failed"]:
            print("      失敗 %s -> %s" % (fail["url"], fail["error"]))
    print("共 %d 則" % len(items))
    if not items:
        print("所有來源都失敗", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

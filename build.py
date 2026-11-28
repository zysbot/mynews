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

from sources import KEYWORDS, SOURCES, STANCES, TOPICS

TPE = timezone(timedelta(hours=8))
MAX_AGE_HOURS = 36
MAX_PER_SOURCE = 60
UA = "Mozilla/5.0 (compatible; mynews-rss-reader/1.0)"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")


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
        })
    items.sort(key=lambda x: x["ts"] or 0, reverse=True)
    items = items[:MAX_PER_SOURCE]
    status["items"] = len(items)
    return items, status


def fmt_time(ts):
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, TPE).strftime("%m/%d %H:%M")


def render(items, statuses, built_at):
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
        lis = []
        for i in col_items:
            lis.append(
                '<li data-topic="%s"><a href="%s" target="_blank" rel="noopener">%s</a>'
                '<div class="meta"><b>%s</b> · %s · %s</div></li>'
                % (e(i["topic"]), e(i["link"]), e(i["title"]), e(i["source"]), e(i["topic"]), fmt_time(i["ts"]))
            )
        cols.append(
            '<section class="col %s"><h2>%s</h2><p class="srcs">%s</p><ul>%s</ul>'
            '<p class="empty" hidden>這個主題目前沒有新聞</p></section>'
            % (key, e(label), e("、".join(names)), "".join(lis) or "<li>目前沒有抓到新聞</li>")
        )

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
        .replace("{{STATUS_ROWS}}", "".join(rows))
        .replace("{{MAX_AGE}}", str(MAX_AGE_HOURS))
    )


def main():
    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(collect, SOURCES))
    items = [i for r in results for i in r[0]]
    statuses = [r[1] for r in results]
    built_at = datetime.now(TPE).strftime("%Y-%m-%d %H:%M")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(render(items, statuses, built_at))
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

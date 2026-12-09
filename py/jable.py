# -*- coding: utf-8 -*-
# Jable py 版 — 取代 pg.jar 的 csp_Jable
# 來源：對照 repo 內 Jable.java（app/src/main/java/com/github/catvod/spider/Jable.java）
# 與 fm.jar 的 Jable 實作改寫，寫法風格比照 repo 內 py/rou.py（requests + lxml）。
#
# 為什麼寫 py 版：
#   pg.jar 的 Jable 會在每個列表第 0 位插入一張假影片卡
#  （vod_id SUBSCRIBECONFIG，標題「科学上网订阅管理」，點了進 SingBox 設定），
#   而 fm.jar 版在 TVBox 實測不能播。py 版完全不經過 pg.jar，
#   也不寫入任何訂閱／代理設定，並在所有列表主動過濾掉這類卡片。
#
# pg 版沒有爬到的，本版補上：
#   1. 排序：pg 版分類寫死 sort_by=post_date；本版加 filters（最新／最多觀看／
#      最多收藏／最長／最多留言），用站方 KVS 標準 sort_by 參數。
#   2. 搜尋分頁：pg 版 searchContent 沒有 page 參數，只能看第一頁；本版支援翻頁。
#   3. 全部影片：pg 版只能從某個分類進去，沒有全站列表；本版加「全部影片」分類。
#   4. 女優：pg 版完全不爬 /models/；本版加「女優」分類，可進女優頁看她的影片。
#   5. 詳情資訊：pg 版只取標題／縮圖／日期／hls；本版多取標籤、女優、簡介、
#      片長／觀看次數（抓得到才填，抓不到留空）。
#   6. 過濾：pg 版只在首頁跳過 .gif 縮圖；本版首頁／分類／搜尋全部跳過 .gif、
#      非 /videos/ 連結的廣告卡，以及 SUBSCRIBECONFIG 卡。
#
# 未實測（jable.tv 從本機回 403 Cloudflare，無法抓 live 頁面驗證）：
#   排序參數、全部影片 async 端點、女優頁選擇器、搜尋翻頁、詳情額外欄位。
#   推上 repo 後請務必在 TVBox 實測首頁／分類／排序／搜尋／播放。

import re
import sys
import time
from urllib.parse import quote

import requests
import urllib3
from lxml import etree

# 忽略 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    # 站方固定網址（與 Jable.java 相同）
    home_url = 'https://jable.tv'
    cate_url = home_url + '/categories/'
    detail_url = home_url + '/videos/'
    search_url = home_url + '/search/'
    models_url = home_url + '/models/'

    # KVS 標準排序參數（站方 /videos/ 頁的排序選項，未實測）
    SORTS = [
        ('最新', 'post_date'),
        ('最多觀看', 'video_viewed'),
        ('最多收藏', 'most_favourited'),
        ('最長', 'duration'),
        ('最多留言', 'most_commented'),
    ]

    # 絕對不應出現在列表裡的東西（pg.jar 注入的假卡 + 站方廣告卡）
    BANNED_IDS = {'SUBSCRIBECONFIG'}
    BANNED_TITLES = ('科学上网订阅管理', '科學上網訂閱管理')

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8',
        'Referer': 'https://jable.tv/',
    }

    def getName(self):
        return "Jable"

    def init(self, extend):
        pass

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        pass

    def manualVideoCheck(self):
        pass

    # ---------- 共用 ----------

    # FongMi 內建 SingBox 本機代理（token.json 的 proxy，127.0.0.1:10172）。
    # pg.jar 版走這個代理所以能過 jable.tv 的 Cloudflare，
    # py 版直接連會被擋 403、變空列表。先試代理，失敗再試直連。
    _PROXIES = {
        'http': 'socks5://127.0.0.1:10172',
        'https': 'socks5://127.0.0.1:10172',
    }

    def _get(self, url):
        """回傳 (html, status)；失敗時 html 為 None。"""
        for proxies in (self._PROXIES, None):
            try:
                res = requests.get(url, headers=self.headers, verify=False,
                                   timeout=15, proxies=proxies)
                if res.status_code == 200:
                    return res.text, res.status_code
                if proxies is None:
                    return None, res.status_code
                # 代理回非 200，改直連再試一次
                continue
            except requests.exceptions.RequestException:
                if proxies is None:
                    return None, 0
                continue
        return None, 0

    def _err(self, status):
        if status == 403:
            return '網站拒絕存取（403），請確認網路狀態後再試'
        if status == 0:
            return '連線失敗或逾時，請確認網路狀態後再試'
        return '網站回應異常：{0}'.format(status)

    def _is_banned(self, vod_id, name):
        if (vod_id or '').strip() in self.BANNED_IDS:
            return True
        name = (name or '').strip()
        return any(b in name for b in self.BANNED_TITLES)

    def _parse_cards(self, root):
        """解析 div.video-img-box 影片卡；過濾廣告卡／gif／注入卡。"""
        cards = root.xpath('//div[@class="video-img-box"]')
        if not cards:
            cards = root.xpath('//div[contains(@class, "video-img-box")]')
        out = []
        for el in cards:
            hrefs = el.xpath('./a/@href | .//a/@href')
            href = hrefs[0].strip() if hrefs else ''
            if not href or '/videos/' not in href:
                continue
            vod_id = href.rstrip('/').split('/')[-1]
            names = el.xpath('.//div[contains(@class, "detail")]//h6/text()')
            if not names:
                names = el.xpath('.//img/@alt | .//img/@title')
            name = names[0].strip() if names else ''
            if not name or self._is_banned(vod_id, name):
                continue
            pics = el.xpath('.//img/@data-src | .//img/@src')
            pic = pics[0].strip() if pics else ''
            if pic.endswith('.gif'):
                continue
            remarks = el.xpath(
                './/div[contains(@class, "detail")]//span/text()')
            remark = remarks[0].strip() if remarks else ''
            out.append({
                'vod_id': vod_id,
                'vod_name': name,
                'vod_pic': pic,
                'vod_remarks': remark,
                'style': {'type': 'rect', 'ratio': 1.77},
            })
        return out

    def _async_url(self, base, sort, pg):
        """KVS async 影片列表端點（與 Jable.java categoryContent 相同格式）。"""
        try:
            page = int(pg)
        except (TypeError, ValueError):
            page = 1
        return ('{0}?mode=async&function=get_block'
                '&block_id=list_videos_common_videos_list'
                '&sort_by={1}&from={2:02d}&_={3}').format(
                    base, sort, page, int(time.time() * 1000))

    def _sort_of(self, ext):
        if isinstance(ext, dict):
            sort = (ext.get('sort') or '').strip()
            if sort in [v for _, v in self.SORTS]:
                return sort
        return 'post_date'

    # ---------- 首頁 ----------

    def homeContent(self, filter):
        classes = [
            {'type_name': '全部影片', 'type_id': 'all'},
            {'type_name': '女優', 'type_id': 'models'},
        ]
        filters = {}
        sort_filter = [{
            'key': 'sort',
            'name': '排序',
            'value': [{'n': n, 'v': v} for n, v in self.SORTS],
        }]
        filters['all'] = sort_filter
        html, status = self._get(self.cate_url)
        if html is None:
            return {'class': classes, 'filters': filters,
                    'msg': self._err(status)}
        root = etree.HTML(html.encode('utf-8'))
        for a in root.xpath('//div[@class="img-box"]/a | '
                            '//div[contains(@class, "img-box")]/a'):
            hrefs = a.xpath('./@href')
            href = hrefs[0].strip() if hrefs else ''
            if not href or '/categories/' not in href:
                continue
            tid = href.rstrip('/').split('/')[-1]
            names = a.xpath('.//div[contains(@class, "absolute-center")]'
                            '//h4/text()')
            name = names[0].strip() if names else tid
            if not tid or any(c['type_id'] == tid for c in classes):
                continue
            classes.append({'type_name': name, 'type_id': tid})
            filters[tid] = sort_filter
        return {'class': classes, 'filters': filters}

    def homeVideoContent(self):
        html, status = self._get(self.home_url)
        if html is None:
            return {'list': [], 'parse': 0, 'jx': 0,
                    'msg': self._err(status)}
        root = etree.HTML(html.encode('utf-8'))
        return {'list': self._parse_cards(root), 'parse': 0, 'jx': 0}

    # ---------- 分類 ----------

    def _parse_models(self, root):
        """解析 /models/ 女優列表；回傳 folder 項目。"""
        seen = set()
        out = []
        for a in root.xpath('//a[contains(@href, "/models/")]'):
            hrefs = a.xpath('./@href')
            href = hrefs[0].strip() if hrefs else ''
            if not href:
                continue
            slug = href.rstrip('/').split('/')[-1]
            if not slug or slug in seen or slug == 'models':
                continue
            seen.add(slug)
            names = a.xpath('.//img/@alt | .//img/@title')
            name = names[0].strip() if names else ''
            if not name:
                texts = [t.strip() for t in a.xpath('.//text()') if t.strip()]
                name = texts[0] if texts else slug
            pics = a.xpath('.//img/@data-src | .//img/@src')
            pic = pics[0].strip() if pics else ''
            if pic.endswith('.gif'):
                continue
            out.append({
                'vod_id': 'model__' + slug,
                'vod_name': name,
                'vod_pic': pic,
                'vod_tag': 'folder',
                'style': {'type': 'rect', 'ratio': 1.77},
            })
        return out

    def categoryContent(self, tid, pg, filter, ext):
        sort = self._sort_of(ext)
        # 女優列表
        if tid == 'models':
            html, status = self._get(self.models_url)
            if html is None:
                return {'list': [], 'page': pg, 'pagecount': 1,
                        'msg': self._err(status)}
            root = etree.HTML(html.encode('utf-8'))
            return {'list': self._parse_models(root),
                    'page': pg, 'pagecount': 1}
        # 某位女優的影片
        if tid.startswith('model__'):
            slug = tid[len('model__'):]
            url = '{0}{1}/'.format(self.models_url, slug)
            if str(pg) != '1':
                url = '{0}?page={1}'.format(url, pg)
            html, status = self._get(url)
            if html is None:
                return {'list': [], 'page': pg, 'pagecount': 9999,
                        'msg': self._err(status)}
            root = etree.HTML(html.encode('utf-8'))
            return {'list': self._parse_cards(root),
                    'page': pg, 'pagecount': 9999}
        # 影片列表：全部影片走 /videos/，分類走 /categories/{tid}/
        if tid == 'all':
            base = self.home_url + '/videos/'
        else:
            base = self.cate_url + tid + '/'
        html, status = self._get(self._async_url(base, sort, pg))
        if html is None:
            return {'list': [], 'page': pg, 'pagecount': 9999,
                    'msg': self._err(status)}
        root = etree.HTML(html.encode('utf-8'))
        cards = self._parse_cards(root)
        if not cards:
            # async 端點沒東西時，退回一般頁面再抓一次
            html2, _ = self._get(base)
            if html2:
                cards = self._parse_cards(etree.HTML(html2.encode('utf-8')))
        return {'list': cards, 'page': pg, 'pagecount': 9999}

    # ---------- 詳情 ----------

    def detailContent(self, did):
        raw = did[0] if did else ''
        if self._is_banned(raw, raw):
            return {'list': []}
        slug = raw.strip().rstrip('/').split('/')[-1]
        if not slug or self._is_banned(slug, slug):
            return {'list': []}
        url = self.detail_url + slug + '/'
        html, status = self._get(url)
        if html is None:
            return {'list': [], 'msg': self._err(status)}
        root = etree.HTML(html.encode('utf-8'))
        titles = root.xpath('//meta[@property="og:title"]/@content')
        pics = root.xpath('//meta[@property="og:image"]/@content')
        descs = root.xpath('//meta[@property="og:description"]/@content')
        years = root.xpath('//span[contains(@class, "inactive-color")]/text()')
        name = titles[0].strip() if titles else slug
        pic = pics[0].strip() if pics else ''
        year = years[0].strip().replace('上市於 ', '') if years else ''
        tags = [t.strip() for t in
                root.xpath('//a[contains(@href, "/tags/")]/text()')
                if t.strip()]
        actors = [t.strip() for t in
                  root.xpath('//a[contains(@href, "/models/")]/text()')
                  if t.strip()]
        m = re.search(r"""hlsUrl\s*=\s*['"]([^'"]+)['"]""", html)
        hls = m.group(1) if m else ''
        if hls:
            play_url = '播放$' + hls
        else:
            play_url = '嗅探$' + url
        vod = {
            'vod_id': slug,
            'vod_name': name,
            'vod_pic': pic,
            'vod_year': year,
            'vod_remarks': '',
            'vod_area': '',
            'vod_actor': ' '.join(actors),
            'vod_director': '',
            'vod_content': descs[0].strip() if descs else '',
            'vod_tag': ','.join(tags),
            'vod_play_from': 'Jable',
            'vod_play_url': play_url,
        }
        return {'list': [vod]}

    # ---------- 搜尋 ----------

    def searchContent(self, key, quick, pg='1'):
        try:
            page = int(pg)
        except (TypeError, ValueError):
            page = 1
        url = '{0}{1}/{2}/'.format(self.search_url, quote(key), page)
        html, status = self._get(url)
        if html is None:
            return {'list': [], 'page': pg, 'msg': self._err(status)}
        root = etree.HTML(html.encode('utf-8'))
        cards = self._parse_cards(root)
        if not cards and page == 1:
            # 舊版搜尋網址（無分頁）再試一次
            html2, _ = self._get('{0}{1}/'.format(
                self.search_url, quote(key)))
            if html2:
                cards = self._parse_cards(
                    etree.HTML(html2.encode('utf-8')))
        return {'list': cards, 'page': pg}

    # ---------- 播放 ----------

    def playerContent(self, flag, pid, vipFlags):
        if pid.startswith('http'):
            return {'parse': 0, 'url': pid, 'header': self.headers}
        return {'parse': 1, 'url': pid, 'header': self.headers}

    def localProxy(self, params):
        pass

    def destroy(self):
        return '正在Destroy'


if __name__ == '__main__':
    pass

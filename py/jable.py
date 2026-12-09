# -*- coding: utf-8 -*-
# Jable py 版 — 忠實照 Jable.java 改寫（app/src/main/java/com/github/catvod/spider/Jable.java）
# 唯一不同：過濾掉 pg.jar 注入的假卡（vod_id SUBSCRIBECONFIG，標題「科学上网订阅管理」）。
# 不加排序、女優、全部影片等額外功能，先求跟 jar 版一樣能看。
# 註：jar 版用 OkHttp + Utils.CHROME（只有 User-Agent），本版照抄，不走代理。

import sys

import requests
import urllib3
from lxml import etree

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return "Jable"

    def init(self, extend):
        self.home_url = 'https://jable.tv'
        self.cate_url = self.home_url + '/categories/'
        self.detail_url = self.home_url + '/videos/'
        self.search_url = self.home_url + '/search/'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
        }

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        pass

    def manualVideoCheck(self):
        pass

    def _get(self, url):
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return None, res.status_code
            return res.text, res.status_code
        except requests.exceptions.RequestException:
            return None, 0

    def _cards(self, root):
        # 照 Jable.java：div.video-img-box，img data-src，a href，div.detail > h6
        out = []
        for el in root.xpath('//div[@class="video-img-box"]'):
            pics = el.xpath('./a/img/@data-src | .//img/@data-src')
            pic = pics[0].strip() if pics else ''
            hrefs = el.xpath('./a/@href | .//a/@href')
            href = hrefs[0].strip() if hrefs else ''
            names = el.xpath('./div[@class="detail"]/h6/text() | .//div[@class="detail"]/h6/text()')
            name = names[0].strip() if names else ''
            if pic.endswith('.gif') or not name:
                continue
            if not href:
                continue
            vod_id = href.rstrip('/').split('/')[-1]
            if vod_id == 'SUBSCRIBECONFIG' or '科学上网订阅管理' in name or '科學上網訂閱管理' in name:
                continue
            out.append({
                'vod_id': vod_id,
                'vod_name': name,
                'vod_pic': pic,
                'style': {'type': 'rect', 'ratio': 1.77},
            })
        return out

    def homeContent(self, filter):
        # 照 Jable.java：抓 /categories/ 的 div.img-box > a
        classes = []
        try:
            res = requests.get(self.cate_url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'class': [], 'msg': 'status_code: {0}'.format(res.status_code)}
            root = etree.HTML(res.text.encode('utf-8'))
            for a in root.xpath('//div[@class="img-box"]/a'):
                href = (a.xpath('./@href')[0].strip() if a.xpath('./@href') else '')
                if not href:
                    continue
                tid = href.rstrip('/').split('/')[-1]
                names = a.xpath('./div[@class="absolute-center"]/h4/text()')
                name = names[0].strip() if names else tid
                if tid:
                    classes.append({'type_name': name, 'type_id': tid})
            if not classes:
                return {'class': [], 'msg': '获取的数据为空'}
            return {'class': classes}
        except requests.exceptions.RequestException as e:
            return {'class': [], 'msg': str(e)}

    def homeVideoContent(self):
        # 照 Jable.java homeContent 後半：抓首頁影片卡
        try:
            res = requests.get(self.home_url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': 'status_code: {0}'.format(res.status_code)}
            root = etree.HTML(res.text.encode('utf-8'))
            cards = self._cards(root)
            if not cards:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': '获取的数据为空'}
            return {'list': cards, 'parse': 0, 'jx': 0}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'parse': 0, 'jx': 0, 'msg': str(e)}

    def categoryContent(self, tid, pg, filter, ext):
        # 照 Jable.java：cateUrl + tid + "/?mode=async&function=get_block&block_id=list_videos_common_videos_list&sort_by=post_date&from=XX&_=" + 時間戳
        import time
        try:
            page = int(pg)
        except (TypeError, ValueError):
            page = 1
        target = '{0}{1}/?mode=async&function=get_block&block_id=list_videos_common_videos_list&sort_by=post_date&from={2:02d}&_={3}'.format(
            self.cate_url, tid, page, int(time.time() * 1000))
        try:
            res = requests.get(target, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'page': pg, 'pagecount': 9999, 'msg': 'status_code: {0}'.format(res.status_code)}
            root = etree.HTML(res.text.encode('utf-8'))
            return {'list': self._cards(root), 'page': pg, 'pagecount': 9999}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'page': pg, 'pagecount': 9999, 'msg': str(e)}

    def detailContent(self, did):
        # 照 Jable.java：og:title、og:image、span.inactive-color、hlsUrl
        import re
        slug = (did[0] if did else '').strip().rstrip('/').split('/')[-1]
        if not slug or slug == 'SUBSCRIBECONFIG':
            return {'list': []}
        url = self.detail_url + slug + '/'
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'msg': 'status_code: {0}'.format(res.status_code)}
            root = etree.HTML(res.text.encode('utf-8'))
            titles = root.xpath('//meta[@property="og:title"]/@content')
            pics = root.xpath('//meta[@property="og:image"]/@content')
            years = root.xpath('//span[@class="inactive-color"]/text()')
            name = titles[0].strip() if titles else slug
            pic = pics[0].strip() if pics else ''
            year = years[0].strip().replace('上市於 ', '') if years else ''
            m = re.search(r"""hlsUrl\s*=\s*['"]([^'"]+)['"]""", res.text)
            hls = m.group(1) if m else ''
            play_url = '播放$' + hls if hls else '嗅探$' + url
            vod = {
                'vod_id': slug,
                'vod_name': name,
                'vod_pic': pic,
                'vod_year': year,
                'vod_play_from': 'Jable',
                'vod_play_url': play_url,
            }
            return {'list': [vod]}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'msg': str(e)}

    def searchContent(self, key, quick, pg='1'):
        # 照 Jable.java：searchUrl + key + "/"，無分頁
        from urllib.parse import quote
        url = '{0}{1}/'.format(self.search_url, quote(key))
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'page': pg, 'msg': 'status_code: {0}'.format(res.status_code)}
            root = etree.HTML(res.text.encode('utf-8'))
            return {'list': self._cards(root), 'page': pg}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'page': pg, 'msg': str(e)}

    def playerContent(self, flag, pid, vipFlags):
        return {'parse': 0, 'url': pid, 'header': self.headers}

    def localProxy(self, params):
        pass

    def destroy(self):
        return '正在Destroy'

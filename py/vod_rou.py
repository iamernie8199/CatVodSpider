# -*- coding: utf-8 -*-
# @Author  : Doubebly
# @Time    : 2025/1/20 14:55

import sys
import requests
import urllib3
from lxml import etree

# 忽略 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

sys.path.append('..')
from base.spider import Spider


class Spider(Spider):
    def getName(self):
        return "Rou"

    def init(self, extend):
        self.home_url = 'https://rou.video'
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        }

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        pass

    def manualVideoCheck(self):
        pass

    def homeContent(self, filter):
        url = self.home_url + '/cat'
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'class': [], 'msg': f'status_code: {res.status_code}'}
            root = etree.HTML(res.text.encode('utf-8'))
            name_list = root.xpath('//div[@class="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3"]/a/text()')
            url_list = root.xpath('//div[@class="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3"]/a/@href')
            
            # Fallback 選擇器
            if len(name_list) < 1 or len(url_list) < 1:
                name_list = root.xpath('//a[contains(@href, "/cat/")]/text()')
                url_list = root.xpath('//a[contains(@href, "/cat/")]/@href')
                
            if len(name_list) < 1 or len(url_list) < 1:
                return {'class': [], 'msg': '获取的数据为空'}
                
            a = []
            for name, url in zip(name_list, url_list):
                name_str = name.strip() if name else ''
                url_str = url.strip() if url else ''
                if name_str and url_str:
                    a.append({'type_name': name_str, 'type_id': url_str})
            return {'class': a}
        except requests.exceptions.RequestException as e:
            return {'class': [], 'msg': str(e)}

    def homeVideoContent(self):
        url = self.home_url + '/home'
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': f'status_code: {res.status_code}'}
            root = etree.HTML(res.text.encode('utf-8'))
            data_list = root.xpath('//div[@class="aspect-video relative"]/a')
            
            # Fallback 選擇器
            if len(data_list) < 1:
                data_list = root.xpath('//a[contains(@href, "/video/")]')
                
            if len(data_list) < 1:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': '获取的数据为空'}
                
            a = []
            for i in data_list:
                hrefs = i.xpath('./@href')
                if not hrefs:
                    continue
                vod_id = hrefs[0]
                
                vod_remarks = i.xpath('./div[2]/text()')
                vod_year = i.xpath('./div[3]/text()')
                vod_name = i.xpath('./img/@alt')
                vod_pic = i.xpath('./img/@src')
                
                remarks = vod_remarks[0].strip() if vod_remarks else ''
                year = vod_year[0].strip() if vod_year else ''
                name = vod_name[0].strip() if vod_name else ''
                pic = vod_pic[0].strip() if vod_pic else ''
                
                a.append(
                    {
                        'vod_id': vod_id,
                        'vod_name': name,
                        'vod_pic': pic,
                        'vod_remarks': remarks,
                        'vod_year': year,
                        'style': {"type": "rect", "ratio": 1.5}
                    }
                )
            return {'list': a, 'parse': 0, 'jx': 0}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'parse': 0, 'jx': 0, 'msg': str(e)}

    def categoryContent(self, cid, page, filter, ext):
        url = f'{self.home_url}{cid}?order=createdAt&page={page}'
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': f'status_code: {res.status_code}'}
            root = etree.HTML(res.text.encode('utf-8'))
            data_list = root.xpath('//div[@class="aspect-video relative"]/a')
            
            # Fallback 選擇器
            if len(data_list) < 1:
                data_list = root.xpath('//a[contains(@href, "/video/")]')
                
            if len(data_list) < 1:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': '获取的数据为空'}
                
            a = []
            for i in data_list:
                hrefs = i.xpath('./@href')
                if not hrefs:
                    continue
                vod_id = hrefs[0]
                
                vod_remarks = i.xpath('./div[2]/text()')
                vod_year = i.xpath('./div[3]/text()')
                vod_name = i.xpath('./img/@alt')
                vod_pic = i.xpath('./img/@src')
                
                remarks = vod_remarks[0].strip() if vod_remarks else ''
                year = vod_year[0].strip() if vod_year else ''
                name = vod_name[0].strip() if vod_name else ''
                pic = vod_pic[0].strip() if vod_pic else ''
                
                a.append(
                    {
                        'vod_id': vod_id,
                        'vod_name': name,
                        'vod_pic': pic,
                        'vod_remarks': remarks,
                        'vod_year': year,
                        'style': {"type": "rect", "ratio": 1.5}
                    }
                )
            return {'list': a, 'parse': 0, 'jx': 0}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'parse': 0, 'jx': 0, 'msg': str(e)}

    def detailContent(self, did):
        ids = did[0]
        video_list = []
        url = self.home_url + f'/api{ids}'
        h = {
            'accept': '*/*',
            'accept-language': 'zh-CN,zh;q=0.9',
            'cache-control': 'no-cache',
            'content-type': 'application/json',
            'referer': 'https://rou.video',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        }
        try:
            res = requests.get(url, headers=h, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': f'status_code: {res.status_code}'}
            video_data = res.json().get('video', {})
            play_url = video_data.get('videoUrl', '')
            if not play_url:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': '未找到播放連結'}
                
            video_list.append(
                {
                    'type_name': '',
                    'vod_id': ids,
                    'vod_name': '',
                    'vod_remarks': '',
                    'vod_year': '',
                    'vod_area': '',
                    'vod_actor': '',
                    'vod_director': '好好学习，天天向上！',
                    'vod_content': '',
                    'vod_play_from': '肉視頻',
                    'vod_play_url': f'高清線路${play_url}',
                }
            )
            return {"list": video_list, 'parse': 0, 'jx': 0}
        except Exception as e:
            return {'list': [], 'msg': str(e)}

    def searchContent(self, key, quick, page='1'):
        url = f'{self.home_url}/search?q={key}&page={page}'
        try:
            res = requests.get(url, headers=self.headers, verify=False, timeout=10)
            if res.status_code != 200:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': f'status_code: {res.status_code}'}
            root = etree.HTML(res.text.encode('utf-8'))
            data_list = root.xpath('//div[@class="aspect-video relative"]/a')
            
            # Fallback 選擇器
            if len(data_list) < 1:
                data_list = root.xpath('//a[contains(@href, "/video/")]')
                
            if len(data_list) < 1:
                return {'list': [], 'parse': 0, 'jx': 0, 'msg': '获取的数据为空'}
                
            a = []
            for i in data_list:
                hrefs = i.xpath('./@href')
                if not hrefs:
                    continue
                vod_id = hrefs[0]
                
                vod_remarks = i.xpath('./div[2]/text()')
                vod_year = i.xpath('./div[3]/text()')
                vod_name = i.xpath('./img/@alt')
                vod_pic = i.xpath('./img/@src')
                
                remarks = vod_remarks[0].strip() if vod_remarks else ''
                year = vod_year[0].strip() if vod_year else ''
                name = vod_name[0].strip() if vod_name else ''
                pic = vod_pic[0].strip() if vod_pic else ''
                
                a.append(
                    {
                        'vod_id': vod_id,
                        'vod_name': name,
                        'vod_pic': pic,
                        'vod_remarks': remarks,
                        'vod_year': year,
                        'style': {"type": "rect", "ratio": 1.5}
                    }
                )
            return {'list': a, 'parse': 0, 'jx': 0}
        except requests.exceptions.RequestException as e:
            return {'list': [], 'parse': 0, 'jx': 0, 'msg': str(e)}

    def playerContent(self, flag, pid, vipFlags):
        return {'url': pid, "header": self.headers, 'parse': 0, 'jx': 0}

    def localProxy(self, params):
        pass

    def destroy(self):
        return '正在Destroy'


if __name__ == '__main__':
    pass

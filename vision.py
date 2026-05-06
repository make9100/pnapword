import os
import base64
import requests
from PIL import Image
import io

class VisionAPI:
    """图片识别API封装 - 支持多种后端"""
    
    def __init__(self, provider='google', api_key=None):
        self.provider = provider
        self.api_key = api_key
        
    def detect_objects(self, image_data):
        """检测图片中的物体并返回英文单词"""
        if self.provider == 'mock':
            return self._mock_detect(image_data)
        elif self.provider == 'google':
            return self._google_vision_detect(image_data)
        else:
            return self._local_detect(image_data)
    
    def _mock_detect(self, image_data):
        """模拟识别 - 用于测试"""
        mock_objects = [
            {'word': 'stapler', 'meaning': '订书机', 'pronunciation': '/ˈsteɪplər/', 'confidence': 0.95},
            {'word': 'notebook', 'meaning': '笔记本', 'pronunciation': '/ˈnəʊtbʊk/', 'confidence': 0.92},
            {'word': 'keyboard', 'meaning': '键盘', 'pronunciation': '/ˈkiːbɔːrd/', 'confidence': 0.88},
            {'word': 'coffee', 'meaning': '咖啡', 'pronunciation': '/ˈkɒfi/', 'confidence': 0.85},
            {'word': 'phone', 'meaning': '手机', 'pronunciation': '/fəʊn/', 'confidence': 0.83},
        ]
        import random
        # 随机返回1-2个物体
        return random.sample(mock_objects, random.randint(1, 2))
    
    def _google_vision_detect(self, image_data):
        """Google Cloud Vision API"""
        try:
            from google.cloud import vision
            client = vision.ImageAnnotatorClient()
            
            image = vision.Image(content=image_data)
            objects = client.object_localization(image=image).localized_object_annotations
            
            results = []
            for obj in objects[:5]:  # 最多取5个
                word_info = self._enrich_word(obj.name.lower())
                results.append({
                    'word': obj.name.lower(),
                    'meaning': word_info.get('meaning', ''),
                    'pronunciation': word_info.get('pronunciation', ''),
                    'confidence': obj.score
                })
            return results
        except Exception as e:
            print(f"Google Vision API error: {e}")
            return []
    
    def _local_detect(self, image_data):
        """本地简单识别（使用颜色/形状分析）"""
        try:
            img = Image.open(io.BytesIO(image_data))
            # 简化版：返回常见物品
            return [{'word': 'object', 'meaning': '物体', 'pronunciation': '/ˈɒbdʒɪkt/', 'confidence': 0.5}]
        except:
            return []
    
    def _enrich_word(self, word):
        """丰富单词信息（调用词典API）"""
        # 这里可以接入有道、金山等词典API
        mock_dict = {
            'stapler': {'meaning': '订书机', 'pronunciation': '/ˈsteɪplər/'},
            'keyboard': {'meaning': '键盘', 'pronunciation': '/ˈkiːbɔːrd/'},
            'notebook': {'meaning': '笔记本', 'pronunciation': '/ˈnəʊtbʊk/'},
            'phone': {'meaning': '手机', 'pronunciation': '/fəʊn/'},
            'coffee': {'meaning': '咖啡', 'pronunciation': '/ˈkɒfi/'},
        }
        return mock_dict.get(word, {'meaning': word, 'pronunciation': ''})
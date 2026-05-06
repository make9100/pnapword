from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from datetime import datetime
import base64
import os
from io import BytesIO
from PIL import Image

from models import db, Word, ReviewSession
from memory_engine import MemoryEngine
from vision import VisionAPI

app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///snapword.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# 初始化服务
vision_api = VisionAPI(provider='mock')  # 使用mock模式，更换为'google'使用真实API
memory_engine = MemoryEngine()

@app.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

@app.route('/api/detect', methods=['POST'])
def detect_objects():
    """接收图片，返回识别到的物体"""
    try:
        if 'image' not in request.files:
            # 支持base64图片
            data = request.json
            if data and 'image' in data:
                image_data = base64.b64decode(data['image'].split(',')[1] 
                                              if ',' in data['image'] 
                                              else data['image'])
            else:
                return jsonify({'error': 'No image provided'}), 400
        else:
            image_data = request.files['image'].read()
        
        objects = vision_api.detect_objects(image_data)
        
        # 保存到数据库
        saved_words = []
        for obj in objects:
            existing = Word.query.filter_by(word=obj['word']).first()
            if not existing:
                word = Word(
                    word=obj['word'],
                    pronunciation=obj['pronunciation'],
                    meaning=obj['meaning'],
                    image_url=f"/api/image/{obj['word']}"
                )
                db.session.add(word)
                db.session.flush()
                saved_words.append(word.to_dict())
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'objects': objects,
            'saved_words': saved_words
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/words/due', methods=['GET'])
def get_due_words():
    """获取需要复习的单词（类似墨墨的开屏复习）"""
    try:
        words = Word.query.all()
        due_words = memory_engine.get_due_words(words, limit=10)
        
        # 准备闪卡数据
        flashcards = []
        for word in due_words:
            # 简单的图片生成（实际项目中用真实图片）
            image_url = f"https://via.placeholder.com/300x200/3498db/ffffff?text={word.word}"
            
            flashcards.append({
                'id': word.id,
                'word': word.word,
                'meaning': word.meaning,
                'pronunciation': word.pronunciation,
                'image_url': image_url,
                'status': word.status,
                'interval': word.interval,
                'ef': word.ef
            })
        
        return jsonify({
            'success': True,
            'count': len(flashcards),
            'words': flashcards
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/review', methods=['POST'])
def submit_review():
    """提交复习反馈（核心记忆更新）"""
    try:
        data = request.json
        word_id = data.get('word_id')
        quality = data.get('quality')  # 0=forget, 1=hard, 2=good
        time_spent = data.get('time_spent', 0)
        
        word = Word.query.get(word_id)
        if not word:
            return jsonify({'error': 'Word not found'}), 404
        
        # 计算下次复习时间
        result = memory_engine.calculate_next_review(word, quality, time_spent)
        
        # 更新单词信息
        word.ef = result['ef']
        word.interval = result['interval']
        word.repetitions = result['repetitions']
        word.next_review = result['next_review']
        word.total_reviews += 1
        if quality >= 2:
            word.correct_count += 1
        
        # 更新学习状态
        memory_engine.update_word_status(word)
        
        # 记录复习会话
        session = ReviewSession(
            word_id=word_id,
            quality=quality,
            time_spent=time_spent
        )
        db.session.add(session)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'word': word.to_dict(),
            'next_review': result['next_review'].isoformat(),
            'message': self._get_feedback_message(quality)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def _get_feedback_message(self, quality):
    messages = {
        0: "别灰心！马上重新学习 📚",
        1: "快想起来了，再巩固一下 💪",
        2: "太棒了！记得很好 🎉"
    }
    return messages.get(quality, "继续加油！")

@app.route('/api/words/stats', methods=['GET'])
def get_stats():
    """获取学习统计"""
    words = Word.query.all()
    stats = memory_engine.get_learning_stats(words)
    return jsonify({'success': True, 'stats': stats})

@app.route('/api/words', methods=['GET'])
def get_all_words():
    """获取所有单词"""
    words = Word.query.order_by(Word.created_at.desc()).all()
    return jsonify({
        'success': True,
        'words': [w.to_dict() for w in words]
    })

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

db = SQLAlchemy()

class Word(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), nullable=False)
    pronunciation = db.Column(db.String(200))
    meaning = db.Column(db.String(500))
    image_url = db.Column(db.String(500))
    
    # SM-2 算法参数
    ef = db.Column(db.Float, default=2.5)  # 易度因子
    interval = db.Column(db.Integer, default=0)  # 当前间隔（分钟）
    repetitions = db.Column(db.Integer, default=0)  # 复习次数
    next_review = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 学习统计
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    total_reviews = db.Column(db.Integer, default=0)
    correct_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='new')  # new, learning, reviewing, mastered
    
    def to_dict(self):
        return {
            'id': self.id,
            'word': self.word,
            'pronunciation': self.pronunciation,
            'meaning': self.meaning,
            'image_url': self.image_url,
            'ef': self.ef,
            'interval': self.interval,
            'repetitions': self.repetitions,
            'next_review': self.next_review.isoformat(),
            'status': self.status,
            'total_reviews': self.total_reviews,
            'correct_count': self.correct_count
        }

class ReviewSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    word_id = db.Column(db.Integer, db.ForeignKey('word.id'))
    quality = db.Column(db.Integer)  # 0: Forget, 1: Hard, 2: Good
    time_spent = db.Column(db.Float)  # 思考时间（秒）
    reviewed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    word = db.relationship('Word', backref='reviews')
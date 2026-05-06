from datetime import datetime, timedelta
import math

class MemoryEngine:
    """基于 SM-2 算法的自适应记忆系统"""
    
    # 质量评级映射
    QUALITY = {
        'forget': 0,  # 完全不记得
        'hard': 1,    # 模糊，想了一会
        'good': 2,    # 轻松想起
    }
    
    @staticmethod
    def calculate_next_review(word, quality, time_spent=0):
        """
        核心算法：根据反馈计算下次复习时间
        
        参数:
            word: 单词对象
            quality: 0=不认识, 1=模糊, 2=认识
            time_spent: 思考时间（秒）
        返回:
            dict: 包含更新后的参数
        """
        ef = word.ef
        interval = word.interval
        repetitions = word.repetitions
        
        # 短期记忆增强：考虑反应时间
        if time_spent > 5 and quality >= 1:
            # 思考时间太长，说明不够熟练
            quality = max(0, quality - 0.5)
        
        if quality < 1:  # 不认识或非常模糊
            # 重新开始，但保留部分EF
            repetitions = 0
            interval = 1  # 1分钟后重试
            ef = max(1.3, ef - 0.2)
        else:
            # 计算新的间隔
            if repetitions == 0:
                interval = 1  # 第一次复习：1分钟后
            elif repetitions == 1:
                interval = 10  # 第二次复习：10分钟后
            else:
                # 通用公式：interval = interval * ef
                interval = round(interval * ef)
            
            repetitions += 1
            
            # 调整易度因子
            if quality >= 2:
                ef += 0.1
            else:
                ef -= 0.25
            
            # 短期记忆优化：对近期学习的内容给予更多复习
            if repetitions < 3:
                interval = min(interval, 30)  # 前3次复习最多30分钟
        
        # 限制参数范围
        ef = max(1.3, min(3.0, ef))
        interval = max(1, min(365 * 24 * 60, interval))  # 最多一年
        
        next_review = datetime.utcnow() + timedelta(minutes=interval)
        
        return {
            'ef': round(ef, 2),
            'interval': interval,
            'repetitions': repetitions,
            'next_review': next_review,
        }
    
    @staticmethod
    def get_due_words(words, limit=20):
        """获取需要复习的单词"""
        now = datetime.utcnow()
        due_words = [w for w in words if w.next_review <= now]
        
        # 优先返回最紧急的（逾期最久的）
        due_words.sort(key=lambda w: w.next_review)
        return due_words[:limit]
    
    @staticmethod
    def get_learning_stats(words):
        """获取学习统计"""
        total = len(words)
        if total == 0:
            return None
        
        mastered = sum(1 for w in words if w.status == 'mastered')
        reviewing = sum(1 for w in words if w.status == 'reviewing')
        new = sum(1 for w in words if w.status == 'new')
        
        avg_ef = sum(w.ef for w in words) / total
        total_reviews = sum(w.total_reviews for w in words)
        
        return {
            'total_words': total,
            'mastered': mastered,
            'reviewing': reviewing,
            'new': new,
            'mastery_rate': round(mastered / total * 100, 1),
            'avg_ef': round(avg_ef, 2),
            'total_reviews': total_reviews,
        }
    
    @staticmethod
    def update_word_status(word):
        """根据学习数据更新单词状态"""
        if word.repetitions == 0:
            word.status = 'new'
        elif word.repetitions < 5:
            word.status = 'learning'
        elif word.repetitions < 10:
            word.status = 'reviewing'
        else:
            word.status = 'mastered'
        return word.status
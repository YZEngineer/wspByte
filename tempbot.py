# -*- coding: utf-8 -*-
"""
Profesyonel Telegram Matematik Botu
Özellikler:
- 4 Dil Desteği (TR, EN, AR, DE)
- 6 Matematik Konusu
- 3 Zorluk Seviyesi
- 2 Sınav Tipi (Klasik, Test)
- Detaylı Logging ve Analitik
- Kullanıcı İstatistikleri
"""

import os
import json
import logging
import random
import sys
from enum import Enum
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
from fractions import Fraction

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ==================== CONFIGURATION ====================
BOT_TOKEN = "8217841323:AAEUCjK9fwGrcgt3jcKHvALKY7PrgZxeHf0"  # Token'ınızı buraya yazın

DEFAULT_QUESTION_COUNT = 5
TOLERANCE = 1e-3
LOGS_DIR = "logs"
STATS_DIR = "stats"

# Set UTF-8 encoding for the environment
os.environ['PYTHONIOENCODING'] = 'utf-8'

# Logging Configuration with UTF-8 support
def setup_logging():
    """Setup logging with UTF-8 encoding support"""
    # Create logs directory
    os.makedirs("logs", exist_ok=True)
    
    # Create formatters
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler with UTF-8
    console_handler = logging.StreamHandler(sys.stdout)
    try:
        if hasattr(console_handler.stream, 'reconfigure'):
            console_handler.stream.reconfigure(encoding='utf-8')
    except:
        pass  # Use system default if reconfigure fails
    console_handler.setFormatter(formatter)
    
    # File handler with explicit UTF-8
    file_handler = logging.FileHandler('bot.log', encoding='utf-8')
    file_handler.setFormatter(formatter)
    
    # Setup root logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logging.getLogger(__name__)

logger = setup_logging()

# ==================== ENUMS ====================
class Language(Enum):
    TURKISH = "tr"
    ENGLISH = "en"
    ARABIC = "ar"
    GERMAN = "de"

class Topic(Enum):
    ADDITION_SUBTRACTION = "add"
    MULTIPLICATION_DIVISION = "mul"
    DECIMALS = "decimals"
    FRACTIONS = "fractions"
    EQUATIONS = "equations"
    POWERS = "powers"

class Difficulty(Enum):
    EASY = 1
    MEDIUM = 2
    HARD = 3

class ExamType(Enum):
    CLASSIC = "classic"
    MULTIPLE_CHOICE = "test"

class UserState(Enum):
    SELECTING_LANGUAGE = "lang"
    SELECTING_TOPIC = "topic"
    SELECTING_DIFFICULTY = "difficulty"
    SELECTING_EXAM_TYPE = "exam_type"
    IN_EXAM = "exam"
    FINISHED = "finished"

# ==================== DATA CLASSES ====================
@dataclass
class Question:
    text: str
    answer: float
    choices: Optional[List[float]] = None
    explanation: Optional[str] = None

@dataclass
class UserAnswer:
    question: str
    user_answer: float
    correct_answer: float
    is_correct: bool
    time_taken: Optional[float] = None

@dataclass
class ExamSession:
    user_id: int
    username: str
    language: Language
    topic: Topic
    difficulty: Difficulty
    exam_type: ExamType
    questions: List
    current_question: int = 0
    correct_answers: int = 0
    answers: List[UserAnswer] = None
    start_time: datetime = None
    
    def __post_init__(self):
        if self.answers is None:
            self.answers = []
        if self.start_time is None:
            self.start_time = datetime.now()

# ==================== LOCALIZATION ====================
TRANSLATIONS = {
    "welcome": {
        Language.TURKISH: " Matematik Botuna Hoş Geldiniz!\n\n Lütfen dilinizi seçin:",
        Language.ENGLISH: " Welcome to Math Bot!\n\n Please select your language:",
        Language.ARABIC: " مرحباً بك في بوت الرياضيات!\n\n الرجاء اختيار اللغة:",
        Language.GERMAN: " Willkommen beim Mathe-Bot!\n\n Bitte wählen Sie Ihre Sprache:"
    },
    
    "select_topic": {
        Language.TURKISH: " Hangi konuda çalışmak istiyorsunuz?",
        Language.ENGLISH: " Which topic would you like to practice?",
        Language.ARABIC: " أي موضوع تريد أن تتدرب عليه؟",
        Language.GERMAN: " Welches Thema möchten Sie üben?"
    },
    
    "select_difficulty": {
        Language.TURKISH: " Zorluk seviyesini seçin:",
        Language.ENGLISH: " Select difficulty level:",
        Language.ARABIC: " اختر مستوى الصعوبة:",
        Language.GERMAN: " Wählen Sie den Schwierigkeitsgrad:"
    },
    
    "select_exam_type": {
        Language.TURKISH: " Sınav tipini seçin:",
        Language.ENGLISH: " Select exam type:",
        Language.ARABIC: " اختر نوع الامتحان:",
        Language.GERMAN: " Wählen Sie den Prüfungstyp:"
    },
    
    "question_prompt": {
        Language.TURKISH: " Soru {current}/{total}:\n\n{question}\n\n Cevabınızı yazın:",
        Language.ENGLISH: " Question {current}/{total}:\n\n{question}\n\n Enter your answer:",
        Language.ARABIC: " السؤال {current}/{total}:\n\n{question}\n\n أدخل إجابتك:",
        Language.GERMAN: " Frage {current}/{total}:\n\n{question}\n\n Geben Sie Ihre Antwort ein:"
    },
    
    "multiple_choice_prompt": {
        Language.TURKISH: " Soru {current}/{total}:\n\n{question}\n\n Doğru seçeneği tıklayın:",
        Language.ENGLISH: " Question {current}/{total}:\n\n{question}\n\n Click the correct option:",
        Language.ARABIC: " السؤال {current}/{total}:\n\n{question}\n\n انقر على الخيار الصحيح:",
        Language.GERMAN: " Frage {current}/{total}:\n\n{question}\n\n Klicken Sie auf die richtige Option:"
    },
    
    "correct_answer": {
        Language.TURKISH: "  Doğru! Tebrikler!",
        Language.ENGLISH: "  Correct! Congratulations!",
        Language.ARABIC: "  صحيح! تهانينا!",
        Language.GERMAN: "  Richtig! Glückwunsch!"
    },
    
    "wrong_answer": {
        Language.TURKISH: " Yanlış. Doğru cevap: {answer}",
        Language.ENGLISH: " Wrong. Correct answer: {answer}",
        Language.ARABIC: " خطأ. الإجابة الصحيحة: {answer}",
        Language.GERMAN: " Falsch. Richtige Antwort: {answer}"
    },
    
    "exam_finished": {
        Language.TURKISH: " Sınav Tamamlandı!\n\n  Sonuçlarınız:\n  Doğru: {correct}\n Yanlış: {wrong}\n Başarı Oranı: %{percentage:.1f}\n Süre: {duration}\n\n Performans: {performance}",
        Language.ENGLISH: " Exam Completed!\n\n  Your Results:\n  Correct: {correct}\n Wrong: {wrong}\n Success Rate: {percentage:.1f}%\n Duration: {duration}\n\n Performance: {performance}",
        Language.ARABIC: " انتهى الامتحان!\n\n  نتائجك:\n  صحيح: {correct}\n خطأ: {wrong}\n معدل النجاح: {percentage:.1f}%\n المدة: {duration}\n\n الأداء: {performance}",
        Language.GERMAN: " Prüfung abgeschlossen!\n\n  Ihre Ergebnisse:\n  Richtig: {correct}\n Falsch: {wrong}\n Erfolgsquote: {percentage:.1f}%\n Dauer: {duration}\n\n Leistung: {performance}"
    },
    
    "invalid_input": {
        Language.TURKISH: " Geçersiz giriş. Lütfen bir sayı veya kesir girin (örn: 5/3, 1.25)",
        Language.ENGLISH: " Invalid input. Please enter a number or fraction (e.g., 5/3, 1.25)",
        Language.ARABIC: " إدخال غير صالح. الرجاء إدخال رقم أو كسر (مثل: 5/3, 1.25)",
        Language.GERMAN: " Ungültige Eingabe. Bitte geben Sie eine Zahl oder einen Bruch ein (z.B. 5/3, 1.25)"
    },
    
    "start_required": {
        Language.TURKISH: " Önce /start komutuyla başlayın.",
        Language.ENGLISH: " Please start with /start command first.",
        Language.ARABIC: " الرجاء البدء بأمر /start أولاً.",
        Language.GERMAN: " Bitte starten Sie zuerst mit dem /start Befehl."
    }
}

LANGUAGE_FLAGS = {
    Language.TURKISH: "TR Türkçe",
    Language.ENGLISH: "EN English", 
    Language.ARABIC: "AR العربية",
    Language.GERMAN: "DE Deutsch"
}

TOPIC_NAMES = {
    Topic.ADDITION_SUBTRACTION: {
        Language.TURKISH: "Toplama & Çıkarma",
        Language.ENGLISH: "Addition & Subtraction",
        Language.ARABIC: "جمع وطرح",
        Language.GERMAN: "Addition & Subtraktion"
    },
    Topic.MULTIPLICATION_DIVISION: {
        Language.TURKISH: " Çarpma & Bölme",
        Language.ENGLISH: " Multiplication & Division",
        Language.ARABIC: " ضرب وقسمة",
        Language.GERMAN: " Multiplikation & Division"
    },
    Topic.DECIMALS: {
        Language.TURKISH: " Ondalık Sayılar",
        Language.ENGLISH: " Decimal Numbers",
        Language.ARABIC: " الأعداد العشرية",
        Language.GERMAN: " Dezimalzahlen"
    },
    Topic.FRACTIONS: {
        Language.TURKISH: " Kesir İşlemleri",
        Language.ENGLISH: " Fractions",
        Language.ARABIC: " الكسور",
        Language.GERMAN: " Brüche"
    },
    Topic.EQUATIONS: {
        Language.TURKISH: " Denklem Çözme",
        Language.ENGLISH: " Solving Equations",
        Language.ARABIC: " حل المعادلات",
        Language.GERMAN: " Gleichungen lösen"
    },
    Topic.POWERS: {
        Language.TURKISH: " Üslü Sayılar",
        Language.ENGLISH: " Powers & Exponents",
        Language.ARABIC: " الأسس",
        Language.GERMAN: " Potenzen"
    }
}

DIFFICULTY_NAMES = {
    Difficulty.EASY: {
        Language.TURKISH: "1 Kolay",
        Language.ENGLISH: "1 Easy",
        Language.ARABIC: "1 سهل",
        Language.GERMAN: "1 Leicht"
    },
    Difficulty.MEDIUM: {
        Language.TURKISH: "2 Orta",
        Language.ENGLISH: "2 Medium",
        Language.ARABIC: "2 متوسط",
        Language.GERMAN: "2 Mittel"
    },
    Difficulty.HARD: {
        Language.TURKISH: "3 Zor",
        Language.ENGLISH: "3 Hard",
        Language.ARABIC: "3 صعب",
        Language.GERMAN: "3 Schwer"
    }
}

EXAM_TYPE_NAMES = {
    ExamType.CLASSIC: {
        Language.TURKISH: " Klasik (Yazılı Cevap)",
        Language.ENGLISH: " Classic (Written Answer)",
        Language.ARABIC: " كلاسيكي (إجابة مكتوبة)",
        Language.GERMAN: " Klassisch (Schriftliche Antwort)"
    },
    ExamType.MULTIPLE_CHOICE: {
        Language.TURKISH: " Test (Çoktan Seçmeli)",
        Language.ENGLISH: " Multiple Choice",
        Language.ARABIC: " اختيار متعدد",
        Language.GERMAN: " Multiple Choice"
    }
}

# ==================== GLOBAL VARIABLES ====================
user_sessions: Dict[int, ExamSession] = {}

# ==================== UTILITY FUNCTIONS ====================
def get_text(key: str, lang: Language, **kwargs) -> str:
    """Dil çevirisi ve string formatlama"""
    text = TRANSLATIONS.get(key, {}).get(lang, f"Missing translation: {key}")
    return text.format(**kwargs) if kwargs else text

def parse_number(text: str) -> Optional[float]:
    """Kullanıcı girişini sayıya çevirir (kesir desteği ile)"""
    try:
        text = text.strip().replace(",", ".")
        if "/" in text:
            return float(Fraction(text))
        return float(text)
    except (ValueError, ZeroDivisionError):
        return None

def is_correct_answer(user_answer: float, correct_answer: float) -> bool:
    """Cevap doğruluğunu kontrol eder"""
    return abs(user_answer - correct_answer) < TOLERANCE

def format_number(num: float) -> str:
    """Sayıyı düzgün formatta gösterir"""
    if num == int(num):
        return str(int(num))
    return f"{num:.3f}".rstrip('0').rstrip('.')

def create_directories():
    """Gerekli klasörleri oluşturur"""
    os.makedirs(LOGS_DIR, exist_ok=True)
    os.makedirs(STATS_DIR, exist_ok=True)

def get_performance_level(percentage: float, lang: Language) -> str:
    """Başarı oranına göre performans seviyesi"""
    performance_levels = {
        Language.TURKISH: {
            90: "Mükemmel! ",
            75: "Çok İyi! ",
            60: "İyi ",
            40: "Orta ",
            0: "Geliştirilmeli "
        },
        Language.ENGLISH: {
            90: "Excellent! ",
            75: "Very Good! ", 
            60: "Good ",
            40: "Average ",
            0: "Needs Improvement "
        },
        Language.ARABIC: {
            90: "ممتاز! ",
            75: "جيد جداً! ",
            60: "جيد ", 
            40: "متوسط ",
            0: "يحتاج تحسين "
        },
        Language.GERMAN: {
            90: "Ausgezeichnet! ",
            75: "Sehr gut! ",
            60: "Gut ",
            40: "Durchschnittlich ", 
            0: "Verbesserungsbedarf "
        }
    }
    
    levels = performance_levels[lang]
    for threshold in sorted(levels.keys(), reverse=True):
        if percentage >= threshold:
            return levels[threshold]
    return levels[0]

def format_duration(start_time: datetime) -> str:
    """Süreyi formatlar"""
    duration = datetime.now() - start_time
    minutes = int(duration.total_seconds() // 60)
    seconds = int(duration.total_seconds() % 60)
    return f"{minutes}:{seconds:02d}"

# ==================== KEYBOARD GENERATORS ====================
def create_language_keyboard() -> InlineKeyboardMarkup:
    """Dil seçim klavyesi"""
    keyboard = []
    for lang in Language:
        keyboard.append([InlineKeyboardButton(
            LANGUAGE_FLAGS[lang], 
            callback_data=f"lang_{lang.value}"
        )])
    return InlineKeyboardMarkup(keyboard)

def create_topic_keyboard(lang: Language) -> InlineKeyboardMarkup:
    """Konu seçim klavyesi"""
    keyboard = []
    for topic in Topic:
        keyboard.append([InlineKeyboardButton(
            TOPIC_NAMES[topic][lang],
            callback_data=f"topic_{topic.value}"
        )])
    return InlineKeyboardMarkup(keyboard)

def create_difficulty_keyboard(lang: Language) -> InlineKeyboardMarkup:
    """Zorluk seçim klavyesi"""
    keyboard = []
    for difficulty in Difficulty:
        keyboard.append([InlineKeyboardButton(
            DIFFICULTY_NAMES[difficulty][lang],
            callback_data=f"difficulty_{difficulty.value}"
        )])
    return InlineKeyboardMarkup(keyboard)

def create_exam_type_keyboard(lang: Language) -> InlineKeyboardMarkup:
    """Sınav tipi seçim klavyesi"""
    keyboard = []
    for exam_type in ExamType:
        keyboard.append([InlineKeyboardButton(
            EXAM_TYPE_NAMES[exam_type][lang],
            callback_data=f"exam_type_{exam_type.value}"
        )])
    return InlineKeyboardMarkup(keyboard)

"""def create_choice_keyboard(choices: List[float]) -> InlineKeyboardMarkup:
    keyboard = []
    for i, choice in enumerate(choices):
        keyboard.append([InlineKeyboardButton(
            format_number(choice),
            callback_data=f"choice_{i}"
        )])
    return InlineKeyboardMarkup(keyboard)"""

# ==================== QUESTION GENERATORS ====================
class QuestionGenerator:
    """Soru üretici sınıfı"""
    
    @staticmethod
    def generate_addition_subtraction(difficulty: Difficulty) -> List:
        """Toplama çıkarma soruları"""
        questions = []
        for _ in range(DEFAULT_QUESTION_COUNT):
            if difficulty == Difficulty.EASY:
                nums = [random.randint(1, 20) for _ in range(3)]
                operations = [random.choice(['+', '-']) for _ in range(2)]
            elif difficulty == Difficulty.MEDIUM:
                nums = [random.randint(-50, 100) for _ in range(4)]
                operations = [random.choice(['+', '-']) for _ in range(3)]
            else:  # HARD
                nums = [random.randint(-100, 200) for _ in range(5)]
                operations = [random.choice(['+', '-']) for _ in range(4)]
            
            question_text = str(nums[0])
            result = nums[0]
            
            for i, op in enumerate(operations):
                question_text += f" {op} {nums[i+1]}"
                if op == '+':
                    result += nums[i+1]
                else:
                    result -= nums[i+1]
            
            questions.append(Question(
                text=question_text,
                answer=float(result)
            ))
        
        return questions
    
    @staticmethod
    def generate_multiplication_division(difficulty: Difficulty) -> List:
        """Çarpma bölme soruları"""
        questions = []
        for _ in range(DEFAULT_QUESTION_COUNT):
            if difficulty == Difficulty.EASY:
                a, b = random.randint(2, 12), random.randint(2, 12)
                question_text = f"{a} × {b}"
                answer = a * b
            elif difficulty == Difficulty.MEDIUM:
                a, b, c = random.randint(2, 20), random.randint(2, 10), random.randint(2, 5)
                question_text = f"({a} × {b}) ÷ {c}"
                answer = (a * b) / c
            else:  # HARD
                nums = [random.randint(2, 15) for _ in range(4)]
                operations = ['×', '÷', '×']
                question_text = str(nums[0])
                result = float(nums[0])
                
                for i, op in enumerate(operations):
                    question_text += f" {op} {nums[i+1]}"
                    if op == '×':
                        result *= nums[i+1]
                    else:
                        result /= nums[i+1]
                answer = result
            
            questions.append(Question(
                text=question_text,
                answer=round(answer, 3)
            ))
        
        return questions
    
    @staticmethod
    def generate_decimals(difficulty: Difficulty) -> List:
        """Ondalık sayı soruları"""
        questions = []
        for _ in range(DEFAULT_QUESTION_COUNT):
            if difficulty == Difficulty.EASY:
                a = round(random.uniform(0, 10), 1)
                b = round(random.uniform(0, 10), 1)
                question_text = f"{a} + {b}"
                answer = a + b
            elif difficulty == Difficulty.MEDIUM:
                a = round(random.uniform(-20, 20), 2)
                b = round(random.uniform(-20, 20), 2)
                c = round(random.uniform(-20, 20), 2)
                question_text = f"{a} + {b} - {c}"
                answer = a + b - c
            else:  # HARD
                nums = [round(random.uniform(-50, 50), 2) for _ in range(4)]
                operations = [random.choice(['+', '-']) for _ in range(3)]
                question_text = str(nums[0])
                result = nums[0]
                
                for i, op in enumerate(operations):
                    question_text += f" {op} {nums[i+1]}"
                    if op == '+':
                        result += nums[i+1]
                    else:
                        result -= nums[i+1]
                answer = result
            
            questions.append(Question(
                text=question_text,
                answer=round(answer, 3)
            ))
        
        return questions
    
    @staticmethod
    def generate_fractions(difficulty: Difficulty) -> List:
        """Kesir soruları"""
        questions = []
        for _ in range(DEFAULT_QUESTION_COUNT):
            if difficulty == Difficulty.EASY:
                a, b = random.randint(1, 8), random.randint(2, 8)
                c, d = random.randint(1, 8), random.randint(2, 8)
                question_text = f"{a}/{b} + {c}/{d}"
                answer = float(Fraction(a, b) + Fraction(c, d))
            elif difficulty == Difficulty.MEDIUM:
                a, b = random.randint(1, 12), random.randint(2, 12)
                c, d = random.randint(1, 12), random.randint(2, 12)
                question_text = f"{a}/{b} - {c}/{d}"
                answer = float(Fraction(a, b) - Fraction(c, d))
            else:  # HARD
                a, b = random.randint(1, 15), random.randint(2, 15)
                c, d = random.randint(1, 15), random.randint(2, 15)
                e, f = random.randint(1, 15), random.randint(2, 15)
                question_text = f"{a}/{b} + {c}/{d} × {e}/{f}"
                answer = float(Fraction(a, b) + Fraction(c, d) * Fraction(e, f))
            
            questions.append(Question(
                text=question_text,
                answer=round(answer, 4)
            ))
        
        return questions
    
    @staticmethod
    def generate_equations(difficulty: Difficulty) -> List:
        """Denklem soruları"""
        questions = []
        for _ in range(DEFAULT_QUESTION_COUNT):
            if difficulty == Difficulty.EASY:
                a = random.randint(2, 10)
                b = random.randint(-20, 20)
                c = random.randint(-50, 50)
                question_text = f"{a}x + {b} = {c}"
                answer = (c - b) / a
            elif difficulty == Difficulty.MEDIUM:
                while True:
                    a = random.randint(1, 8)
                    b = random.randint(-15, 15)
                    c = random.randint(2, 8)
                    d = random.randint(1, 5)
                    e = random.randint(-20, 20)
                    denom = c * d - a
                    if abs(denom) > 0.1:
                        break
                question_text = f"({a}x + {b})/{c} = {d}x + {e}"
                answer = (b - c * e) / denom
            else:  # HARD
                while True:
                    a = random.randint(1, 6)
                    b = random.randint(-10, 10)
                    c = random.randint(2, 6)
                    d = random.randint(1, 6)
                    e = random.randint(-15, 15)
                    f = random.randint(2, 6)
                    denom = c * d - a * f
                    if abs(denom) > 0.1:
                        break
                question_text = f"({a}x + {b})/{c} = ({d}x + {e})/{f}"
                answer = (b * f - c * e) / denom
            
            questions.append(Question(
                text=question_text + " → x = ?",
                answer=round(answer, 3)
            ))
        
        return questions
    
    @staticmethod
    def generate_powers(difficulty: Difficulty) -> List:
        """Üslü sayı soruları"""
        questions = []
        for _ in range(DEFAULT_QUESTION_COUNT):
            if difficulty == Difficulty.EASY:
                base = random.randint(2, 8)
                exp = random.randint(2, 4)
                question_text = f"{base}^{exp}"
                answer = base ** exp
            elif difficulty == Difficulty.MEDIUM:
                base1 = random.randint(2, 6)
                exp1 = random.randint(2, 3)
                base2 = random.randint(2, 6)
                exp2 = random.randint(2, 3)
                question_text = f"{base1}^{exp1} × {base2}^{exp2}"
                answer = (base1 ** exp1) * (base2 ** exp2)
            else:  # HARD
                base = random.randint(2, 8)
                exp1 = random.randint(2, 4)
                exp2 = random.randint(2, 3)
                question_text = f"({base}^{exp1})^{exp2}"
                answer = base ** (exp1 * exp2)
            
            questions.append(Question(
                text=question_text,
                answer=float(answer)
            ))
        
        return questions
    
    @staticmethod
    def generate_choices(correct_answer: float, question_type: Topic) -> List[float]:
        """Çoktan seçmeli seçenekler üretir"""
        choices = [correct_answer]
        
        # Konu tipine göre yanlış seçenekler
        if question_type in [Topic.ADDITION_SUBTRACTION, Topic.MULTIPLICATION_DIVISION ]:
            deltas = [-3, -2, -1, 1, 2, 3, 5, -5]
        elif question_type in [Topic.DECIMALS]:
            deltas = [-0.5, -0.25, -0.1, 0.1, 0.25, 0.5, 1.0, -1.0]
        else:  # EQUATIONS, POWERS
            deltas = [-2, -1, 1, 2, 0.5, -0.5]
        
        while len(choices) < 4:
            delta = random.choice(deltas)

            if question_type in [Topic.ADDITION_SUBTRACTION, Topic.MULTIPLICATION_DIVISION, Topic.DECIMALS]:
                fake_answer = correct_answer + delta 
            else:
                if random.choice([True, False]):
                    fake_answer = correct_answer + delta
                else:
                    fake_answer = correct_answer * delta

            if fake_answer not in choices :
                choices.append(fake_answer)
        
        random.shuffle(choices)
        return choices

def generate_questions(topic: Topic, difficulty: Difficulty, exam_type: ExamType) -> List:
    """Ana soru üretici fonksiyonu"""
    generator = QuestionGenerator()
    
    # Konuya göre soru üret
    if topic == Topic.ADDITION_SUBTRACTION:
        questions = generator.generate_addition_subtraction(difficulty)
    elif topic == Topic.MULTIPLICATION_DIVISION:
        questions = generator.generate_multiplication_division(difficulty)
    elif topic == Topic.DECIMALS:
        questions = generator.generate_decimals(difficulty)
    elif topic == Topic.FRACTIONS:
        questions = generator.generate_fractions(difficulty)
    elif topic == Topic.EQUATIONS:
        questions = generator.generate_equations(difficulty)
    elif topic == Topic.POWERS:
        questions = generator.generate_powers(difficulty)
    else:
        questions = []
    
    # Test tipindeyse seçenekler ekle
    if exam_type == ExamType.MULTIPLE_CHOICE:
        for question in questions:
            question.choices = generator.generate_choices(question.answer, topic)
    
    return questions

# ==================== LOGGING & ANALYTICS ====================
def save_exam_log(session: ExamSession):
    """Sınav sonuçlarını kaydet"""
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        user_name = session.username.replace(" ", "_") if session.username else f"user_{session.user_id}"
        filename = f"{timestamp}_{user_name}_{session.topic.value}_{session.difficulty.value}.json"
        filepath = os.path.join(LOGS_DIR, filename)
        
        # Sınav verilerini hazırla
        exam_data = {
            "user_id": session.user_id,
            "username": session.username,
            "timestamp": timestamp,
            "language": session.language.value,
            "topic": session.topic.value,
            "difficulty": session.difficulty.value,
            "exam_type": session.exam_type.value,
            "total_questions": len(session.questions),
            "correct_answers": session.correct_answers,
            "success_rate": (session.correct_answers / len(session.questions)) * 100,
            "duration_seconds": (datetime.now() - session.start_time).total_seconds(),
            "answers": [asdict(answer) for answer in session.answers]
        }
        
        # JSON olarak kaydet
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(exam_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Exam log saved: {filepath}")
        
    except Exception as e:
        logger.error(f"Error saving exam log: {e}")

def update_user_statistics(session: ExamSession):
    """Kullanıcı istatistiklerini güncelle"""
    try:
        stats_file = os.path.join(STATS_DIR, f"user_{session.user_id}_stats.json")
        
        # Mevcut istatistikleri yükle
        if os.path.exists(stats_file):
            with open(stats_file, 'r', encoding='utf-8') as f:
                stats = json.load(f)
        else:
            stats = {
                "user_id": session.user_id,
                "username": session.username,
                "total_exams": 0,
                "total_questions": 0,
                "total_correct": 0,
                "topics": {},
                "difficulties": {},
                "exam_types": {},
                "first_exam": None,
                "last_exam": None
            }
        
        # İstatistikleri güncelle
        now = datetime.now().isoformat()
        stats["username"] = session.username
        stats["total_exams"] += 1
        stats["total_questions"] += len(session.questions)
        stats["total_correct"] += session.correct_answers
        stats["last_exam"] = now
        
        if not stats["first_exam"]:
            stats["first_exam"] = now
        
        # Konu istatistikleri
        topic_key = session.topic.value
        if topic_key not in stats["topics"]:
            stats["topics"][topic_key] = {"exams": 0, "questions": 0, "correct": 0}
        stats["topics"][topic_key]["exams"] += 1
        stats["topics"][topic_key]["questions"] += len(session.questions)
        stats["topics"][topic_key]["correct"] += session.correct_answers
        
        # Zorluk istatistikleri
        diff_key = str(session.difficulty.value)
        if diff_key not in stats["difficulties"]:
            stats["difficulties"][diff_key] = {"exams": 0, "questions": 0, "correct": 0}
        stats["difficulties"][diff_key]["exams"] += 1
        stats["difficulties"][diff_key]["questions"] += len(session.questions)
        stats["difficulties"][diff_key]["correct"] += session.correct_answers
        
        # Sınav tipi istatistikleri
        exam_type_key = session.exam_type.value
        if exam_type_key not in stats["exam_types"]:
            stats["exam_types"][exam_type_key] = {"exams": 0, "questions": 0, "correct": 0}
        stats["exam_types"][exam_type_key]["exams"] += 1
        stats["exam_types"][exam_type_key]["questions"] += len(session.questions)
        stats["exam_types"][exam_type_key]["correct"] += session.correct_answers
        
        # İstatistikleri kaydet
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        
        logger.info(f"User statistics updated: {stats_file}")
        
    except Exception as e:
        logger.error(f"Error updating user statistics: {e}")

# ==================== BOT HANDLERS ====================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start komutu handler'ı"""
    user_id = update.effective_user.id
    
    # Önceki session'ı temizle
    if user_id in user_sessions:
        del user_sessions[user_id]
    
    await update.message.reply_text(
        get_text("welcome", Language.ENGLISH),
        reply_markup=create_language_keyboard()
    )
    
    logger.info(f"User {user_id} started the bot")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inline button handler'ı"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    username = query.from_user.full_name or f"User_{user_id}"
    data = query.data
    
    logger.info(f"Button pressed by user {user_id}: {data}")
    
    try:
        # Dil seçimi
        if data.startswith("lang_"):
            lang_code = data.split("_")[1]
            try:
                language = Language(lang_code)
            except ValueError:
                logger.error(f"Invalid lang_code: {lang_code} from data: {data}")
                await query.edit_message_text("Geçersiz dil kodu. Lütfen /start ile başlayın.")
                return
            
            # Yeni session başlat
            user_sessions[user_id] = ExamSession(
                user_id=user_id,
                username=username,
                language=language,
                topic=None,
                difficulty=None,
                exam_type=None,
                questions=[]
            )
            
            await query.edit_message_text(
                get_text("select_topic", language),
                reply_markup=create_topic_keyboard(language)
            )
        
        # Konu seçimi
        elif data.startswith("topic_"):
            if user_id not in user_sessions:
                await query.edit_message_text(get_text("start_required", Language.TURKISH))
                return
            
            topic_code = data.split("_")[1]
            try:
                topic = Topic(topic_code)
            except ValueError:
                logger.error(f"Invalid topic_code: {topic_code} from data: {data}")
                await query.edit_message_text("Geçersiz konu kodu. Lütfen /start ile başlayın.")
                return
            
            session = user_sessions[user_id]
            session.topic = topic
            
            await query.edit_message_text(
                get_text("select_difficulty", session.language),
                reply_markup=create_difficulty_keyboard(session.language)
            )
        
        # Zorluk seçimi
        elif data.startswith("difficulty_"):
            if user_id not in user_sessions:
                await query.edit_message_text(get_text("start_required", Language.TURKISH))
                return
            
            try:
                difficulty_value = int(data.split("_")[1])
                difficulty = Difficulty(difficulty_value)
            except (ValueError, IndexError):
                logger.error(f"Invalid difficulty data: {data}")
                await query.edit_message_text("Geçersiz zorluk seviyesi. Lütfen /start ile başlayın.")
                return
            
            session = user_sessions[user_id]
            session.difficulty = difficulty
            
            await query.edit_message_text(
                get_text("select_exam_type", session.language),
                reply_markup=create_exam_type_keyboard(session.language)
            )
        
        # Sınav tipi seçimi
        elif data.startswith("exam_type_"):
            if user_id not in user_sessions:
                await query.edit_message_text(get_text("start_required", Language.TURKISH))
                return
            
            exam_type_code = data.split("_", 2)[2] if "_" in data.split("_", 1)[1] else data.split("_")[1]
            try:
                exam_type = ExamType(exam_type_code)
            except ValueError:
                logger.error(f"Invalid exam_type_code: {exam_type_code} from data: {data}")
                await query.edit_message_text("Geçersiz sınav tipi. Lütfen /start ile başlayın.")
                return
            
            session = user_sessions[user_id]
            session.exam_type = exam_type
            
            # Soruları üret
            session.questions = generate_questions(session.topic, session.difficulty, session.exam_type)
            session.start_time = datetime.now()
            
            # İlk soruyu gönder
            await send_current_question(query, session)
        
        # Çoktan seçmeli cevap
        elif data.startswith("choice_"):
            if user_id not in user_sessions:
                await query.edit_message_text(get_text("start_required", Language.TURKISH))
                return
            
            try:
                choice_index = int(data.split("_")[1])
            except (ValueError, IndexError):
                logger.error(f"Invalid choice data: {data}")
                await query.edit_message_text("Geçersiz seçim. Lütfen tekrar deneyin.")
                return
            
            session = user_sessions[user_id]
            
            # Session durumunu kontrol et
            if (session.current_question >= len(session.questions) or 
                not session.questions or 
                not session.questions[session.current_question].choices or 
                choice_index >= len(session.questions[session.current_question].choices)):
                logger.error(f"Invalid session state or choice_index: {choice_index}")
                await query.edit_message_text("Sınav durumu geçersiz. Lütfen /start ile başlayın.")
                return
            
            current_question = session.questions[session.current_question]
            user_answer = current_question.choices[choice_index]
            await process_answer(query, session, user_answer)
    
    except Exception as e:
        logger.error(f"Error in button_handler: {e}")
        await query.edit_message_text("Bir hata oluştu. Lütfen /start ile başlayın.")

async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Metin mesajları handler'ı"""
    user_id = update.effective_user.id
    
    if user_id not in user_sessions:
        await update.message.reply_text(get_text("start_required", Language.TURKISH))
        return
    
    session = user_sessions[user_id]
    
    # Sadece klasik sınavda metin cevap kabul et
    if session.exam_type != ExamType.CLASSIC:
        return
    
    # Sınav devam ediyorsa
    if session.current_question < len(session.questions):
        user_input = update.message.text.strip()
        user_answer = parse_number(user_input)
        
        if user_answer is None:
            await update.message.reply_text(
                get_text("invalid_input", session.language)
            )
            return
        
        await process_answer_message(update, session, user_answer)

async def send_current_question(query_or_update, session: ExamSession):
    """Mevcut soruyu gönderir"""
    current_q = session.current_question
    question = session.questions[current_q]
    
    if session.exam_type == ExamType.MULTIPLE_CHOICE:
        message = get_text("multiple_choice_prompt", session.language,
                          current=current_q + 1,
                          total=len(session.questions),
                          question=question.text)
        markup = create_choice_keyboard(question.choices ,question)
    else:
        message = get_text("question_prompt", session.language,
                          current=current_q + 1,
                          total=len(session.questions),
                          question=question.text)
        markup = None
    
    if hasattr(query_or_update, 'edit_message_text'):
        await query_or_update.edit_message_text(message, reply_markup=markup)
    else:
        await query_or_update.message.reply_text(message, reply_markup=markup)

async def process_answer(query, session: ExamSession, user_answer: float):
    """Cevabı işler (callback query için)"""
    current_question = session.questions[session.current_question]
    is_correct = is_correct_answer(user_answer, current_question.answer)
    
    # Cevabı kaydet
    session.answers.append(UserAnswer(
        question=current_question.text,
        user_answer=user_answer,
        correct_answer=current_question.answer,
        is_correct=is_correct
    ))
    
    if is_correct:
        session.correct_answers += 1
        response = get_text("correct_answer", session.language)
    else:
        response = get_text("wrong_answer", session.language, 
                           answer=format_number(current_question.answer))
    
    await query.edit_message_text(response)
    
    # Sonraki soru veya bitir
    session.current_question += 1
    if session.current_question < len(session.questions):
        await send_current_question(query, session)
    else:
        await finish_exam(query, session)

async def process_answer_message(update, session: ExamSession, user_answer: float):
    """Cevabı işler (metin mesajı için)"""
    current_question = session.questions[session.current_question]
    is_correct = is_correct_answer(user_answer, current_question.answer)
    
    # Cevabı kaydet
    session.answers.append(UserAnswer(
        question=current_question.text,
        user_answer=user_answer,
        correct_answer=current_question.answer,
        is_correct=is_correct
    ))
    
    if is_correct:
        session.correct_answers += 1
        response = get_text("correct_answer", session.language)
    else:
        response = get_text("wrong_answer", session.language, 
                           answer=format_number(current_question.answer))
    
    await update.message.reply_text(response)
    
    # Sonraki soru veya bitir
    session.current_question += 1
    if session.current_question < len(session.questions):
        await send_current_question(update, session)
    else:
        await finish_exam_message(update, session)

async def finish_exam(query, session: ExamSession):
    """Sınavı bitirir (callback query için)"""
    total = len(session.questions)
    correct = session.correct_answers
    percentage = (correct / total) * 100
    duration = format_duration(session.start_time)
    performance = get_performance_level(percentage, session.language)
    
    result_message = get_text("exam_finished", session.language,
                             correct=correct,
                             wrong=total - correct,
                             percentage=percentage,
                             duration=duration,
                             performance=performance)
    
    await query.message.reply_text(result_message)
    
    # Logs ve istatistikleri kaydet
    save_exam_log(session)
    update_user_statistics(session)
    
    # Session'ı temizle
    del user_sessions[session.user_id]

async def finish_exam_message(update, session: ExamSession):
    """Sınavı bitirir (metin mesajı için)"""
    total = len(session.questions)
    correct = session.correct_answers
    percentage = (correct / total) * 100
    duration = format_duration(session.start_time)
    performance = get_performance_level(percentage, session.language)
    
    result_message = get_text("exam_finished", session.language,
                             correct=correct,
                             wrong=total - correct,
                             percentage=percentage,
                             duration=duration,
                             performance=performance)
    
    await update.message.reply_text(result_message)
    
    # Logs ve istatistikleri kaydet
    save_exam_log(session)
    update_user_statistics(session)
    
    # Session'ı temizle
    del user_sessions[session.user_id]


def format_fraction(num: float) -> str:
    """Sayıyı mümkünse kesir olarak gösterir"""
    # Tam sayı kontrolü
    if num == int(num):
        return str(int(num))
    
    # Kesir olarak dönüştürme denemesi
    try:
        frac = Fraction(num).limit_denominator(1000)
        # Eğer kesir basitse (payda makul büyüklükteyse)
        if frac.denominator <= 100:
            return f"{frac.numerator}/{frac.denominator}"
    except:
        pass
    
    # Kesir olarak gösterilemeyen veya karmaşık kesirler için ondalık gösterim
    return f"{num:.3f}".rstrip('0').rstrip('.')

def create_choice_keyboard(choices: List[float] , question) -> InlineKeyboardMarkup:
    """Çoktan seçmeli cevap klavyesi"""
    keyboard = []
    for i, choice in enumerate(choices):
        keyboard.append([InlineKeyboardButton(
            format_fraction(choice),  # format_number yerine format_fraction kullanıyoruz
            callback_data=f"choice_{i}"
        )])
    return InlineKeyboardMarkup(keyboard)


# ==================== MAIN APPLICATION ====================
def main():
    """Ana uygulama"""
    # Gerekli klasörleri oluştur
    create_directories()
    
    # Bot'u başlat
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Handler'ları ekle
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    
    logger.info("Profesyonel Matematik Botu başlatılıyor...")
    logger.info("Desteklenen diller: Türkçe, İngilizce, Arapça, Almanca")
    logger.info("Desteklenen konular: 6 farklı matematik konusu")
    logger.info("Zorluk seviyeleri: Kolay, Orta, Zor")
    logger.info("Sınav tipleri: Klasik, Çoktan Seçmeli")
    
    # Bot'u çalıştır
    application.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
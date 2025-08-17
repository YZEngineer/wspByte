# -*- coding: utf-8 -*-
import os
import random
from fractions import Fraction
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "8316309505:AAGInn4rdeeAUkPSZdIYuPuUnrBKfHiuvM8"
USER_STATE = {}

# ------------------ Diller, Konular, Seviyeler ------------------
LANGS = {
    "tr": "🇹🇷 Türkçe",
    "en": "🇬🇧 English",
    "ar": "🇸🇦 العربية",
    "de": "🇩🇪 Deutsch"
}

# Konular
TOPICS = {
    "add_sub": {"tr": "➕➖ Toplama & Çıkarma", "en": "➕➖ Addition & Subtraction", "ar": "➕➖ جمع وطرح", "de": "➕➖ Addition & Subtraktion"},
    "mul_div": {"tr": "✖️➗ Çarpma & Bölme", "en": "✖️➗ Multiplication & Division", "ar": "✖️➗ ضرب وقسمة", "de": "✖️➗ Multiplikation & Division"},
    "fractions": {"tr": "📐 Kesir İşlemleri", "en": "📐 Fractions", "ar": "📐 الكسور", "de": "📐 Bruchrechnen"},
    "decimals": {"tr": "🔢 Ondalık Sayılar", "en": "🔢 Decimals", "ar": "🔢 الأعداد العشرية", "de": "🔢 Dezimalzahlen"},
    "powers": {"tr": "💥 Üslü Sayılar", "en": "💥 Powers", "ar": "💥 الأسس", "de": "💥 Potenzen"},
    "equations": {"tr": "❓ Denklem Çözme", "en": "❓ Equations", "ar": "❓ المعادلات", "de": "❓ Gleichungen"}
}

# Zorluklar
LEVELS = {
    1: {"tr": "1️⃣ Kolay", "en": "1️⃣ Easy", "ar": "1️⃣ سهل", "de": "1️⃣ Leicht"},
    2: {"tr": "2️⃣ Orta", "en": "2️⃣ Medium", "ar": "2️⃣ متوسط", "de": "2️⃣ Mittel"},
    3: {"tr": "3️⃣ Zor", "en": "3️⃣ Hard", "ar": "3️⃣ صعب", "de": "3️⃣ Schwer"}
}


MESSAGES = {
    "select_lang": {
        "tr": "🌍 Dil seçiniz:",
        "en": "🌍 Please select a language:",
        "ar": "🌍 الرجاء اختيار اللغة:",
        "de": "🌍 Bitte wählen Sie eine Sprache:"
    },
    "select_topic": {
        "tr": "📚 Konu seçiniz:",
        "en": "📚 Select a topic:",
        "ar": "📚 اختر الموضوع:",
        "de": "📚 Wählen Sie ein Thema:"
    },
    "select_level": {
        "tr": "⚡ Zorluk seçiniz:",
        "en": "⚡ Select difficulty level:",
        "ar": "⚡ اختر مستوى الصعوبة:",
        "de": "⚡ Wählen Sie den Schwierigkeitsgrad:"
    },
    "answer_prompt": {
        "tr": "Cevabınızı yazınız:",
        "en": "Enter your answer:",
        "ar": "أدخل إجابتك:",
        "de": "Geben Sie Ihre Antwort ein:"
    },
    "start_first": {
        "tr": "❗ Önce /start ile başlayın.",
        "en": "❗ Please start with /start first.",
        "ar": "❗ الرجاء بدء البوت بالأمر /start.",
        "de": "❗ Bitte starten Sie zuerst mit /start."
    },
    "invalid_number": {
        "tr": "⚠️ Lütfen geçerli bir sayı veya kesir girin (örn: 5/3 veya 1.666).",
        "en": "⚠️ Please enter a valid number or fraction (e.g., 5/3 or 1.666).",
        "ar": "⚠️ الرجاء إدخال رقم صحيح أو كسر (مثال: 5/3 أو 1.666).",
        "de": "⚠️ Bitte geben Sie eine gültige Zahl oder einen Bruch ein (z.B. 5/3 oder 1.666)."
    },
    "correct": {
        "tr": "✅ Doğru!",
        "en": "✅ Correct!",
        "ar": "✅ صحيح!",
        "de": "✅ Richtig!"
    },
    "wrong": {
        "tr": "❌ Yanlış. Doğru cevap: {answer}",
        "en": "❌ Wrong. Correct answer: {answer}",
        "ar": "❌ خطأ. الإجابة الصحيحة: {answer}",
        "de": "❌ Falsch. Richtige Antwort: {answer}"
    },
    "test_finished": {
        "tr": "🎉 Test bitti!\nSonuç: {correct}/{total} doğru",
        "en": "🎉 Test finished!\nResult: {correct}/{total} correct",
        "ar": "🎉 انتهى الاختبار!\nالنتيجة: {correct}/{total} صحيحة",
        "de": "🎉 Test beendet!\nErgebnis: {correct}/{total} richtig"
    }
}


# ------------------ Klavyeler ------------------
def make_lang_keyboard():
    keyboard=[[InlineKeyboardButton(v,callback_data=f"lang_{k}")] for k,v in LANGS.items()]
    return InlineKeyboardMarkup(keyboard)

def make_topic_keyboard(lang):
    keyboard=[[InlineKeyboardButton(v[lang],callback_data=f"topic_{k}")] for k,v in TOPICS.items()]
    return InlineKeyboardMarkup(keyboard)

def make_level_keyboard(lang):
    keyboard=[[InlineKeyboardButton(v[lang],callback_data=f"level_{k}")] for k,v in LEVELS.items()]
    return InlineKeyboardMarkup(keyboard)

# ------------------ Answer Parser ------------------
def parse_answer(user_text):
    try:
        user_text = user_text.replace(",",".")
        if "/" in user_text:
            return float(Fraction(user_text))
        return float(user_text)
    except:
        return None

# ------------------ Handlers ------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(MESSAGES["select_lang"]["en"], reply_markup=make_lang_keyboard())

async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query=update.callback_query
    user_id=query.from_user.id
    data=query.data

    if data.startswith("lang_"):
        lang=data.split("_")[1]
        USER_STATE[user_id]={"lang":lang}
        await query.edit_message_text(MESSAGES["select_topic"][lang], reply_markup=make_topic_keyboard(lang))

    elif data.startswith("topic_"):
        topic=data.split("_")[1]
        USER_STATE[user_id]["topic"]=topic
        lang=USER_STATE[user_id]["lang"]
        await query.edit_message_text(MESSAGES["select_level"][lang], reply_markup=make_level_keyboard(lang))

    elif data.startswith("level_"):
        level=int(data.split("_")[1])
        USER_STATE[user_id]["level"]=level
        topic=USER_STATE[user_id]["topic"]
        lang=USER_STATE[user_id]["lang"]

        questions=generate_question(topic,level)
        USER_STATE[user_id]["questions"]=questions
        USER_STATE[user_id]["current"]=0
        USER_STATE[user_id]["correct"]=0
        USER_STATE[user_id]["answers"]=[]

        first_q=list(questions.keys())[0]
        await query.edit_message_text(f"📝 Soru 1:\n{first_q}\n\n{MESSAGES['answer_prompt'][lang]}")

    await query.answer()

async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id=update.message.from_user.id
    if user_id not in USER_STATE or "questions" not in USER_STATE[user_id]:
        await update.message.reply_text(MESSAGES["start_first"]["tr"])
        return

    state=USER_STATE[user_id]
    questions=state["questions"]
    q_keys=list(questions.keys())
    idx=state["current"]
    correct_answer=questions[q_keys[idx]]
    lang=state["lang"]

    user_ans=parse_answer(update.message.text.strip())
    if user_ans is None:
        await update.message.reply_text(MESSAGES["invalid_number"][lang])
        return

    is_correct=abs(round(user_ans,3)-round(correct_answer,3))<1e-3
    if is_correct:
        await update.message.reply_text(MESSAGES["correct"][lang])
        state["correct"]+=1
    else:
        await update.message.reply_text(MESSAGES["wrong"][lang].format(answer=round(correct_answer,3)))

    # Cevabı kaydet
    state["answers"].append({
        "question":q_keys[idx],
        "user_answer":user_ans,
        "correct_answer":correct_answer,
        "is_correct":is_correct
    })

    state["current"]+=1

    if state["current"]<len(q_keys):
        next_q=q_keys[state["current"]]
        await update.message.reply_text(f"📝 Soru {state['current']+1}:\n{next_q}\n\n{MESSAGES['answer_prompt'][lang]}")
    else:
        total=len(q_keys)
        correct=state["correct"]
        await update.message.reply_text(MESSAGES["test_finished"][lang].format(correct=correct,total=total))

        # logs klasörünü oluştur
        os.makedirs("logs", exist_ok=True)
        user_name=update.message.from_user.full_name.replace(" ","_")
        timestamp=datetime.now().strftime("%Y-%m-%d_%H%M%S")
        file_path=f"logs/{timestamp}_{user_name}.txt"

        with open(file_path,"w",encoding="utf-8") as f:
            f.write(f"User: {user_name}\nDate: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\nTopic: {state['topic']}\nLevel: {state['level']}\n\n")
            for i,a in enumerate(state["answers"],1):
                f.write(f"Soru {i}: {a['question']}\n")
                f.write(f"Cevap: {a['user_answer']}\n")
                f.write(f"Doğru Cevap: {a['correct_answer']}\n")
                f.write(f"Doğru mu: {'✅' if a['is_correct'] else '❌'}\n\n")

        del USER_STATE[user_id]


# ------------------ RUN ------------------
def main():
    app=Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(CallbackQueryHandler(handle_buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,handle_answer))
    print("🤖 Bot çalışıyor...")
    app.run_polling()


# ================== Question Generators ==================
def generate_question(topic, level):
    if topic == "add": return generate_add_sub(level)
    if topic == "mul": return generate_mul_div(level)
    if topic == "fractions": return generate_fractions(level)
    if topic == "decimals": return generate_decimals(level)
    if topic == "powers": return generate_powers(level)
    if topic == "equations": return generate_equations(level)

# 1️⃣ Toplama & Çıkarma
def generate_add_sub(level, num_questions=5):
    questions = {}
    for _ in range(num_questions):
        if level == 1: nums = [random.randint(0,10) for _ in range(3)]
        elif level == 2: nums = [random.randint(-50,50) for _ in range(5)]
        else: nums = [random.randint(-100,100) for _ in range(7)]
        q = "".join([f"{'+' if n>=0 else ''}{n}" for n in nums])[1:]
        questions[q] = sum(nums)
    return questions

# 2️⃣ Çarpma & Bölme
def generate_mul_div(level, num_questions=5):
    questions = {}
    for _ in range(num_questions):
        if level == 1:
            a,b = random.randint(1,10), random.randint(1,10)
            q = f"{a} * {b}"; questions[q] = a*b
        elif level == 2:
            a,b,c = random.randint(1,20), random.randint(1,10), random.randint(1,5)
            q = f"({a}*{b}) / {c}"; questions[q] = (a*b)/c
        else:
            nums = [random.randint(1,50) for _ in range(4)]
            q = "*".join(map(str,nums)); questions[q] = eval(q)
    return questions

# 3️⃣ Kesir İşlemleri
def generate_fractions(level,num_questions=5):
    questions = {}
    for _ in range(num_questions):
        if level == 1:
            a,b=random.randint(1,5),random.randint(1,5)
            q=f"{a}/{b} + {b}/{a}"; questions[q]=float(Fraction(a,b)+Fraction(b,a))
        elif level == 2:
            a,b,c,d=random.randint(1,10),random.randint(1,10),random.randint(1,10),random.randint(1,10)
            q=f"{a}/{b} - {c}/{d}"; questions[q]=float(Fraction(a,b)-Fraction(c,d))
        else:
            a,b,c,d=random.randint(1,20),random.randint(1,20),random.randint(1,20),random.randint(1,20)
            q=f"{a}/{b} + {c}/{d} - {a}/{d}"; questions[q]=float(Fraction(a,b)+Fraction(c,d)-Fraction(a,d))
    return questions

# 4️⃣ Ondalık Sayılar
def generate_decimals(level,num_questions=5):
    questions={}
    for _ in range(num_questions):
        if level==1: a,b=round(random.uniform(0,10),1),round(random.uniform(0,10),1); q=f"{a}+{b}"; questions[q]=round(a+b,2)
        elif level==2: a,b,c=round(random.uniform(-20,20),1),round(random.uniform(-20,20),1),round(random.uniform(-20,20),1); q=f"{a}+{b}-{c}"; questions[q]=round(a+b-c,2)
        else: nums=[round(random.uniform(-50,50),2) for _ in range(4)]; q=" + ".join(map(str,nums)); questions[q]=round(sum(nums),2)
    return questions

# 5️⃣ Üslü Sayılar
def generate_powers(level,num_questions=5):
    questions={}
    for _ in range(num_questions):
        if level==1: a,b=random.randint(1,5),random.randint(1,3); q=f"{a}^{b}"; questions[q]=a**b
        elif level==2: a,b,c=random.randint(1,5),random.randint(1,3),random.randint(1,3); q=f"{a}^{b}*{c}^{b}"; questions[q]=(a**b)*(c**b)
        else: a,b,c,d=random.randint(1,5),random.randint(1,3),random.randint(1,3),random.randint(1,3); q=f"{a}^{b}*{c}^{d}"; questions[q]=(a**b)*(c**d)
    return questions

# 6️⃣ Denklem Çözme
def generate_equations(level,num_questions=5):
    questions={}
    for _ in range(num_questions):
        if level==1: a,b,c=random.randint(1,10),random.randint(0,10),random.randint(10,50)
        elif level==2: a,b,c=random.randint(1,20),random.randint(-10,10),random.randint(10,100)
        else: a,b,c=random.randint(1,50),random.randint(-50,50),random.randint(50,200)
        q=f"{a}*x + {b} = {c}"; questions[q]=(c-b)/a
    return questions



def generate_equations(level, num_questions=5):
    questions = {}
    for _ in range(num_questions):
        if level == 1:
            a = random.randint(1, 10)
            b = random.randint(-10, 10)
            e = random.randint(0, 50)
            q = f"{a}*x + {b} = {e}"
            questions[q] = (e - b) / a

        elif level == 2:
            while True:
                a = random.randint(1, 10)
                b = random.randint(-10, 10)
                c = random.randint(1, 10)  # c ≠ 0
                d = random.randint(1, 5)
                e = random.randint(-10, 10)
                denom = c*d - a
                if denom != 0:
                    break
            q = f"({a}*x + {b}) / {c} = {d}*x + {e}"
            questions[q] = (b - c*e) / denom

        else:
            while True:
                a = random.randint(1, 10)
                b = random.randint(-10, 10)
                c = random.randint(1, 10)  # c ≠ 0
                d = random.randint(1, 10)
                e = random.randint(-10, 10)
                f = random.randint(1, 10)  # f ≠ 0
                denom = c*d - a*f
                if denom != 0:
                    break
            q = f"({a}*x + {b}) / {c} = ({d}*x + {e}) / {f}"
            questions[q] = (b*f - c*e) / denom
    return questions



# ================== RUN ==================
if __name__ == "__main__":
    main()




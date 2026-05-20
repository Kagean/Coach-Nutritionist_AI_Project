import sqlite3
import os
from pydantic import BaseModel, Field

# Aynı şekilde yolu burada da sabitliyoruz
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sports_nutrition.db")

class DatabaseQueryInput(BaseModel):
    supplement_name: str = Field(..., description="Sorgulanacak takviyenin adı (Örn: Kreatin)")

def query_supplement_db(supplement_name: str) -> dict:
    """Veritabanından takviyeye ait bilimsel verileri ve limitleri sorgular."""
    conn = sqlite3.connect(DB_PATH)  # Güncellenen satır
    cursor = conn.cursor()

    cursor.execute(
        "SELECT name, safe_limit_grams, scientific_reasoning, side_effects FROM supplements WHERE name LIKE ?",
        (f"%{supplement_name}%",)
    )
    row = cursor.fetchone()
    conn.close()

    if row:
        return {
            "name": row[0],
            "safe_limit_grams": row[1],
            "scientific_reasoning": row[2],
            "side_effects": row[3],
            "found": True
        }
    return {
        "name": supplement_name,
        "safe_limit_grams": 0.0,
        "scientific_reasoning": "Veritabanında bu takviyeye dair veri bulunamadı.",
        "side_effects": "Bilinmiyor.",
        "found": False
    }


def calculate_tdee(height: float, weight: float, age: int, gender: str, activity_level: str, goal: str) -> int:
    """
    Kullanıcının biyometrik verilerine göre günlük harcadığı net kaloriyi (TDEE)
    ve hedefine uygun alması gereken kalori bütçesini deterministik olarak hesaplar.
    """
    # 1. Bazal Metabolizma Hızı (BMR) Hesaplama
    if gender.lower() == "male":
        bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
    else:
        bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161

    # 2. Aktivite Katsayıları (Arkadaşın gibi dövüş sporcuları 'very_active' kategorisine girer)
    activity_multipliers = {
        "sedentary": 1.2,  # Spor yapmayan, masa başı
        "light": 1.375,  # Haftada 1-3 gün hafif spor
        "moderate": 1.55,  # Haftada 3-5 gün orta yoğunlukta spor
        "active": 1.725,  # Haftada 6-7 gün ağır spor
        "very_active": 1.9  # Günde 2 kez ağır antrenman, dövüş sporları, ağır işler
    }

    multiplier = activity_multipliers.get(activity_level.lower(), 1.2)
    tdee = bmr * multiplier

    # 3. Hedefe Göre Kalori Ayarı (Bulk / Cut / Maintain)
    if goal.lower() == "bulk":
        target_calories = tdee + 300  # Temiz kas kütlesi için kalori fazlası
    elif goal.lower() == "cut":
        target_calories = tdee - 500  # Yağ yakımı için kalori açığı
    else:
        target_calories = tdee

    return int(target_calories)
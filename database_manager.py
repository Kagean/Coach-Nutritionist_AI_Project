import sqlite3
import os
from tools import calculate_tdee

# Veritabanının her zaman bu Python dosyasının olduğu klasörde oluşmasını garantiliyoruz
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sports_nutrition.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS supplements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            safe_limit_grams REAL,
            scientific_reasoning TEXT,
            side_effects TEXT
        )
    """)

    supplements_data = [
        # --- ÖNCEKİ TEMEL VERİLER ---
        ("Kreatin Monohidrat", 5.0,
         "İdame dozu günlük 5g'dır. Ancak hızlı doygunluk için 5-7 gün boyunca günde 20g (yükleme fazı) alınabilir. Kas içi ATP resentezini artırır.",
         "Aşırı dozda (20g+) gastrointestinal rahatsızlık. Yükleme fazı 1 haftayı geçmemelidir."),
        ("Beta-Alanin", 6.4,
         "Kas içi karnozin seviyesini artırarak yüksek yoğunluklu antrenmanlarda laktik asit birikimini geciktirir.",
         "Yüksek dozlarda geçici parestezi (karıncalanma hissi)."),
        ("Kafein", 0.4, "Merkezi sinir sistemini uyararak odaklanmayı, güç üretimini ve antrenman hacmini artırır.",
         "Uykusuzluk, taşikardi ve anksiyete."),
        ("Hoca Onaylı Süper Toz", 9.9,
         "Sadece final projelerinde öğrencilerin veritabanı kullandığını kanıtlamak için ATP üretir.",
         "Fazla kullanımı sunum heyecanı yaratır."),
        ("Whey Protein Tozu (İzole/Konsantre)", 50.0,
         "Hızlı emilimi sayesinde antrenman sonrası kas protein sentezini (MPS) akut olarak maksimize eder.",
         "Aşırı tüketimi yağlanmaya ve laktoz intoleransı olanlarda şişkinliğe yol açabilir."),
        ("Kazein Protein", 40.0,
         "Yavaş sindirilen yapısı sayesinde gece boyunca kaslara sürekli amino asit akışı sağlar ve yıkımı önler.",
         "Midede ağırlık hissi."),
        ("L-Sitrülin (Citrulline)", 8.0,
         "Nitrik oksit (NO) üretimini artırarak kaslara giden kan akışını (pump) maksimize eder.",
         "Nadiren hafif mide yanması."),
        ("Omega-3 (Balık Yağı)", 3.0,
         "Hücre zarı akışkanlığını artırır, inflamasyonu (DOMS) azaltır ve eklem sağlığını destekler.",
         "Aşırı dozda kanın pıhtılaşma süresinin uzaması."),
        ("ZMA", 2.0, "Eksikliğinde düşen testosteron seviyelerini optimize eder, derin uyku (REM) kalitesini artırır.",
         "Boş mideye alınmadığında emilim düşüklüğü."),
        ("BCAA", 10.0,
         "Dallı zincirli amino asitler (Lösin, İzolösin, Valin) kas protein yıkımını (katabolizma) azaltır ve antrenman içi enerji sağlar.",
         "Aşırı kullanımı insülin direncini tetikleyebilir."),
        ("L-Karnitin (L-Carnitine)", 3.0,
         "Yağ asitlerini mitokondriye taşıyarak enerji (ATP) üretimini ve yağ yakımını (oksidasyon) destekler.",
         "Yüksek dozda mide bulantısı ve terde balık kokusu."),
        ("L-Glutamin", 15.0,
         "Yoğun antrenman sonrası bağışıklık sistemini güçlendirir ve bağırsak florasını onararak sindirimi düzenler.",
         "Çok yüksek dozlarda hafif sindirim bozukluğu."),
        ("L-Arjinin (Arginine)", 6.0,
         "Damar genişlemesi (vazodilatasyon) sağlayarak kaslara besin taşınımını hızlandırır.",
         "Mide bozulması ve ishal."),
        ("Taurin", 3.0, "Hücresel hidrasyonu sağlar, oksidatif stresi azaltır ve kas kramplarını önler.",
         "Bilinen ciddi bir toksisitesi yoktur."),
        ("Mass Gainer (Karbonhidrat Tozu)", 150.0,
         "Kalori fazlası oluşturmayı kolaylaştırarak ektomorf (zor kilo alan) bireylerde hacim (bulk) artışını destekler.",
         "Yüksek glisemik indeks nedeniyle kan şekeri dalgalanmaları ve yağlanma."),
        ("Magnezyum", 0.4, "Kas kasılması, sinir sistemi fonksiyonu ve uyku kalitesi için kritik bir mineraldir.",
         "Aşırı alımda ishal (laksatif etki) ve tansiyon düşüklüğü."),
        ("Multivitamin", 1.0,
         "Günlük mikro besin ihtiyacını güvence altına alarak hücresel metabolizmayı ve bağışıklığı destekler.",
         "Yağda eriyen vitaminlerin (A,D,E,K) birikimine bağlı toksisite riski."),
        ("Kollajen (Collagen) Peptitler", 15.0,
         "Eklem, tendon ve bağ dokusu esnekliğini artırarak ağır antrenmanlarda sakatlık riskini azaltır.",
         "Nadiren midede şişkinlik.")
    ]

    for item in supplements_data:
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO supplements (name, safe_limit_grams, scientific_reasoning, side_effects)
                VALUES (?, ?, ?, ?)
            """, item)
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    conn.close()
    print(f"Veritabanı başarıyla oluşturuldu: {DB_PATH}")


if __name__ == "__main__":
    init_db()
import os
from typing import TypedDict, List
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END, START
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from models import DailyMealPlan
import json
from tools import query_supplement_db, calculate_tdee

# .env dosyasındaki API anahtarlarını yükle
load_dotenv()


class AgentState(TypedDict):
    user_request: str
    user_biometrics: dict
    research_notes: str
    final_plan: dict
    errors: List[str]


def read_prompt(filename: str) -> str:
    with open(f"prompts/{filename}", "r", encoding="utf-8") as f:
        return f.read()


llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite-preview",
    temperature=0.7,
    google_api_key=os.getenv("GOOGLE_API_KEY")
)


# ---- AJAN DÜĞÜMLERİ (NODES) ----

def init_node(state: AgentState):
    """Akışı paralel olarak ikiye bölmek için başlangıç noktası (Fan-out)."""
    return {}


def researcher_node(state: AgentState):
    """Ajan 1: Paralel çalışır. Veritabanını sorgular ve bilimsel analiz raporunu hazırlar."""
    prompt = read_prompt("bio_researcher.md")
    user_req_lower = state['user_request'].lower()

    # 1. Gelişmiş Anahtar Kelime Taraması (Birden fazla takviye bulabilir)
    # Veritabanındaki takviyeler ve kullanıcının yazabileceği olası kelimeler
    keywords_map = {
        "Kreatin Monohidrat": ["kreatin", "creatine", "güç", "atp", "yükleme"],
        "Kafein": ["kafein", "caffeine", "kahve", "enerji", "pre-workout"],
        "Beta-Alanin": ["alanin", "beta", "karıncalanma"],
        "Whey Protein Tozu (İzole/Konsantre)": ["whey", "protein tozu", "izole"],
        "Kazein Protein": ["kazein", "casein", "gece proteini"],
        "L-Sitrülin (Citrulline)": ["sitrülin", "citrulline", "pump", "damar"],
        "Omega-3 (Balık Yağı)": ["omega", "balık yağı", "eklem"],
        "ZMA": ["zma", "çinko", "uyku", "testosteron"],
        "BCAA": ["bcaa", "amino asit", "kas yıkımı"],
        "L-Karnitin (L-Carnitine)": ["karnitin", "carnitine", "yağ yakımı", "definisyon", "termo"],
        "L-Glutamin": ["glutamin", "glutamine", "bağışıklık", "bağırsak"],
        "L-Arjinin (Arginine)": ["arjinin", "arginine", "damar genişlemesi"],
        "Taurin": ["taurin", "taurine", "kramp"],
        "Mass Gainer (Karbonhidrat Tozu)": ["gainer", "kilo aldırıcı", "karbonhidrat tozu", "hacim"],
        "Magnezyum": ["magnezyum", "magnesium", "kasılması"],
        "Multivitamin": ["multivitamin", "vitamin", "bağışıklık"],
        "Kollajen (Collagen) Peptitler": ["kollajen", "collagen", "eklem", "tendon", "hyaluronik"],
        "Hoca Onaylı Süper Toz": ["süper toz", "hoca onaylı"]
    }

    target_supplements = []

    # Kullanıcının cümlesinde hangi takviyeler geçiyor kontrol et
    for db_name, search_words in keywords_map.items():
        if any(word in user_req_lower for word in search_words):
            target_supplements.append(db_name)

    # Akıllı Varsayılan (Fallback) Mekanizması
    # Eğer kullanıcı spesifik bir toz söylemediyse ama "kas/bulk" dediyse temel bir paket öner
    if not target_supplements:
        if "kas" in user_req_lower or "hacim" in user_req_lower or "bulk" in user_req_lower:
            target_supplements = ["Kreatin Monohidrat", "Whey Protein Tozu"]
        elif "uyku" in user_req_lower or "yorgunluk" in user_req_lower:
            target_supplements = ["ZMA", "Omega-3"]
        else:
            target_supplements = ["Whey Protein Tozu"]  # En risksiz varsayılan

    # 2. Bulunan TÜM takviyeleri veritabanından çek ve metin olarak birleştir
    db_results_text = ""
    for supp in target_supplements:
        res = query_supplement_db(supp)
        if res.get("found"):
            db_results_text += (
                f"- Takviye: {res['name']}\n"
                f"  Güvenli Limit: {res['safe_limit_grams']}g\n"
                f"  Bilimsel Gerekçe: {res['scientific_reasoning']}\n"
                f"  Yan Etkiler: {res['side_effects']}\n\n"
            )

    # 3. Veritabanından gelen çoklu bilgileri LLM'e bağlam olarak veriyoruz
    system_instructions = (
        f"{prompt}\n\n"
        f"GÜVENİLİR VERİTABANI VERİLERİ:\n"
        f"{db_results_text if db_results_text else 'Veritabanında uygun takviye bulunamadı.'}"
    )

    response = llm.invoke([
        SystemMessage(content=system_instructions),
        HumanMessage(content=state['user_request'])
    ])

    return {"research_notes": response.content}


def planner_node(state: AgentState):
    """Ajan 2: Researcher'ın notlarını BEKLER, matematiği hesaplar ve ona göre nihai planı çıkarır."""
    prompt = read_prompt("safety_critic.md")
    bio = state["user_biometrics"]

    # 1. Aracı çalıştırıp net kalori bütçesini buluyoruz (Deterministik Katman)
    exact_calories = calculate_tdee(
        height=bio["height"],
        weight=bio["weight"],
        age=bio["age"],
        gender=bio["gender"],
        activity_level=bio["activity_level"],
        goal=bio["goal"]
    )

    # 2. LLM'e bu kaloriyi bir kelepçe gibi takıyoruz
    system_instructions = (
        f"{prompt}\n\n"
        f"KATI PARS GÜVENLİK KURALI:\n"
        f"Kullanıcının biyometrik hesaplamalarına göre günlük kalori bütçesi KESİNLİKLE {exact_calories} kcal olmak zorundadır.\n"
        f"Yazacağın öğünlerin toplam kalorisi tam olarak bu sayıya eşit olmalıdır. Kafana göre kalori belirleyemezsin.\n\n"
        f"Araştırmacı Notları: {state.get('research_notes', 'Not bulunamadı.')}"
    )

    structured_llm = llm.with_structured_output(DailyMealPlan)

    try:
        validated_plan = structured_llm.invoke([
            SystemMessage(content=system_instructions),
            HumanMessage(content=f"Kullanıcı İsteği: {state['user_request']}")
        ])
        return {"final_plan": validated_plan.model_dump(), "errors": []}
    except Exception as e:
        return {"errors": [f"Pydantic Doğrulama Hatası: {str(e)}"]}


def verifier_node(state: AgentState):
    """BİRLEŞME NOKTASI (Fan-in): İki ajan da işini bitirdiğinde burası tetiklenir.
    Hocanın bahsettiği 'geçer not alma' ve son kontrol kontrolü burada yapılır."""

    # Eğer planner_node aşamasında bir Pydantic hatası oluştuysa akışı durdurur
    if state.get("errors"):
        return {"errors": state["errors"]}

    # Burada istersen ek bir mantıksal kontrol yapabilirsin.
    # Planlayıcının çıkardığı diyet ile araştırmacının notları uyuşuyor mu diye bakılır.
    return {}


# ---- GRAF AKIŞINI KURMA (PARALEL MİMARİ) ----

workflow = StateGraph(AgentState)

workflow.add_node("researcher", researcher_node)
workflow.add_node("planner", planner_node)

workflow.set_entry_point("researcher")
workflow.add_edge("researcher", "planner")
workflow.add_edge("planner", END)

app = workflow.compile()

# ---- ÇALIŞTIRMA VE EKRANA YAZDIRMA ----
if __name__ == "__main__":
    inputs = {
        "user_request": "Kas kütlemi artırmak istiyorum, bana veritabanındaki takviyelerle uyumlu bir beslenme planı çıkar.",
        "user_biometrics": {
            "height": 183.0,
            "weight": 81.0,
            "age": 24,
            "gender": "male", #male, female
            "activity_level": "light",  # sedentary: Spor yapmayan, light: Haftada 1-3 gün hafif spor, moderate: Haftada 3-5 gün orta yoğunlukta spor, active: Günde 2 kez ağır antrenman, dövüş sporları, ağır işler, very_active: Haftada 6-7 gün ağır spor,
            "goal": "cut"   # bulk: Temiz kas kütlesi için kalori fazlası, cut: Yağ yakımı için kalori açığı
        }
    }

    print("\n Multi-Agent Sistemi Başlatıldı...")

    for output in app.stream(inputs):
        for key, value in output.items():
            if key not in ["researcher", "planner"]:
                continue

            print(f"\n" + "=" * 30)
            print(f" {key.upper()} ADIMI TAMAMLANDI")
            print("=" * 30)

            safe_value = value or {}

            if key == "researcher":
                # Researcher'ın bilimsel makale gibi olan metnini yazdırıyoruz
                notes = safe_value.get("research_notes", "")
                if isinstance(notes, list) and len(notes) > 0:
                    print(notes[0].get("text", "Not bulunamadı."))
                else:
                    print(notes)

            elif key == "planner":
                # Eğer Pydantic bir güvenlik hatası fırlattıysa onu bas
                if safe_value.get("errors"):
                    print(f" SİSTEM DURDURULDU: {safe_value['errors'][0]}")
                else:
                    # Hata yoksa planı JSON olarak harika bir formatta bas
                    print(" PLAN ONAYLANDI:\n")
                    plan = safe_value.get("final_plan", {})
                    print(json.dumps(plan, indent=4, ensure_ascii=False))
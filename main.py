import os
from typing import TypedDict, List
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END, START
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from models import DailyMealPlan
import json
from tools import query_supplement_db, calculate_tdee

# Load API keys from .env file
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


# ---- AGENT NODES ----

def init_node(state: AgentState):
    """Akışı paralel olarak ikiye bölmek için başlangıç noktası (Fan-out)."""
    return {}


def researcher_node(state: AgentState):
    """Ajan 1: Paralel çalışır. Veritabanını sorgular ve bilimsel analiz raporunu hazırlar."""
    prompt = read_prompt("bio_researcher.md")
    user_req_lower = state['user_request'].lower()

    # 1. Advanced Keyword Scanning (Can identify multiple supplements)
    # Database supplements and possible keywords the user might use
    keywords_map = {
        "Kreatin Monohidrat": ["kreatin", "creatine", "güç", "atp", "yükleme", "power", "strength", "loading"],
        "Kafein": ["kafein", "caffeine", "kahve", "enerji", "pre-workout", "energy", "focus", "tired"],
        "Beta-Alanin": ["alanin", "beta", "karıncalanma", "endurance", "tingling"],
        "Whey Protein Tozu (İzole/Konsantre)": ["whey", "protein tozu", "izole", "protein", "muscle", "recovery"],
        "Kazein Protein": ["kazein", "casein", "gece proteini", "night", "slow release"],
        "L-Sitrülin (Citrulline)": ["sitrülin", "citrulline", "pump", "damar", "veins", "blood flow"],
        "Omega-3 (Balık Yağı)": ["omega", "balık yağı", "eklem", "fish oil", "joints"],
        "ZMA": ["zma", "çinko", "uyku", "testosteron", "sleep", "zinc", "magnesium"],
        "BCAA": ["bcaa", "amino asit", "kas yıkımı", "muscle breakdown"],
        "L-Karnitin (L-Carnitine)": ["karnitin", "carnitine", "yağ yakımı", "definisyon", "termo", "fat loss",
                                     "weight loss", "shred"],
        "L-Glutamin": ["glutamin", "glutamine", "bağışıklık", "bağırsak", "immunity", "gut"],
        "L-Arjinin (Arginine)": ["arjinin", "arginine", "damar genişlemesi", "vasodilation"],
        "Taurin": ["taurin", "taurine", "kramp", "cramp"],
        "Mass Gainer (Karbonhidrat Tozu)": ["gainer", "kilo aldırıcı", "karbonhidrat tozu", "hacim", "weight gain",
                                            "mass", "bulking"],
        "Magnezyum": ["magnezyum", "magnesium", "kasılması", "muscle contraction"],
        "Multivitamin": ["multivitamin", "vitamin", "bağışıklık", "health", "wellness"],
        "Kollajen (Collagen) Peptitler": ["kollajen", "collagen", "eklem", "tendon", "hyaluronik", "skin", "joints"],
        "Hoca Onaylı Süper Toz": ["süper toz", "hoca onaylı", "super powder", "presentation", "teacher approved"]
    }

    target_supplements = []

    # Check which supplements are mentioned in the user's request
    for db_name, search_words in keywords_map.items():
        if any(word in user_req_lower for word in search_words):
            target_supplements.append(db_name)

    # Smart Fallback Mechanism
    # If the user didn't specify a powder but mentioned "muscle/bulk", suggest a base pack
    if not target_supplements:
        if any(word in user_req_lower for word in ["kas", "hacim", "bulk", "muscle", "mass"]):
            target_supplements = ["Kreatin Monohidrat", "Whey Protein Tozu (İzole/Konsantre)"]
        elif any(word in user_req_lower for word in ["uyku", "yorgunluk", "sleep", "tired", "fatigue"]):
            target_supplements = ["ZMA", "Omega-3 (Balık Yağı)"]
        else:
            target_supplements = ["Whey Protein Tozu (İzole/Konsantre)"]  # En risksiz varsayılan

    # 2. Retrieve all found supplements from the database and combine as text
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

    # 3. Provide multi-data as context to the LLM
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

    # 1. Execute tool to find net calorie budget (Deterministic Layer)
    exact_calories = calculate_tdee(
        height=bio["height"],
        weight=bio["weight"],
        age=bio["age"],
        gender=bio["gender"],
        activity_level=bio["activity_level"],
        goal=bio["goal"]
    )

    # 2. Impose this calorie count on the LLM as a constraint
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

# ---- SETUP GRAPH FLOW (PARALLEL ARCHITECTURE) ----

workflow = StateGraph(AgentState)

workflow.add_node("researcher", researcher_node)
workflow.add_node("planner", planner_node)

workflow.set_entry_point("researcher")
workflow.add_edge("researcher", "planner")
workflow.add_edge("planner", END)

app = workflow.compile()

# ---- RUN AND PRINT ----
if __name__ == "__main__":
    inputs = {
        "user_request": "Kas kütlemi artırmak istiyorum, bana veritabanındaki takviyelerle uyumlu bir beslenme planı çıkar.",
        "user_biometrics": {
            "height": 183.0,
            "weight": 81.0,
            "age": 24,
            "gender": "male", #male, female
            "activity_level": "light",  # sedentary: Spor yapmayan, light: Haftada 1-3 gün hafif spor, moderate: Haftada 3-5 gün orta yoğunlukta spor, active: Günde 2 kez ağır antrenman, dövüş sporları, ağır işler, very_active: Haftada 6-7 gün ağır spor,
            "goal": "bulk"   # bulk: Temiz kas kütlesi için kalori fazlası, cut: Yağ yakımı için kalori açığı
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
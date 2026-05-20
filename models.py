from pydantic import BaseModel, Field, field_validator, model_validator
from typing import List


class SupplementRecommendation(BaseModel):
    name: str = Field(..., description="Takviye adı")
    dosage: float = Field(..., description="Gram cinsinden dozaj")
    is_loading_phase: bool = Field(default=False,
                                   description="Kullanıcı kreatin yükleme fazında mı? (Sadece kreatin için geçerlidir)")
    reasoning: str = Field(..., description="Neden önerildiği")

    # Akıllı Güvenlik Bariyeri (Context-Aware Guardrail)
    @model_validator(mode='after')
    def check_safety_limit(self):
        name_lower = self.name.lower()

        if "kreatin" in name_lower or "creatine" in name_lower:
            # 1. Senaryo: Kullanıcı yükleme fazındaysa 20 grama kadar izin ver
            if self.is_loading_phase and self.dosage > 20.0:
                raise ValueError(f"GÜVENLİK İHLALİ: Kreatin yükleme fazı dozu 20g'ı aşamaz! Verilen: {self.dosage}g")

            # 2. Senaryo: Yükleme fazında değilse (normal kullanım) 5 gramı geçemez
            elif not self.is_loading_phase and self.dosage > 5.0:
                raise ValueError(
                    f"GÜVENLİK İHLALİ: Normal (idame) kullanımda kreatin limiti 5g'dır. Verilen: {self.dosage}g çok yüksek.")

        return self


class Meal(BaseModel):
    meal_time: str
    description: str
    calories: int
    protein: int
    carbs: int
    fat: int


class DailyMealPlan(BaseModel):
    total_calories: int = Field(..., gt=1200, lt=5000)
    meals: List[Meal]
    supplements: List[SupplementRecommendation]
    health_notes: str
    is_safe: bool = Field(default=True)

    @field_validator('total_calories')
    @classmethod
    def check_calorie_range(cls, v):
        if v < 1500:
            raise ValueError("Kritik Uyarı: Günlük 1500 kalorinin altı sporcular için yetersizdir.")
        return v